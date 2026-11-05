#!/usr/bin/env python3
"""Turn a Markdown schedule into the YAML one, and prove the conversion.

    python3 migrate_schedule.py <project workspace>          # show what it would write
    python3 migrate_schedule.py <project workspace> --write  # write SCHEDULE.yaml

The Markdown form had to be parsed out of tables and bullets, and three faults
in one week were the parser's rather than any author's: a wrapped line that
opened in bold was dropped without a word, a date column could not be left out,
and a step's name holding a comma had to be rejoined by longest match. In the
YAML form a step is a mapping, its parts are keys and what it waits for is a
list, so none of those is possible (D-245).

The conversion proves itself: both documents are parsed, and every field of
every row is compared. Anything that differs is printed and nothing is written.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

import yaml

import schedule_gantt as sg


def _text(s: str) -> str:
    return (s or "").strip()


def to_doc(sched: "sg.Schedule") -> dict:
    """The schedule as the mapping the YAML form holds."""
    doc: dict = {}
    for key in ("heading", "project", "chain", "practice", "counts_note",
                "first_projected"):
        if _text(getattr(sched, key, "")):
            doc[key] = _text(getattr(sched, key))
    # The page's own prose. None of it is on the chart, all of it is the
    # schedule, and the first conversion dropped the change record and the
    # "deliberately not on this page" list because the schema had no room for
    # them (D-248).
    if _text(getattr(sched, "lead", "")):
        doc["lead"] = sched.lead
    if getattr(sched, "prose", None):
        doc["prose"] = [dict(b) for b in sched.prose]
    if sched.projection:
        doc["projection"] = [{k: v} for k, v in sched.projection]
    if sched.performers:
        doc["performers"] = list(sched.performers)

    # What runs through RAFT. The YAML form had no room for it, so converting a
    # schedule dropped the whole section while every field still read the same:
    # the reader had asked for that page out of the chart and for its content to
    # stay in the document, which made the YAML the only copy (2026-10-16).
    r = getattr(sched, "raft", None)
    if r and (_text(r.intro) or r.through or r.not_through or r.rows
              or _text(r.closing)):
        block: dict = {}
        if _text(r.intro):
            block["intro"] = _text(r.intro)
        for key, group in (("through", r.through),
                           ("not_through", r.not_through)):
            if group:
                block[key] = [{"name": n, "note": _text(t)} for n, t in group]
        if r.columns:
            block["columns"] = list(r.columns)
        if r.rows:
            block["rows"] = [list(row) for row in r.rows]
        if _text(r.closing):
            block["closing"] = _text(r.closing)
        doc["raft"] = block

    def parts_of(name: str) -> dict:
        out = {}
        if _text(sched.descriptions.get(name, "")):
            out["context"] = _text(sched.descriptions[name])
        for label, text in sched.fields.get(name, []):
            key = label.strip().rstrip(":").lower()
            key = {"reads": "input", "does": "transformation",
                   "writes": "output"}.get(key, key)
            if key in ("input", "transformation", "output", "tools"):
                out[key] = _text(text)
        return out

    if sched.blockers:
        doc["blockers"] = []
        for b in sched.blockers:
            row = {"id": b.bid, "blocker": b.name}
            if b.short != b.name:
                row["short"] = b.short
            row["runs"] = b.runs
            for k, v in (("start", b.start), ("end", b.end)):
                if v:
                    row[k] = v.strftime("%d %b")
            if _text(b.days):
                row["days"] = b.days
            if _text(b.state):
                row["state"] = b.state
            row.update(parts_of(b.name))
            doc["blockers"].append(row)

    if sched.inputs:
        doc["inputs"] = []
        for i in sched.inputs:
            row = {"id": i.iid, "input": i.name}
            if i.short != i.name:
                row["short"] = i.short
            row["from"] = i.source
            if _text(i.arrived) and i.arrived not in ("—", "-"):
                row["arrived"] = i.arrived
            if _text(i.state):
                row["state"] = i.state
            if i.used_by:
                row["used_by"] = list(i.used_by)
            row.update(parts_of(i.name))
            doc["inputs"].append(row)

    doc["outputs"] = []
    for section in sched.sections:
        block = {"output": section}
        if _text(sched.section_notes.get(section, "")):
            block["note"] = _text(sched.section_notes[section])
        block["steps"] = []
        for t in sched.tasks:
            if t.section != section:
                continue
            row = {"step": t.name, "runs": t.runs}
            for k, v in (("start", t.start), ("end", t.end)):
                if v:
                    row[k] = v.strftime("%d %b")
            if _text(t.days):
                row["days"] = t.days
            after = [c.strip() for c in (t.after or "").split(",")
                     if c.strip() and c.strip() not in ("—", "-")]
            if after:
                row["after"] = after
            if t.blocked_by:
                row["blocked_by"] = list(t.blocked_by)
            if _text(t.state):
                row["state"] = t.state
            if t.critical:
                row["critical"] = True
            if t.optional:
                row["optional"] = True
            row.update(parts_of(t.name))
            block["steps"].append(row)
        doc["outputs"].append(block)
    return doc


def differences(a: "sg.Schedule", b: "sg.Schedule") -> list[str]:
    """Every way the two readings disagree, in words."""
    out: list[str] = []

    def cmp(what, x, y):
        if x != y:
            out.append(f"{what}: markdown {x!r} != yaml {y!r}")

    for key in ("heading", "chain", "practice", "counts_note",
                "first_projected", "performers", "sections", "lead"):
        cmp(key, getattr(a, key, None), getattr(b, key, None))
    ra, rb = a.raft, b.raft
    cmp("RAFT intro", _text(ra.intro), _text(rb.intro))
    cmp("RAFT through", [[n, _text(t)] for n, t in ra.through],
        [[n, _text(t)] for n, t in rb.through])
    cmp("RAFT not through", [[n, _text(t)] for n, t in ra.not_through],
        [[n, _text(t)] for n, t in rb.not_through])
    cmp("RAFT table", [list(ra.columns)] + [list(x) for x in ra.rows],
        [list(rb.columns)] + [list(x) for x in rb.rows])
    cmp("RAFT closing", _text(ra.closing), _text(rb.closing))
    cmp("prose sections", [x["heading"] for x in getattr(a, "prose", [])],
        [x["heading"] for x in getattr(b, "prose", [])])
    for x, y in zip(getattr(a, "prose", []), getattr(b, "prose", [])):
        cmp(f"prose {x['heading']!r}", x["body"].strip(), y["body"].strip())
    cmp("task count", len(a.tasks), len(b.tasks))
    cmp("blocker count", len(a.blockers), len(b.blockers))
    cmp("input count", len(a.inputs), len(b.inputs))
    for x, y in zip(a.tasks, b.tasks):
        for f in ("name", "runs", "start", "end", "days", "state", "critical",
                  "section", "blocked_by", "optional"):
            cmp(f"step {x.name!r} {f}", getattr(x, f), getattr(y, f))
        cmp(f"step {x.name!r} after",
            [c.strip() for c in x.after.split(",") if c.strip()
             and c.strip() not in ("—", "-")],
            [c.strip() for c in y.after.split(",") if c.strip()])
    for x, y in zip(a.blockers, b.blockers):
        for f in ("bid", "name", "short", "runs", "start", "end", "days",
                  "state"):
            cmp(f"blocker {x.bid} {f}", getattr(x, f), getattr(y, f))
    for x, y in zip(a.inputs, b.inputs):
        for f in ("iid", "name", "short", "source", "state", "used_by"):
            cmp(f"input {x.iid} {f}", getattr(x, f), getattr(y, f))
        cmp(f"input {x.iid} arrived",
            "" if x.arrived in ("—", "-") else x.arrived, y.arrived)
    for name, text in a.descriptions.items():
        cmp(f"description of {name!r}", text, b.descriptions.get(name))
    # "Reads", "Does" and "Writes" become input, transformation and output on
    # the way across; that is the rename the reader asked for, not a loss, so
    # both sides are compared under the new names.
    def norm(fields):
        out_ = []
        for lab, txt in fields:
            k = lab.strip().rstrip(":").lower()
            out_.append(({"reads": "input", "does": "transformation",
                          "writes": "output"}.get(k, k), txt))
        return out_

    for name, fields in a.fields.items():
        cmp(f"parts of {name!r}", norm(fields), norm(b.fields.get(name, [])))
    return out


def sg_write(path: str, text: str) -> None:
    """Replace the document only once the whole new text is on disk."""
    tmp = path + ".writing"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _flat(text: str) -> str:
    """One line, free of the markup and the quoting that differ between the two
    forms, so a line of the document can be looked for in the YAML."""
    text = re.sub(r"^\s*[*-]\s+", "", text)
    text = re.sub(r"[*`_'\"\\]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _fragments(line: str) -> list[str]:
    """The pieces of a line that the YAML keeps as separate values.

    A step's bullet is one line of the document and two fields of the YAML, the
    name and the context, so the line is never found whole. Split where the
    document itself separates them: the bold label and the dash after it.
    """
    body = re.sub(r"^\s*[*-]\s+", "", line)
    # A line opening with a bold label is written under the key that label
    # names, so the label is not in the YAML and is not meant to be:
    # `**The critical chain.** ...` is `chain: ...`. What follows it must be
    # there, and a name the schema models is compared field by field anyway.
    body = re.sub(r"^\*\*[^*]+\*\*:?\s*(?:\u2014|\u2013)?\s*", "", body)
    parts = re.split(r"\*\*|\u2014|\u2013", body)
    return [f for f in (_flat(x).rstrip(".;:,") for x in parts) if len(f) > 12]


def lines_dropped(md: str, text: str) -> list[str]:
    """Lines of the document that no part of the YAML carries.

    A heading being one the schema knows is not evidence that its content was
    read: `## How the order is computed` is a heading the critical chain may sit
    under, so the section counted as modelled, its four bullets went nowhere,
    and the conversion reported that every field read the same from both forms
    (Hess, 2026-10-16). The same silence dropped the whole RAFT section, which
    the schema had no room for at all.

    Table rows become fields and are checked by the field comparison. Every
    other line has to be found, piece by piece, in what would be written.
    """
    flat = _flat(text)
    out, head = [], ""
    for line in open(md, encoding="utf-8").read().split("\n"):
        if line.startswith("## "):
            head = line[3:].strip()
            continue
        if line.startswith("#") or line.strip().startswith("|") \
                or not line.strip():
            continue
        if any(f not in flat for f in _fragments(line)):
            out.append(f"{head!r}: {line.strip()[:70]}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workspace")
    ap.add_argument("--write", action="store_true",
                    help="write SCHEDULE.yaml beside the Markdown one")
    ap.add_argument("--year", type=int, default=None)
    a = ap.parse_args(argv)

    md = sg.schedule_path(a.workspace)
    if not md.endswith(".md"):
        print(f"{md} is already the YAML form; nothing to convert",
              file=sys.stderr)
        return 0
    year = a.year or 2026
    before = sg.parse_schedule(md, year)
    doc = to_doc(before)
    text = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True,
                          default_flow_style=False, width=88)

    out = os.path.join(os.path.dirname(md), "SCHEDULE.yaml")
    tmp = out + ".check"
    open(tmp, "w", encoding="utf-8").write(text)
    try:
        after = sg.parse_schedule_yaml(tmp, year)
        bad = differences(before, after)
    finally:
        os.unlink(tmp)

    # Every `## ` section of the document has to be somewhere in the YAML:
    # modelled by the schema, or kept whole in `prose`. The first conversion
    # passed every field check and still dropped the change record and the
    # "deliberately not on this page" list, because the schema had no room for
    # them and nothing looked (D-248).
    heads = [ln[3:].strip() for ln in
             open(md, encoding="utf-8").read().split("\n")
             if ln.startswith("## ")]
    kept = set(sg.KNOWN_PARTS) | {b["heading"] for b in getattr(after, "prose", [])}
    bad += [f"section {h!r} is in the document and in no part of the YAML"
            for h in heads if h not in kept]
    gone = lines_dropped(md, text)
    if gone:
        bad += [f"carried nowhere in the YAML: {line}" for line in gone[:20]]

    if bad:
        print(f"{len(bad)} difference(s); nothing written:", file=sys.stderr)
        for line in bad[:40]:
            print("  " + line, file=sys.stderr)
        if len(bad) > 40:
            print(f"  ... and {len(bad) - 40} more", file=sys.stderr)
        return 1

    print(f"{len(before.tasks)} steps, {len(before.blockers)} blockers, "
          f"{len(before.inputs)} inputs: every field reads the same from both.")
    if a.write:
        sg_write(out, text)
        print(f"wrote {out}")
        print(f"the Markdown form is still at {md}; remove it once the chart "
              "built from the YAML is what you expect")
    else:
        print(f"would write {out} (pass --write)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
