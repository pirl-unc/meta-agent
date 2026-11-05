#!/usr/bin/env python3
"""Turn a project's QUESTIONS.md and DECISIONS.md into the YAML forms.

    python3 migrate_docs.py <project workspace>          # show what it would write
    python3 migrate_docs.py <project workspace> --write  # write the YAML files

The two documents are not equally tabular, and the conversion treats them
differently for that reason.

`DECISIONS.md` is a schema with prose inside it: a date, a title, and four
labelled paragraphs (question, decision, rationale, consequence). Each becomes
a field.

`QUESTIONS.md` is structured at the top of each entry and free below it: a
state, who it was asked of, what it blocks, and then nested bullets that carry
most of the content. The head becomes fields; the body is kept whole, verbatim,
in `note`. Nothing is summarised and nothing is dropped.

The conversion proves itself. Every structured field is read back from the YAML
and compared, and every non-blank line of each original entry must appear in
the YAML. Anything missing is printed and nothing is written (D-245, GAN-S07).
"""
from __future__ import annotations

import argparse
import os
import re
import sys

import yaml

# A question is a second-level heading in one project and a third-level one
# under a topic heading in another. Both are read, and the level and the topic
# are kept so the Markdown view is written back in the shape it came in
# (the Brudno manager, 2026-10-16).
Q_HEAD = re.compile(r"^(?P<level>\#{2,3}) +Q(?P<key>\d+)(?P<sep>[.:]?) *(?P<title>.*)$")
# The separator after the date is a full stop in one project and a dash in
# another; taking only `.` or `:` left the dash at the front of all 86 Brudno
# titles (the Brudno manager, 2026-10-17).
D_HEAD = re.compile(r"^(?P<level>\#{2}) +(?P<key>\d{4}-\d{2}-\d{2})"
                    r"(?P<sep>(?:\s*[.:\u2013\u2014-])?) *(?P<title>.*)$")
TOPIC = re.compile(r"^## +(?!Q\d)(?P<topic>.+?)\s*$")
FIELD = re.compile(
    r"^\* +\*\*([A-Za-z][A-Za-z ]*?)"      # the label
    r"(?::\s*([^*]*?))?"                   # a value inside the bold
    r"[.:]?\*\*:? *(.*)$")                 # and the rest after it
PARA = re.compile(r"^\*\*([A-Za-z][A-Za-z ]*)\.\*\* *(.*)$")

DECIDED = re.compile(r"\bDECIDED\b|\bmoved to\b", re.I)


def entries(text: str, head: re.Pattern) -> list[dict]:
    """One row per entry the heading matches, with what it was written under.

    `topic` and `level` are carried so a document whose entries are grouped
    under topic headings is written back grouped, rather than flattened into a
    list that loses the grouping (`GAN-S11`).
    """
    out: list[dict] = []
    cur: dict | None = None
    topic = ""
    for line in text.split("\n"):
        m = head.match(line)
        if m:
            cur = {"key": m.group("key"), "title": m.group("title").strip(),
                   "sep": m.group("sep") or "", "body": [],
                   "level": len(m.group("level")),
                   "topic": topic if len(m.group("level")) > 2 else ""}
            out.append(cur)
            continue
        g = TOPIC.match(line)
        if g and not head.match(line):
            topic = g.group("topic").strip()
            cur = None
            continue
        if cur is not None:
            cur["body"].append(line)
    return out


def questions(text: str) -> list[dict]:
    rows = []
    for e in entries(text, Q_HEAD):
        num, title, body = e["key"], e["title"], e["body"]
        row: dict = {"id": f"Q{num}", "question": title}
        if e["topic"]:
            row["topic"] = e["topic"]
        for line in body:
            m = FIELD.match(line.strip())
            if not m:
                continue
            label = m.group(1).strip().lower()
            inside = (m.group(2) or "").strip().rstrip(".")
            after = (m.group(3) or "").strip()
            if label.startswith("state"):
                row["state"] = inside.split(".")[0].strip() or \
                    after.split(".")[0].strip() or "Open"
            elif label.startswith("asked of"):
                row["asked_of"] = (inside or after).rstrip(".")
            elif label.startswith("block"):
                row["blocks"] = (inside or after).rstrip(".")
        if DECIDED.search(title):
            row["state"] = "Decided"
        row.setdefault("state", "Open")
        row["revisit"] = ""
        note = "\n".join(body).strip("\n")
        if note.strip():
            row["note"] = note + "\n"
        row["_body"] = "\n".join(body)
        row["_level"] = e["level"]
        row["_sep"] = e["sep"]
        rows.append(row)
    return rows


