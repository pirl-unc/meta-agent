#!/usr/bin/env python3
"""Propose per-job settings from what the jobs used, and write them when asked.

    python3 tools/tune.py [--jobs /jobs] [--min-runs 3] [--agent SPOOL ...] [--write]

For every (agent, job name) under <jobs>/spool/*/ with status.yaml records:
memory proposed = 1.5 x the largest maximum RSS seen, rounded up to a whole GB
(never below 2G); time proposed = 2 x the longest elapsed, rounded up to 15
minutes (never below 15 minutes). CPUs proposed = 1.25 x the largest CPU use
seen, rounded up to a whole core (never below 1), where a run's CPU use is its
cpu_time (sacct's TotalCPU) divided by its elapsed; one completed run is enough,
and with fewer than --min-runs a CPU proposal is printed only when it differs
from the request. CPUs are never lowered below the request of a run that used
over 80% of it, and when they are lowered, the time is raised if a run's elapsed
x its CPUs / the new CPUs would pass the time limit. Runs without cpu_time
leave the CPUs as requested. A job that ended OUT_OF_MEMORY or TIMEOUT gets that
resource doubled from what that run requested (the largest such request when
several failed), at once, whatever the run count; the base is the failed run's
request and not the latest one, so a later run at the doubled value is not doubled
again on the next pass. A completed run whose maximum RSS is within 0.5% of what it
asked for counts as a run killed for memory (RES-C18): the measurement stops at the
limit, so it is a floor. Otherwise a proposal needs --min-runs completed runs, and
a doubled value is kept when the completed runs would propose less. Jobs of a --skip-kind (by default
agent_session: a session's length follows its inbox, not a script, so the
longest seen is no ceiling, and a session killed at its limit loses its report)
get no proposal. --write puts each proposal into <tuning>/settings/<agent>.yaml with its
basis and today's date, where <tuning> is this agent's own output/tuning folder, the job
system's site.yaml naming it for the broker (paths.tuning); without --write the tool
prints and changes nothing.
Existing entries are replaced only when the proposal differs.
"""
import argparse
import math
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import yaml


def mem_mb(s):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([KMGT]?)B?\s*", str(s), re.I)
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2).upper()
    return n * {"": 1, "K": 1 / 1024, "M": 1, "G": 1024, "T": 1024 * 1024}[unit]


def time_s(s):
    """Seconds from [D-][HH:]MM:SS[.mmm]; the fraction is kept, as cpu_time of a short run needs it."""
    parts = str(s).split("-")
    days = int(parts[0]) if len(parts) == 2 else 0
    hms = [float(x) for x in parts[-1].split(":")]
    while len(hms) < 3:
        hms.insert(0, 0)
    return days * 86400 + hms[0] * 3600 + hms[1] * 60 + hms[2]


def fmt_time(sec):
    h, rem = divmod(int(sec), 3600)
    m = rem // 60
    return f"{h:02d}:{m:02d}:00"


def cpu_use(r):
    """Cores busy on average over the run: cpu_time / elapsed; None without both."""
    if not r.get("cpu_time") or not r.get("elapsed"):
        return None
    el = time_s(r["elapsed"])
    return time_s(r["cpu_time"]) / el if el else None


def gather(jobs_root):
    """Records per (agent, job name); each record carries the job's kind."""
    groups = defaultdict(list)
    for spool in sorted(d for d in (jobs_root / "spool").glob("*/") if d.is_dir()):
        for d in spool.iterdir():
            sf = d / "status.yaml"
            if not sf.exists():
                continue
            st = yaml.safe_load(sf.read_text()) or {}
            jf = d / "job.yaml"
            job = (yaml.safe_load(jf.read_text()) or {}) if jf.exists() else {}
            name = st.get("name") or job.get("name")
            if name and st.get("state") in ("COMPLETED", "FAILED", "TIMEOUT", "OUT_OF_MEMORY"):
                st.setdefault("kind", job.get("kind") or "default")
                groups[(spool.name, name)].append(st)
    return groups


def asked(r, key):
    """What a run requested for one resource; None when its record does not say."""
    return (r.get("requested") or {}).get(key)


def at_ceiling(r):
    """True when a run's max RSS is within 0.5% of the memory it asked for: the measurement stopped at the limit."""
    rss, req = mem_mb(r.get("max_rss")), mem_mb(asked(r, "mem"))
    return bool(rss and req and rss >= 0.995 * req)


