#!/usr/bin/env python3
"""Checks for check_handoff.py: a draft the user can act on passes, and each rule the
project-handoff skill states refuses the draft that breaks it.

    python3 /skills/core/project-handoff/test_check_handoff.py
"""
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_handoff as c

FAILED = 0
TODAY = dt.date(2026, 12, 7)

GOOD = """---
project: SITC
as_of: 20261207
---
done:
- the predictive-prognostic figure step finished
decided:
- the audits run at the end of the work, because the figures are still moving
blocked:
- the project repository, from you
next:
- write the figure caption rewrite item (mine)
paths:
- /vast/som/bgvincentlab/users/dbortone/agent_work/analyses/SITC
- /vast/som/bgvincentlab/users/dbortone/agent_work/analyses/SITC/project_manager/output/SCHEDULE.yaml
"""


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}\n       got  {got!r}\n       want {want!r}")


def found(text, **kw):
    return [what for _, what in c.check(text, today=TODAY, **kw)]


def test_a_draft_the_user_can_act_on_passes():
    expect("the good draft passes", found(GOOD), [])
    expect("the vault name is accepted when it matches",
           found(GOOD, project="SITC"), [])


def test_each_rule_refuses_its_break():
    def has(text, phrase, name, **kw):
        expect(name, any(phrase in w for w in found(text, **kw)), True)

    has(GOOD + "extra\n" * 3, "stays under 15", "a sixteenth line")
    has(GOOD.replace("as_of: 20261207", "as_of: 2026-12-07"), "YYYYMMDD",
        "a dashed date")
    has(GOOD.replace("as_of: 20261207", "as_of: 20270101"), "in the future",
        "a snapshot from the future")
    has(GOOD, "is not the vault folder name", "a project that is not the vault name",
        project="CD45")
    has(GOOD.replace("decided:\n", "surprises:\ndecided:\n"), "not one of the five",
        "a sixth section")
    has(GOOD.replace("done:\n- the predictive-prognostic figure step finished\n",
                     "done:\n"), "nothing substantive", "an empty done")
    has(GOOD.replace("the predictive-prognostic figure step finished",
                     "refactored the audit view, 412 lines"), "activity",
        "an activity entry under done")
    has(GOOD.replace("write the figure caption rewrite item (mine)",
                     "write the figure caption rewrite item"),
        "does not say whose", "a next entry with no owner")
    has(GOOD.replace("- /vast/som/bgvincentlab/users/dbortone/agent_work/analyses/SITC\n", ""),
        "a person resumes from 2 to 4", "one path only")
    has(GOOD.replace("---\nproject: SITC\n", "---\n"), "exactly project: and as_of:",
        "front matter with a field missing")


def test_counts_and_models_are_activity():
    base = GOOD.replace("the predictive-prognostic figure step finished", "{}")
    for entry in ("touched 9 files", "3 commits of cleanup", "spent 2 hours on it",
                  "generated the heatmap", "cleaned up the scripts",
                  "opus drafted the captions"):
        got = found(base.replace("{}", entry))
        expect(f"activity refused: {entry}", any("activity" in w for w in got), True)
    got = found(GOOD)
    expect("a path with digits is not read as a count", got, [])


if __name__ == "__main__":
    for fn in list(globals().values()):
        if callable(fn) and getattr(fn, "__name__", "").startswith("test_"):
            fn()
    print(f"\n{FAILED} expectation(s) failed")
    sys.exit(1 if FAILED else 0)