def decisions(text: str) -> list[dict]:
    """Each decision as a date, a title and its labelled paragraphs in order.

    Most entries are question, decision, rationale and consequence. Some carry
    more, and the round-trip check found them: a schema admitting only four
    dropped a fifth without a word, which is the fault this whole move exists
    to stop.
    """
    rows = []
    for e in entries(text, D_HEAD):
        date, title, body, sep = e["key"], e["title"], e["body"], e["sep"]
        parts, label, buf = [], None, []

        def flush():
            if label is not None:
                parts.append({"label": label,
                              "text": "\n".join(buf).strip("\n") + "\n"})

        for line in body:
            m = PARA.match(line.strip())
            if m:
                flush()
                label, buf = m.group(1).strip(), (
                    [m.group(2).rstrip()] if m.group(2).strip() else [])
            elif label is not None:
                buf.append(line.rstrip())
            elif line.strip():
                flush()
                label, buf = "", [line.rstrip()]
        flush()
        rows.append({"date": date, "title": title, "parts": parts,
                     "_sep": sep, "_body": "\n".join(body)})
    return rows


def render_decisions(rows: list[dict], preamble: str) -> str:
    """The Markdown view, from the YAML. The file keeps its name and its shape
    because 1,681 files in one project cite it by path: the YAML is where it is
    written, this is what is read."""
    out = [preamble.rstrip("\n"), ""]
    for r in rows:
        out.append(f"## {r['date']}{r.get('_sep', '.')} {r['title']}")
        out.append(str(r.get("_body", "")))
    return "\n".join(out).rstrip("\n") + "\n"


def render_questions(rows: list[dict], preamble: str) -> str:
    """The Markdown view of the questions, from the YAML.

    A document whose questions are grouped under topic headings is written
    back grouped, at the heading level it used.
    """
    out = [preamble.rstrip("\n"), ""]
    topic = ""
    for r in rows:
        if r.get("topic") and r["topic"] != topic:
            topic = r["topic"]
            out.append(f"## {topic}")
            out.append("")
        hashes = "#" * int(r.get("_level", 2) or 2)
        sep = r.get("_sep", ".") or "."
        out.append(f"{hashes} {r['id']}{sep} {r['question']}")
        out.append(str(r.get("_body", "")))
    return "\n".join(out).rstrip("\n") + "\n"


def preamble_of(text: str, head: "re.Pattern") -> str:
    """Everything before the first entry: the file's own explanation of itself.

    In a grouped document the first thing after the preamble is a topic
    heading, which the rendering writes back itself; taking it as preamble as
    well wrote it twice and the round-trip check refused the conversion.
    """
    grouped = any(e["level"] > 2 for e in entries(text, head))
    lines = []
    for line in text.split("\n"):
        if head.match(line) or (grouped and TOPIC.match(line)):
            break
        lines.append(line)
    return "\n".join(lines)


def write_file(path: str, text: str) -> None:
    """Replace a document only once its whole new text is on disk.

    `open(path, "w")` empties the file before anything is written, so a failure
    between the two leaves no document at all. That is what emptied a live
    `QUESTIONS.yaml` on 2026-10-16. The temporary file is in the same directory
    so the replace is atomic.
    """
    tmp = path + ".writing"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def carry_fields_the_markdown_cannot_hold(out: str, key: str, rows: list[dict]) -> list[str]:
    """Keep the fields an existing YAML entry has and the Markdown has no place for.

    The conversion builds the YAML from the Markdown alone, so a field that lives only in
    the YAML was replaced by it: the Brudno project lost the `short` of all 86 decisions
    that way on 2026-10-20, and its agent carried every one back by hand. The round-trip
    checks cannot see it, because they compare the YAML with the Markdown and the Markdown
    has no place for the field.

    An existing entry is matched by its date and its title, which the Markdown does carry,
    and every other field of that entry is copied onto the new one. The names kept are
    returned, so the caller says what it carried; an entry that matches nothing is simply
    new. Nothing is overwritten: a field the Markdown states wins, because the document is
    where that field is written.
    """
    if not os.path.exists(out):
        return []
    try:
        existing = (yaml.safe_load(open(out, encoding="utf-8").read()) or {}).get(key) or []
    except (OSError, yaml.YAMLError):
        return []
    def mark(e):
        return (str(e.get("date") or "").strip(), str(e.get("title") or "").strip())
    was = {mark(e): e for e in existing if isinstance(e, dict)}
    kept = set()
    for row in rows:
        old_row = was.get(mark(row))
        if not old_row:
            continue
        for field, value in old_row.items():
            if field not in row and str(value).strip():
                row[field] = value
                kept.add(field)
    return sorted(kept)


