#!/usr/bin/env python3
"""Write a run's baseline.yaml after the fact, or refresh named subjects in it, from the source project as it is now.

    python3 tools/baseline.py <run dir> [--source /project]
    python3 tools/baseline.py <run dir> --refresh <subject>[:<audit type>] ... [--source /project]

snapshot.py writes baseline.yaml as the copy is taken. A run made before that
existed gets one here, marked `recorded: after_run` with a note, because the
source's audit results may have changed since the snapshot. Refuses to overwrite
a baseline recorded at the snapshot.

--refresh re-reads only the named entries from the source as it is now and marks
each result `recorded: refreshed` with its own `recorded_at`; the rest of the
file stays as it was, and the guard above does not apply, since nothing recorded
at the snapshot is overwritten but the entries named. An item is `F08` (every
audit type the source holds for F08) or `F08:figure` (that one entry; the audit
type as baseline.yaml names it: rationale, reproducibility, transformation,
statistics, figure), so an item can touch exactly the entry Heimdall named
(D-61). For a run whose copy the auditors audited at a newer commit than the
source's results held at the snapshot: Heimdall matches a finding on a control
against the baseline entry of the same evaluator commit (D-60), and an entry of
an older commit matches nothing.

A subject whose files in the source differ from what the run's snapshot.yaml
recorded for it (an artifact's or figure's directory; claims.yaml for a claim)
is refused, naming the files: a result read from a changed source is a result
on different content than the copy holds, so it is no baseline for the copy.
There is no --force; take a new run instead.
"""
import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import loki  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--source", type=Path, default=None, help="the source project (default: the truth's source_project.path)")
    ap.add_argument("--refresh", nargs="+", metavar="SUBJECT[:AUDIT_TYPE]",
                    help="re-read only these entries from the source as it is now (F08: every audit type; F08:figure: that one); "
                         "leave the rest of the file as it was; refused for a subject whose files differ from snapshot.yaml's record")
    a = ap.parse_args()
    run = loki.Run(a.run)
    truth = run.truth()
    src = (a.source or Path(truth["source_project"]["path"])).resolve()
    if not loki.ws(src).is_dir():
        sys.exit(f"{src} has no workspace/ or analysis/output/; it is not a project root")
    if a.refresh:
        if not run.baseline_file.exists():
            sys.exit(f"{run.baseline_file} does not exist; write it first (without --refresh)")
        if not run.snapshot_file.exists():
            sys.exit(f"{run.snapshot_file} does not exist; without the snapshot's record of the copy's files, "
                     f"whether the source still holds the same content cannot be checked, so nothing is refreshed")
        doc = yaml.safe_load(run.baseline_file.read_text()) or {}
        items = loki.refresh_baseline(doc, src, a.refresh, snapshot_files=run.snapshot())
        print(loki.write_baseline(run.dir, doc) + "; refreshed " + ", ".join(
            f"{item} ({1 if ':' in item else len(doc['subjects'][item])} result(s))" for item in items))
        return
    if run.baseline_file.exists():
        old = yaml.safe_load(run.baseline_file.read_text()) or {}
        if old.get("recorded") == "at_snapshot":
            sys.exit(f"{run.baseline_file} was recorded at the snapshot; not overwriting it with a later state of the source "
                     f"(--refresh <subject> ... re-reads named entries only)")
    created = truth.get("created_at")
    doc = loki.audit_baseline(src, truth["run_id"], recorded="after_run",
                              note=f"Recorded after the run, not at the snapshot ({created}): the source's audit "
                                   f"results are as they were at recorded_at, which may differ from the snapshot.")
    print(loki.write_baseline(run.dir, doc))


if __name__ == "__main__":
    main()
