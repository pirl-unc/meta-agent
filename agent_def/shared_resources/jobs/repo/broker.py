#!/usr/bin/env python3
"""The host side of the job broker: turn agents' job requests into Slurm jobs.

    python3 broker.py JOBS_DIR            # loop until stopped (broker.sbatch keeps it running)
    python3 broker.py JOBS_DIR --once     # one pass, for tests and checks

JOBS_DIR is the job system's state folder: spool/, control/, state/. The tuning files
(policy.yaml, settings/<agent>.yaml) are where site.yaml's paths.tuning says, which is
the Resource Audit's own output folder, and tuning/ beside spool/ when it names none. This code runs from a released version under JOBS_DIR/versions/, which
no agent can write, and takes every image, bind and mode from that version's
agents.yaml and site.yaml (registry.py); a request says only what to run (D-103).

Each loop, for every folder under spool/: write a heartbeat; stamp each new request with
its context (the project, Claude home and rerun clone it runs with: the defaults, the
context of the agent's live session for a job that session asked for, or what an
endorsement under control/<agent>/ names, which only the Meta-Agent and the loop drivers
can write); submit every request that has job.yaml and no status.yaml, once its `after`
jobs have Slurm ids, with the resources tuning/settings/<agent>.yaml gives the job's
name, else the policy's defaults for its kind, else what the agent asked, all capped;
refresh the state of every PENDING or RUNNING job from squeue and, when it has left the
queue, from sacct; cancel a job whose directory holds a `cancel` file.

The Slurm script a job runs is complete when it is submitted: the apptainer command with
every bind, the program and its arguments. Slurm copies it at submission, so nothing an
agent can write is read when the job starts.

The broker needs sbatch, squeue, sacct and scancel on PATH and the spool folders
readable and writable. It rereads the policy on every loop. It never runs agent
commands itself.
"""
import argparse
import calendar
import json
import shlex
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from commit_audits import commit_quiet, commit_requests  # noqa: E402
from sitefile import read_site  # noqa: E402
import registry as registry_mod  # noqa: E402

ROOT_DIR = Path(__file__).resolve().parent   # this code: a released version, read-only to every agent
LOOP_KINDS = ("analysis_loop", "trust_loop")
CONTEXT_KEYS = ("project", "claude_home", "rerun", "remote_control")
ALLOWED_TOOLS = "Bash,Read,Edit,Write,MultiEdit,NotebookEdit,Glob,Grep,LS,WebFetch,WebSearch,Skill,TodoWrite"
FINAL = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL", "BOOT_FAIL", "DEADLINE", "PREEMPTED"}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime())


def utc(local_stamp):
    """An sacct or squeue time (the host's local clock, no offset) as UTC with an offset;
    the same string back when it is not a time."""
    try:
        epoch = time.mktime(time.strptime(local_stamp, "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return local_stamp
    return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(epoch))


def log(msg):
    print(f"{now()} {msg}", flush=True)


def read(p):
    return (yaml.safe_load(p.read_text()) or {}) if p.exists() else {}


def write(p, doc):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(yaml.safe_dump(doc, sort_keys=False))
    os.replace(tmp, p)


def agent_name(spool):
    """spool/<agent>/ : the folder name is the agent."""
    return spool.name


def mem_mb(s):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([KMGT]?)B?\s*", str(s), re.I)
    if not m:
        raise ValueError(f"memory {s!r}")
    n, unit = float(m.group(1)), m.group(2).upper()
    return n * {"": 1, "K": 1 / 1024, "M": 1, "G": 1024, "T": 1024 * 1024}[unit]


def time_s(s):
    parts = str(s).split("-")
    days = int(parts[0]) if len(parts) == 2 else 0
    hms = [int(x) for x in parts[-1].split(":")]
    while len(hms) < 3:
        hms.insert(0, 0)
    return days * 86400 + hms[0] * 3600 + hms[1] * 60 + hms[2]


def mem_text(mb):
    """Memory as a request writes it, from megabytes: whole gigabytes where it divides."""
    mb = int(mb + 0.999)
    return f"{mb // 1024}G" if mb >= 1024 and mb % 1024 == 0 else f"{mb}M"


def time_text(seconds):
    """A time limit as a request writes it, from seconds."""
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def session_model(policy, settings=None):
    """The model an unattended session runs on, or None to leave it to the account.

    An unattended session has no one to pick a model: it reads the agent's own
    claude_home, only the Meta-Agent's names one, and every other agent silently took
    the account default. Five auditors re-audited the whole analysis on Sonnet on
    2026-09-25 and nothing said so (D-99, D-101). policy.yaml names it for every agent;
    settings/<agent>.yaml wins, so one agent can differ without moving the rest.
    """
    return (settings or {}).get("session_model") or policy.get("session_model")


def resources(policy, job, settings=None):
    """CPUs, memory and time for a job, and where each came from.

    The order: the kind's defaults in policy.yaml; then what the agent asked for
    (cpus, mem, time in the request); then, winning over both, the entry for the
    job's name in settings/<agent>.yaml, or, when the name matches none, the entry for
    a file the command runs (`argv`); then the caps.

    Returns the entry's key as well, so the status record says which one applied.
    """
    kinds = policy.get("kinds") or {}
    base = dict(kinds.get("default") or {})
    base.update(kinds.get(job.get("kind") or "default") or {})
    source = {k: "kind" for k in ("cpus", "mem", "time")}
    for k in ("cpus", "mem", "time"):
        if job.get(k):
            base[k] = job[k]; source[k] = "request"
    entries = ((settings or {}).get("jobs") or {})
    key = job.get("name") or ""
    tuned = entries.get(key, {}) or {}
    if not tuned:
        # The settings are keyed on the script's file name, and a job may be named
        # without its extension. The Hess WES alignment was submitted as
        # `21_align_wes`, matched no entry, took the kind's 2 CPUs and 6G, and was
        # killed at 6,292,540K after 11 minutes with its three dependents cancelled;
        # its own entry gives 16 CPUs, 32G and 12 hours, and the run that completed on
        # 2026-10-12 peaked at 33.5 GB (that project's outbox, 2026-10-20). A script
        # the command names decides the entry when the job's name does not.
        for word in job.get("argv") or []:
            cand = str(word).rsplit("/", 1)[-1]
            if cand in entries and (entries[cand] or {}):
                key, tuned = cand, entries[cand] or {}
                break
    for k in ("cpus", "mem", "time"):
        if tuned.get(k):
            base[k] = tuned[k]; source[k] = "settings"
    # What a retry the broker wrote must ask for wins over the entry: the entry is what
    # completed runs used, and the job this one repeats has just died above it.
    for k in ("cpus", "mem", "time"):
        if (job.get("retry_raise") or {}).get(k):
            base[k] = job["retry_raise"][k]; source[k] = "retry"
    caps = policy.get("caps") or {}
    capped = []
    if caps.get("cpus") and int(base["cpus"]) > int(caps["cpus"]):
        base["cpus"] = int(caps["cpus"]); capped.append("cpus")
    if caps.get("mem") and mem_mb(base["mem"]) > mem_mb(caps["mem"]):
        base["mem"] = caps["mem"]; capped.append("mem")
    if caps.get("time") and time_s(base["time"]) > time_s(caps["time"]):
        base["time"] = caps["time"]; capped.append("time")
    return base, capped, source, (key if tuned else None)


# policy.yaml and settings/<agent>.yaml are tuning the Resource Audit writes; they are
# not authority. A key that would be (a bind, an image, a path, a Claude home, a project,
# Apptainer arguments) is refused outright, and every value that reaches the Slurm
# script is checked for shape, so tuning can never add a line to it (D-103).
FORBIDDEN_TUNING = {"binds", "bind", "image", "images", "paths", "path", "claude_home", "claude_homes",
                    "projects", "project", "agents", "roles", "apptainer", "apptainer_args",
                    "extra_apptainer_args", "env", "command", "argv"}
SAFE = {"partition": re.compile(r"^[A-Za-z0-9_.,-]{1,64}$"),
        "account": re.compile(r"^[A-Za-z0-9_.-]{1,64}$"),
        "notify_email": re.compile(r"^[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+$"),
        "session_model": re.compile(r"^[A-Za-z0-9_.:\[\]-]{1,64}$"),
        "cpus": re.compile(r"^[1-9][0-9]{0,3}$"),
        "mem": re.compile(r"^[0-9]+(\.[0-9]+)?[KMGT]?B?$", re.I),
        "time": re.compile(r"^([0-9]+-)?[0-9]{1,3}(:[0-9]{2}){0,2}$")}


TUNING_SAID = set()


def tuning_folder(root):
    """The folder policy.yaml and settings/ are in, which site.yaml's paths.tuning names
    (registry.py). It is read every pass, so a configured folder that is not there yet
    falls back to tuning/ beside spool/ and is said once rather than stopping the loop."""
    named = (registry_mod.site_doc(ROOT_DIR).get("paths") or {}).get("tuning")
    tuning = registry_mod.tuning_dir(ROOT_DIR, root)
    if named and Path(named) != tuning and named not in TUNING_SAID:
        TUNING_SAID.add(named)
        log(f"tuning: site.yaml names {named}, which is not a folder; reading {tuning}")
    return tuning


def tuning_problems(doc, what):
    """Keys in a tuning file that would be authority, found anywhere in it."""
    found = []
    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if str(k) in FORBIDDEN_TUNING:
                    found.append(f"{what}: {'.'.join(path + [str(k)])} is authority, not tuning; it belongs in agents.yaml or site.yaml")
                walk(v, path + [str(k)])
        elif isinstance(node, list):
            for v in node:
                walk(v, path)
    walk(doc or {}, [])
    return found


def check_script_values(policy, res, model):
    """Every tuning value the Slurm script will carry, checked for shape."""
    vals = {"partition": policy.get("partition"), "account": policy.get("account"),
            "notify_email": policy.get("notify_email"), "session_model": model,
            "cpus": res.get("cpus"), "mem": res.get("mem"), "time": res.get("time")}
    for k, v in vals.items():
        if v in (None, "") and k not in ("partition", "cpus", "mem", "time"):
            continue
        if not SAFE[k].match(str(v)):
            raise ValueError(f"{k} {str(v)[:60]!r} is not a {k} (tuning/policy.yaml or settings)")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


# The one Slurm query this program makes, and the cache that keeps its rate inside
# Research Computing's guideline of one call every two minutes per user (D-96).
# slurmctld serves every user on the cluster, so a tight polling loop here is felt
# as slow squeue/sbatch/scancel by everyone, including our own jobs.
_QUEUE = {"at": 0.0, "rows": []}


def queue_snapshot(root, min_interval=0):
    """The user's Slurm jobs, written to queue.yaml; returns ([{id, name, state, node, elapsed,
    cpus, mem, time_limit, started_at}], refetched), the last four fields so that an allocation
    can be costed. Slurm is asked at most once every min_interval seconds; in between, the rows
    from the last call are returned unchanged and refetched is False."""
    # Keyed on when the call was made, not on whether it returned rows: an empty queue is
    # an answer, and treating it as "no cache" would poll Slurm every pass when idle.
    if min_interval and _QUEUE["at"] and time.time() - _QUEUE["at"] < min_interval:
        return _QUEUE["rows"], False
    # The partition is in the row because a session's name does not say whether it is a
    # job: both are `<short name>-<slot>`, and the partition is what tells them apart, so
    # a reader of queue.yaml can see which it is looking at rather than inferring it from
    # the memory the allocation holds.
    r = run(["squeue", "-h", "-u", os.environ.get("USER", ""),
             "-o", "%i|%j|%T|%N|%M|%C|%m|%l|%S|%P"])
    rows = []
    if r.returncode == 0:
        for line in r.stdout.strip().splitlines():
            f = (line.split("|") + [""] * 10)[:10]
            rows.append({"id": f[0], "name": f[1], "state": f[2], "node": f[3], "elapsed": f[4],
                         "cpus": f[5], "mem": f[6], "time_limit": f[7],
                         "started_at": utc(f[8]) if f[8] not in ("", "N/A") else None,
                         "partition": f[9]})
    elif _QUEUE["at"]:
        return _QUEUE["rows"], False   # a failed call is not an empty queue
    _QUEUE.update({"at": time.time(), "rows": rows})
    write(root / "queue.yaml", {"taken_at": now(), "jobs": rows})
    return rows, True


def rss_kb(text):
    """An sacct MaxRSS such as 4981384K, 1.5G or 2048M as kilobytes; None when absent."""
    if not text:
        return None
    m = re.match(r"^\s*([0-9.]+)([KMGT]?)\s*$", text)
    if not m:
        return None
    return int(float(m.group(1)) * {"": 1 / 1024, "K": 1, "M": 1024, "G": 1024 ** 2, "T": 1024 ** 3}[m.group(2)])


_ALLOC = {"at": 0.0}


def record_allocations(root, min_interval=0):
    """The interactive allocations the user starts with srun or salloc, with what they
    asked for and what they used, appended to allocations.yaml so the Resource Audit can
    cost them the way it costs jobs.

    Asked of sacct directly rather than derived from the difference between two squeue
    snapshots (D-96). The snapshot diff could only see an allocation that outlived the
    interval between two snapshots, so raising that interval to respect the cluster's
    Slurm guideline would have blinded it to short allocations; sacct is the accounting
    record and holds every allocation whatever its length. sacct also reads slurmdbd
    rather than slurmctld, so this costs the scheduler nothing.

    Jobs a spool submitted carry their own status.yaml and are skipped, as is the broker
    chain. Rows are keyed by job id, so repeating this records nothing twice."""
    if min_interval and _ALLOC["at"] and time.time() - _ALLOC["at"] < min_interval:
        return
    path = root / "allocations.yaml"
    doc = read(path)
    known = {str(r.get("id")) for r in (doc.get("allocations") or [])}
    # Ask from a day before the last allocation already recorded, so a job that ended
    # while the previous call was in flight is still offered; ids keep it from doubling.
    ends = [r.get("ended_at") for r in (doc.get("allocations") or []) if r.get("ended_at")]
    try:
        last = max(calendar.timegm(time.strptime(e[:19], "%Y-%m-%dT%H:%M:%S")) for e in ends)
        since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(last - 86400))
    except (ValueError, TypeError):
        since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 7 * 86400))
    a = run(["sacct", "-u", os.environ.get("USER", ""), "-S", since, "-n", "-P",
             "-o", "JobID,JobName,State,Elapsed,MaxRSS,TotalCPU,Start,End,AllocCPUS,ReqMem,NodeList,Timelimit"])
    _ALLOC["at"] = time.time()
    if a.returncode != 0:
        return
    recs = [line.split("|") for line in a.stdout.strip().splitlines() if line.strip()]
    steps = {}
    for r in recs:
        if "." in r[0]:
            steps.setdefault(r[0].split(".")[0], []).append(r)
    spooled = set()
    for st in (root / "spool").glob("*/*/status.yaml"):
        sid = read(st).get("slurm_job_id")
        if sid:
            spooled.add(str(sid))
    rows = []
    for main in recs:
        sid = main[0]
        if "." in sid or sid in known or sid in spooled or main[1] == "broker":
            continue
        if main[2].split()[0] not in FINAL:
            continue   # still running; it will be offered again on a later call
        mine = steps.get(sid, [])
        rss = max((rss_kb(r[4]) or 0) for r in mine) if mine else (rss_kb(main[4]) or 0)
        cpu = next((r[5] for r in mine if r[5] and r[5] != "00:00:00"), None) or main[5] or None
        rows.append({"id": sid, "name": main[1], "state": main[2].split()[0], "node": main[10] or None,
                     "cpus": main[8] or None, "mem": main[9] or None,
                     "time_limit": main[11] or None,
                     "started_at": utc(main[6]) if main[6] not in ("Unknown", "") else None,
                     "ended_at": utc(main[7]) if main[7] not in ("Unknown", "") else now(),
                     "elapsed": main[3], "max_rss": f"{rss}K" if rss else None, "cpu_time": cpu})
    if not rows:
        return
    doc.setdefault("allocations", []).extend(rows)
    write(path, doc)
    for r in rows:
        log(f"allocation {r['id']} ({r['name']}): {r['state']} in {r['elapsed']}, {r['cpus']} cpu {r['mem']}, maxrss {r['max_rss']}, cpu {r['cpu_time']}")


