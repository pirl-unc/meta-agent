#!/usr/bin/env python3
"""Checks for tools/handoff_sync.py: which handoffs are pending upload.

What this pins:

* a project with a non-empty handoff that was never uploaded is pending;
* an empty or missing handoff is never pending;
* a marked handoff is not pending until its text changes;
* the session-start notice is empty when nothing is pending.

    python3 /workspace/tools/test_handoff_sync.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import handoff_sync as s  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    listing, state = tmp / "projects.yaml", tmp / "state.json"
    rows = []
    for name, text in [("Full_2026", "done: a step\n"), ("Empty_2026", ""), ("Missing_2026", None)]:
        mount = tmp / name
        mount.mkdir()
        if text is not None:
            (mount / "handoff.md").write_text(text)
        rows.append(f"  - name: {name}\n    mount: {mount}\n")
    listing.write_text("projects:\n" + "".join(rows))

    names = lambda: [n for n, _ in s.pending(listing, state)]  # noqa: E731
    expect("a never-uploaded handoff is pending; empty and missing ones are not",
           names(), ["Full_2026"])
    expect("marking an empty handoff is refused", s.mark("Empty_2026", listing, state), False)
    expect("marking the real one succeeds", s.mark("Full_2026", listing, state), True)
    expect("a marked handoff is no longer pending", names(), [])
    expect("the notice is empty with nothing pending", s.notice(s.pending(listing, state)), "")
    (tmp / "Full_2026" / "handoff.md").write_text("done: another step\n")
    expect("a changed handoff is pending again", names(), ["Full_2026"])
    expect("the notice names the pending project",
           "Full_2026" in s.notice(s.pending(listing, state)), True)
    stamp = tmp / "Full_2026" / s.STAMP
    stamp.parent.mkdir(parents=True)
    stamp.write_text(s.digest(tmp / "Full_2026" / "handoff.md") + "  /project/handoff.md\n")
    expect("a handoff its manager uploaded and stamped is not pending", names(), [])
    (tmp / "Full_2026" / "handoff.md").write_text("done: a third step\n")
    expect("a handoff changed after the manager's upload is pending", names(), ["Full_2026"])

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
