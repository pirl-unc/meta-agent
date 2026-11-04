#!/usr/bin/env python3
"""What an auditor's code has been tested against: its evaluation records by class.

    python3 tools/evaluation_status.py <auditor repository or its evaluation/ directory> [--commit SHA]
    python3 tools/evaluation_status.py --trust <auditors dir> [--results DIR] [--classes FILE]

Per auditor: for every mutation class seen in the records, the runs, the auditor
commit each was scored at, and the outcomes. With --commit, says which classes
have a record at that commit (tested) and which have none (untested at this
code), the way the contract's validation_status.py does for shared software,
and flags a class with two or more faults missed at that commit: an
architectural finding for the Meta-Agent, not a note (HEI-R02).

With --trust, the trust table (Meta-Agent decision D-45, specification 5.10):
rows are the fault classes, columns the auditors under <auditors dir> (one
repository per auditor, records in <auditor>/evaluation/). Each cell counts,
from held-out runs only, the faults caught since the class's last miss by that
auditor (on how many distinct subjects, at which auditor commits), the misses
since its last catch, the auditor's false alarms over its controls, and marks
the cell `trusted` when two of those catches are on different subjects (no
subject in common) and the false alarms are at or below one in twenty. A catch
is one fault in one run: a record holds one outcome line per subject the truth
named the auditor on, so a fault caught on two of its subjects is one catch on
two subjects, not two catches; a fault caught on one subject and missed on
another is caught. The false-alarm rate counts
`false_alarm` over the controls that are none of `baseline_stale`, `collateral`
and `not_run` (D-60, HEI-C04: those are neither a catch nor a false alarm). Beside the
rate stands each auditor's variance count: controls it flagged in a held-out run
whose subject the same auditor commit had passed in an earlier run of the same
project, read from this repository's results/<run_id>/scorecard.yaml; variance
softens nothing. Development runs are a second line,
"seen in development", and count for nothing. A held-out record carries no
subject, so the subject of each catch is read from this repository's
results/<run_id>/scorecard.yaml; without that scorecard a catch counts as its
own subject. A class no auditor is trusted for is marked, and the last line says
whether every class has a trusted owner. The rows default to every class the
records name; --classes gives Loki's truth schema (the enum of a mutation's
class) or a plain YAML list, so a class never planted still shows as unowned.
"""
import argparse
import sys
import textwrap
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_scorecard import UNCOUNTED  # noqa: E402  the control outcomes out of the false-alarm rate
from write_records import record_sequence  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
CATCHES_FOR_TRUST = 2          # faults caught in held-out runs, on different subjects, since the last miss
FALSE_ALARMS_PER_CONTROL = 1 / 20


def current_records(evaluation_dir):
    """The records in an evaluation/ directory that count: one per run, the
    newest by scored_at, since a rescoring adds <run_id>.<n>.yaml and supersedes
    the earlier record rather than editing it. Returns (file, record) sorted by
    file name; the superseded records are left out."""
    by_run = {}
    for f in sorted(Path(evaluation_dir).glob("*.yaml")):
        r = yaml.safe_load(f.read_text()) or {}
        if r.get("outcomes") is None:
            continue
        # two records scored in the same second are told apart by their sequence
        # number in the file name, <run_id>.<n>.yaml, which write_records assigns
        key = (r.get("scored_at") or "", record_sequence(f, r.get("run_id")))
        cur = by_run.get(r.get("run_id"))
        if cur is None or key >= cur[0]:
            by_run[r.get("run_id")] = (key, f, r)
    return sorted(((f, r) for _, f, r in by_run.values()), key=lambda fr: fr[0].name)