def convert(ws: str, name: str, parse, head, write: bool) -> int:
    src = os.path.join(ws, "docs", f"{name}.md")
    if not os.path.exists(src):
        print(f"{name}.md: not here, nothing to convert")
        return 0
    text = open(src, encoding="utf-8").read()
    rows = parse(text)
    if not rows:
        print(f"{src}: no entries found; its headings are not the shape this "
              f"reads ({head.pattern})", file=sys.stderr)
        return 1

    key = name.lower()
    doc = {key: [{k: v for k, v in r.items() if k != "_source"} for r in rows]}
    out = os.path.join(ws, "docs", f"{name}.yaml")
    kept = carry_fields_the_markdown_cannot_hold(out, key, doc[key])
    body = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True,
                          default_flow_style=False, width=88)
    back = yaml.safe_load(body)[key]
    for a, b in zip(rows, back):
        for field in a:
            if field == "_source":
                continue
            if str(a[field]).strip() != str(b.get(field, "")).strip():
                print(f"{name}: {a.get('id') or a.get('date')} field "
                      f"{field!r} does not read back the same; nothing written",
                      file=sys.stderr)
                return 1
    # A field the source states must be the field the YAML carries. The round
    # trip cannot see this: it preserves the body verbatim, so a wrongly read
    # `State` renders back perfectly while the YAML says Open and the source
    # says Asked. That is exactly what happened on the first live conversion.
    wrong = []
    for row, e in zip(rows, entries(text, head)):
        text_of = "\n".join(e["body"])
        for field in ("state", "asked_of", "blocks"):
            value = str(row.get(field) or "").strip()
            if value and value not in text_of and value != "Decided":
                wrong.append(f"{row.get('id') or row.get('date')}: {field} "
                             f"reads {value!r}, which its entry does not say")
    if wrong:
        print(f"{name}: {len(wrong)} field(s) do not match the source; "
              f"nothing written:", file=sys.stderr)
        for line in wrong[:15]:
            print("   " + line, file=sys.stderr)
        return 1

    # The strongest check there is: render the Markdown back from the YAML and
    # compare it with the file on disk. The document keeps its name and its
    # readers; the YAML becomes where it is written.
    render = render_questions if name == "QUESTIONS" else render_decisions
    again = render(back, preamble_of(text, head))
    if again.strip() != text.strip():
        a, b = text.strip().split("\n"), again.strip().split("\n")
        print(f"{name}: the Markdown does not come back from the YAML "
              f"unchanged ({len(a)} lines in, {len(b)} out); nothing written",
              file=sys.stderr)
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y:
                print(f"   first difference at line {i + 1}:", file=sys.stderr)
                print(f"     was:  {x[:78]}", file=sys.stderr)
                print(f"     now:  {y[:78]}", file=sys.stderr)
                break
        return 1

    print(f"{name}: {len(rows)} entries. Every field reads back, every line of "
          f"the source is carried, and the Markdown renders back unchanged.")
    if kept:
        print(f"   kept from the YAML already there, which {name}.md has no place for: "
              f"{', '.join(kept)}")
    if write:
        write_file(out, body)
        print(f"   wrote {out}; remove {src} once what reads it is happy")
    else:
        print(f"   would write {out} (pass --write)")
    return 0


def rerender(ws: str, name: str, head) -> int:
    """Write the Markdown view from the YAML.

    The YAML is where these documents are written from now on; the Markdown is
    what is read, and it keeps its name because the projects cite it by path
    1,681 times in one case. Run this after every edit to the YAML, the way the
    chart is regenerated after every edit to the schedule (GAN-S03).
    """
    src = os.path.join(ws, "docs", f"{name}.yaml")
    md = os.path.join(ws, "docs", f"{name}.md")
    if not os.path.exists(src):
        return 0
    doc = yaml.safe_load(open(src, encoding="utf-8").read())
    rows = (doc or {}).get(name.lower()) if isinstance(doc, dict) else None
    if not rows:
        print(f"{src} carries no {name.lower()} entries; {name}.md is left as "
              f"it is. Restore the YAML before rendering from it.",
              file=sys.stderr)
        return 1
    preamble = preamble_of(open(md, encoding="utf-8").read(), head) \
        if os.path.exists(md) else ""
    render = render_questions if name == "QUESTIONS" else render_decisions
    write_file(md, render(rows, preamble))
    print(f"{name}: {len(rows)} entries rendered to {md}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workspace")
    ap.add_argument("--write", action="store_true",
                    help="write the YAML files")
    ap.add_argument("--render", action="store_true",
                    help="write the Markdown view from the YAML, after editing it")
    a = ap.parse_args(argv)
    # A path this session does not mount is a caller's mistake, not an empty
    # workspace. Returning 0 here let a session render nothing, trust the exit
    # status and leave the Markdown stale (the Hess analysis agent, 2026-10-20).
    if not os.path.isdir(os.path.join(a.workspace, "docs")):
        print(f"no docs/ directory under {a.workspace}, so nothing was read or "
              f"written. Name the workspace this session mounts.", file=sys.stderr)
        return 2
    if a.render:
        rc = rerender(a.workspace, "QUESTIONS", Q_HEAD)
        rc |= rerender(a.workspace, "DECISIONS", D_HEAD)
        return rc
    rc = convert(a.workspace, "QUESTIONS", questions, Q_HEAD, a.write)
    rc |= convert(a.workspace, "DECISIONS", decisions, D_HEAD, a.write)
    return rc


if __name__ == "__main__":
    sys.exit(main())
