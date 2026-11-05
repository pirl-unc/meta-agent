#!/usr/bin/env python3
"""Checks for write_words.py: which conversation copies it writes and which it keeps.

    python3 test_write_words.py
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
failed = 0


def ok(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        failed += 1


def transcript(d: pathlib.Path, name: str, turns: int, stamp="2026-10-28") -> pathlib.Path:
    """A transcript of `turns` plain exchanges, in the shape the copier reads."""
    p = d / f"{name}.jsonl"
    with open(p, "w") as fh:
        for i in range(turns):
            fh.write(json.dumps({
                "type": "user" if i % 2 == 0 else "assistant",
                "uuid": f"{i:08d}",
                "timestamp": f"{stamp}T12:00:0{i % 10}Z",
                "message": {"content": [{"type": "text", "text": f"turn {i}"}]},
            }) + "\n")
    return p


def run(d: pathlib.Path, *args) -> str:
    r = subprocess.run([sys.executable, str(HERE / "write_words.py"), str(d), *args],
                       capture_output=True, text=True)
    return r.stdout + r.stderr


with tempfile.TemporaryDirectory() as t:
    d = pathlib.Path(t)
    tr = transcript(d, "08d8f6b7-c7e6-40d3-bd87-bbfb2b94d75e", 4)
    run(d)
    out = d / "words" / "2026-10-28_08d8f6b7.md"
    ok(out.exists(), "the conversation is copied beside the transcript, named for its date and id")
    ok(out.read_text().count("## [t") == 4, "every turn is in the copy")

    # Nothing has changed: the copy is kept, which is what makes a sleep cheap.
    before = out.stat().st_mtime_ns
    run(d)
    ok(out.stat().st_mtime_ns == before, "a copy whose transcript has not changed is kept")

    # The session is resumed: the transcript grows, and the copy is older than it.
    transcript(d, "08d8f6b7-c7e6-40d3-bd87-bbfb2b94d75e", 9)
    time.sleep(0.01)
    run(d)
    ok(out.read_text().count("## [t") == 9,
       "a copy older than its transcript is written again, with the turns the session gained")

    # The guard is on the transcript's own time, not on the count.
    older = transcript(d, "1545c45b-899b-42a2-a95d-41ea84e5b125", 2)
    run(d)
    kept = d / "words" / "2026-10-28_1545c45b.md"
    stamp = kept.stat().st_mtime_ns
    import os
    os.utime(older, (kept.stat().st_atime, kept.stat().st_mtime - 60))
    run(d)
    ok(kept.stat().st_mtime_ns == stamp, "a transcript older than its copy is not copied again")

    # The harness records the whole request sent to the model as an entry of its
    # own, which holds the rule files and every hook's output. One of those is
    # not a turn, and copying it put the rules into the conversation a second
    # time (2026-11-05).
    payload = d / "payload"
    payload.mkdir()
    tr = transcript(payload, "ca407eeb-0d5e-4e3c-9f4f-6a3e0b6a1d55", 2)
    with open(tr, "a") as fh:
        fh.write(json.dumps({
            "type": "api-request-blob",
            "uuid": "ffffffff",
            "timestamp": "2026-10-28T12:00:09Z",
            "message": {"content": [
                {"type": "text", "text": "the managed rule file, sent again"}]},
        }) + "\n")
    run(payload)
    out = payload / "words" / "2026-10-28_ca407eeb.md"
    body = out.read_text()
    ok(body.count("## [t") == 2, "the request sent to the model is not copied as a turn")
    ok("sent again" not in body, "nothing of the request payload reaches the conversation")

    # A message the user sends while the agent is working reaches the transcript
    # as an attachment entry of its own and as no user entry, and the digest of
    # one session cited such a message (2026-11-05).
    midturn = d / "midturn"
    midturn.mkdir()
    tr = transcript(midturn, "5e36aef7-43c4-4307-b372-a485e3c59aeb", 2)
    with open(tr, "a") as fh:
        fh.write(json.dumps({
            "type": "attachment",
            "uuid": "7144e309",
            "timestamp": "2026-10-28T12:00:09Z",
            "attachment": {"type": "queued_command", "prompt": "never mind, that is done",
                           "origin": {"kind": "human"}},
        }) + "\n")
    run(midturn)
    body = (midturn / "words" / "2026-10-28_5e36aef7.md").read_text()
    ok(body.count("## [t") == 3, "a message the user sent mid-turn is a turn of the conversation")
    ok("never mind, that is done" in body, "the words of that message are in the copy")

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
