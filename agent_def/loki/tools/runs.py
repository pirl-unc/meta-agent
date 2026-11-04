#!/usr/bin/env python3
"""List the runs under a runs directory, or discard one.

    python3 tools/runs.py <runs dir> list
    python3 tools/runs.py <runs dir> discard <run_id> [--force]

list: per run, the set, the mutation count, which audit subtrees of the copy hold
results, and when a file under the copy's audit tree last changed. discard removes
the run directory; it refuses while any file under the copy's audit tree changed in
the last 30 minutes, because an auditor is probably still bound to it (removing a
bound directory breaks the auditor's mount), unless --force.
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import loki  # noqa: E402


def audit_state(project):
    audit = project / "workspace" / "audit"
    subtrees, latest = [], 0.0
    # each auditor's and the review's output/ in a project with one folder per agent
    dirs = [project / a / "output" for a in sorted(set(loki.AUDITOR_FOLDERS.values()) | {loki.REVIEW_FOLDER})] \
        if loki.per_agent(project) else (sorted(audit.iterdir()) if audit.is_dir() else [])
    if dirs:
        for d in dirs:
            if d.is_dir():
                n = len(list(d.glob("*/audit.yaml")))
                if n:
                    subtrees.append(f"{d.name} {n}")
                for f in d.rglob("*"):
                    if f.is_file():
                        latest = max(latest, f.stat().st_mtime)
    return subtrees, latest


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", type=Path)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("discard"); p.add_argument("run_id"); p.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.cmd == "list":
        runs = sorted(d for d in a.runs.iterdir() if (d / "truth.yaml").exists()) if a.runs.is_dir() else []
        if not runs:
            print("no runs")
        for d in runs:
            t = yaml.safe_load((d / "truth.yaml").read_text()) or {}
            subtrees, latest = audit_state(d / "project")
            age = f"{(time.time() - latest) / 60:.0f} min ago" if latest else "never"
            print(f"{d.name}: {t.get('set')}, {len(t.get('mutations') or [])} mutation(s), "
                  f"source {t.get('source_project', {}).get('name')}; audits: {', '.join(subtrees) or 'none'}; "
                  f"audit tree last written {age}")
        return
    d = a.runs / a.run_id
    if not (d / "truth.yaml").exists():
        sys.exit(f"{d} is not a run")
    _, latest = audit_state(d / "project")
    if latest and time.time() - latest < 1800 and not a.force:
        sys.exit(f"refusing: a file under {d.name}/project's audit results changed "
                 f"{(time.time() - latest) / 60:.0f} min ago; an auditor may still be bound to it. "
                 "Wait, or pass --force.")
    shutil.rmtree(d)
    print(f"discarded {d}")


if __name__ == "__main__":
    main()