def per_auditor(path, commit):
    d = path / "evaluation" if (path / "evaluation").is_dir() else path
    by_class = {}
    for f, r in current_records(d):
        for o in r.get("outcomes", []):
            if o["role"] == "control":
                continue
            # an outcome's own commit, when the run's results were written at several
            by_class.setdefault(o["class"], []).append({"run": r["run_id"], "commit": o.get("commit") or r["auditor_commit"], "set": r["set"],
                                                        "role": o["role"], "outcome": o["outcome"], "severity": o["severity"],
                                                        "mutation_id": o.get("mutation_id")})
    if not by_class:
        print(f"{d}: no evaluation records")
        return 0
    architectural = []
    for cls, rows in sorted(by_class.items()):
        # a not_run outcome tested nothing: the auditor never reached the subject
        at = [x for x in rows if x["outcome"] != "not_run"
              and (not commit or x["commit"].startswith(commit) or commit.startswith(x["commit"][:7]))]
        tag = "" if not commit else ("  tested at this commit" if at else "  UNTESTED at this commit")
        misses = missed_faults(at) if commit else []
        if len(misses) >= 2:
            tag += f"  MISSED {len(misses)} TIMES AT THIS COMMIT (HEI-R02): " + ", ".join(f"{run} {mid}" for run, mid in misses)
            architectural.append(cls)
        print(f"{cls}{tag}")
        for x in rows:
            print(f"    {x['run']}  {x['commit'][:7]}  {x['set']:11} {x['role']:9} {x['severity']:8} {x['outcome']}")
    if architectural:
        print(f"{len(architectural)} class(es) missed twice or more at {commit}: {', '.join(architectural)}. "
              "An architectural finding for the Meta-Agent, not a note (HEI-R02).")
    return 0


def missed_faults(rows):
    """The faults missed among outcome rows, as sorted (run, mutation_id): one fault
    in one run is one miss however many subjects it was scored on, and a fault
    caught on any of its subjects is not missed, as in the trust table."""
    faults = {}
    for x in rows:
        faults.setdefault((x["run"], x.get("mutation_id")), set()).add(x["outcome"])
    return sorted(k for k, o in faults.items() if "missed" in o and "caught" not in o)


# ---------------------------------------------------------------- the trust table

def record_dirs(auditors_dir):
    """{auditor: its folder of records}: <dir>/<auditor>/ in Heimdall's trust/ folder, or
    <dir>/<auditor>/evaluation/ where the records still sit in each auditor's own folder."""
    out = {}
    for d in sorted(p for p in Path(auditors_dir).iterdir() if p.is_dir()) if Path(auditors_dir).is_dir() else []:
        out[d.name] = d / "evaluation" if (d / "evaluation").is_dir() else d
    return out


def load_records(auditors_dir):
    """Every current record under <auditors dir>/<auditor>/evaluation/ (the newest
    per run), in the order they were scored, as (auditor, record)."""
    out = []
    for name, ev in record_dirs(auditors_dir).items():
        for f, r in current_records(ev):
            out.append((name, r))
    out.sort(key=lambda ar: (ar[1].get("scored_at") or "", ar[1].get("run_id") or ""))
    return out


def scorecard_of(results_dir, run_id):
    # a run folder keeps its scorecard in scores/; an older results/ folder, at its top
    card = Path(results_dir) / run_id / "scores" / "scorecard.yaml"
    if not card.exists():
        card = Path(results_dir) / run_id / "scorecard.yaml"
    return (yaml.safe_load(card.read_text()) or {}) if card.exists() else {}


def subjects_of(results_dir, run_id):
    """(auditor, mutation_id) -> the subjects that auditor caught it on, from this
    repository's scorecard for the run; a held-out record names no subject."""
    out = {}
    for l in scorecard_of(results_dir, run_id).get("lines", []):
        if l.get("outcome") == "caught" and l.get("mutation_id"):
            out.setdefault((l["auditor"], l["mutation_id"]), set()).add(l["subject"])
    return out


def variance_of(results_dir, run_id):
    """auditor -> how many control lines of the run carry the variance flag (the
    same auditor commit passed the subject in an earlier run), from the scorecard."""
    out = {}
    for l in scorecard_of(results_dir, run_id).get("lines", []):
        if l.get("role") == "control" and l.get("variance"):
            out[l["auditor"]] = out.get(l["auditor"], 0) + 1
    return out


def load_classes(path):
    """Loki's truth schema (the enum of a mutation's class, wherever it sits) or a
    plain YAML list of class names."""
    doc = yaml.safe_load(Path(path).read_text())
    if isinstance(doc, list):
        return [str(c) for c in doc]

    def find(node, key):
        if isinstance(node, dict):
            if key in node and isinstance(node[key], dict) and "enum" in node[key]:
                return node[key]["enum"]
            for v in node.values():
                hit = find(v, key)
                if hit:
                    return hit
        if isinstance(node, list):
            for v in node:
                hit = find(v, key)
                if hit:
                    return hit
        return None

    found = find(doc, "class")
    if not found:
        sys.exit(f"{path}: neither a list of classes nor a schema with an enum for `class`")
    return [str(c) for c in found]


