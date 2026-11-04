#!/usr/bin/env python3
"""Check every project's QUESTIONS.md against the four states (D-147, D-148).

An unresolved item is Open, Asked or Punted, and a decided one is not in this file
at all. What this checks is that each entry says which, and says enough for the
state to mean something:

  * every entry has exactly one state;
  * every entry has a `blocks` line, which may say nothing blocks;
  * an Asked entry names who was asked and when;
  * a Punted entry gives the date the user had no view, what happens meanwhile,
    and what would bring it back.

It also fails on a surviving ON_HOLD.md, which the four states replace: an item
waiting on someone outside is Asked, and that file demanded a decision first.

The point of checking rather than instructing: a state nobody verifies decays into
prose, and the failure this guards against (a question re-raised until the user
answers it to stop the asking) is invisible in any one session.

    python3 tools/questions_check.py              # every project in docs/projects.yaml
    python3 tools/questions_check.py --projects docs/projects.yaml
    python3 tools/questions_check.py --file PATH  # one file, for a test

Exit status 1 when any project fails, 2 when nothing could be read.
"""
import argparse
import pathlib
import re
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import project_paths  # noqa: E402

STATES = ("Open", "Asked", "Punted")
# Any heading may start an entry: "## Q04. ..." or, where a project groups its
# questions under category headings, "### Q04. ..." under "## Biology". A heading
# that only groups deeper ones carries no state of its own and is not an entry.
HEADING = re.compile(r"^(#{2,6})\s+(.+?)\s*$", re.M)
# "* **State:** Punted", "- State: Asked", "**State:** Open"
STATE_LINE = re.compile(r"^[-*\s]*\**state\**\s*:\s*\**\s*(\w+)", re.M | re.I)
BLOCKS = re.compile(r"\**blocks\**\s*:", re.I)
MEANWHILE = re.compile(r"\**meanwhile\**\s*:", re.I)
COMES_BACK = re.compile(r"\**(comes back|back when|reopens? on|would bring it back)\**", re.I)
WHO_ASKED = re.compile(r"\**(asked of|who was asked|from)\**\s*:", re.I)
DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
# A heading may group questions and hold none of its own, which a project says in so
# many words rather than leaving the section to be guessed at. Declared emptiness is
# not a missing state; an undeclared empty section is, because the two look alike.
NONE_OPEN = re.compile(r"\b(none open|no open questions?|nothing open|none outstanding)\b", re.I)


def entries(text):
    """[(heading, body)] for each entry, at whatever heading depth a project uses.

    An entry's body is the text under its heading down to the next heading of any
    depth. A heading that only groups deeper headings is not an entry: a project may
    write one question per `##`, or group them under `## Biology` with a `###` each,
    and both are well formed. A grouping heading that carries a state of its own is
    still an entry, so a mixed file is read as written rather than refused.
    """
    marks = list(HEADING.finditer(text))
    out = []
    for i, m in enumerate(marks):
        own_end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        own = text[m.end():own_end]
        deeper = (i + 1 < len(marks)
                  and len(marks[i + 1].group(1)) > len(m.group(1)))
        if deeper and not STATE_LINE.search(own):
            continue
        if NONE_OPEN.search(own) and not STATE_LINE.search(own):
            continue
        out.append((m.group(2), own))
    return out


def problems(text, rel):
    """One string per fault. An empty list means the file is well formed."""
    out = []
    items = entries(text)
    if not items:
        return out  # a file with no entries is a project with no open questions
    for heading, body in items:
        where = f"{rel}: {heading[:60]}"
        found = [s for s in STATE_LINE.findall(body)]
        named = [s for s in found if s.capitalize() in STATES]
        if not found:
            out.append(f"{where}: no state; one of {', '.join(STATES)} is required "
                       f"(a heading that holds no question says so: \"None open.\")")
            continue
        if not named:
            out.append(f"{where}: state '{found[0]}' is not one of {', '.join(STATES)}")
            continue
        if len(named) > 1:
            out.append(f"{where}: {len(named)} states ({', '.join(named)}); an item is in one")
        state = named[0].capitalize()
        if not BLOCKS.search(body):
            out.append(f"{where}: no 'blocks' line; say what stops, or that nothing does")
        if state == "Asked":
            if not WHO_ASKED.search(body):
                out.append(f"{where}: Asked, but nobody is named as asked")
            if not DATE.search(body):
                out.append(f"{where}: Asked, but no date")
        if state == "Punted":
            if not DATE.search(body):
                out.append(f"{where}: Punted, but no date the user had no view")
            if not MEANWHILE.search(body):
                out.append(f"{where}: Punted, but no 'meanwhile': say what the analysis does")
            if not COMES_BACK.search(body):
                out.append(f"{where}: Punted, but nothing says what would bring it back")
    return out


def questions_files(workspace):
    """QUESTIONS.md at the workspace root or under docs/, as the contract allows both."""
    return [p for p in (workspace / "QUESTIONS.md", workspace / "docs" / "QUESTIONS.md")
            if p.exists()]


def check_project(name, mount):
    """(faults, checked) for one project. A project not mounted here is skipped.

    The workspace is resolved from the project, so a project keeping one folder per
    agent is read in its analysis agent's output and one keeping a single workspace in
    `workspace/` (tools/project_paths.py).
    """
    ws = project_paths.for_project(mount)["workspace"]
    if not ws.is_dir():
        return [], False
    faults = []
    for stale in (ws / "ON_HOLD.md", ws / "docs" / "ON_HOLD.md"):
        if stale.exists():
            faults.append(f"{stale.relative_to(ws.parent)}: ON_HOLD.md is retired; an item "
                          f"waiting on someone outside is Asked in QUESTIONS.md (D-148)")
    files = questions_files(ws)
    if not files:
        return faults, bool(faults)
    for f in files:
        # Named relative to the project, so the path reads the same whichever shape
        # the project has: analysis/output/docs/QUESTIONS.md, workspace/docs/QUESTIONS.md.
        faults.extend(problems(f.read_text(), str(f.relative_to(pathlib.Path(mount)))))
    return faults, True


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--projects", default=str(pathlib.Path(__file__).resolve().parent.parent
                                              / "docs" / "projects.yaml"))
    ap.add_argument("--file", help="check one QUESTIONS.md and stop")
    args = ap.parse_args()

    if args.file:
        path = pathlib.Path(args.file)
        faults = problems(path.read_text(), path.name)
        for x in faults:
            print(f"  - {x}")
        print(f"{len(faults)} problem(s) in {path}" if faults else f"{path} is well formed")
        return 1 if faults else 0

    doc = yaml.safe_load(pathlib.Path(args.projects).read_text()) or {}
    total, checked = 0, 0
    for project in doc.get("projects") or []:
        faults, did = check_project(project["name"], project["mount"])
        if not did:
            print(f"{project['name']}: not mounted here, not checked")
            continue
        checked += 1
        for x in faults:
            print(f"  - {x}")
        print(f"{project['name']}: {len(faults)} problem(s)" if faults
              else f"{project['name']}: well formed")
        total += len(faults)
    if not checked:
        print("no project was checked")
        return 2
    print(f"\n{total} problem(s) across {checked} project(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
