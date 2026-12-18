#!/usr/bin/env python3
"""Checks for tools/check_supersedes.py: which surviving copies are reported.

What this pins:

* a superseded file still on disk, with no line pointing at the generated one,
  is reported;
* the same file is not reported once its first line names the generated record;
* a superseded path that is gone is not reported;
* a generated record carrying no `generated:` date is reported;
* a superseded path under no tree searched is reported as unknown rather than
  passed, because that copy may be live on a machine this session cannot see;
* a file with no front matter, and one that declares nothing, are both left
  alone.

    python3 /workspace/tools/test_check_supersedes.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_supersedes as c  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


GENERATED = """---
generated: 20261215
generated_by: exporter/update_archive.js
supersedes:
  - notes/email_archive.md
---
# The archive
"""

NO_DATE = """---
generated_by: exporter/update_archive.js
supersedes:
  - notes/old_tasks.md
---
# The tasks
"""

OFF_MACHINE = """---
generated: 20261215
supersedes:
  - /elsewhere/projects/Hess/correspondence.md
---
# The archive
"""

PLAIN = "# A document nobody generates\n"


def fault_names(faults):
    return sorted(pathlib.Path(f.split(":")[0]).name for f in faults)


with tempfile.TemporaryDirectory() as tmp:
    tree = pathlib.Path(tmp) / "work"
    (tree / "notes").mkdir(parents=True)
    (tree / "state").mkdir()

    (tree / "state" / "email_archive.md").write_text(GENERATED)
    (tree / "notes" / "email_archive.md").write_text("# Email archive\n\nby hand\n")
    (tree / "notes" / "plain.md").write_text(PLAIN)

    expect("a surviving superseded copy is reported",
           fault_names(c.check([tree])), ["email_archive.md"])

    (tree / "notes" / "email_archive.md").write_text(
        "Superseded by `email_archive.md` under `state/`.\n")
    expect("a copy whose first line names the generated record is not reported",
           c.check([tree]), [])

    (tree / "notes" / "email_archive.md").unlink()
    expect("a superseded copy that is gone is not reported", c.check([tree]), [])

    (tree / "state" / "tasks.md").write_text(NO_DATE)
    faults = c.check([tree])
    expect("a generated record with no date is reported", len(faults), 1)
    expect("and the fault names the missing date",
           "no `generated:` date" in faults[0], True)
    (tree / "state" / "tasks.md").unlink()

    (tree / "state" / "off_machine.md").write_text(OFF_MACHINE)
    faults = c.check([tree])
    expect("a superseded path under no tree searched is reported as unknown",
           len(faults), 1)
    expect("and the fault says no tree reaches it",
           "no tree searched reaches" in faults[0], True)
    (tree / "state" / "off_machine.md").unlink()

    expect("a document with no front matter is left alone", c.check([tree]), [])

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