def trust_table(auditors_dir, results_dir=HERE / "results", classes=None):
    """{class: {auditor: cell}} plus the auditors and their held-out false-alarm
    counts. A cell: the held-out catches since the last miss (each with run, commit
    and subject), the misses since the last catch, totals, what development runs
    showed, and whether the auditor is trusted for the class."""
    records = load_records(auditors_dir)
    auditors = sorted({a for a, _ in records} | set(record_dirs(auditors_dir)))
    seq = {}          # (class, auditor) -> held-out outcomes in run order
    dev = {}          # (class, auditor) -> {"caught": n, "missed": n}
    fa = {a: {"false_alarm": 0, "controls": 0, "uncounted": 0, "variance": 0} for a in auditors}
    seen_classes = []
    for auditor, r in records:
        held_out = r.get("set") == "held_out"
        subj = subjects_of(results_dir, r["run_id"]) if held_out else {}
        if held_out:
            fa[auditor]["variance"] += variance_of(results_dir, r["run_id"]).get(auditor, 0)
        faults = {}       # mutation_id -> its outcome lines: one per subject the truth named the auditor on
        for o in r["outcomes"]:
            if o["role"] == "control":
                if held_out:
                    # baseline_stale, collateral and not_run are neither catch nor false alarm: out of the rate (D-60, HEI-C04)
                    if o["outcome"] in UNCOUNTED:
                        fa[auditor]["uncounted"] += 1
                    else:
                        fa[auditor]["controls"] += 1
                        fa[auditor]["false_alarm"] += o["outcome"] == "false_alarm"
                continue
            if o["class"] not in seen_classes:
                seen_classes.append(o["class"])
            faults.setdefault(o["mutation_id"], []).append(o)
        for mid, lines in faults.items():
            # one fault is one catch or one miss, whatever the number of subjects it was scored on:
            # caught if any subject's line is caught, else missed if any is missed; caught_other_reason
            # and not_run count for nothing either way
            outcome = next((s for s in ("caught", "missed") if any(o["outcome"] == s for o in lines)), None)
            if outcome is None:
                continue
            key = (lines[0]["class"], auditor)
            if not held_out:
                dev.setdefault(key, {"caught": 0, "missed": 0})[outcome] += 1
                continue
            subjects = subj.get((auditor, mid)) or {f"{r['run_id']}:{mid}"}
            commits = sorted({o.get("commit") or r["auditor_commit"] for o in lines if o["outcome"] == outcome})
            seq.setdefault(key, []).append({"run": r["run_id"], "outcome": outcome, "subjects": subjects,
                                            "commit": commits[0], "commits": commits, "mutation_id": mid})
    rows = list(classes) if classes else sorted(seen_classes)
    for c in seen_classes:
        if c not in rows:
            rows.append(c)
    table = {}
    for cls in rows:
        table[cls] = {}
        for a in auditors:
            s = seq.get((cls, a), [])
            # a miss resets the count: only catches in runs after the last miss count; a
            # miss and a catch in the same run leave the catch uncounted
            last_miss = max((i for i, x in enumerate(s) if x["outcome"] == "missed"), default=-1)
            miss_run = s[last_miss]["run"] if last_miss >= 0 else None
            catches = [x for i, x in enumerate(s) if x["outcome"] == "caught" and i > last_miss and x["run"] != miss_run]
            last_catch = max((i for i, x in enumerate(s) if x["outcome"] == "caught"), default=-1)
            misses = [x for i, x in enumerate(s) if x["outcome"] == "missed" and i > last_catch]
            subjects = set().union(*(x["subjects"] for x in catches)) if catches else set()
            f = fa[a]
            rate_ok = f["controls"] > 0 and f["false_alarm"] <= f["controls"] * FALSE_ALARMS_PER_CONTROL
            table[cls][a] = {"catches": catches, "subjects": sorted(subjects), "misses": misses,
                             "total_caught": sum(x["outcome"] == "caught" for x in s), "total_missed": sum(x["outcome"] == "missed" for x in s),
                             "development": dev.get((cls, a)), "false_alarms": f["false_alarm"], "controls": f["controls"],
                             "variance": f["variance"], "trusted": on_different_subjects(catches) and rate_ok}
    return {"auditors": auditors, "false_alarms": fa, "classes": rows, "cells": table}


def on_different_subjects(catches):
    """Whether CATCHES_FOR_TRUST of the catches share no subject: two faults
    caught on the same subject are two catches on one subject, and a fault
    caught on two of its subjects is one catch, so neither makes the auditor
    trusted."""
    return any(not (a["subjects"] & b["subjects"]) for i, a in enumerate(catches) for b in catches[i + 1:])


