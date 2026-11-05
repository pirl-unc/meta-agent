#!/usr/bin/env python3
"""Reduce a held-out adversarial run to its records, or remove the run entirely.

A run is a folder of `adversarial_runs/<project>_<timestamp>/` (docs/layout.md). Its
parts are read by different things, so what a removal costs depends on the part:

* `truth.yaml`, `mutations/`, `scores/`, `snapshot.yaml`, `MUTATED_COPY.md` and
  `auditors_at_start.yaml` are what the tools read. The loop dashboard reads the truth
  and the scorecard, and Heimdall's trust table reads the scorecard for the subject of
  each held-out catch and for each auditor's variance count. Remove a scored run's
  scorecard and leave its trust records in place, and every catch of that run starts
  counting as its own subject, which is the "two faults on subjects that do not overlap"
  bar of ARC-H13 met by one fault. These parts are a few megabytes, and `shrink` keeps
  every one of them.
* `held_out_results/`, `baseline.yaml` and `project/` are the material the score was made
  from: the auditors' own output on the mutated copy, the pre-mutation check state, and
  the copy itself. Nothing reads them once Heimdall has scored the run; they are the
  evidence behind a score if a score is ever disputed. `shrink` removes these.
* `homes/<agent>/` are the auditors' Claude homes for the run, which hold their
  transcripts. Those are kept and shrunk, never deleted (META-M24), so `shrink` leaves
  them and prints the `prune_transcripts.py` command for them.

Both levels hold back a run whose findings are not fixed yet, because what a fix is
built and checked against is the auditors' own output on that run's copy: Heimdall's
`auditor_improvements.yaml` says what each run found wrong in an auditor and whether the
fix is finished. A finished entry stands on its own, and the run is removable.

`delete` removes the whole folder. It refuses while any trust record names the run,
because that is the combination that loosens the trust bar silently; `--with-records`
removes those record files with it, which withdraws the run from each auditor's record
of what it caught.

Both levels print what would go and remove nothing until `--go`. Both refuse while a
session that may bind the run looks live (META-V03), and both append a line to
`removed.md` in the runs folder, which is the only account of what a run held.

    python3 /workspace/tools/adversarial_runs.py list
    python3 /workspace/tools/adversarial_runs.py shrink --scored --go
    python3 /workspace/tools/adversarial_runs.py delete RUN --with-records --go

Run it in a Meta-Agent session: that session binds `adversarial_runs/` read-write, and
the definition repository that holds the trust records with it.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
COMPONENTS = HERE.parent / "docs" / "components.yaml"

# What each part of a run is for, and whether a level removes it.
RECORDS = ("truth.yaml", "mutations", "scores", "snapshot.yaml", "MUTATED_COPY.md",
           "auditors_at_start.yaml")
EVIDENCE = ("held_out_results", "baseline.yaml", "project")
TRANSCRIPTS = ("homes",)

# Where a definition repository keeps Heimdall's trust records, relative to the layout
# root: `<domain>_agent_def/heimdall/trust/<auditor>/<run id>[.n].yaml`, and the same
# under a shared_resources/ folder, which is where the records sat before the fold.
TRUST_GLOBS = ("*_agent_def/*/trust/*", "*_agent_def/shared_resources/*/trust/*")
# Heimdall's record of what the runs found wrong in each auditor and what was done about
# it, which names the runs a finding came from. It is history, never removed, and an entry
# whose fix is not finished holds back the run it came from.
MENTION_GLOBS = ("*_agent_def/*/auditor_improvements.yaml",
                 "*_agent_def/shared_resources/*/auditor_improvements.yaml")


def layout_root(components=COMPONENTS):
    """The tree `docs/components.yaml` names, which holds `adversarial_runs/`."""
    try:
        doc = yaml.safe_load(Path(components).read_text()) or {}
    except (OSError, ValueError, yaml.YAMLError):
        return None
    roots = doc.get("layout_roots") or []
    return Path(roots[0]) if roots else None


def size_kb(path):
    """What a file or a folder occupies on disk, in KB, and how many files it holds.

    Blocks rather than file lengths, because that is what a removal frees: the runs hold
    thousands of small files, and on this filesystem 139 MB of content sits in 437 MB of
    allocated blocks.
    """
    path = Path(path)
    if path.is_file():
        return path.stat().st_blocks * 512 // 1024, 1
    total = count = 0
    for p in path.rglob("*"):
        try:
            if p.is_file() and not p.is_symlink():
                total += p.stat().st_blocks * 512
                count += 1
        except OSError:
            pass
    return total // 1024, count


def parts(run_dir, names):
    """The parts of that run which exist, each with what it occupies and how many files."""
    return [(n, *size_kb(run_dir / n)) for n in names if (run_dir / n).exists()]


def scorecard(run_dir):
    card = run_dir / "scores" / "scorecard.yaml"
    return yaml.safe_load(card.read_text()) or {} if card.is_file() else {}


def truth(run_dir):
    t = run_dir / "truth.yaml"
    return yaml.safe_load(t.read_text()) or {} if t.is_file() else {}


def trust_records(root, run_id):
    """Every trust record naming that run, wherever a definition repository keeps them."""
    out = []
    if not root:
        return out
    for g in TRUST_GLOBS:
        for d in root.glob(g):
            if d.is_dir():
                out += sorted(list(d.glob(f"{run_id}.yaml")) + list(d.glob(f"{run_id}.*.yaml")))
    return out


def mentions(root, run_id):
    """Files that name the run as history: Heimdall's improvement entries and job records."""
    out = []
    if not root:
        return out
    for g in MENTION_GLOBS:
        for f in root.glob(g):
            try:
                if run_id in f.read_text():
                    out.append(f)
            except OSError:
                pass
    return out