def propose(records, min_runs):
    completed = [r for r in records if r.get("state") == "COMPLETED"]
    oom = [r for r in records if r.get("state") == "OUT_OF_MEMORY"]
    timeout = [r for r in records if r.get("state") == "TIMEOUT"]
    last = max(records, key=lambda r: r.get("ended_at") or "")
    req = last.get("requested") or {}
    prop, basis = {}, []
    # RES-C18: a completed run whose max RSS reached its request was bound by the limit, a floor and not a need
    ceiling = [r for r in completed if at_ceiling(r)]
    if oom or ceiling:
        # the failed run's own request, not the latest: a run at the doubled value must not double it again
        at = max((asked(r, "mem") for r in oom + ceiling), key=lambda v: mem_mb(v) or 0)
        prop["mem"] = f"{math.ceil((mem_mb(at) or 4096) * 2 / 1024)}G"
        why = [f"{len(oom)} run(s) out of memory"] if oom else []
        if ceiling:
            why.append(f"{len(ceiling)} completed run(s) at their memory ceiling")
        basis.append(f"{' and '.join(why)} at {at}; doubled")
    if timeout:
        at = max((asked(r, "time") for r in timeout), key=lambda v: time_s(v or "0"))
        prop["time"] = fmt_time(math.ceil(time_s(at or "01:00:00") * 2 / 900) * 900)
        basis.append(f"{len(timeout)} run(s) timed out at {at}; doubled")
    if len(completed) >= min_runs:
        rss = [mem_mb(r.get("max_rss")) for r in completed if r.get("max_rss")]
        el = [time_s(r["elapsed"]) for r in completed if r.get("elapsed")]
        if rss:
            mx = max(rss)
            mem = max(2, math.ceil(mx * 1.5 / 1024))
            if "mem" not in prop or mem > mem_mb(prop["mem"]) / 1024:
                prop["mem"] = f"{mem}G"
                basis.append(f"max RSS {mx / 1024:.1f}G over {len(rss)} run(s); +50%")
        if el:
            mx = max(el)
            sec = max(900, math.ceil(mx * 2 / 900) * 900)
            if "time" not in prop or sec > time_s(prop["time"]):
                prop["time"] = fmt_time(sec)
                basis.append(f"longest {mx / 60:.0f} min over {len(el)} run(s); x2")
    # CPUs from one completed run (RES-C14): too few slows a job, it does not kill it
    used = [(r, cpu_use(r)) for r in completed]
    used = [(r, u) for r, u in used if u is not None]
    if used:
        old = int(req.get("cpus") or 1)
        mx = max(u for _, u in used)
        cpus = max(1, math.ceil(mx * 1.25))  # RES-C15
        note = f"CPU use up to {mx:.2f} core(s) over {len(used)} run(s); +25%"
        # RES-C16 needs no branch: a run above 80% of its request gives 1.25 x use > that request
        if cpus < old:
            # RES-C17: the slowest run, scaled to the new CPUs, must fit the time limit
            limit = time_s(prop.get("time") or req.get("time") or "0")
            need = max(time_s(r["elapsed"]) * int(asked(r, "cpus") or old) / cpus
                       for r, _ in used if r.get("elapsed"))
            if limit and need > limit:
                prop["time"] = fmt_time(math.ceil(need / 900) * 900)
                note += f"; time raised to {prop['time']} for {old} -> {cpus} CPUs"
        if len(completed) >= min_runs or cpus != old:
            prop["cpus"] = cpus
            basis.append(note)
    if prop:
        prop.setdefault("cpus", int(req.get("cpus") or 1))
    return prop, "; ".join(basis), len(completed)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", type=Path, default=Path("/jobs"))
    ap.add_argument("--tuning", type=Path, default=Path("/resource_audit/output/tuning"),
                    help="where the tuning files are written; this agent's own folder")
    ap.add_argument("--min-runs", type=int, default=3)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--skip-kind", action="append", default=None, metavar="KIND",
                    help="kinds that get no proposal (default: agent_session); --skip-kind '' skips none")
    ap.add_argument("--agent", action="append", default=None, metavar="SPOOL",
                    help="only these spool names (default: every spool), such as the ones still sent jobs")
    a = ap.parse_args()
    skip = {k for k in (a.skip_kind if a.skip_kind is not None else ["agent_session"]) if k}
    groups = gather(a.jobs)
    if not groups:
        print("no job records under", a.jobs / "spool")
        return
    today = time.strftime("%Y-%m-%d", time.gmtime())
    changed = 0
    for (agent, name), records in sorted(groups.items()):
        if a.agent and agent not in a.agent:
            continue
        kind = max(records, key=lambda r: r.get("ended_at") or "").get("kind")
        if kind in skip:
            print(f"{agent}/{name}: kind {kind} is not tuned per job; no proposal")
            continue
        prop, basis, n = propose(records, a.min_runs)
        # The tuning files are this agent's own output since the fold of the nested
        # repositories (D-103, MQ96); the two older shapes are read where they are still
        # the ones on disk, so a fixture and an unmoved folder both work.
        if a.tuning.is_dir():
            sdir = a.tuning / "settings"
        elif (a.jobs / "tuning").is_dir():
            sdir = a.jobs / "tuning" / "settings"
        else:
            sdir = a.jobs / "settings"
        sfile = sdir / f"{agent}.yaml"
        doc = (yaml.safe_load(sfile.read_text()) or {}) if sfile.exists() else {}
        doc.setdefault("jobs", {})
        current = {k: doc["jobs"].get(name, {}).get(k) for k in ("cpus", "mem", "time")}
        if not prop:
            print(f"{agent}/{name}: {n} completed run(s), fewer than {a.min_runs}; no proposal")
            continue
        # only what is proposed is compared: a CPU-only proposal leaves mem and time as they are
        same = all(str(current.get(k)) == str(prop.get(k)) for k in prop)
        print(f"{agent}/{name}: {'keep' if same else 'propose'} cpus {prop['cpus']}, mem {prop.get('mem', 'as before')}, time {prop.get('time', 'as before')}  ({basis})")
        if a.write and not same:
            entry = {**doc["jobs"].get(name, {}), **prop, "basis": basis, "updated": today}
            doc["jobs"][name] = entry
            sfile.parent.mkdir(parents=True, exist_ok=True)
            sfile.write_text(yaml.safe_dump(doc, sort_keys=False))
            changed += 1
    if a.write:
        print(f"{changed} entr(y/ies) written")


if __name__ == "__main__":
    main()
