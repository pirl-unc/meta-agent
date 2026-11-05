#!/usr/bin/env python3
"""The agent's side of the job broker: submit work, watch it, wait for it.

    python3 /jobs/jobs.py submit --command "Rscript scripts/06_qc.R" [--kind r_step]
            [--name 06_qc] [--cpus N] [--mem 32G] [--time HH:MM:SS] [--after JOB_ID ...]
    python3 /jobs/jobs.py status [JOB_ID ...]
    python3 /jobs/jobs.py wait JOB_ID ... [--poll 15] [--timeout SECONDS]
    python3 /jobs/jobs.py cancel JOB_ID
    python3 /jobs/jobs.py list

This agent's request folder is the one folder under /jobs/spool/ it can write
(its run command mounts /jobs read-only and its own spool/<agent>/ read-write);
--spool or JOBS_SPOOL overrides. `submit` writes <spool>/<job_id>/job.yaml: the
program and its arguments (argv), any leading NAME=value words as the job's
environment, the kind and the name. A command with shell syntax (&&, a pipe, a
redirection, a variable) is submitted as `bash -c <command>`, so the shell runs
inside the container and the host program parses nothing (D-103). The host
program builds the job itself, in this agent's image, at /workspace, with the
binds the job system's registry gives this agent, and writes status.yaml, stdout.log and stderr.log beside
job.yaml. The job's name (--name, or the script's file name) is what
tuning/settings/<agent>.yaml keys on, so keep it stable; where the name matches no
entry, the file the command runs decides it, and status.yaml names the entry that
applied under resource_entry. `wait` blocks until
every job named is final and exits non-zero if any failed; run it in the
background to be told when the work is done. Where the host program wrote a job
again, because it was killed for want of memory or time or was cancelled behind
one that was, `wait` follows that repeat and `status` names it, so the work is
waited for once and asked for once.
"""
import argparse
import os
import re
import shlex
import sys
import time
from pathlib import Path

import yaml

FINAL = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL"}


def read(p):
    return (yaml.safe_load(p.read_text()) or {}) if p.exists() else {}


def status_of(spool, jid):
    """(state, status) for a job; a job that wrote its own end record (end.yaml) while
    the host program had not yet recorded the end is final by that record."""
    d = spool / jid
    if not (d / "job.yaml").exists():
        return None
    s = read(d / "status.yaml")
    state = s.get("state", "QUEUED")
    end = read(d / "end.yaml")
    if state not in FINAL and end.get("ended_at"):
        code = int(end.get("exit_code") or 0)
        s = {**s, "state": "COMPLETED" if code == 0 else "FAILED", "exit_code": code, "ended_at": end["ended_at"],
             "reason": "per the job's own end record; the host program has not recorded it yet"}
        state = s["state"]
    return state, s


def heartbeat_age(spool):
    hb = spool / ".broker_heartbeat"
    if not hb.exists():
        return None
    try:
        return time.time() - float(hb.read_text().split()[0])
    except (ValueError, IndexError):
        return None


def find_spool():
    """The one folder under /jobs/spool this container can write."""
    env = os.environ.get("JOBS_SPOOL")
    if env:
        return Path(env)
    root = Path("/jobs/spool")
    writable = [d for d in sorted(root.glob("*/")) if d.is_dir() and os.access(d, os.W_OK)] if root.is_dir() else []
    if len(writable) == 1:
        return writable[0]
    if not writable:
        sys.exit("no writable folder under /jobs/spool: this agent's run command does not mount its spool read-write")
    sys.exit("more than one writable folder under /jobs/spool; pass --spool or set JOBS_SPOOL")


# Anything a shell would act on. A command holding it runs as `bash -c <command>` inside
# the agent's own container, where a shell can reach nothing the container cannot; the
# broker on the host still receives a plain argument list and parses nothing (D-103).
SHELL = re.compile(r"[|&;<>`*?]|\$|\n")
ENV_WORD = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)


