#!/usr/bin/env python3
"""Self-test for migrate_schedule.py.

What it pins is the conversion reporting success while something the document
says reaches no part of the YAML. The first conversion dropped the change
record, which `prose` then fixed. The second dropped `## How the order is
computed` with its four bullets, because that heading is one the critical chain
may sit under: the heading was counted as modelled, nothing checked that any of
its content had been read, and the conversion printed "every field reads the
same from both" (Hess, 2026-10-16).

So the check is on the lines, not on the headings.

    python3 /skills/core/schedule-gantt-chart/test_migrate_schedule.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import migrate_schedule as ms
from test_schedule_gantt import SCHEDULE

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


# Four bullets under a heading the schema knows, which is how the real one hid:
# nothing in the schema models them, so nothing in the YAML carries them.
UNMODELLED = """
## How the order is computed

* A step's column is the longest run of steps that must finish before it.
* No duration is estimated: a bar is where a step sits, not how long it takes.
* The critical chain is the longest run of unfinished steps to the last output.
* A blocker's weight is what cannot proceed until it clears.
"""


def workspace(doc):
    ws = pathlib.Path(tempfile.mkdtemp())
    (ws / "schedule").mkdir()
    (ws / "schedule" / "SCHEDULE.md").write_text(doc, encoding="utf-8")
    return ws


def main():
    ws = workspace(SCHEDULE)
    rc = ms.main([str(ws)])
    expect(rc == 0, "a document the schema models converts, and says so")
    expect(not (ws / "schedule" / "SCHEDULE.yaml").exists(),
           "a dry run writes nothing")

    rc = ms.main([str(ws), "--write"])
    out = ws / "schedule" / "SCHEDULE.yaml"
    expect(rc == 0 and out.exists() and out.read_text(encoding="utf-8").strip(),
           "--write leaves a YAML document that is not empty")
    expect(not list((ws / "schedule").glob("*.writing")),
           "no temporary file is left behind")

    ws = workspace(SCHEDULE + UNMODELLED)
    rc = ms.main([str(ws), "--write"])
    expect(rc != 0, "a section the YAML carries nowhere is refused")
    expect(not (ws / "schedule" / "SCHEDULE.yaml").exists(),
           "nothing is written when a line of the document would be lost")
    gone = ms.lines_dropped(str(ws / "schedule" / "SCHEDULE.md"), "chain: x\n")
    expect(any("longest run of steps" in g for g in gone),
           "the check names the lines that went nowhere, not the heading")
    expect(all("How the order is computed" in g for g in gone
               if "longest run" in g),
           "each named line carries the heading it sits under")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