def agent_job_running(spool, queue):
    """True while a job this agent submitted is still in the queue.

    A session ends while the compute jobs it submitted go on writing the agent's own
    folder, and the next commit pass then committed a step's output without the manifest
    that records its checksum: for two minutes the repository held an artifact whose own
    manifest contradicted it, which is the signature of a corrupted artifact (the Hess
    manager, 2026-10-30). The queue is read rather than the spools' status files, because
    the spools hold thousands of job folders and this runs every audit_commit_seconds. A
    compute job is named `<short name>-<request id>` and a session `<short name>-1`, both
    built from `Registry.short`, so one prefix covers both.
    """
    try:
        short = REG["reg"].short(agent_name(spool))
    except (registry_mod.RegistryError, AttributeError, KeyError, SystemExit):
        return False
    starts = (f"{short}-", f"{short[:20]}-")
    return any(q["state"] in ("PENDING", "RUNNING", "CONFIGURING", "COMPLETING")
               and (q["name"] == short or str(q["name"]).startswith(starts))
               for q in queue)


def agent_running(policy, spool, queue, after=()):
    """Why an agent_session for this spool must wait, or None.

    `after` names the requests this session depends on. A dependency that has ended is
    better evidence than the freshness window below: the window waits a fixed time after
    the last transcript write because the broker cannot tell an open session from a
    finished one, and a dependency says the session ended. So when every dependency has
    ended and nothing has been written since the last of them ended, the window is
    skipped and Slurm's own dependency does the sequencing (D-130). A human's
    interactive session is no less protected than it was: today ten minutes of idleness
    lets a second session in regardless.
    """
    # This program's own record of what it submitted, which is never stale, so a session
    # started moments ago is seen even between queue snapshots (D-96).
    # Every session request is named <timestamp>_session or <timestamp>_session_after, so
    # this reads a handful of files rather than walking a spool of hundreds of compute jobs.
    for d in sorted(x for x in spool.glob("*_session*") if x.is_dir()):
        if read(d / "status.yaml").get("state") in ("PENDING", "RUNNING"):
            return f"{spool.name}/{d.name} is a session this broker already submitted"
    for q in queue:
        if q["name"] == spool.name and q["state"] in ("PENDING", "RUNNING", "CONFIGURING", "COMPLETING"):
            return f"Slurm job {q['id']} named {spool.name} is {q['state']}"
    # The dependencies, if every one of them is an ended session request here. A
    # dependency in another agent's spool is not: it says that agent's work ended, and
    # nothing about whether a session of this one is still open, so it never skips the
    # window (D-223).
    ended_at = []
    for dep in after or ():
        depdir = registry_mod.request_dir(spool, dep)
        ds = read(depdir / "status.yaml") if depdir is not None and depdir.parent == spool else {}
        if ds.get("state") not in FINAL or not ds.get("ended_at"):
            ended_at = None
            break
        ended_at.append(stamp_seconds(ds["ended_at"]))
    settled = max(ended_at) if ended_at else None

    fresh = int(policy.get("session_fresh_seconds") or 600)
    setup = setup_of(spool.name)
    if setup:
        home = Path(setup, "claude_home", ".claude")
        # The session file is written when the session's status changes, so it
        # stays old through a long busy turn; the transcript is written on every
        # tool call, so both are read.
        for f in list(home.glob("sessions/*.json")) + list(home.glob("projects/*/*.jsonl")):
            mtime = f.stat().st_mtime
            age = time.time() - mtime
            if age >= fresh:
                continue
            if settled is not None and mtime <= settled:
                continue   # written by a session this request waits for, which has ended
            return f"{f.name} written {age:.0f} s ago"
    return None