def open_findings(root, run_id):
    """Findings from that run whose fix is not finished, from the improvement entries.

    A finished entry stands on its own: it says what was found and what was changed. An
    entry still commissioned is a diagnosis in progress, and the auditor's own output on
    the mutated copy is what the fix is built and checked against, so the run keeps it.
    """
    out = []
    for f in mentions(root, run_id):
        try:
            doc = yaml.safe_load(Path(f).read_text()) or {}
        except (OSError, ValueError, yaml.YAMLError):
            continue
        for e in doc.get("entries") or []:
            if run_id in (e.get("runs") or []) and e.get("status") != "fixed":
                out.append(f"{e.get('auditor')}, found {e.get('found_on')}, "
                           f"{e.get('status') or 'no status'}")
    return out


def live_in(run_dir, minutes):
    """Rows for every session whose Claude home is inside that run and looks live.

    A session started against a run keeps its home in `<run>/homes/<agent>/`
    (tools/launch_agent.py), so a live session file there is the run in use.
    """
    rows, now = [], time.time()
    for sfile in run_dir.glob("homes/*/.claude/sessions/*.json"):
        try:
            d = json.loads(sfile.read_text())
        except (OSError, ValueError):
            continue
        last = (d.get("updatedAt") or 0) / 1000
        for t in (sfile.parent.parent / "projects").glob("*/*.jsonl"):
            try:
                last = max(last, t.stat().st_mtime)
            except OSError:
                pass
        age = (now - last) / 60
        if age <= minutes:
            rows.append(f"{sfile.parents[3].name}  pid {d.get('pid')}  "
                        f"last activity {age:.1f} min ago")
    return rows


def resolve(runs, names):
    """The run folders those names mean, refusing a name that is not one run's folder."""
    out = []
    for n in names:
        d = runs / n
        if Path(n).name != n or not d.is_dir():
            sys.exit(f"not a run folder in {runs}: {n}")
        out.append(d)
    return out


def log(runs, line):
    with (runs / "removed.md").open("a") as f:
        f.write(line + "\n")


def describe(run_dir):
    """One line: the run, what it holds and what reads it."""
    t, card = truth(run_dir), scorecard(run_dir)
    kept = sum(kb for _, kb, _ in parts(run_dir, RECORDS))
    ev, ev_files = (sum(kb for _, kb, _ in parts(run_dir, EVIDENCE)),
                    sum(n for _, _, n in parts(run_dir, EVIDENCE)))
    homes = sum(kb for _, kb, _ in parts(run_dir, TRANSCRIPTS))
    return (f"{run_dir.name}\n"
            f"    set {t.get('set') or '?'}, "
            f"{'scored' if card else 'not scored'}, "
            f"{len(t.get('mutations') or [])} faults, {len(t.get('controls') or [])} controls\n"
            f"    records {kept/1024:.1f} MB, evidence {ev/1024:.1f} MB in {ev_files} "
            f"files, transcripts {homes/1024:.1f} MB")


def cmd_list(args, runs, root):
    for d in sorted(x for x in runs.iterdir() if x.is_dir()):
        recs = trust_records(root, d.name)
        print(describe(d))
        print(f"    trust records: {len(recs)}" + (f" ({', '.join(sorted({r.parent.name for r in recs}))})"
                                                   if recs else ""))
        for o in open_findings(root, d.name):
            print(f"    OPEN FINDING  {o}")
        for row in live_in(d, args.minutes):
            print(f"    LIVE  {row}")
    kb, files = size_kb(runs)
    print(f"\n{runs}: {kb/1024:.0f} MB on disk in {files} files")
    return 0


