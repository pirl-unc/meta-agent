#!/usr/bin/env python3
"""What attention_calls.py must find in a transcript, and what it must leave alone.

The rows are what the Resource Audit reads instead of the conversations, so a call
the walk misses is a demand on the user that nothing can see, and a row invented
from a line that is not a call is a demand that was never made. The case that
matters most is the rule text: every session carries the writing rules, which quote
all five place labels, so a walk that reads anything but the agent's own words
counts the rules and reports a number many times too large.

Run it with `python3 test_attention_calls.py`; it prints a line per case and exits
non-zero when any fails.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# `live_sessions.py` sits beside the tool in its home, `meta/tools/`; while the tool is
# drafted elsewhere its import is resolved from there.
sys.path.append("/workspace/tools")
import attention_calls as A  # noqa: E402

bad = 0


def check(label, ok):
    global bad
    print(("ok   " if ok else "FAIL ") + label)
    bad += 0 if ok else 1


def said(stamp, text):
    return json.dumps({"type": "assistant", "timestamp": stamp,
                       "message": {"content": [{"type": "text", "text": text}]}})


def called(stamp, name):
    return json.dumps({"type": "assistant", "timestamp": stamp, "message": {"content": [
        {"type": "tool_use", "name": name, "input": {"message": "x"}}]}})


def typed(stamp, text):
    return json.dumps({"type": "user", "timestamp": stamp,
                       "message": {"content": [{"type": "text", "text": text}]}})


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    root = tmp / "managed"
    sessions = root / "rationale" / "claude_home" / ".claude" / "projects" / "-rationale"
    sessions.mkdir(parents=True)
    (sessions / "s1.jsonl").write_text("\n".join([
        said("2026-11-01T14:00:00.000Z", "Run this.\n\n**On a login node:** it prints ok\n"),
        said("2026-11-01T15:00:00.000Z", "**As a batch job:** the build\n\n**On your Mac:** open it"),
        called("2026-11-01T16:00:00.000Z", "PushNotification"),
        called("2026-11-01T16:05:00.000Z", "Bash"),
        typed("2026-11-01T17:00:00.000Z", "do the next one"),
        # a tool's result comes back as a user entry and is not a turn the user took
        json.dumps({"type": "user", "timestamp": "2026-11-01T17:01:00.000Z", "message": {
            "content": [{"type": "tool_result", "content": "ok"}]}}),
        # the writing rules reach the session as a request blob, quoting every label
        json.dumps({"type": "api-request-blob", "timestamp": "2026-11-01T17:02:00.000Z",
                    "blob": "COM-C14: **On a login node:** **As a batch job:** "
                            "**In an interactive session:** **In an agent session:** "
                            "**On your Mac:**"}),
        # a session-start hook prints the same rules into a system entry
        json.dumps({"type": "system", "timestamp": "2026-11-01T17:03:00.000Z",
                    "content": "**On a login node:** **On your Mac:**"}),
        # a message the user sent while the agent worked is a turn
        json.dumps({"type": "attachment", "timestamp": "2026-11-01T18:00:00.000Z",
                    "attachment": {"type": "queued_command", "prompt": "stop and check the lock"}}),
        # a machine notification arrives the same way and is not
        json.dumps({"type": "attachment", "timestamp": "2026-11-01T18:01:00.000Z",
                    "attachment": {"type": "queued_command",
                                   "prompt": "<task-notification>done</task-notification>"}}),
        "{not json at all",
    ]) + "\n")
    empty = tmp / "components.yaml"
    empty.write_text("components: []\n")
    rows = A.collect(root, 0, components=empty, projects=tmp / "no_projects.yaml")

    kinds = sorted((r["kind"], r["place"]) for r in rows)
    check("every call and turn is found, and nothing that is not one",
          kinds == [(A.COMMAND, "as a batch job"), (A.COMMAND, "on a login node"),
                    (A.COMMAND, "on your Mac"), (A.PUSH, ""), (A.TURN, ""), (A.TURN, "")])
    check("the rule text quoting all five labels yields no call",
          not any(r["place"] in ("in an interactive session", "in an agent session")
                  for r in rows))
    check("two blocks in one reply are two calls",
          len([r for r in rows if r["kind"] == A.COMMAND
               and r["at"] == "2026-11-01T15:00:00.000Z"]) == 2)
    check("a tool call that is not a push is not a call on the user",
          len([r for r in rows if r["kind"] == A.PUSH]) == 1)
    check("the nth call of a kind in a session is numbered",
          sorted(r["nth_in_session"] for r in rows if r["kind"] == A.COMMAND) == [1, 2, 3])
    check("each row carries the agent and the session it came from",
          all(r["agent"] == "rationale" and r["session"] == "s1" for r in rows))
    check("the Eastern time is written with am or pm",
          any(r["at_eastern"] == "2026-11-01 10:00 am" for r in rows))
    check("a stamp the walk could not parse leaves the Eastern time empty",
          A.eastern("not a time") == "")

    out = tmp / "rows.jsonl"
    total, added = A.merge(rows, out)
    check("every row is written the first time", (total, added) == (len(rows), len(rows)))
    total, added = A.merge(rows, out)
    check("a second run of the same walk adds nothing", (total, added) == (len(rows), 0))
    # A root with no transcripts stands for the pruning or archiving of the one above.
    bare = tmp / "pruned"
    (bare / "rationale" / "claude_home" / ".claude" / "projects").mkdir(parents=True)
    gone = A.collect(bare, 0, components=empty, projects=tmp / "no_projects.yaml")
    check("a walk that finds nothing yields no rows", gone == [])
    total, added = A.merge(gone, out)
    check("a row already written survives the transcript going away",
          (total, added) == (len(rows), 0))

print(f"\n{bad} expectation(s) failed")
sys.exit(1 if bad else 0)