def stamp_seconds(text):
    """An ISO timestamp from a status.yaml as seconds, the way the rest of this file
    reads one, or 0 when it cannot be read."""
    try:
        return calendar.timegm(time.strptime(str(text)[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return 0.0


# The released registry and the state folder, set by one_pass(); module state so the
# helpers below keep the signatures the rest of this file and the tools call.
REG = {"reg": None, "jobs": None}

# Spool folders named after no agent in this version's registry, already reported. A
# folder left behind by a request that was never registered holds nothing to run, and
# saying so every pass buried the log: 2026-10-27 to 2026-10-28 it wrote several hundred
# lines about one empty folder. A folder that holds requests is reported once per broker
# job, which is often enough to be seen and rare enough to read.
UNKNOWN_SPOOLS = set()


def setup_of(agent):
    """The agent's setup directory on this host, from the registry; None for an agent it
    does not list."""
    try:
        return REG["reg"].setup(agent)
    except (registry_mod.RegistryError, AttributeError):
        return None


def context_record(agent, rid):
    """What the broker stamped on a request when it first saw it: the context it runs
    with and whether it was endorsed. Under state/, which no agent can write."""
    if not REG["jobs"]:
        return {}
    return read(Path(REG["jobs"], "state", agent, f"{rid}.yaml"))


def endorsement(agent, rid):
    """control/<agent>/<request id>.yaml, written by tools/session.py, tools/loop.py or
    tools/trust_loop.py when they run as the Meta-Agent or on the host. No agent binds
    control/ read-write, so an endorsement is what lets a request name a context other
    than the default, or ask for a loop that runs on the host."""
    return read(Path(REG["jobs"], "control", agent, f"{rid}.yaml")) if REG["jobs"] else {}


def live_session_context(spool):
    """The context of this agent's session that the broker submitted and that is queued or
    running now; a job or a follow-up that session asks for runs with the same one, so an
    audit of a Loki copy submits its per-subject jobs against the copy too."""
    best = None
    for f in sorted(Path(REG["jobs"], "state", spool.name).glob("*.yaml")):
        rec = read(f)
        if rec.get("kind") != "agent_session":
            continue
        if read(spool / f.stem / "status.yaml").get("state") in ("PENDING", "RUNNING"):
            best = rec.get("context")
    return dict(best or {})


def stamp(spool, jobdir, job):
    """The request's context, stamped once, the first time the broker sees it; returns
    (record, reason it is refused). one_pass() stamps every new request before it
    refreshes any state, so a job asked for in the last moments of a session still takes
    that session's context."""
    agent, rid = spool.name, jobdir.name
    sf = Path(REG["jobs"], "state", agent, f"{rid}.yaml")
    if sf.exists():
        return read(sf), None
    kind = job.get("kind") or "default"
    end = endorsement(agent, rid)
    asked = [k for k in CONTEXT_KEYS if job.get(k) not in (None, "", "default")]
    if end:
        ctx = {k: str(end.get(k) or "default") for k in CONTEXT_KEYS}
        if end.get("kind") and end.get("kind") != kind:
            return None, f"the endorsement is for kind {end.get('kind')}, the request is {kind}"
    else:
        if asked:
            return None, (f"names {', '.join(asked)}; only a request endorsed under control/ "
                          "(tools/session.py run by the Meta-Agent, or a loop driver) may")
        if kind in LOOP_KINDS:
            driver = "loop" if kind == "analysis_loop" else "trust_loop"
            return None, f"a {kind} is requested with tools/{driver}.py by the Meta-Agent, not from an agent's own folder"
        ctx = {k: "default" for k in CONTEXT_KEYS}
        ctx.update(live_session_context(spool))
    rec = {"kind": kind, "context": ctx, "endorsed": bool(end), "stamped_at": now()}
    sf.parent.mkdir(parents=True, exist_ok=True)
    write(sf, rec)
    return rec, None


def stamp_new(spool):
    """Stamp every request in this folder the broker has not seen yet (see stamp())."""
    for d in sorted(x for x in spool.iterdir() if x.is_dir() and (x / "job.yaml").exists()):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", d.name):
            continue   # submit() refuses it with the reason
        if not Path(REG["jobs"], "state", spool.name, f"{d.name}.yaml").exists() and not (d / "status.yaml").exists():
            rec, why = stamp(spool, d, read(d / "job.yaml"))
            if why:
                fail(d / "status.yaml", spool, d, why)


def fail(status_file, spool, jobdir, reason):
    write(status_file, {"state": "FAILED", "reason": reason, "exit_code": 1, "ended_at": now()})
    log(f"{spool.name}/{jobdir.name}: refused: {reason}")


def argv_of(job):
    """The program and its arguments, as a list of strings; the broker never parses a shell
    string (D-103). None when the request carries none."""
    argv = job.get("argv")
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and "\0" not in a for a in argv):
        return None
    return argv


def env_of(job):
    """The request's environment map, checked: plain names, no value that could end the
    --env argument or add another."""
    env = job.get("env") or {}
    if not isinstance(env, dict):
        raise ValueError("env is not a map")
    for k, v in env.items():
        if not registry_mod.ENV_NAME.match(str(k)) or str(k).upper().startswith(("APPTAINER", "SINGULARITY", "JOBS_")):
            raise ValueError(f"env name {k!r} is not allowed")
        if any(c in str(v) for c in ",\n\r\0"):
            raise ValueError(f"env {k} holds a comma, newline or NUL")
    return {str(k): str(v) for k, v in env.items()}


# Cloning into a folder that exists and is not a clone ends the job before the agent
# starts: "destination path already exists and is not an empty directory", exit 128,
# which is how a Brudno reproducibility session died on 2026-10-28 with its inbox item
# unread. Such a folder is moved aside rather than emptied, because what is in it is
# unknown to this program and nothing here removes an agent's work; the user clears the
# leftovers. A folder that is already a clone is brought to production's head instead.
RERUN_CLONE = (
    "if [ -e {rerun} ]; then\n"
    "    mv -- {rerun} {rerun}.not_a_clone.\"$(date -u +%Y%m%d_%H%M%S)\"\n"
    "fi\n"
    "git clone -q {project} {rerun}")

RERUN_UPDATE = (
    "if [ -d {git} ]; then\n"
    "    HEAD_SHA=\"$(git -C {project} rev-parse HEAD)\"\n"
    "    git -C {rerun} fetch -q origin\n"
    "    git -C {rerun} reset -q --hard \"$HEAD_SHA\"\n"
    "    git -C {rerun} clean -fdq\n"
    "else\n"
    + "".join("    " + line + "\n" for line in RERUN_CLONE.splitlines())
    + "fi")


# A Remote Control session is an interactive one, and Claude Code decides that
# from its terminal: in a batch job there is none, so it falls back to print mode
# and refuses to start without a prompt ("Input must be provided either through
# stdin or as a prompt argument when using --print"). That is how the first phone
# session died, 17 seconds in, with an empty log (2026-10-16). The container runs
# under a pseudo-terminal for that case only. argv is passed through, so nothing
# is re-quoted or re-parsed, and the exit status is the container's.
PTY_SPAWN = ("import pty,sys,os; "
             "os._exit(os.waitstatus_to_exitcode(pty.spawn(sys.argv[1:])))")


def render_container(plan, job, jobdir, session, prompt=None, model=None, env=None, guard_exec=False):
    """The lines of the Slurm script that start the agent's image: every directory the
    binds need, the lock copy, the Reproducibility clone, then one apptainer command whose
    every bind comes from the plan."""
    q = shlex.quote
    out = []
    for path, how in plan.prepare:
        # A bind target that is a file takes no folder and no sentinel: the guard
        # accepts it through AGENT_WRITABLE_FILES instead, and an unguarded mkdir
        # here failed loudly on every start once a registry bound one (2026-12-07).
        line = f"mkdir -p {q(path)}" + (f" && touch {q(path + '/.allow_agent_work')}" if how == "sentinel" else "")
        out.append(f"[ -f {q(path)} ] || {{ {line}; }}")
    if session:
        out.append(f"mkdir -p {q(plan.claude_home)}")
    else:
        out += [f"JOB_HOME={q(str(jobdir / 'home'))}", 'mkdir -p "$JOB_HOME"']
    if plan.lock_source:
        out += ['LOCK="$(mktemp -t contract.lock.XXXXXX)"', f'cp {q(plan.lock_source)} "$LOCK"']
    if plan.empty:
        out.append('EMPTY="$(mktemp -d)"   # bound over what this agent must not read')
    if plan.rerun:
        out.append(f"mkdir -p {q(str(Path(plan.rerun).parent))}")
        if session and plan.rerun_default:
            # Production's HEAD is read before the fetch, not after: the broker commits
            # audit results continuously, and a commit landing between the fetch and the
            # rev-parse gave a sha the clone did not have (2026-09-25).
            out += RERUN_UPDATE.format(git=q(plan.rerun + "/.git"), project=q(plan.project),
                                       rerun=q(plan.rerun)).splitlines()
        else:
            # A job runs while the session uses the clone: it never resets or cleans it.
            out.append(f"if [ ! -d {q(plan.rerun + '/.git')} ]; then")
            out += ["    " + line for line in RERUN_CLONE.format(
                project=q(plan.project), rerun=q(plan.rerun)).splitlines()]
            out.append("fi")
        if plan.data:
            # The clone has the project's shape, so where the data link goes follows it.
            out.append(f"ln -sfn {q(plan.data)} {q(plan.rerun + '/' + plan.data_link)}")
        out.append(f"touch {q(plan.rerun + '/.allow_agent_work')}")
    remote = str(job.get("remote_control") or "").strip() if session else ""
    cmd = ["apptainer", "run" if session or guard_exec else "exec"]
    if session and not remote:
        out.append("TOKEN_ENV=()")
        tok = REG["reg"].token() if REG["reg"] else None
        if tok:
            # A long-lived subscription token (`claude setup-token`), read at job start from
            # a folder no agent binds; never written into this script or a log.
            #
            # An unattended session only. Claude Code refuses to open the Remote Control
            # bridge for a session this token authenticated: "Remote Control requires a
            # full-scope login token. Long-lived tokens (from `claude setup-token` or
            # CLAUDE_CODE_OAUTH_TOKEN) are limited to inference-only for security
            # reasons." The session starts, draws its terminal into the job log and
            # reaches no phone. Three sessions ran that way before the cause was read
            # out of the client (2026-10-18). A remote-controlled session authenticates
            # from the login in the agent's own /claude_home, as the host launchers do.
            out.append(f'[[ -r {q(tok)} ]] && TOKEN_ENV=(--env "CLAUDE_CODE_OAUTH_TOKEN=$(tr -d \'[:space:]\' < {q(tok)})")')
        cmd.append('${TOKEN_ENV[@]+"${TOKEN_ENV[@]}"}')
    # The node's resolver files: dropping bind-paths leaves the container's resolv.conf
    # empty on the batch nodes, so nothing resolves and no session reaches Anthropic
    # (2026-12-08, c0522: five of five lookups failed without them, none with them).
    cmd += ["--containall", "--cleanenv", "--no-mount", "home,cwd,hostfs,bind-paths",
            "--bind", "/etc/resolv.conf:/etc/resolv.conf:ro",
            "--bind", "/etc/hosts:/etc/hosts:ro",
            "--pwd", plan.workdir]
    # Where the tool store is bound, for a lock that names a pinned tool by its version
    # alone: the contract's resolver reads AGENT_TOOLS first (versioning.md).
    if plan.tools:
        cmd += ["--env", q(f"AGENT_TOOLS={plan.tools}")]
    if plan.workdir != "/workspace":
        # A project with one folder per agent gives the agent a working tree of its own
        # inside the project. The image's guard reads it from AGENT_WORKDIR and refuses a
        # write outside it; unset, the guard takes /workspace, which this project has not
        # got. Passed only where the working tree has moved, so nothing changes for an
        # agent that works at /workspace.
        cmd += ["--env", q(f"AGENT_WORKDIR={plan.workdir}")]
        # The agent's channels, which in this layout are beside its code rather than
        # inside its working tree: without this a session reads the empty folder next to
        # its work and misses every inbox item (D-367).
        comms = [d for _, d, _ in plan.binds if d == "/agent_lib/comms"]
        if comms:
            cmd += ["--env", q(f"AGENT_COMMS={comms[0]}")]
        # The commit of the code this session runs, read where the repository is whole:
        # the copy bound into the container has no .git, so a result written from it named
        # its own code `unknown` (D-368). The last commit that changed this agent's own
        # shared code, not the repository's tip, with the state beside it, which is what
        # the terminal launcher's code_version() passes and what every agent's
        # install_lib.py reads. An auditor refuses a changed verdict on an unchanged
        # subject at the same commit, so a version that moved with every unrelated commit
        # would let a verdict drift unremarked, and a short hash here against a full one
        # there reads as a change that never happened.
        shared = [s for s, d, _ in plan.binds
                  if d in ("/agent_lib/lib", "/agent_lib/tools", "/agent_lib/tests")]
        if shared:
            # Each path is asked of the repository that holds it. An agent whose shared
            # code spans both definition repositories, which every type the general
            # repository defines and a domain refines does, used to be asked as one git
            # call with a pathspec from the other repository in it: git answers that with
            # "is outside repository" and exit 128, and `set -e` killed the session three
            # seconds in with both logs empty. Where the code does span two, the hashes
            # are joined with `+`: a reader comparing one run against the next still sees
            # a change in either repository, which is what this value is for.
            out.append("AGENT_COMMIT=; AGENT_COMMIT_STATE=clean")
            out.append("_agent_roots=")
            for path in shared:
                out.append(f'_r="$(git -C {q(path)} rev-parse --show-toplevel 2>/dev/null)"')
                out.append('case " $_agent_roots " in *" $_r "*) ;; *)')
                out.append('  [ -n "$_r" ] && _agent_roots="$_agent_roots $_r" ;;')
                out.append('esac')
            out.append('for _r in $_agent_roots; do')
            paths = " ".join(q(path) for path in shared)
            out.append(f'  _p=; for _c in {paths}; do case "$_c" in "$_r"/*) _p="$_p $_c" ;; esac; done')
            out.append('  [ -n "$_p" ] || continue')
            out.append('  _h="$(git -C "$_r" log -1 --format=%H -- $_p 2>/dev/null)"')
            out.append('  [ -n "$_h" ] || continue')
            out.append('  AGENT_COMMIT="${AGENT_COMMIT:+$AGENT_COMMIT+}$_h"')
            out.append('  if [ -n "$(git -C "$_r" status --porcelain -- $_p 2>/dev/null)" ]; then')
            out.append('    AGENT_COMMIT_STATE=dirty')
            out.append('  fi')
            out.append('done')
            out.append('[ -n "$AGENT_COMMIT" ] || { AGENT_COMMIT=unknown; AGENT_COMMIT_STATE=unknown; }')
            cmd += ["--env", '"AGENT_COMMIT=$AGENT_COMMIT"',
                    "--env", '"AGENT_COMMIT_STATE=$AGENT_COMMIT_STATE"']
    tmp_root = REG["reg"].paths.get("tmp_root") if REG["reg"] else None
    if tmp_root:
        # --containall gives /tmp a 64 MB tmpfs, which truncated a decompression without
        # naming the cause and made a 525 MB download impossible (Hess, 2026-10-02).
        # --workdir puts /tmp and /var/tmp on scratch instead, one folder per job so two
        # jobs of one agent never share a /tmp.
        jt = f"{tmp_root}/{Path(jobdir).parent.name}/{Path(jobdir).name}"
        out.append(f"mkdir -p {q(jt)}")
        cmd += ["--workdir", q(jt)]
    if plan.threads:
        # SLURM_CPUS_PER_TASK itself goes in as well as the library variables. --cleanenv
        # strips it, so a script that asks the allocation how many CPUs it has was given
        # nothing and fell back to the node's core count: Hess step 21 ran bwa and
        # samtools sort with 256 threads inside a 16-CPU, 32G job and was OOM-killed
        # (2026-10-12, D-217). A script cannot size itself against an allocation it
        # cannot see.
        for v in ("SLURM_CPUS_PER_TASK", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
            cmd += ["--env", f'"{v}=${{SLURM_CPUS_PER_TASK:-1}}"']
    for k, v in (env or {}).items():
        cmd += ["--env", q(f"{k}={v}")]
    for src, dst, mode in plan.binds:
        if src == "${JOB_HOME}":
            cmd += ["--bind", f'"$JOB_HOME:{dst}:{mode}"']
        elif src.startswith("${"):
            cmd += ["--bind", f'"{src}:{dst}:{mode}"']
        else:
            cmd += ["--bind", q(f"{src}:{dst}:{mode}")]
    # A file bound read-write cannot carry the guard's sentinel, so the guard
    # (image v0.1.21 and later) accepts it only when named here, exactly as the
    # launcher names it (launch_agent.py). Left unnamed, the guard refuses the
    # start, which stopped every manager session the day a registry first bound
    # the project's handoff.md read-write (2026-12-07).
    writable_files = ":".join(dst for src, dst, mode in plan.binds
                              if mode == "rw" and not src.startswith("${")
                              and Path(src).is_file())
    if writable_files:
        cmd += ["--env", q(f"AGENT_WRITABLE_FILES={writable_files}")]
    cmd.append(q(plan.image))
    if session:
        # A session the user drives from a phone (D-249, the user's decision of
        # 2026-10-16). The agent runs here, with its own binds and its own image;
        # the person is at the other end of Remote Control rather than at a
        # terminal on the host.
        #
        # It is given neither dontAsk nor the allow list, and that is the trade
        # the user approved: both exist because an unattended agent cannot be
        # asked, and a remote-controlled one can. It is the same footing as the
        # interactive session the user already runs on the host, moved into a
        # batch job. What does not change is in the image and in the queueing,
        # not in this command: the managed deny rules, the guard hook, the binds,
        # and the refusal to start a second session of an agent while one is live.
        if remote:
            cmd += ["--remote-control", q(remote)]
            if model:
                cmd += ["--model", q(str(model))]
        else:
            cmd += ["-p", q(prompt or "")]
            if model:
                cmd += ["--model", q(str(model))]
            # dontAsk: a call the allow list does not cover is denied, never prompted; the
            # image's managed settings keep their deny rules and hook in force. No Agent/Task:
            # an unattended agent does its work in one session (D-54).
            cmd += ["--permission-mode", "dontAsk", "--allowedTools", q(ALLOWED_TOOLS)]
    else:
        if guard_exec:
            # The image's guard checks the write boundary, then runs the program (D-103).
            cmd.append("--exec")
        cmd += [q(a) for a in job["argv"]]
    # One flag and its value per line, so the script reads as the old launchers did.
    lines, i = [], 0
    while i < len(cmd):
        if cmd[i] in ("--bind", "--env", "--pwd", "--no-mount", "-p", "--model",
                      "--permission-mode", "--allowedTools",
                      "--remote-control") and i + 1 < len(cmd):
            lines.append(f"{cmd[i]} {cmd[i + 1]}"); i += 2
        else:
            lines.append(cmd[i]); i += 1
    head = lines.pop(0) + " " + lines.pop(0)
    rendered = " \\\n    ".join([head] + lines)
    if remote:
        # In front of the whole command, so the apptainer line reads as it always has.
        rendered = f"python3 -c {q(PTY_SPAWN)} \\\n    " + rendered
    out.append(rendered)
    return out


def submit(policy, spool, jobdir, job, settings, queue=()):
    status_file = jobdir / "status.yaml"
    kind = job.get("kind") or "default"
    session = kind == "agent_session"
    reg = REG["reg"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", jobdir.name):
        # The folder name reaches the Slurm script's header; the agent chose it.
        fail(status_file, spool, jobdir, "the request folder's name is not letters, digits, . _ and -")
        return
    try:
        allowed = reg.kinds(spool.name)
    except registry_mod.RegistryError as e:
        fail(status_file, spool, jobdir, str(e))
        return
    if kind not in allowed and kind not in LOOP_KINDS:
        fail(status_file, spool, jobdir, f"kind {kind} is not one {spool.name} may ask for ({', '.join(allowed)})")
        return
    rec, why = stamp(spool, jobdir, job)
    if why:
        fail(status_file, spool, jobdir, why)
        return
    ctx = rec["context"]
    if session:
        why = agent_running(policy, spool, queue, job.get("after") or ())
        if why:
            prev = read(status_file)
            if prev.get("reason") != why:
                write(status_file, {"state": "WAITING", "reason": why, "since": prev.get("since") or now()})
                log(f"{spool.name}/{jobdir.name}: waiting: {why}")
            return
    deps = []
    for dep in job.get("after") or []:
        depdir = registry_mod.request_dir(spool, dep)
        if depdir is None:
            fail(status_file, spool, jobdir, f"after names {dep!r}, not a request id")
            return
        ds = read(depdir / "status.yaml")
        if ds.get("state") in FINAL and ds.get("state") != "COMPLETED" and not session:
            write(status_file, {"state": "CANCELLED", "reason": f"dependency {dep} ended {ds['state']}", "ended_at": now(), "exit_code": 1})
            log(f"{spool.name}/{jobdir.name}: cancelled, dependency {dep} {ds['state']}")
            return
        if not ds.get("slurm_job_id"):
            # The dependency is not in Slurm yet; try next loop. Say so in status.yaml:
            # a request waiting on another agent's work waits for hours, and silence
            # there is indistinguishable from a request the broker never saw (D-223).
            prev = read(status_file)
            why = f"dependency {dep} is not in Slurm yet"
            if prev.get("reason") != why:
                write(status_file, {"state": "WAITING", "reason": why, "since": prev.get("since") or now()})
            return
        if ds.get("state") not in FINAL:
            deps.append(str(ds["slurm_job_id"]))
    plan, env = None, {}
    if kind not in LOOP_KINDS:
        try:
            # A session that will be given the long-lived token signs in with it; a
            # remote-controlled session signs in from the Claude home it starts in,
            # because no credentials file is bound into a session at all (D-312).
            plan = reg.plan(spool.name, session, project_key=ctx.get("project"), home_key=ctx.get("claude_home"),
                            rerun_key=ctx.get("rerun"))
            env = {} if session else env_of(job)
        except (registry_mod.RegistryError, ValueError, OSError) as e:
            fail(status_file, spool, jobdir, str(e))
            return
        if session and not Path(plan.claude_home, ".claude", ".credentials.json").exists() \
                and not (reg.token() and Path(reg.token()).exists()):
            fail(status_file, spool, jobdir,
                 f"{plan.claude_home} holds no credentials and there is no token; sign that home in "
                 f"once with `claude auth login` inside it")
            return
        if not session and argv_of(job) is None:
            fail(status_file, spool, jobdir, "no argv: the request is in the old format (a shell string); "
                                             "submit it again with this version's jobs.py")
            return
        if not Path(plan.image).exists():
            fail(status_file, spool, jobdir, f"image {plan.image} does not exist")
            return
    res, capped, source, entry = resources(policy, job, settings)
    try:
        check_script_values(policy, res, session_model(policy, settings) if session else None)
    except ValueError as e:
        fail(status_file, spool, jobdir, str(e))
        return
    # What the queue calls this. A session is `<analysis short name>-<agent type>-<clone
    # number>` and says nothing about being a job, because the partition says that (the
    # user, 2026-10-29). It is the shape every session of an agent is named in, whoever
    # started it: the agent's own run script renames the ones it starts when they claim a
    # slot, and a session the broker starts is the one holding the agent's own Claude
    # home, which is slot 1 (D-288). The first two parts follow the project this request
    # names, so a session of an agent that serves several projects says in the queue
    # which one it served (the user, 2026-10-26).
    short = reg.short(agent_name(spool), plan.project_listed if plan else None)
    jobname = f"{short}-1" if session else f"{short[:20]}-{jobdir.name[-30:]}"
    lines = ["#!/bin/bash",
             f"#SBATCH --job-name={jobname}",
             f"#SBATCH --partition={policy['partition']}",
             f"#SBATCH --cpus-per-task={res['cpus']}",
             f"#SBATCH --mem={res['mem']}",
             f"#SBATCH --time={res['time']}",
             f"#SBATCH --output={jobdir}/stdout.log",
             f"#SBATCH --error={jobdir}/stderr.log",
             "#SBATCH --export=NONE"]
    if policy.get("account"):
        lines.append(f"#SBATCH --account={policy['account']}")
    # Slurm emails when the loop job ends (a cycle finishes or an impasse is hit), only
    # for the loop, not every compute job. The loop also sends its own richer message
    # (loop.py, notify_webhook); this is the always-on fallback (D-55).
    if kind in LOOP_KINDS and policy.get("notify_email"):
        lines.append("#SBATCH --mail-type=END,FAIL")
        lines.append(f"#SBATCH --mail-user={policy['notify_email']}")
    if deps:
        # A session that follows its own batch jobs runs whatever they did: reading a
        # failure is the reason it was asked for (D-76). Every other job wants afterok.
        lines.append(f"#SBATCH --dependency={'afterany' if session else 'afterok'}:{':'.join(deps)}")
    lines.append(f"# Built by the job system {ROOT_DIR.name} for {spool.name}; context "
                 + ", ".join(f"{k} {ctx.get(k)}" for k in CONTEXT_KEYS)
                 + ("; endorsed" if rec.get("endorsed") else ""))
    if session:
        prompt = job.get("prompt") if job.get("prompt") is not None else job.get("command")
        body = render_container(plan, job, jobdir, True, prompt=prompt, model=session_model(policy, settings))
        body[-1] = "exec " + body[-1]
        lines += ["set -euo pipefail"] + body
    elif kind in LOOP_KINDS:
        # The loop drivers run on the host itself, from this released version: they write
        # requests and read files.
        driver = "loop.py" if kind == "analysis_loop" else "trust_loop.py"
        lines += ["set -uo pipefail",
                  f"export JOBS_DIR={shlex.quote(str(REG['jobs']))}",
                  f"python3 {shlex.quote(str(ROOT_DIR / 'tools' / driver))} run {shlex.quote(str(jobdir))}",
                  "code=$?",
                  f"printf 'ended_at: %s\\nexit_code: %s\\n' \"$(date -u +%Y-%m-%dT%H:%M:%S+0000)\" \"$code\" > {shlex.quote(str(jobdir / 'end.yaml'))}",
                  "exit $code"]
    else:
        # The job records its own end (end.yaml), so a completed job is never left
        # RUNNING when this program is behind or down; jobs.py reads it too. The
        # container step runs in a subshell so a failed preparation is an exit code too.
        body = render_container(plan, job, jobdir, False, env=env, guard_exec=reg.guard_exec(plan.image_version))
        lines += ["set -uo pipefail", "(", "set -euo pipefail"] + body + [")",
                  "code=$?",
                  f"printf 'ended_at: %s\\nexit_code: %s\\n' \"$(date -u +%Y-%m-%dT%H:%M:%S+0000)\" \"$code\" > {shlex.quote(str(jobdir / 'end.yaml'))}",
                  "exit $code"]
    script = "\n".join(lines) + "\n"
    # Submitted from the broker's own folder: Slurm copies the script at submission, and
    # the copy under state/ is the record of what the job was built from. The agent gets
    # a copy to read in its request folder; that copy is never executed.
    built = Path(REG["jobs"], "state", spool.name, f"{jobdir.name}.slurm.sh")
    built.write_text(script)
    try:
        (jobdir / "slurm.sh").write_text(script)
    except OSError:
        pass
    r = run(["sbatch", "--parsable", str(built)])
    if r.returncode != 0:
        write(status_file, {"state": "FAILED", "reason": "sbatch: " + (r.stderr.strip() or r.stdout.strip())[:300], "exit_code": 1, "ended_at": now()})
        log(f"{spool.name}/{jobdir.name}: sbatch failed: {r.stderr.strip()[:200]}")
        return
    sid = r.stdout.strip().split(";")[0]
    st = {"state": "PENDING", "slurm_job_id": sid, "submitted_at": now(), "name": job.get("name"),
          "requested": res, "resource_source": source, "capped": capped, "depends_on_slurm": deps,
          "context": ctx, "endorsed": bool(rec.get("endorsed"))}
    if entry:
        st["resource_entry"] = entry
    if plan:
        st["image"] = plan.image
    write(status_file, st)
    log(f"{spool.name}/{jobdir.name}: submitted as {sid} ({res['cpus']} cpu, {res['mem']}, {res['time']}{', capped ' + ','.join(capped) if capped else ''})")


def refresh(spool, jobdir, st, by_job, policy=None):
    sid = str(st["slurm_job_id"])
    if st.get("state") == "PENDING":
        # Slurm leaves a dependant of a failed job PENDING for ever; end it here with the reason
        job = read(jobdir / "job.yaml")
        # A session that follows its own jobs runs whatever they did (D-76); Slurm's
        # afterany releases it, so it is never the dependant left PENDING for ever.
        for dep in ([] if job.get("kind") == "agent_session" else job.get("after") or []):
            depdir = registry_mod.request_dir(spool, dep)
            ds = read(depdir / "status.yaml") if depdir is not None else {}
            if ds.get("state") in FINAL and ds.get("state") != "COMPLETED":
                run(["scancel", sid])
                st.update({"state": "CANCELLED", "reason": f"dependency {dep} ended {ds['state']}", "exit_code": 1, "ended_at": now()})
                write(jobdir / "status.yaml", st)
                log(f"{spool.name}/{jobdir.name}: cancelled, dependency {dep} {ds['state']}")
                return
    # A job writes end.yaml as its own script ends. The summary this pass reads can be
    # up to queue_seconds old, so a job that ended inside that window kept its PENDING
    # record, and an agent polling the record read a stall that was over. The end
    # record only asks the question: finalize() answers it from sacct, which stays the
    # authority, so an end record Slurm does not confirm leaves the job where it was
    # and the agent-writable spool cannot end its own job (D-103). One extra sacct call
    # per ended job, once, against the 13-19 a pass that D-96 removed.
    if st.get("state") not in FINAL and (jobdir / "end.yaml").exists():
        finalize(spool, jobdir, st, policy)
        if st.get("state") in FINAL:
            return
    # State and node come from the one squeue call this pass already made, never from a
    # per-job query: asking again for what the summary just returned was 13-19 extra
    # calls a pass and the bulk of this program's load on slurmctld (D-96).
    row = by_job.get(sid)
    if row:
        state, node = row["state"].strip(), row["node"]
        if state == "RUNNING" and st.get("state") != "RUNNING":
            st.update({"state": "RUNNING", "node": node, "started_at": now()})
            write(jobdir / "status.yaml", st)
            log(f"{spool.name}/{jobdir.name}: running on {node}")
        elif state in FINAL:
            finalize(spool, jobdir, st, policy)
        return
    finalize(spool, jobdir, st, policy)


def session_harness(spool, jobdir, job, st):
    """Which Claude Code version and which model(s) actually ran an agent session.

    Neither is in the image's software record, and deliberately so: the harness writes
    the scripts, it does not compute the results, so putting it there would make every
    CLI update look like a change of reproducibility identity (agent_software_record.py).
    But it was recorded nowhere at all, and "which model audited this" is a fair question
    about a scientific result. The transcript knows: every assistant line carries the
    model, and every line carries the CLI version (D-99).

    Read only the lines the session itself wrote, by each line's own timestamp inside the
    job's window, so a long-lived claude_home does not attribute an older session's model
    to this one. A file's modification time is not enough: a transcript touched during the
    job still holds every earlier line (D-110).

    A safety-filter fallback is recorded too, and noted under the session's final message,
    because Claude Code switches model on its own and the agent's report never says so:
    on 2026-09-26 a review finished on Opus 4.8 and only the model counts showed it. The
    user chose to let such a session continue and to have the switch reported (D-110)."""
    ctx = context_record(spool.name, jobdir.name).get("context") or {}
    try:
        home = Path(REG["reg"].home_for(spool.name, ctx))
    except (registry_mod.RegistryError, KeyError, AttributeError):
        return
    started = st.get("started_at") or st.get("submitted_at")
    try:
        # These timestamps are UTC with a +0000 offset (now()), so they are read as UTC.
        # time.mktime would read them as local and shift the window by the host's offset.
        lo = calendar.timegm(time.strptime(started[:19], "%Y-%m-%dT%H:%M:%S")) - 120
    except (ValueError, TypeError):
        return
    models, versions, fallbacks = read_transcripts(Path(home, ".claude", "projects"), lo)
    if models:
        st["models"] = [f"{m} ({n})" for m, n in sorted(models.items(), key=lambda kv: -kv[1])]
    if versions:
        st["claude_code"] = sorted(versions)
    if fallbacks:
        st["model_fallbacks"] = fallbacks
        note_fallbacks(jobdir / "stdout.log", fallbacks)


FALLBACK_NOTE = "Job system: this session changed model during the run."


def read_transcripts(projects, lo):
    """Models, CLI versions and safety-filter fallbacks in the transcript lines written
    at or after `lo` (epoch seconds), subagents' transcripts included."""
    models, versions, fallbacks = {}, set(), []
    for f in Path(projects).rglob("*.jsonl"):
        try:
            if f.stat().st_mtime < lo:
                continue
            with f.open(errors="ignore") as fh:
                for line in fh:
                    # A cheap substring gate first: these files reach tens of MB and
                    # json.loads on every line of every one of them is not free.
                    if '"model"' not in line and '"version"' not in line and "_fallback" not in line:
                        continue
                    try:
                        d = json.loads(line)
                        at = calendar.timegm(time.strptime(d["timestamp"][:19], "%Y-%m-%dT%H:%M:%S"))
                    except (ValueError, KeyError, TypeError):
                        continue
                    if at < lo:
                        continue
                    if d.get("version"):
                        versions.add(d["version"])
                    if str(d.get("subtype", "")).endswith("_fallback"):
                        fallbacks.append({"at": d["timestamp"][:19] + "+0000", "kind": d["subtype"], "to": None})
                        continue
                    m = (d.get("message") or {}).get("model")
                    if m:
                        models[m] = models.get(m, 0) + 1
                        if fallbacks and fallbacks[-1]["to"] is None:
                            fallbacks[-1]["to"] = m
        except OSError:
            continue
    return models, versions, fallbacks


def note_fallbacks(log_path, fallbacks):
    """Append one line per fallback under the agent's final message, once."""
    try:
        text = log_path.read_text(errors="ignore") if log_path.exists() else ""
        if FALLBACK_NOTE in text:
            return
        lines = [f"- {f['at']}: {f['kind'].replace('_', ' ')}; the rest ran on {f['to'] or 'an unrecorded model'}"
                 for f in fallbacks]
        with log_path.open("a") as fh:
            fh.write("\n\n---\n" + FALLBACK_NOTE + "\n" + "\n".join(lines) + "\n")
    except OSError as e:
        log(f"{log_path}: fallback note: {e}")


def finalize(spool, jobdir, st, policy=None):
    sid = str(st["slurm_job_id"])
    job = read(jobdir / "job.yaml")
    if job.get("kind") == "agent_session":
        try:
            session_harness(spool, jobdir, job, st)
        except Exception as e:  # never let a record problem fail a job
            log(f"{spool.name}/{jobdir.name}: harness record: {type(e).__name__}: {e}")
    a = run(["sacct", "-j", sid, "-n", "-P", "-o", "JobID,State,ExitCode,Elapsed,MaxRSS,NodeList,Start,End,TotalCPU"])
    rows = [line.split("|") for line in a.stdout.strip().splitlines() if line.strip()] if a.returncode == 0 else []
    main = next((r for r in rows if r[0] == sid), None)
    batch = next((r for r in rows if r[0] == f"{sid}.batch"), None)
    if main is None:
        if time.time() - time.mktime(time.strptime(st.get("submitted_at", now()), "%Y-%m-%dT%H:%M:%S+0000")) < 600:
            return  # sacct can lag a fresh job; try again next loop
        end = read(jobdir / "end.yaml")
        if end.get("ended_at"):
            code = int(end.get("exit_code") or 0)
            st.update({"state": "COMPLETED" if code == 0 else "FAILED", "exit_code": code, "ended_at": end["ended_at"],
                       "reason": "sacct has no record; the job's own end record"})
            write(jobdir / "status.yaml", st)
            log(f"{spool.name}/{jobdir.name}: {st['state']} exit {code} per end.yaml; no sacct record")
            return
        st.update({"state": "FAILED", "reason": "left the queue and sacct has no record", "exit_code": 1, "ended_at": now()})
        write(jobdir / "status.yaml", st)
        log(f"{spool.name}/{jobdir.name}: no sacct record")
        return
    state = main[1].split()[0]
    if state not in FINAL:
        return
    code = main[2].split(":")[0]
    try:
        code = int(code)
    except ValueError:
        code = 1
    if state != "COMPLETED" and code == 0:
        code = 1
    st.update({"state": state, "exit_code": code, "elapsed": main[3], "node": main[5] or st.get("node"),
               "started_at": utc(main[6]) if main[6] not in ("Unknown", "") else st.get("started_at"),
               "ended_at": utc(main[7]) if main[7] not in ("Unknown", "") else now(),
               "max_rss": (batch[4] if batch and batch[4] else main[4]) or None,
               # TotalCPU: user plus system time of the whole job, so CPUs can be tuned like memory
               "cpu_time": (batch[8] if batch and len(batch) > 8 and batch[8] else (main[8] if len(main) > 8 else None)) or None})
    write(jobdir / "status.yaml", st)
    log(f"{spool.name}/{jobdir.name}: {state} exit {code} in {main[3]}, maxrss {st['max_rss']}, cpu {st['cpu_time']}")
    tell_when_done(policy, spool, jobdir, job, st)
    follow_unfinished(spool, jobdir, st)
    if policy and state in STARVED:
        try:
            retry_starved(policy, spool, jobdir, job, st)
        except Exception as e:  # a retry problem never changes how the job ended
            log(f"{spool.name}/{jobdir.name}: retry: {type(e).__name__}: {e}")


def tell_when_done(policy, spool, jobdir, job, st):
    """The alert a request asked for, once, as that job ends.

    `notify: true` in a request (`session.py --notify`, `jobs.py submit --notify`) is the
    user asking to be told when this one piece of work ends, rather than watching for it:
    an agent cannot wait in a loop for a job and nothing else was telling anyone. It
    carries what a person reads on a phone and acts on: which agent, how it ended, how
    long it took, and the first line of what it reported. Best effort, like every other
    alert, and written in the log either way so a missing alert can be told from a
    missing end.
    """
    if not job.get("notify") or not policy:
        return
    first = ""
    try:
        for line in (jobdir / "stdout.log").read_text(errors="replace").splitlines():
            if line.strip() and not line.startswith("="):
                first = line.strip()[:200]
                break
    except OSError:
        pass
    title = f"{spool.name}: {st.get('state', '?').lower()}"
    body = (f"{jobdir.name} ended {st.get('state')}, exit {st.get('exit_code')}, "
            f"after {st.get('elapsed') or '?'}." + (f"\n{first}" if first else ""))
    notify(policy, title, body)
    log(f"{spool.name}/{jobdir.name}: told the user it ended ({st.get('state')})")


def follow_unfinished(spool, jobdir, st):
    """D-76's guarantee, enforced instead of asked for: a session that ends while jobs it
    submitted are still queued or running gets a follow-up session with `after` them, so
    somebody reads what they produced.

    The rule has been in the agents' own files since D-76 and it does not hold. On the
    night of 2026-09-25 four unattended sessions ended on a background wait, two of them
    from an agent whose rule file states the reason verbatim, and every one of those passes
    had to be restarted by hand. A rule only the agent can keep is not a guarantee; this is
    the same reasoning D-54 used for the subagent ban.
    """
    job = read(jobdir / "job.yaml")
    if job.get("kind") != "agent_session":
        return
    started = st.get("started_at") or job.get("submitted_at")
    if not started:
        return
    unfinished, follow_open = [], False
    for d in sorted(x for x in spool.iterdir() if x.is_dir() and (x / "job.yaml").exists()):
        j, state = read(d / "job.yaml"), read(d / "status.yaml").get("state")
        live = state in (None, "WAITING", "PENDING", "RUNNING")
        if j.get("kind") == "agent_session":
            # A follow-up already waiting on this agent's jobs: one is enough.
            if live and j.get("after"):
                follow_open = True
            continue
        # Only jobs this session itself submitted; an older one is somebody else's.
        if live and (j.get("submitted_at") or "") >= started:
            unfinished.append(d.name)
    if not unfinished or follow_open:
        return
    jid = time.strftime("%Y%m%d_%H%M%S", time.gmtime()) + "_session_after"
    d = spool / jid
    if d.exists():
        return
    prompt = (
        "This is an unattended session started as a batch job. Your previous session ended while "
        "the jobs it submitted were still running, so nothing read them; an unattended session ends "
        "when its foreground work does, and a background wait is never seen through (D-76). Those "
        "jobs have now ended: " + ", ".join(unfinished) + ". Read what each produced, finish the work "
        "that session started, and write its results. Then do any pending Meta-Agent inbox items, "
        "those marked before-other-work first. Then check that this repository's .gitignore still "
        "fits what the session wrote; fix it if not. Commit. End with your report as your rules say "
        "(your final message is kept as this job's stdout.log). If work will again outlast this "
        "session, submit it and ask for your own follow-up with "
        "`python3 /jobs/tools/session.py <agent> --after <job id>` rather than waiting in the "
        "background. When that is done, stop; do not wait for a reply.")
    d.mkdir()
    follow = {"job_id": jid, "name": "session", "command": prompt, "kind": "agent_session",
              "submitted_at": now(), "after": unfinished,
              "reason": f"{jobdir.name} ended with {len(unfinished)} job(s) of its own still running"}
    if job.get("time"):
        follow["time"] = job["time"]
    # The follow-up runs with the context of the session it follows, which the broker
    # itself stamps: the request it writes into the agent's folder names none.
    parent = context_record(spool.name, jobdir.name)
    sf = Path(REG["jobs"], "state", spool.name, f"{jid}.yaml")
    sf.parent.mkdir(parents=True, exist_ok=True)
    write(sf, {"kind": "agent_session", "context": parent.get("context") or {k: "default" for k in CONTEXT_KEYS},
               "endorsed": bool(parent.get("endorsed")), "stamped_at": now(), "follows": jobdir.name})
    write(d / "job.yaml", follow)
    log(f"{spool.name}/{jid}: follow-up session queued; {jobdir.name} ended with "
        f"{len(unfinished)} of its own job(s) still running")


def cancel(spool, jobdir, st):
    if st.get("slurm_job_id"):
        run(["scancel", str(st["slurm_job_id"])])
    st.update({"state": "CANCELLED", "reason": "cancelled by the agent", "exit_code": 1, "ended_at": now()})
    write(jobdir / "status.yaml", st)
    log(f"{spool.name}/{jobdir.name}: cancelled")


# The two ways a job can die for want of what it asked for, and what more of it to ask
# for. Slurm never kills a job for having too few CPUs: one with too few runs slowly and
# finishes, so a death says nothing about them and the agent that measures CPU time per
# script is the one that raises them.
STARVED = {"OUT_OF_MEMORY": "mem", "TIMEOUT": "time"}


def retry_raise_for(policy, job, st, settings):
    """What a job killed for want of memory or time should ask for: twice what it had,
    and never above the caps. None where it already had the cap, because then there is
    nothing left to ask for and the agent is told instead (its outbox)."""
    what = STARVED.get(st.get("state") or "")
    if not what:
        return None
    res = resources(policy, job, settings)[0]
    caps = policy.get("caps") or {}
    size, text = (mem_mb, mem_text) if what == "mem" else (time_s, time_text)
    had = size(res[what])
    want = had * 2
    if caps.get(what):
        cap = size(caps[what])
        if had >= cap:
            return None
        want = min(want, cap)
    return {what: text(want)}


def copy_request(spool, jobdir, job, suffix, extra):
    """Write a request that repeats this one, and return its id.

    The broker writes the new request's state record itself, with the context the request
    it repeats was stamped with: a request that names a context of its own is refused
    (stamp()), and a repeat has to run where the original ran.
    """
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", str(job.get("name") or job.get("kind") or "job"))[:40]
    jid = f"{time.strftime('%Y%m%d_%H%M%S', time.gmtime())}_{suffix}_{slug or 'job'}"
    d = spool / jid
    if d.exists():
        return None
    new = {k: v for k, v in job.items() if k not in ("job_id", "submitted_at", "reason")}
    new["job_id"] = jid
    new["submitted_at"] = now()
    new.update(extra)
    parent = context_record(spool.name, jobdir.name)
    sf = Path(REG["jobs"], "state", spool.name, f"{jid}.yaml")
    sf.parent.mkdir(parents=True, exist_ok=True)
    write(sf, {"kind": job.get("kind") or "default",
               "context": parent.get("context") or {k: "default" for k in CONTEXT_KEYS},
               "endorsed": bool(parent.get("endorsed")), "stamped_at": now(), "repeats": jobdir.name})
    d.mkdir()
    write(d / "job.yaml", new)
    return jid


def retry_starved(policy, spool, jobdir, job, st):
    """A job killed for want of memory or time, asked for again once with twice as much.

    The tuning is set tight from what completed runs used, so a step whose data has grown
    dies rather than slows, and every such death waited for an agent to notice it and ask
    again with more; one retry makes that a delay instead. A job that merely failed is
    left alone, because its script is wrong and not its allocation. An agent session is
    left alone too: a session that runs out of its hours has work half done, which is for
    the follow-up session, not for a longer allocation.
    """
    if not policy.get("retry_starved", True):
        return
    if (job.get("kind") or "default") == "agent_session" or job.get("retry_of"):
        return
    settings = read(tuning_folder(Path(REG["jobs"])) / "settings" / f"{spool.name}.yaml") if REG.get("jobs") else {}
    raise_to = retry_raise_for(policy, job, st, settings)
    if not raise_to:
        log(f"{spool.name}/{jobdir.name}: {st.get('state')} with the cap already asked for; not repeated")
        return
    said = ", ".join(f"{k} {v}" for k, v in sorted(raise_to.items()))
    jid = copy_request(spool, jobdir, job, "retry",
                       {"retry_of": jobdir.name, "retry_raise": raise_to,
                        "reason": f"{jobdir.name} ended {st.get('state')}; asked again with {said}"})
    if not jid:
        return
    st["retried_as"] = jid
    write(jobdir / "status.yaml", st)
    log(f"{spool.name}/{jid}: repeats {jobdir.name}, which ended {st.get('state')}, with {said}")


def requeue_behind_retry(spool, jobdir, job, st):
    """A request cancelled because the job it waited on died, asked for again behind that
    job's retry.

    Chained jobs are submitted `afterok`, so when one dies everything behind it is
    cancelled; a retry that repairs the dead job alone leaves the rest of the chain in
    the state the death left it. One link moves per pass: the next request waits on this
    one's repeat, which exists once this pass has written it.
    """
    if st.get("requeued_as") or job.get("requeue_of"):
        return
    after = list(job.get("after") or [])
    swap = {}
    for dep in after:
        depdir = registry_mod.request_dir(spool, dep)
        ds = read(depdir / "status.yaml") if depdir is not None else {}
        if ds.get("retried_as") or ds.get("requeued_as"):
            swap[dep] = ds.get("retried_as") or ds.get("requeued_as")
    if not swap:
        return
    moved = [swap.get(x, x) for x in after]
    died = ", ".join(sorted(swap))
    jid = copy_request(spool, jobdir, job, "again",
                       {"requeue_of": jobdir.name, "after": moved,
                        "reason": f"{jobdir.name} was cancelled when {died} died; this waits on its repeat"})
    if not jid:
        return
    st["requeued_as"] = jid
    write(jobdir / "status.yaml", st)
    log(f"{spool.name}/{jid}: repeats {jobdir.name}, cancelled behind {died}, and waits on {', '.join(moved)}")


def mirror_name(repo):
    return str(repo).strip("/").replace("/", "__") + ".git"


def notify(policy, title, body):
    """Push one line to the address notify.yaml names, best effort.

    The same route the analysis loop uses (loop.py, notify_webhook): a webhook or an
    ntfy topic, read by the user on a phone. A failure here never fails a pass.
    """
    url = policy.get("notify_webhook")
    if not url:
        return
    try:
        subprocess.run(["curl", "-sS", "--max-time", "20", "-H", f"Title: {title}",
                        "-d", f"{title}\n{body}", url], capture_output=True, timeout=30)
    except Exception:
        pass


def committed_version(root):
    """The version number the repository has committed for the job system's source, as
    vX.Y.Z, or nothing where no source folder or no repository answers. source/ where the
    folder has been renamed, repo/ while it carries the name it had as a repository of its
    own; both are plain folders of a larger repository since the fold (MQ96)."""
    for name in ("source", "repo"):
        folder = root / name
        if not folder.is_dir():
            continue
        top = run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"])
        prefix = run(["git", "-C", str(folder), "rev-parse", "--show-prefix"])
        if top.returncode != 0 or prefix.returncode != 0:
            continue
        rel = prefix.stdout.strip().rstrip("/")
        spec = f"HEAD:{rel}/VERSION" if rel else "HEAD:VERSION"
        r = run(["git", "-C", top.stdout.strip(), "show", spec])
        if r.returncode == 0 and r.stdout.strip():
            return "v" + r.stdout.strip()
    return None


def release_pass(policy, root):
    """Install what the Meta-Agent proposes, where the user has opened that door.

    `auto_release` in the policy says whether this runs. With it off, nothing happens
    here and a release stays the user's own command. With it on, a version number
    committed in the source folder higher than the released one is installed by the same
    script the user runs, from the released version, inside the image whose checksum that
    version names: the trigger is the committed bump, so an uncommitted edit ships
    nothing. The number is read with `git show HEAD:<folder>/VERSION` rather than from the
    file, because the source folder is one folder of a larger repository since the fold
    (MQ96) and the file there may hold an edit no commit carries.

    What this gives up is the chance to read the change first, which was not being
    taken. What replaces it is `bind_pass`, which reports and pushes an alert when a
    release leaves any agent able to write somewhere new. The report is after the fact: a
    release's own binds cannot be computed before it, because that would mean importing
    unreleased code on the host (D-103).
    """
    if not policy.get("auto_release"):
        return
    host_release = ROOT_DIR / "tools" / "release_host.sh"
    if not host_release.exists():
        return
    want = committed_version(root)
    if not want:
        return
    have = ROOT_DIR.name
    if want == have:
        return
    if (root / "versions" / want).exists():
        return                      # already released; the source has not moved on
    # One attempt per version number. A version written into VERSION and not committed is
    # not seen here at all, and without this every failed attempt would try again and push
    # another alert.
    tried = root / "state" / ".release_tried"
    if tried.exists() and tried.read_text().strip() == want:
        return
    tried.parent.mkdir(parents=True, exist_ok=True)
    tried.write_text(want + "\n")
    log(f"release: {have} is running and the committed source says {want}; releasing it")
    try:
        # Only `--yes`: the script finds the jobs folder from its own path, and naming
        # it again would pass the flag twice to the release it runs.
        r = subprocess.run(["bash", str(host_release), "--yes"], cwd=str(root),
                           capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        log(f"release: {want} did not finish in fifteen minutes; it stays the user's command")
        return
    tail = (r.stdout or "").strip().splitlines()[-3:] + (r.stderr or "").strip().splitlines()[-3:]
    for line in tail:
        if line.strip():
            log(f"release:   {line.strip()[:300]}")
    if r.returncode != 0:
        log(f"release: {want} was not installed (exit {r.returncode}); it stays the user's command")
        notify(policy, f"job system {want} did not release",
               "the broker tried and it failed; the log has the reason")
        return
    log(f"release: {want} is installed; this loop ends and its successor runs it")


def bind_pass(policy, root):
    """Record every agent's writable binds, and report what a release changed.

    The release's own diff is not read by anyone. What matters in it is whether an agent
    comes out able to write somewhere new, so each version records the write access it
    gives, this compares the record with the one the previous version left, and a release
    that widens anybody's access says so in the log and in one push to the user. A
    release that moves no writable bind passes in silence.

    Both records are written by released code: this version computes its own, and the
    version before computed the one it is compared with, so no unreleased code is
    imported here (D-103).
    """
    sys.path.insert(0, str(ROOT_DIR / "tools"))
    try:
        import bind_diff
    except Exception as e:
        log(f"binds: the report tool does not import: {type(e).__name__}: {e}")
        return
    finally:
        sys.path.pop(0)
    snap_file = root / "state" / "bind_snapshot.yaml"
    old = read(snap_file)
    if old.get("version") == ROOT_DIR.name:
        return                      # this version's write access is already recorded
    new = bind_diff.snapshot(root)
    if old:
        headline, lines = bind_diff.compare(old, new)
        log(f"binds: {old.get('version')} -> {new.get('version')}: {headline}")
        for line in lines:
            for part in str(line).splitlines():
                if part.strip():
                    log(f"binds:   {part}")
        gained = bind_diff.widened(old, new)
        if gained:
            notify(policy, f"⚠ job system {new.get('version')}: write access widened",
                   "these agents can write somewhere new: " + ", ".join(gained))
    else:
        log(f"binds: first record, {len(new.get('agents') or {})} agent(s) under "
            f"{new.get('version')}; nothing to compare it with")
    snap_file.parent.mkdir(parents=True, exist_ok=True)
    write(snap_file, new)


def mirror_pass(root):
    """Fetch every listed repository into a bare mirror under a directory no
    container binds (mirror.yaml beside the policy). Branch and tag refspecs carry
    no `+`, so a rewritten history is rejected and logged, never mirrored over; a
    deleted branch stays. Git runs inside the agent image when `image` is set,
    because the host's Git cannot open the shared repositories' worktree extension."""
    conf_file = root / "mirror.yaml"
    if not conf_file.exists():
        return
    conf = read_site(conf_file)          # '{root}' filled from system/config.yaml
    mirror_dir = Path(conf.get("dir") or "")
    repos = [Path(r) for r in conf.get("repos") or []]
    if not conf.get("dir") or not repos:
        return
    stamp = mirror_dir / ".last_mirror"
    every = int(conf["every_seconds"]) if conf.get("every_seconds") is not None else 600
    if stamp.exists() and time.time() - stamp.stat().st_mtime < every:
        return
    mirror_dir.mkdir(parents=True, exist_ok=True)
    fetched = rejected = 0
    for repo in repos:
        if not (repo / ".git").exists() and not (repo / "HEAD").exists():
            log(f"mirror: {repo} is not a Git repository; skipped")
            continue
        target = mirror_dir / mirror_name(repo)
        if conf.get("git_command"):
            git = list(conf["git_command"])
        elif conf.get("image"):
            # `--pwd /`: without it Apptainer tries the host's home directory, which no
            # bind brings in, and every pass writes a warning about the working directory
            # into the log beside the line that matters (2026-10-17).
            git = ["apptainer", "exec", "--containall", "--no-mount", "home,cwd,hostfs,bind-paths",
                   "--pwd", "/",
                   "--bind", f"{mirror_dir}:{mirror_dir}:rw", "--bind", f"{repo}:{repo}:ro", str(conf["image"]), "git"]
        else:
            git = ["git"]
        if not target.exists():
            r = run(git + ["init", "--bare", "--quiet", str(target)])
            if r.returncode != 0:
                log(f"mirror: init {target.name} failed: {r.stderr.strip()[:200]}")
                continue
            log(f"mirror: created {target.name}")
        r = run(git + ["-C", str(target), "fetch", "--no-prune", str(repo),
                       "refs/heads/*:refs/heads/*", "refs/tags/*:refs/tags/*"])
        if r.returncode != 0:
            rejected += 1
            log(f"mirror: {repo} -> {target.name}: {(r.stderr.strip() or 'fetch failed')[:300]}")
        else:
            fetched += 1
    log(f"mirror: {fetched} repositories fetched into {mirror_dir}, {rejected} rejected")
    stamp.touch()


def audits_pass(policy, root, queue):
    """Every audit_commit_seconds, commit each quiet auditor's results in the
    project repository (tools/commit_audits.py); an agent with a session open, a
    fresh session file, or a job of its own still in the queue is skipped, so nothing
    is committed under a session or a step that is still writing. A project an analysis loop is running is also skipped
    while its `.loop_no_autocommit` marker is fresh: the loop commits its own
    workspace and batches the audit results (D-53).

    Then the agents that asked. An agent with no write access to its project's
    repository cannot commit its own folder at a moment of its choosing, and was
    handing the user a Git command to run instead; it now writes `commit_now.md` into
    its own request folder, with the message as its content, and this commits that
    folder whether or not its session is still open. Every commit covers one agent's own
    folder, so an agent still has no way to commit another's work."""
    every = int(policy.get("audit_commit_seconds") or 300)
    stamp = root / ".last_audit_commit"
    if stamp.exists() and time.time() - stamp.stat().st_mtime < every:
        return
    stamp.write_text(now() + "\n")
    skip = {spool.name for spool in (root / "spool").glob("*/")
            if spool.is_dir() and (agent_running(policy, spool, queue)
                                   or agent_job_running(spool, queue))}
    commit_quiet(REG["reg"], skip, log=log)
    # An agent that asked for its own folder to be committed is not skipped for being
    # live: it is the writer of that folder and it chose the moment, which is what a
    # session cannot do for itself with no write access to the repository.
    commit_requests(REG["reg"], root, log=log)


DIGEST_PROMPT = (
    "This is an unattended session started as a batch job, for one job only. "
    "Follow the `session-digest` skill and write the digest of every session of "
    "yours that is more than three days old and has no digest yet. First run "
    "`python3 .claude/skills/session-digest/write_words.py --days 3`, which "
    "copies each session's conversation out of its transcript and writes nothing "
    "else; then read each conversation in claude_home/.claude/projects/*/words/, "
    "write the digest of the same name under digests/ in your own folder, which your "
    "repository tracks and which is not the folder the conversation is in, citing the "
    "turns it came from, and run the skill's check on what you wrote. Do as many as "
    "your context allows, say in your report how many are left, and stop: the next "
    "pass takes "
    "the rest. Then, if none are left and you wrote at least one, or if there is "
    "no rollup.md beside digests/ yet, rewrite that one roll-up from the digests "
    "and the roll-up that is there, by the skill's roll-up rules: one page, every "
    "point labelled with the digest and turn it came from, nothing repeated that a "
    "skill or your own rule file already states, and what is open kept until a "
    "digest closes it. Run the skill's check with --rollup on it. Write nothing "
    "else, change no file of the project or the "
    "repository, and start no other work. End with your report as your rules "
    "say: how many you digested, how many are left, whether you rewrote the "
    "roll-up, and anything a digest could not establish from the words alone.")


def digests_due(setup, days):
    """Sessions of this agent older than `days` with no digest written yet.

    A digest carries the name of the words copy it was written from, `<date>_<id
    head>.md`, so what is missing is a set difference on the names. The digests sit in
    `digests/` in the agent's own folder, which its repository tracks (session-digest
    SDG-W13); an agent that has not moved them out of its Claude home yet still keeps
    them beside the words copy, so both places are counted.
    """
    setup = Path(setup)
    out = []
    for home in sorted(setup.glob("**/claude_home/.claude/projects/*")):
        words = home / "words"
        if not words.is_dir():
            continue
        have = set()
        for digests in (setup / "digests", setup / "workspace" / "digests",
                        home / "digests"):
            if digests.is_dir():
                have |= {p.stem for p in digests.glob("*.md")}
        for w in words.glob("*.md"):
            if w.stem in have:
                continue
            tr = next((t for t in home.glob(f"*{w.stem.split('_')[-1]}*.jsonl")), None)
            age = (time.time() - (tr or w).stat().st_mtime) / 86400
            if age >= days:
                out.append(w)
    return out


def digests_pass(policy, root, queue, entry=None):
    """Ask each agent to digest its own old sessions: the broker writes the
    request, the agent writes the digests. How often is one entry of
    `periodic.yaml`, which keeps the clock.

    A session's transcript is the whole record and nobody reads it twice; the
    digest is the page a later session reads instead (D-274). It happens here
    because the cluster has no user crontab and this program is the one thing
    that keeps running (the user, 2026-10-17).
    """
    days = float(policy.get("digest_age_days") or 3)
    reg = REG["reg"]
    for spool in sorted(d for d in (root / "spool").glob("*/") if d.is_dir()):
        agent = spool.name
        setup = setup_of(agent)
        if not setup or agent_running(policy, spool, queue):
            continue
        due = digests_due(setup, days)
        if not due:
            continue
        jid = time.strftime("%Y%m%d_%H%M%S", time.gmtime()) + "_digests"
        d = spool / jid
        if d.exists():
            continue
        d.mkdir()
        (d / "job.yaml").write_text(yaml.safe_dump(
            {"job_id": jid, "name": "digests", "kind": "agent_session",
             "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime()),
             "command": DIGEST_PROMPT}, sort_keys=False))
        log(f"digests: {agent} has {len(due)} session(s) older than {days:g} "
            f"days with no digest; requested {jid}")


def periodic_list():
    """The recurring passes, from the released copy of `periodic.yaml` beside the code."""
    doc = read(ROOT_DIR / "periodic.yaml")
    return [e for e in (doc.get("passes") or []) if e.get("name")]


def revisits_pass(policy, root, queue, entry):
    """Tell each project's manager what its own schedule says has come due.

    A hold, a question or a step put off until a named step comes due the moment
    that step finishes, which is exactly when nobody is editing the schedule and
    so nothing redraws the chart that would warn (the Hess manager, 2026-10-17).
    This tells the manager; whether the work then runs stays the manager's and
    the user's (D-281). It starts no session and writes nothing but one item.
    """
    reg = REG["reg"]
    gen = Path(reg.site.get("paths", {}).get("resources", "")) / \
        "skills" / "repo" / "core" / "schedule-gantt-chart" / "schedule_gantt.py"
    if not gen.exists():
        log("revisits: no chart generator at " + str(gen))
        return
    for agent, a in sorted((reg.site.get("agents") or {}).items()):
        if (a or {}).get("role") != "project_manager":
            continue
        try:
            ws = Path(reg.local(reg.project_path(agent))) / "workspace"
        except Exception:
            continue
        if not (ws / "schedule").is_dir():
            continue
        try:
            out = subprocess.run([sys.executable, str(gen), str(ws), "--due"],
                                 capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.SubprocessError) as e:
            log(f"revisits: {agent}: {e}")
            continue
        due = [ln for ln in (out.stdout or "").splitlines() if ln.strip()]
        if not due:
            continue
        body = ("Your own schedule says these are due again. Each was put off until a step "
                "that is now done.\n\n"
                + "\n".join(f"- {ln}" for ln in due)
                + "\n\nThis is the periodic check the host program makes, not a change anyone "
                  "has made to your schedule. Whether the work runs is yours to plan and the "
                  "user's to approve (D-281).\n")
        try:
            path = write_item(agent, "What your schedule says is due again", body)
        except Exception as e:
            log(f"revisits: {agent}: cannot write an item: {e}")
            continue
        log(f"revisits: {agent} has {len(due)} item(s) due; wrote {path.name}")


def write_item(agent, title, body, priority="when-convenient"):
    """One inbox item, in the shape every agent's SessionStart hook reads."""
    setup = setup_of(agent)
    for cand in (setup / "workspace" / "comms" / "inbox", setup / "comms" / "inbox",
                 setup / "workspace" / "meta_comms" / "inbox", setup / "meta_comms" / "inbox"):
        if cand.is_dir():
            inbox = cand
            break
    else:
        raise FileNotFoundError(f"no inbox under {setup}")
    today = time.strftime("%Y-%m-%d", time.gmtime())
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:60]
    path = inbox / f"{today}_{slug}.md"
    k = 2
    while path.exists():
        path = inbox / f"{today}_{slug}_{k}.md"
        k += 1
    path.write_text(f"---\ntitle: {title}\nfrom: the host program\ndate: {today}\n"
                    f"priority: {priority}\n---\n\n{body.rstrip()}\n")
    return path


def command_pass(policy, root, queue, entry):
    """Run one program on the host, with `{name}` filled in from site.yaml's paths.

    For work that needs no judgment and so needs no session: the weekly pass over
    the instruction files is the first of them (the user, 2026-10-17).
    """
    paths = dict((REG["reg"].site.get("paths") or {}))
    paths["jobs"] = str(root)
    try:
        cmd = [str(a).format(**paths) for a in (entry.get("command") or [])]
    except KeyError as e:
        log(f"{entry['name']}: no path named {e} in site.yaml")
        return
    if not cmd:
        return
    out_dir = Path(cmd[-1]).parent if cmd[-1].endswith((".tsv", ".csv")) else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.SubprocessError) as e:
        log(f"{entry['name']}: {e}")
        return
    first = (r.stdout or r.stderr or "").strip().splitlines()
    log(f"{entry['name']}: exit {r.returncode}" + (f"; {first[0][:120]}" if first else ""))


PASS_KINDS = {"digests": digests_pass, "revisits": revisits_pass, "command": command_pass}


def periodic_passes(policy, root, queue):
    """Every entry of `periodic.yaml` whose interval has elapsed, each on its own clock.

    One mechanism with a list of entries rather than a function per chore: the
    digest pass was the first of them and the next two would each have been a
    copy of its timing (D-281).
    """
    for entry in periodic_list():
        every = int(entry.get("every_seconds") or 0)
        fn = PASS_KINDS.get(entry.get("do"))
        if every <= 0 or fn is None:
            log(f"periodic: {entry.get('name')} names no interval or no known work")
            continue
        stamp = root / f".last_{entry['name']}"
        if stamp.exists() and time.time() - stamp.stat().st_mtime < every:
            continue
        stamp.write_text(now() + "\n")
        try:
            fn(policy, root, queue, entry)
        except Exception as e:                      # one chore never stops the program
            log(f"periodic: {entry['name']}: {type(e).__name__}: {e}")


def one_pass(jobs_dir):
    root = Path(jobs_dir)
    tuning = tuning_folder(root)
    policy = yaml.safe_load((tuning / "policy.yaml").read_text()) or {}
    policy.update(read(root / "notify.yaml"))   # the notification addresses, not committed (D-55)
    problems = tuning_problems(policy, f"{tuning}/policy.yaml")
    for f in sorted((tuning / "settings").glob("*.yaml")):
        problems += tuning_problems(read(f), f"{tuning}/settings/{f.name}")
    # The registry is this released version's own, so it is the same every pass; it is
    # loaded each pass only so that a broken one is reported and holds the requests,
    # rather than stopping the loop.
    try:
        REG["reg"] = registry_mod.Registry(ROOT_DIR, root)
    except registry_mod.RegistryError as e:
        log(f"registry: {e}; no request is submitted until it is fixed and released")
        REG["reg"] = None
    REG["jobs"] = root
    if problems:
        for pr in problems:
            log(f"tuning: {pr}")
        log("tuning: no request is submitted until the tuning files hold only tuning")
        REG["reg"] = None
    # Submission stays on poll_seconds so a request is picked up quickly; Slurm itself is
    # asked only every queue_seconds, and job state is only re-read when it was (D-96).
    queue, fresh = queue_snapshot(root, int(policy.get("queue_seconds") or 120))
    by_job = {q["id"]: q for q in queue}
    try:
        record_allocations(root, int(policy.get("allocations_seconds") or 600))
    except Exception as e:  # a record problem never stops the jobs
        log(f"allocations: error: {type(e).__name__}: {e}")
    if REG["reg"]:
        try:
            audits_pass(policy, root, queue)
        except Exception as e:  # a commit problem never stops the jobs
            log(f"audits: error: {type(e).__name__}: {e}")
        try:
            periodic_passes(policy, root, queue)
        except Exception as e:  # nor does a digest request
            log(f"digests: error: {type(e).__name__}: {e}")
    spools = sorted(d for d in (root / "spool").glob("*/") if d.is_dir())
    for spool in spools:
        (spool / ".broker_heartbeat").write_text(f"{time.time():.0f} {socket.gethostname()} {os.getpid()}\n")
    if not REG["reg"]:
        # A registry that does not load is fixed by releasing the reader that refuses
        # it, so the release runs before this pass gives up: otherwise the two wait on
        # each other and every agent's submissions stop until someone releases by hand.
        try:
            release_pass(policy, root)
        except Exception as e:  # a release problem never stops the jobs
            log(f"release: error: {type(e).__name__}: {e}")
        return policy
    # Stamp every new request before any state is refreshed (stamp()).
    for spool in spools:
        if spool.name in REG["reg"].agents:
            stamp_new(spool)
    for spool in spools:
        if spool.name not in REG["reg"].agents:
            waiting = any((d / "job.yaml").exists() for d in spool.iterdir() if d.is_dir())
            if waiting and spool.name not in UNKNOWN_SPOOLS:
                UNKNOWN_SPOOLS.add(spool.name)
                log(f"{spool.name}: not an agent in this version's site.yaml; its requests wait")
            continue
        settings = read(tuning / "settings" / f"{spool.name}.yaml")
        jobdirs = sorted(d for d in spool.iterdir() if d.is_dir() and (d / "job.yaml").exists())
        active = sum(1 for d in jobdirs if read(d / "status.yaml").get("state") in ("PENDING", "RUNNING"))
        for d in jobdirs:
            st = read(d / "status.yaml")
            state = st.get("state")
            if (d / "cancel").exists() and state not in FINAL:
                cancel(spool, d, st)
            elif not state or state == "WAITING":
                cap = int((policy.get("caps") or {}).get("concurrent_per_spool") or 10 ** 6)
                if active >= cap:
                    continue
                submit(policy, spool, d, read(d / "job.yaml"), settings, queue)
                if read(d / "status.yaml").get("state") == "PENDING":
                    active += 1
            elif state in ("PENDING", "RUNNING") and fresh:
                refresh(spool, d, st, by_job, policy)
            elif state == "CANCELLED" and st.get("reason") != "cancelled by the agent":
                # All three places that cancel a request behind a dead dependency are
                # caught here, on the pass after the retry was written.
                try:
                    requeue_behind_retry(spool, d, read(d / "job.yaml"), st)
                except Exception as e:  # a requeue problem never stops the pass
                    log(f"{spool.name}/{d.name}: requeue: {type(e).__name__}: {e}")
    # Before the mirror, because this is what a release has to be reported by and the
    # fetch below is the pass's longest step.
    try:
        bind_pass(policy, root)
    except Exception as e:  # a report problem never stops the jobs
        log(f"binds: error: {type(e).__name__}: {e}")
    try:
        release_pass(policy, root)
    except Exception as e:  # a release problem never stops the jobs
        log(f"release: error: {type(e).__name__}: {e}")
    # Last, so that a fetch that is killed with the job (a pack of a large commit
    # under the job's memory) has cost the requests nothing this pass.
    try:
        mirror_pass(root)
    except Exception as e:  # a mirror problem never stops the jobs
        log(f"mirror: error: {type(e).__name__}: {e}")
    # Regenerate loop_dashboard.html in a fresh interpreter. It reads every loop's
    # records and every scored run, so it takes tens of seconds and longer when the
    # filesystem is cold; a slow or failed render leaves the dashboard as it was and
    # never reads as a broker error.
    try:
        subprocess.run([sys.executable, str(ROOT_DIR / "tools" / "loop_metrics.py")], capture_output=True,
                       timeout=600, env=dict(os.environ, JOBS_DIR=str(root)))
    except Exception as e:  # a dashboard problem never stops the jobs
        log(f"dashboard: error: {type(e).__name__}: {e}")
    return policy


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("jobs_dir", help="the job system's state folder (spool/, tuning/, control/, state/)")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    for tool in ("sbatch", "squeue", "sacct", "scancel"):
        if subprocess.run(["which", tool], capture_output=True).returncode != 0:
            sys.exit(f"{tool} not on PATH; the broker runs on a host with Slurm, outside the containers")
    jobs = Path(a.jobs_dir).resolve()
    for d in ("control", "state"):
        (jobs / d).mkdir(exist_ok=True)
    current = jobs / "versions" / "current"
    log(f"broker {ROOT_DIR.name} started, jobs {jobs}")
    while True:
        try:
            policy = one_pass(jobs)
        except Exception as e:  # keep the loop alive; the error is in the log
            log(f"error: {type(e).__name__}: {e}")
            policy = {}
        if a.once:
            break
        # A release moves versions/current; the chain's successor starts from wherever it
        # points, so this loop steps aside and the new version takes over (tools/release.sh).
        if current.exists() and current.resolve() != ROOT_DIR:
            log(f"versions/current is now {current.resolve().name}; exiting with 75 so the successor takes over")
            sys.exit(75)
        time.sleep(int(policy.get("poll_seconds") or 20))


if __name__ == "__main__":
    main()