def cmd_shrink(args, runs, root):
    chosen = ([d for d in sorted(x for x in runs.iterdir() if x.is_dir()) if scorecard(d)]
              if args.scored else resolve(runs, args.run))
    if not chosen:
        sys.exit("no run named, and --scored found none")
    freed, done = 0, []
    for d in chosen:
        if not scorecard(d):
            print(f"{d.name}: REFUSED, Heimdall has not scored it, so its results are the "
                  f"only copy of what the auditors produced")
            continue
        live = live_in(d, args.minutes)
        if live:
            print(f"{d.name}: REFUSED, a session of this run looks live: " + "; ".join(live))
            continue
        open_ones = [] if args.even_with_open_findings else open_findings(root, d.name)
        if open_ones:
            print(f"{d.name}: REFUSED, {len(open_ones)} finding(s) of this run are not fixed "
                  f"yet, and the fix is built against the auditors' own output here:")
            for o in open_ones:
                print(f"    {o}")
            print("    Pass --even-with-open-findings to shrink it anyway.")
            continue
        going = parts(d, EVIDENCE)
        if not going:
            print(f"{d.name}: nothing to remove, it holds its records only")
            continue
        for name, kb, files in going:
            print(f"{'removing' if args.go else 'would remove'} {d.name}/{name}  "
                  f"{kb/1024:.1f} MB in {files} file(s)")
            freed += kb
            if args.go:
                p = d / name
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        done.append(d)
        if args.go:
            log(runs, f"- {stamp()} shrank `{d.name}` to its records: removed "
                      + ", ".join(f"{n} ({kb/1024:.1f} MB, {files} files)"
                                  for n, kb, files in going))
    print(f"\n{freed/1024:.0f} MB {'freed' if args.go else 'would be freed'} "
          f"from {len(done)} run(s). Every record the dashboard and the trust table read "
          f"is kept.")
    if args.go and done:
        print("The auditors' transcripts in homes/ are kept (META-M24). Shrink them with\n"
              f"  python3 {HERE}/prune_transcripts.py --root {runs}")
    if not args.go:
        print("Nothing was removed. Add --go to remove it.")
    return 0


def cmd_delete(args, runs, root):
    for d in resolve(runs, args.run):
        recs, named = trust_records(root, d.name), mentions(root, d.name)
        live = live_in(d, args.minutes)
        if live:
            print(f"{d.name}: REFUSED, a session of this run looks live: " + "; ".join(live))
            continue
        open_ones = [] if args.even_with_open_findings else open_findings(root, d.name)
        if open_ones:
            print(f"{d.name}: REFUSED, {len(open_ones)} finding(s) of this run are not fixed "
                  f"yet: " + "; ".join(open_ones)
                  + ". Pass --even-with-open-findings to remove it anyway.")
            continue
        if recs and not args.with_records:
            print(f"{d.name}: REFUSED, {len(recs)} trust record(s) name it:")
            for r in recs:
                print(f"    {r}")
            print("    Removing the run alone leaves those records with no scorecard, and "
                  "every\n    catch in them then counts as its own subject, which meets the "
                  "ARC-H13 bar\n    for two faults on separate subjects with one fault. Pass "
                  "--with-records to\n    withdraw the run from each auditor's record too, or "
                  "shrink the run instead.")
            continue
        for f in named:
            print(f"{d.name}: {f} names this run and is kept: it records what was found, "
                  f"not the run's data")
        size, files = size_kb(d)
        print(f"{'removing' if args.go else 'would remove'} {d}  {size/1024:.1f} MB "
              f"in {files} file(s)")
        for r in recs:
            print(f"{'removing' if args.go else 'would remove'} {r}")
        if args.go:
            t, card = truth(d), scorecard(d)
            line = (f"- {stamp()} deleted `{d.name}` ({size/1024:.1f} MB in {files} files, set "
                    f"{t.get('set') or '?'}, {'scored' if card else 'not scored'}, "
                    f"{len(t.get('mutations') or [])} faults)"
                    + (f", with {len(recs)} trust record(s): "
                       + ", ".join(sorted({r.parent.name for r in recs})) if recs else ""))
            shutil.rmtree(d)
            for r in recs:
                r.unlink()
            log(runs, line)
    if not args.go:
        print("\nNothing was removed. Add --go to remove it.")
    return 0


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, help_text in (("list", "every run, what it holds and what names it"),
                            ("shrink", "remove the material a scored run's score was made from"),
                            ("delete", "remove a run entirely")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--runs", help="the adversarial_runs folder")
        p.add_argument("--trees", help="the folder holding the definition repositories whose "
                                       "trust records name a run")
        p.add_argument("--components", default=str(COMPONENTS),
                       help="the components file naming the layout root")
        p.add_argument("--minutes", type=float, default=30, help="activity window")
        if name != "list":
            p.add_argument("--go", action="store_true", help="remove it, rather than saying what would go")
            p.add_argument("--even-with-open-findings", action="store_true",
                           help="remove a run whose findings in auditor_improvements.yaml "
                                "are not fixed yet")
        if name == "shrink":
            p.add_argument("run", nargs="*", help="the runs to shrink")
            p.add_argument("--scored", action="store_true", help="every scored run")
        if name == "delete":
            p.add_argument("run", nargs="+", help="the runs to remove")
            p.add_argument("--with-records", action="store_true",
                           help="remove the trust records naming the run with it")
    args = ap.parse_args()
    root = Path(args.trees) if args.trees else layout_root(Path(args.components))
    runs = Path(args.runs) if args.runs else (root / "adversarial_runs" if root else None)
    if not runs or not runs.is_dir():
        sys.exit(f"no runs folder: {runs}. Name one with --runs.")
    return {"list": cmd_list, "shrink": cmd_shrink, "delete": cmd_delete}[args.cmd](args, runs, root)


if __name__ == "__main__":
    sys.exit(main())