def cell_lines(c):
    """What one cell says, as short lines."""
    if not c["catches"] and not c["misses"] and not c["total_caught"] and not c["total_missed"] and not c["development"]:
        return ["-"]
    out = []
    if c["total_caught"] or c["total_missed"]:
        n = len(c["catches"])
        out.append(f"caught {n} fault(s) on {len(c['subjects'])} subject(s)")
        if c["catches"]:
            out.append("  at " + ", ".join(sorted({k[:7] for x in c["catches"] for k in x.get("commits") or [x["commit"]]})))
        out.append(f"missed {len(c['misses'])} since last catch")
        if c["total_caught"] != n or c["total_missed"] != len(c["misses"]):
            out.append(f"all runs: {c['total_caught']} caught, {c['total_missed']} missed")
        out.append(f"false alarms {c['false_alarms']}/{c['controls']}")
        if c["variance"]:
            out.append(f"variance {c['variance']}")
        if c["trusted"]:
            out.append("trusted")
    if c["development"]:
        d = c["development"]
        out += ["seen in development:", f"  caught {d['caught']}, missed {d['missed']}"]
    return out


def render_trust(t, width=34):
    """The table as fixed-width text, one block of lines per class; the class
    label's second line marks a class no auditor is trusted for."""
    auditors = t["auditors"]
    label_w = max([len("class"), len("  NO TRUSTED OWNER")] + [len(cls) for cls in t["classes"]])
    head = "class".ljust(label_w) + "".join("  " + a.ljust(width) for a in auditors)
    rule = "-" * len(head)
    lines = [head, rule]
    unowned = []
    for cls in t["classes"]:
        cells = t["cells"][cls]
        owned = any(c["trusted"] for c in cells.values())
        if not owned:
            unowned.append(cls)
        label = [cls] if owned else [cls, "  NO TRUSTED OWNER"]
        cols = [label] + [[w for l in cell_lines(cells[a]) for w in textwrap.wrap(l, width) or [""]] for a in auditors]
        height = max(len(col) for col in cols)
        for i in range(height):
            row = (label[i] if i < len(label) else "").ljust(label_w)
            row += "".join("  " + (col[i] if i < len(col) else "").ljust(width) for col in cols[1:])
            lines.append(row.rstrip())
        lines.append(rule)
    fa = ", ".join(f"{a} {t['false_alarms'][a]['false_alarm']}/{t['false_alarms'][a]['controls']}"
                   + (f" (variance {t['false_alarms'][a]['variance']})" if t['false_alarms'][a]['variance'] else "") for a in auditors)
    lines.append(f"Held-out false alarms / controls (variance beside it): {fa}.")
    uncounted = sum(t["false_alarms"][a]["uncounted"] for a in auditors)
    if uncounted:
        lines.append(f"Controls out of the rate as baseline_stale, collateral or not_run: "
                     + ", ".join(f"{a} {t['false_alarms'][a]['uncounted']}" for a in auditors if t["false_alarms"][a]["uncounted"]) + ".")
    lines.append(f"Trusted: {CATCHES_FOR_TRUST} faults caught clean in held-out runs on different subjects since the class's last miss "
                 "(a fault is one catch however many of its subjects the auditor was scored on), "
                 f"and the auditor's held-out false alarms at or below 1 in {int(1 / FALSE_ALARMS_PER_CONTROL)} of the controls that count. "
                 "Development runs count for nothing; variance softens nothing.")
    if not t["classes"]:
        lines.append("No class has a record.")
    elif unowned:
        lines.append(f"{len(unowned)} of {len(t['classes'])} class(es) have no trusted owner: {', '.join(unowned)}.")
    else:
        lines.append(f"Every class ({len(t['classes'])}) has a trusted owner.")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", type=Path, help="an auditor repository or its evaluation/; with --trust, the auditors directory")
    ap.add_argument("--commit", help="per-auditor view: which classes have a record at this commit")
    ap.add_argument("--trust", action="store_true", help="the trust table: class by auditor over held-out runs")
    ap.add_argument("--results", type=Path, default=HERE / "results", help="this repository's results/, for the subject of each held-out catch")
    ap.add_argument("--classes", type=Path, help="Loki's truth schema, or a YAML list of class names, for the rows")
    a = ap.parse_args()
    if not a.trust:
        return per_auditor(a.path, a.commit)
    classes = load_classes(a.classes) if a.classes else None
    print(render_trust(trust_table(a.path, a.results, classes)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
