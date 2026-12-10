#!/usr/bin/env python3
"""Checks for tools/check_bind_sources.py: what a missing bind source means.

What this pins, for a source that is not there:

* a read-only source refuses the start, because Apptainer creates no source;
* a read-write folder is made by the launcher, so its absence refuses nothing;
* a read-write source named as a file, by one of a named list of suffixes, refuses the
  start, because the launcher would make a folder of that name and the agent would read
  a directory where it expects a file, while a version folder such as v3.1b2 is not
  read as a file for its number;
* the rerun clone at /rerun waits for the job system, which makes it when a rerun is
  commissioned, and the launcher leaves it alone on purpose.

    python3 /workspace/tools/test_check_bind_sources.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_bind_sources as c  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}\n       got  {got!r}\n       want {want!r}")


def test_what_a_missing_source_means():
    expect("a read-only folder refuses the start",
           c.verdict("/tree/system/tools", "/tools", "ro"), "refused")
    expect("a read-only file refuses the start",
           c.verdict("/tree/analyses/P/PROJECT_RULES.md", "/project/PROJECT_RULES.md", "ro"),
           "refused")
    expect("a read-write folder is made at the start",
           c.verdict("/tree/system/homes/gamer_P", "/claude_home", "rw"), "made at the start")
    expect("a read-write file refuses the start, rather than becoming a folder",
           c.verdict("/tree/analyses/P/PROJECT_RULES.md", "/project/PROJECT_RULES.md", "rw"),
           "refused")
    expect("the rerun clone waits for the job system",
           c.verdict("/tree/system/scratch/reruns/P", "/rerun", "rw"), "waits")
    expect("a folder whose name holds a dot is still made at the start",
           c.verdict("/tree/system/homes/agent.d", "/claude_home", "rw"),
           "made at the start")
    expect("a version folder is not read as a file because of its number",
           c.verdict("/tree/system/tools/hmmer/versions/v3.1b2", "/tools/hmmer", "rw"),
           "made at the start")


if __name__ == "__main__":
    for fn in list(globals().values()):
        if callable(fn) and getattr(fn, "__name__", "").startswith("test_"):
            fn()
    print(f"\n{FAILED} expectation(s) failed")
    sys.exit(1 if FAILED else 0)
