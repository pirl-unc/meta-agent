#!/usr/bin/env python3
"""What the jobs asked for and what they used, per spool and kind.

    python3 tools/report.py policy.yaml [--days N] [--jobs DIR]

Reads every status.yaml under the job system's spool/*/. Per spool and kind: jobs,
outcomes, median and maximum elapsed time against the time requested, maximum RSS
against the memory requested, and how often the caps cut a request. This is the
evidence for editing policy.yaml: a kind whose jobs use a tenth of their time and
memory is over-asking and waits longer in the queue than it needs to.
"""
import argparse
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import registry  # noqa: E402
from broker import agent_name, mem_mb, time_s  # noqa: E402


def rss_mb(s):
    if not s:
        return None
    try:
        return mem_mb(s)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("policy")
    ap.add_argument("--days", type=float, default=30)
    ap.add_argument("--jobs", help="the job system's state folder, which holds spool/")
    a = ap.parse_args()
    policy = yaml.safe_load(Path(a.policy).read_text())
    cutoff = time.time() - a.days * 86400
    groups = defaultdict(list)
    # The tuning folder is no longer inside the job system's state folder (MQ96), so
    # spool/ is found from this code's own place, or from --jobs, and not from the policy
    # file's parent, which named the wrong folder once tuning/ moved out.
    code = Path(__file__).resolve().parents[1]
    jobs = Path(a.jobs).resolve() if a.jobs else Path(registry.default_jobs_dir(code))
    for spool in sorted(d for d in (jobs / "spool").glob("*/") if d.is_dir()):
        for d in spool.iterdir():
            sf = d / "status.yaml"
            if not sf.exists() or not (d / "job.yaml").exists() or sf.stat().st_mtime < cutoff:
                continue
            st = yaml.safe_load(sf.read_text()) or {}
            job = yaml.safe_load((d / "job.yaml").read_text()) or {}
            groups[(agent_name(spool), job.get("kind") or "default")].append((job, st))
    if not groups:
        print("no jobs in the window")
        return
    for (agent, kind), rows in sorted(groups.items()):
        final = [(j, s) for j, s in rows if s.get("state") in ("COMPLETED", "FAILED", "TIMEOUT", "OUT_OF_MEMORY", "CANCELLED")]
        outcomes = defaultdict(int)
        for _, s in rows:
            outcomes[s.get("state", "QUEUED")] += 1
        print(f"{agent} / {kind}: {len(rows)} job(s): " + ", ".join(f"{k} {n}" for k, n in sorted(outcomes.items())))
        el = [(time_s(s["elapsed"]), time_s(s["requested"]["time"])) for _, s in final if s.get("elapsed") and s.get("requested")]
        if el:
            frac = [e / r for e, r in el if r]
            print(f"  time: median {statistics.median(e for e, _ in el) / 60:.0f} min, max {max(e for e, _ in el) / 60:.0f} min; "
                  f"used {statistics.median(frac) * 100:.0f}% (median) to {max(frac) * 100:.0f}% (max) of the request")
        mem = [(rss_mb(s.get("max_rss")), mem_mb(s["requested"]["mem"])) for _, s in final if s.get("requested")]
        mem = [(u, r) for u, r in mem if u is not None and r]
        if mem:
            print(f"  memory: max RSS {max(u for u, _ in mem) / 1024:.1f} G of {max(r for _, r in mem) / 1024:.0f} G requested; "
                  f"median use {statistics.median(u / r for u, r in mem) * 100:.0f}%")
        capped = sum(1 for _, s in rows if s.get("capped"))
        if capped:
            print(f"  {capped} request(s) cut by the caps")


if __name__ == "__main__":
    main()
