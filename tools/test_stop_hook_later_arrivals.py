#!/usr/bin/env python3
"""Checks that a note or an inbox item arriving later in a session is handed over.

    python3 test_stop_hook_later_arrivals.py

It copies the Meta-Agent's tools into a temporary folder, installs an agent's hooks
from the copy, and runs the stop hook with a fixed session id: with one note, with
the same note again, and after a second note was written; then the same for an inbox
item. Where the copy does not yet carry the change, the two scenarios are run against
it first, so the checks show what the change fixes rather than only that it works;
once it is installed, the live tools carry it and those two scenarios are reported as
not applicable instead of failing.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
LIVE_TOOLS = pathlib.Path("/workspace/tools")
FAILED = []


def expect(ok: bool, what: str) -> None:
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILED.append(what)


def install(tools: pathlib.Path, ws: pathlib.Path) -> None:
    ws.mkdir(parents=True)
    r = subprocess.run([sys.executable, str(tools / "inbox.py"), str(ws),
                        "--install"], capture_output=True, text=True)
    if r.returncode:
        sys.exit("the hooks could not be installed: " + r.stderr)


def stop(ws: pathlib.Path, session: str, want: str,
         sessions: "pathlib.Path | None" = None) -> bool:
    """One stop of a session: True when the hook handed that guard's text back."""
    hook = ws / ".claude" / "hooks" / "session_stop.py"
    # The guards remember what they have already handed over in a marker file under
    # the temporary folder, keyed by the session id, so each run of this test gets a
    # temporary folder of its own: a marker left by an earlier run would otherwise
    # make a guard look as though it had already fired.
    marks = ws.parent / (ws.name + "-marks")
    marks.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ws), TMPDIR=str(marks))
    if sessions is not None:
        env["CLAUDE_SESSIONS_DIR"] = str(sessions)
    r = subprocess.run([sys.executable, str(hook)],
                       input=json.dumps({"session_id": session,
                                         "transcript_path": ""}),
                       capture_output=True, text=True, env=env)
    return r.returncode == 2 and want in r.stderr


def notes_runs(tools: pathlib.Path, ws: pathlib.Path, session: str) -> tuple:
    install(tools, ws)
    notes = ws / "comms" / "NOTES.md"
    notes.write_text("- [2026-11-05 10:00] the first note\n", encoding="utf-8")
    first = stop(ws, session, "NOTES")
    again = stop(ws, session, "NOTES")
    notes.write_text("- [2026-11-05 10:00] the first note\n"
                     "- [2026-11-05 11:30] a note written later in the session\n",
                     encoding="utf-8")
    return first, again, stop(ws, session, "NOTES")


def inbox_runs(tools: pathlib.Path, ws: pathlib.Path, session: str) -> tuple:
    """The same three stops for inbox items.

    The guard names an item whose file is newer than the session's own start, which
    it reads from Claude Code's session files, so the test writes one of those and
    points the hook at it with CLAUDE_SESSIONS_DIR.
    """
    install(tools, ws)
    sessions = ws.parent / (ws.name + "-sessions")
    sessions.mkdir(parents=True, exist_ok=True)
    (sessions / f"{session}.json").write_text(
        json.dumps({"sessionId": session,
                    "startedAt": (time.time() - 60) * 1000}), encoding="utf-8")
    item = ws / "comms" / "inbox" / "2026-11-05_the_first_item.md"
    item.write_text("---\ntitle: the first item\n---\n\nwork\n", encoding="utf-8")
    first = stop(ws, session, "INBOX ITEM ARRIVED", sessions)
    again = stop(ws, session, "INBOX ITEM ARRIVED", sessions)
    second = ws / "comms" / "inbox" / "2026-11-05_an_item_written_later.md"
    second.write_text("---\ntitle: an item written later\n---\n\nwork\n",
                      encoding="utf-8")
    return first, again, stop(ws, session, "INBOX ITEM ARRIVED", sessions)


def main() -> int:
    root = pathlib.Path(tempfile.mkdtemp(prefix="later-arrivals-"))
    try:
        tools = root / "tools"
        shutil.copytree(LIVE_TOOLS, tools, symlinks=True)

        # The gap itself, which only an unpatched copy can show. The live tools are
        # what is copied, so once the change is installed these two scenarios would
        # invert: they are reported as not applicable rather than failed.
        installed = "block_new_message(\"notes_guard\"" in (tools / "inbox.py").read_text()
        if installed:
            print("n/a  the two scenarios that show the gap need a copy without the "
                  "change, and the installed tools carry it")
        else:
            first, again, after = notes_runs(tools, root / "notes-before", "nbefore")
            expect(first, "as it stands, the first note stops the session")
            expect(not again, "and the same note does not stop it twice")
            expect(not after, "but a note written later in the session is never "
                              "handed over, which is what this change is for")

            first, again, after = inbox_runs(tools, root / "inbox-before", "ibefore")
            expect(first, "as it stands, an item that arrived is handed over once")
            expect(not again, "and not twice")
            expect(not after, "and an item written after that first stop is never "
                              "handed over either")

        r = subprocess.run([sys.executable,
                            str(HERE / "apply_stop_hook_later_arrivals.py"),
                            str(tools)], capture_output=True, text=True)
        expect(r.returncode == 0,
               "the change applies to a copy of the tools: "
               + (r.stdout.strip().splitlines() or [r.stderr.strip()])[0])

        first, again, after = notes_runs(tools, root / "notes-after", "nafter")
        expect(first, "with the change, the first note still stops the session")
        expect(not again, "an unchanged notes file still does not stop it twice")
        expect(after, "and a note written later in the session is handed over")

        first, again, after = inbox_runs(tools, root / "inbox-after", "iafter")
        expect(first, "with the change, an item that arrived still stops the "
                      "session once")
        expect(not again, "the same item does not stop it twice")
        expect(after, "and an item written after the first stop is handed over")

        r = subprocess.run([sys.executable,
                            str(HERE / "apply_stop_hook_later_arrivals.py"),
                            str(tools)], capture_output=True, text=True)
        expect(r.returncode == 0 and "already applied" in r.stdout,
               "applying it twice changes nothing and says so")
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print()
    if FAILED:
        print(f"{len(FAILED)} checks failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
