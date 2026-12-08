#!/usr/bin/env python3
"""Refuse a handoff.md draft that breaks the project-handoff skill's rules.

    python3 check_handoff.py DRAFT.md [--project NAME]

It reports, with the line: front matter that is not exactly `project:` and `as_of:`;
an `as_of` that is not YYYYMMDD or is in the future; a `project` that differs from
--project when one is given; a missing, repeated, reordered or extra section; a file
of more than 15 lines; an activity entry (a count of lines, files, commits, hours or
minutes, the words "generated", "refactored" or "cleaned up", or a model name); an
empty `done` that is not the words "nothing substantive"; a `next` entry that does
not say whose it is; and a `paths` section outside 2 to 4 entries.

Exit status 1 when anything is reported, so a write guarded by `&&` never installs a
draft the user cannot act on.
"""
import argparse
import datetime as dt
import pathlib
import re
import sys

SECTIONS = ["done", "decided", "blocked", "next", "paths"]
ACTIVITY = re.compile(r"\b\d+\s*(lines?|files?|commits?|hours?|minutes?)\b"
                      r"|\b(generated|refactored|cleaned\s+up)\b"
                      r"|\b(claude|opus|sonnet|haiku|fable|gpt)\b", re.I)
WHOSE = re.compile(r"\b(mine|yours|your call|the user'?s?)\b", re.I)


def parse(lines):
    """The front matter fields and each section's entries, with line numbers."""
    fields, sections, errors = {}, {s: [] for s in SECTIONS}, []
    order = []
    if not lines or lines[0].strip() != "---":
        errors.append((1, "the file opens with --- and the two front matter lines"))
        body = list(enumerate(lines, 1))
    else:
        end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
        if end is None:
            return fields, sections, order, [(1, "the front matter never closes")]
        for i, l in enumerate(lines[1:end], 2):
            m = re.match(r"(\w+):\s*(.*?)\s*(?:#.*)?$", l.strip())
            if m:
                fields[m.group(1)] = m.group(2)
            elif l.strip():
                errors.append((i, f"not a front matter line: {l.strip()[:40]}"))
        body = list(enumerate(lines[end + 1:], end + 2))
    current = None
    for i, l in enumerate(lines, 1):
        if (i, l) not in body:
            continue
        m = re.match(r"(\w+):\s*(.*?)\s*(?:#.*)?$", l.strip())
        if m and m.group(1) in SECTIONS:
            current = m.group(1)
            order.append(current)
            if m.group(2):
                sections[current].append((i, m.group(2)))
        elif m and not l.strip().startswith(("-", "*")):
            errors.append((i, f"a section that is not one of the five: {m.group(1)}"))
            current = None
        elif l.strip().startswith(("-", "*")) and current:
            sections[current].append((i, l.strip().lstrip("-* ")))
        elif l.strip() and current:
            sections[current].append((i, l.strip()))
        elif l.strip():
            errors.append((i, f"a line outside every section: {l.strip()[:40]}"))
    return fields, sections, order, errors


def check(text, project=None, today=None):
    lines = text.splitlines()
    fields, sections, order, findings = parse(lines)
    if len(lines) > 15:
        findings.append((len(lines), f"{len(lines)} lines; the snapshot stays under 15"))
    if set(fields) != {"project", "as_of"}:
        findings.append((2, "the front matter is exactly project: and as_of:, and holds "
                            f"{sorted(fields) or 'nothing'}"))
    when = str(fields.get("as_of", ""))
    if not re.fullmatch(r"\d{8}", when):
        findings.append((3, f"as_of is YYYYMMDD, not {when!r}"))
    else:
        try:
            day = dt.date(int(when[:4]), int(when[4:6]), int(when[6:]))
            if day > (today or dt.date.today()):
                findings.append((3, f"as_of {when} is in the future"))
        except ValueError:
            findings.append((3, f"as_of {when} is not a date"))
    if project and fields.get("project") and fields["project"] != project:
        findings.append((2, f"project: {fields['project']} is not the vault folder "
                            f"name {project}"))
    if order != [s for s in SECTIONS if s in order] or set(order) != set(SECTIONS):
        findings.append((1, f"the sections are {', '.join(SECTIONS)}, in that order; "
                            f"this draft has {', '.join(order) or 'none'}"))
    if len(order) != len(set(order)):
        findings.append((1, "a section appears twice"))
    for name in SECTIONS:
        for i, entry in sections[name]:
            m = ACTIVITY.search(entry)
            if m and name != "paths":
                findings.append((i, f"activity, not progress: {m.group(0)!r}"))
    done = [e for _, e in sections["done"]]
    if not done:
        findings.append((1, 'an empty done: write "nothing substantive" and say '
                            "under next what is still being worked on"))
    for i, entry in sections["next"]:
        if not WHOSE.search(entry):
            findings.append((i, f"a next entry that does not say whose it is: "
                                f"{entry[:40]!r}"))
    n = len(sections["paths"])
    if not 2 <= n <= 4:
        findings.append((1, f"{n} paths; a person resumes from 2 to 4"))
    return sorted(findings)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("draft")
    ap.add_argument("--project", help="the vault initiative folder name to require")
    args = ap.parse_args()
    found = check(pathlib.Path(args.draft).read_text(), project=args.project)
    for line, what in found:
        print(f"{args.draft}:{line}: {what}")
    if found:
        print(f"{len(found)} finding(s); the draft is not written until none remain")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
