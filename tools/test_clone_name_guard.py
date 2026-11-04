#!/usr/bin/env python3
"""Self-test for the clone-name check in the Stop hook.

Several sessions of one agent can be open at once: one that writes and others
that read and queue. A reply signed with the agent's plain name leaves the
reader unable to tell which session answered, and the session itself is the
last thing that should be trusted to remember which it is. The slot name is in
the environment the launcher set, so the hook checks the opening line against
it and hands the message back once.

    python3 /workspace/tools/test_clone_name_guard.py
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import inbox

FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what + (f"  [{detail}]" if not ok and detail else ""))
    if not ok:
        FAILED.append(what)


def transcript(path: pathlib.Path, text: str) -> pathlib.Path:
    path.write_text(json.dumps({
        "type": "assistant",
        "message": {"content": [{"type": "text", "text": text}]},
    }) + "\n")
    return path


def run(ws: pathlib.Path, script: pathlib.Path, tpath: pathlib.Path,
        slot: str, sid: str, role: str = "reader"):
    env = dict(os.environ)
    env.pop("SLURM_JOB_ID", None)
    env["CLAUDE_PROJECT_DIR"] = str(ws)
    env["TMPDIR"] = str(ws.parent)
    env["COMMUNICATION_STYLE_SKILL"] = str(
        pathlib.Path("/workspace/.claude/skills/communication-style/SKILL.md"))
    # The launcher sets both, and the role is what the hook decides on: the primary holds
    # a named slot too and signs with the agent's short name alone (COM-R03).
    if slot:
        env["CLONE_NAME"] = slot
        env["CLONE_ROLE"] = role
    else:
        env.pop("CLONE_NAME", None)
        env.pop("CLONE_ROLE", None)
    return subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps({"session_id": sid, "transcript_path": str(tpath)}),
        capture_output=True, text=True, env=env)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp())
    ws = tmp / "workspace"
    (ws / "comms" / "inbox").mkdir(parents=True)
    script = ws / "session_stop.py"
    script.write_text(inbox.STOP_SCRIPT)

    unsigned = ("Meta ===========================================================\n\n"
                "- A reply that does not say which session wrote it.\n")
    signed = ("Meta secondary ================================================\n\n"
              "- A reply that says which session wrote it.\n")

    r = run(ws, script, transcript(tmp / "a.jsonl", unsigned), "secondary", "s1")
    expect(r.returncode == 2 and "AND THE MESSAGE DOES NOT SAY SO" in r.stderr,
           "a reader's reply without its slot name is handed back",
           f"rc={r.returncode} {r.stderr[:120]}")

    r = run(ws, script, transcript(tmp / "b.jsonl", signed), "secondary", "s2")
    expect("AND THE MESSAGE DOES NOT SAY SO" not in r.stderr,
           "the same reply with the name in the opening line passes",
           r.stderr[:120])

    r = run(ws, script, transcript(tmp / "c.jsonl", unsigned), "Will", "s3", role="primary")
    expect("AND THE MESSAGE DOES NOT SAY SO" not in r.stderr,
           "the primary signs with the agent's plain name and is left alone",
           r.stderr[:120])

    r = run(ws, script, transcript(tmp / "d.jsonl", unsigned), "", "s4")
    expect("AND THE MESSAGE DOES NOT SAY SO" not in r.stderr,
           "and so is a session started without a slot at all",
           r.stderr[:120])

    # Handed back once, not in a loop: an unattended session cannot leave one.
    t = transcript(tmp / "e.jsonl", unsigned)
    first = run(ws, script, t, "tertiary", "s5")
    again = run(ws, script, t, "tertiary", "s5")
    expect(first.returncode == 2
           and "AND THE MESSAGE DOES NOT SAY SO" not in again.stderr,
           "the same message is handed back once and then let through")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
