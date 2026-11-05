#!/usr/bin/env python3
"""Find history in an instruction file: what belongs in a decision record, not a rule.

    python3 check_history.py FILE [FILE ...]      # one line per place found

An instruction file states what to do now. A date, a decision-record id, or a
requirement signed with who asked for it and when tells a reader how the rule
came to be written, which is the decision record's subject and not the rule's.
This reads a `SKILL.md`, a `CLAUDE.md` or any other instruction file and prints
every place that carries one, with the line and what was matched.

Exit status is 1 when anything was found and 0 when nothing was, so a commit or
a test can gate on it. Text inside backticks and inside fenced code blocks is
skipped: a file name, an id format or a label the rule tells someone to write is
content, not a reference to the past.

Only the standard library is used, so it runs in any agent image.
"""
import argparse
import pathlib
import re
import sys

PATTERNS = [
    ("date", re.compile(r"\b\d{4}-\d{2}-\d{2}\b")),
    ("date", re.compile(r"\b(?:January|February|March|April|May|June|July|August"
                        r"|September|October|November|December)(?:\s+\d{1,2},?)?\s+\d{4}\b")),
    ("decision id", re.compile(r"\bD-\d+\b")),
    ("attribution", re.compile(r"\((?:the user|the reader|decided|asked by|per the user)\b[^)]*\)")),
    ("past practice", re.compile(r"\b(?:it was tried|has already gone"
                                 r"|until 20\d\d|as of 20\d\d|was renamed"
                                 r"|used to (?:sit|say|be|hold|carry|stand|live|read|name))\b")),
]
FENCE = re.compile(r"^\s*```")
TICKS = re.compile(r"`[^`]*`")


def findings(path):
    out, fenced = [], False
    for n, line in enumerate(pathlib.Path(path).read_text(errors="replace").splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        bare = TICKS.sub("", line)
        for kind, rx in PATTERNS:
            for m in rx.finditer(bare):
                out.append((n, kind, m.group(0).strip()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--quiet", action="store_true", help="print the count per file only")
    args = ap.parse_args()
    total = 0
    for f in args.files:
        found = findings(f)
        total += len(found)
        if args.quiet:
            print(f"{len(found):3d}  {f}")
            continue
        for n, kind, text in found:
            print(f"{f}:{n}: {kind}: {text}")
    if not args.quiet and total:
        print(f"\n{total} place(s) carrying history. A rule states what to do now;"
              " the decision record holds how it came to be written.")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