def parse_command(command):
    """(argv, env) from a command line. A plain one is split into words, and leading
    NAME=value words become the environment; one with shell syntax (a pipe, &&, a
    redirection, a variable) becomes ["bash", "-c", command], to run in the container."""
    if SHELL.search(command):
        return ["bash", "-c", command], {}
    try:
        words = shlex.split(command)
    except ValueError as e:
        sys.exit(f"--command {command!r}: {e}")
    env = {}
    while words and ENV_WORD.match(words[0]):
        k, v = ENV_WORD.match(words.pop(0)).groups()
        env[k] = v
    if not words:
        sys.exit(f"--command {command!r} names no program")
    return words, env


def submit_one(spool, command, kind="default", name=None, cpus=None, mem=None,
               time_=None, after=None, notify=False):
    """Write one job request and return its id. The shared half of `submit` and `wave`."""
    argv, env = parse_command(command)
    name = name or command.split()[-1].rsplit("/", 1)[-1]
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:40]
    jid = time.strftime("%Y%m%d_%H%M%S", time.gmtime()) + "_" + slug
    d = spool / jid
    n = 1
    while d.exists():
        n += 1
        d = spool / f"{jid}_{n}"
    d.mkdir()
    job = {"job_id": d.name, "name": name, "argv": argv, "kind": kind,
           "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime())}
    if env:
        job["env"] = env
    for k, v in (("cpus", cpus), ("mem", mem), ("time", time_)):
        if v:
            job[k] = v
    if after:
        job["after"] = list(after)
    if notify:
        # The user asked to be told when this one ends, rather than watching for it.
        job["notify"] = True
    (d / "job.yaml").write_text(yaml.safe_dump(job, sort_keys=False))
    return d.name


def check_spool(spool):
    """Exit or warn about the things that stop a request from ever running."""
    if not spool.is_dir():
        sys.exit(f"{spool} does not exist")


def warn_heartbeat(spool):
    age = heartbeat_age(spool)
    if age is None:
        print(f"warning: broker.py has never written to {spool}; the job waits until someone starts it on the host", file=sys.stderr)
    elif age > 120:
        print(f"warning: broker.py last checked this folder {age / 60:.0f} min ago; the job waits until it runs again", file=sys.stderr)


def submit(a):
    check_spool(a.spool)
    jid = submit_one(a.spool, a.command, a.kind, a.name, a.cpus, a.mem, a.time, a.after,
                     getattr(a, "notify", False))
    warn_heartbeat(a.spool)
    print(jid)


def wave(a):
    """Submit one job per name in a single call: the first alone, the rest --after it.

    This is the canary pattern the auditors' rule files describe, done in one
    process so it cannot come out as one request per turn. A shared cause (a
    package the image lacks, a helper that fails at start) then costs the canary
    and the broker cancels the dependants (D-85).
    """
    check_spool(a.spool)
    if "{}" not in a.template and "{name}" not in a.template:
        sys.exit("--template must contain {} or {name}, the placeholder each name is put into")
    ids = []
    for i, name in enumerate(a.names):
        command = a.template.replace("{name}", name).replace("{}", name)
        after = None if i == 0 else [ids[0]]
        ids.append(submit_one(a.spool, command, a.kind, name, a.cpus, a.mem, a.time, after))
    warn_heartbeat(a.spool)
    print(f"{len(ids)} job(s): {ids[0]} alone, {len(ids) - 1} after it", file=sys.stderr)
    for jid in ids:
        print(jid)


def repeat_of(s):
    """The request the broker wrote in place of this one, where it wrote one: a job it
    repeated because the job was killed for want of memory or time, or was cancelled
    behind one that was (broker.py, retry_starved)."""
    return s.get("retried_as") or s.get("requeued_as")


def fmt_row(jid, st, s):
    extra = ""
    if st in FINAL:
        extra = f"exit {s.get('exit_code')}, {s.get('elapsed', '?')}, maxrss {s.get('max_rss', '?')}"
        if s.get("reason"):
            extra += f", {s['reason']}"
        if repeat_of(s):
            extra += f", written again as {repeat_of(s)}"
    elif st == "RUNNING":
        extra = f"on {s.get('node', '?')} since {s.get('started_at', '?')}"
    elif st == "PENDING":
        extra = f"slurm {s.get('slurm_job_id')}"
    elif st == "WAITING":
        extra = s.get("reason", "")
    return f"{jid:<48} {st:<12} {extra}"


def status(a):
    ids = a.job_ids or sorted(p.name for p in a.spool.iterdir() if (p / "job.yaml").exists())
    for jid in ids:
        r = status_of(a.spool, jid)
        print(f"{jid:<48} (no such job)" if r is None else fmt_row(jid, *r))
    age = heartbeat_age(a.spool)
    print(f"broker heartbeat: {'none' if age is None else f'{age:.0f} s ago'}")


def wait(a):
    seen = {}
    ids = list(a.job_ids)
    t0 = time.time()
    while True:
        pending = []
        for i, jid in enumerate(ids):
            r = status_of(a.spool, jid)
            if r is None:
                sys.exit(f"{jid}: no such job in {a.spool}")
            st, s = r
            # A job the broker wrote again is waited for as that repeat: the work is the
            # chain's and not the request id's, and a wait that ended at the death would
            # have the agent ask for the same raise a second time.
            if repeat_of(s) and status_of(a.spool, repeat_of(s)) is not None:
                print(fmt_row(jid, st, s), flush=True)
                jid = ids[i] = repeat_of(s)
                st, s = status_of(a.spool, jid)
            if seen.get(jid) != st:
                print(fmt_row(jid, st, s), flush=True)
                seen[jid] = st
            if st not in FINAL:
                pending.append(jid)
        if not pending:
            break
        age = heartbeat_age(a.spool)
        stale = age is None or age > 120
        if stale and not seen.get("_stale"):
            print(f"warning: the host program last looked at this folder {'never' if age is None else f'{age / 60:.0f} min ago'}; "
                  "the states above may be behind, a job that ends still writes its own end.yaml", flush=True)
        seen["_stale"] = stale
        if a.timeout and time.time() - t0 > a.timeout:
            print(f"timeout after {a.timeout} s; still not final: {', '.join(pending)}")
            sys.exit(124)
        time.sleep(a.poll)
    worst = 0
    for jid in ids:
        st, s = status_of(a.spool, jid)
        code = s.get("exit_code")
        if st != "COMPLETED":
            worst = max(worst, int(code) if isinstance(code, int) and code else 1)
    sys.exit(worst)


def cancel(a):
    d = a.spool / a.job_id
    if not (d / "job.yaml").exists():
        sys.exit(f"{a.job_id}: no such job")
    (d / "cancel").write_text(time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime()) + "\n")
    print(f"{a.job_id}: cancel requested; the broker cancels it on its next loop")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spool", type=Path, default=None, help="this agent's folder under /jobs/spool (found automatically)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("submit"); p.add_argument("--command", required=True); p.add_argument("--kind", default="default")
    p.add_argument("--name"); p.add_argument("--cpus", type=int); p.add_argument("--mem"); p.add_argument("--time")
    p.add_argument("--after", nargs="+")
    p.add_argument("--notify", action="store_true",
                   help="send the user's alert when this job ends, with how it ended")
    p = sub.add_parser("wave", help="one job per NAME in a single call: the first alone, the rest --after it")
    p.add_argument("names", nargs="+")
    p.add_argument("--template", required=True, help="the command, with {} or {name} where each name goes")
    p.add_argument("--kind", default="default")
    p.add_argument("--cpus", type=int); p.add_argument("--mem"); p.add_argument("--time")
    p = sub.add_parser("status"); p.add_argument("job_ids", nargs="*")
    p = sub.add_parser("wait"); p.add_argument("job_ids", nargs="+"); p.add_argument("--poll", type=int, default=15)
    p.add_argument("--timeout", type=int, default=0)
    p = sub.add_parser("cancel"); p.add_argument("job_id")
    sub.add_parser("list")
    a = ap.parse_args()
    a.spool = (a.spool or find_spool()).resolve()
    if a.cmd == "submit":
        submit(a)
    elif a.cmd == "wave":
        wave(a)
    elif a.cmd in ("status", "list"):
        if a.cmd == "list":
            a.job_ids = []
        status(a)
    elif a.cmd == "wait":
        wait(a)
    elif a.cmd == "cancel":
        cancel(a)


if __name__ == "__main__":
    main()
