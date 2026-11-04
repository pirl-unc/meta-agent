#!/usr/bin/env python3
"""The communication-style skill reaches a session without the session asking.

The skill was installed, listed and imported from `CLAUDE.md`, and still did not
arrive: the `@` import was not expanded through the symlink, and loading the skill
was left to a decision. These checks pin the hook that replaced that arrangement
(2026-10-16).

    python3 tools/test_style_hook.py
"""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inbox  # noqa: E402

FAILED = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(("  ok  " if cond else "  FAIL") + f"  {name}" + (f": {detail}" if detail and not cond else ""))
    if not cond:
        FAILED.append(name)


def run_script(path: pathlib.Path, skill: pathlib.Path | None) -> str:
    env = dict(os.environ)
    env["COMMUNICATION_STYLE_SKILL"] = str(skill) if skill else "/nonexistent/SKILL.md"
    r = subprocess.run(["bash", str(path)], capture_output=True, text=True, env=env)
    return r.stdout


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        ws = pathlib.Path(tmp) / "workspace"
        ws.mkdir()
        inbox.install(ws)

        script = ws / ".claude" / "hooks" / "session_style.sh"
        check("the installer writes the style hook", script.exists(), str(script))

        settings = json.loads((ws / ".claude" / "settings.json").read_text())
        starts = settings["hooks"]["SessionStart"]
        cmds = [h["command"] for e in starts for h in e["hooks"]]
        check("the style hook is wired into SessionStart", inbox.STYLE_COMMAND in cmds)
        check("it runs before the inbox hook, so the rules precede the work",
              cmds and cmds[0] == inbox.STYLE_COMMAND, str(cmds))

        inbox.install(ws)
        settings = json.loads((ws / ".claude" / "settings.json").read_text())
        cmds = [h["command"] for e in settings["hooks"]["SessionStart"] for h in e["hooks"]]
        check("installing twice wires it once",
              cmds.count(inbox.STYLE_COMMAND) == 1, str(cmds))

        skill = pathlib.Path(tmp) / "SKILL.md"
        skill.write_text("# Communication Style\n\n* COM-V01: Use the standard term.\n")
        out = run_script(script, skill)
        check("the skill's own text is printed, not a pointer to it",
              "COM-V01: Use the standard term." in out, out[:200])
        check("the text is introduced as governing this session's first reply",
              "GOVERNS EVERY REPLY" in out and "INCLUDING THE FIRST ONE" in out, out[:200])
        # D-240 told the session not to spend a tool call, because the whole
        # skill was supposed to arrive. It does not when the block is cut, so
        # the instruction is now conditional: read the file when that happens.
        check("a tool call is asked for exactly when the block is cut short",
              "do not spend a tool call" not in out
              and "IF THIS BLOCK IS CUT SHORT" in out, out[:200])

        # What has to survive a truncated hook message. The harness keeps a
        # short preview of a long hook block and saves the rest to a file, so
        # the first bytes carry the order to read the file and the two rules
        # that shape every reply. A Meta-Agent session received the first 2 KB
        # of 14 and wrote every reply without the rest (2026-10-17).
        before = out.split("COM-V01")[0]
        check("the order to read the file comes before the skill's own text",
              "READ" in before and "BEFORE YOUR FIRST REPLY" in before,
              before[:300])
        check("the two rules that shape a reply are named in that opening",
              "COM-R01" in before and "COM-F11" in before, before[:300])
        # The preview a long hook block is cut to is 2 KB, and the opening has to fit
        # inside it whole, with room for the line that says where the rest was saved.
        check("the opening fits a short preview, so a cut cannot remove it",
              len(before.encode()) < 1900, f"{len(before.encode())} bytes")
        check("the skill's text still follows it", out.index("COM-V01") > 0)

        out = run_script(script, None)
        check("a missing skill is reported rather than passed over in silence",
              "IS NOT INSTALLED" in out, out[:200])
        check("and the session is told to say so",
              "Say so in your first reply." in out, out[:200])

        # The way out. A rule the session had in front of it did not stop a
        # report full of ids the reader could not look up, so the message is
        # read on its way to the reader (D-262).
        stop = ws / ".claude" / "hooks" / "session_stop.py"
        checker = pathlib.Path(tmp) / "skill" / "check_identifiers.py"
        checker.parent.mkdir()
        real = pathlib.Path("/managed/agent_resources/skills/repo/core/"
                            "communication-style/check_identifiers.py")
        checker.write_text(real.read_text())
        (checker.parent / "SKILL.md").write_text("# Communication Style\n")
        # The guard blocks once per session id, and the mark it leaves outlives
        # this run, so each case gets an id of its own.
        run_id = os.path.basename(tmp)

        def stop_with(message: str, name: str, slot: str = "Bob", role: str = "primary"):
            """Run the Stop hook over a transcript whose last reply is `message`.

            The slot and the role are set here rather than inherited, because
            the session running this test holds a slot of its own and the name
            guard would otherwise judge the test's messages by it."""
            tr = pathlib.Path(tmp) / f"{name}.jsonl"
            tr.write_text(json.dumps({
                "type": "assistant",
                "message": {"content": [{"type": "text", "text": message}]}}) + "\n")
            env = dict(os.environ)
            env["COMMUNICATION_STYLE_SKILL"] = str(checker.parent / "SKILL.md")
            env["CLONE_NAME"] = slot
            env["CLONE_ROLE"] = role
            return subprocess.run(
                [sys.executable, str(stop)], env=env, capture_output=True, text=True,
                input=json.dumps({"session_id": f"{name}{run_id}",
                                  "transcript_path": str(tr)}))

        # The message this turn produced can reach the transcript at the moment
        # this hook runs, so the hook waits for one it has not seen. A clean
        # message is recorded as seen, or every later turn would wait for it.
        slow = pathlib.Path(tmp) / "slow.jsonl"
        slow.write_text("")
        env = dict(os.environ)
        env["COMMUNICATION_STYLE_SKILL"] = str(checker.parent / "SKILL.md")
        import threading
        def write_late():
            import time as _t
            _t.sleep(0.6)
            slow.write_text(json.dumps({
                "type": "assistant",
                "message": {"content": [{"type": "text",
                                         "text": "Meta\n\nD-167 says so."}]}}) + "\n")
        th = threading.Thread(target=write_late)
        th.start()
        r = subprocess.run([sys.executable, str(stop)], env=env, capture_output=True,
                           text=True, input=json.dumps(
                               {"session_id": "late" + run_id,
                                "transcript_path": str(slow)}))
        th.join()
        check("a message that arrives while the hook runs is still read",
              r.returncode == 2 and "D-167" in r.stderr,
              f"exit {r.returncode}: {r.stderr[:160]}")

        unresolvable = "Meta\n\nRAF-U11 changes 3 and 5 are not made."
        r = stop_with(unresolvable, "ids")
        check("a reply naming ids the reader cannot look up is handed back",
              r.returncode == 2, f"exit {r.returncode}: {r.stderr[:200]}")
        check("the guard quotes what it found, not only the rule",
              "RAF-U11" in r.stderr and "3 and 5" in r.stderr, r.stderr[:300])
        check("and names the two shapes that replace them",
              "in parentheses" in r.stderr and "COM-L06" in r.stderr, r.stderr[:300])
        r = stop_with(unresolvable, "ids")
        check("the same message a second time is let through, not a loop",
              r.returncode == 0, f"exit {r.returncode}")
        r = stop_with("Meta\n\nAnd D-167 says the lock was repinned.", "ids")
        check("the next reply is checked too, because the reader reads them all",
              r.returncode == 2, f"exit {r.returncode}: {r.stderr[:200]}")
        for i in range(3):
            r = stop_with(f"Meta\n\nC04{i} stayed WARN all week.", "ids")
        check("a session is stopped at most three times, so it can always finish",
              r.returncode == 0, f"exit {r.returncode}")

        r = stop_with("Meta\n\nThe pMHC filter keeps the allele column "
                      "(`RAF-U11`), and two of the five changes are not made.",
                      "clean")
        check("a reply that names the thing in words passes",
              r.returncode == 0, f"exit {r.returncode}: {r.stderr[:200]}")

        # Which session answered. The guard reads the role and not the name:
        # the primary holds a named slot too, and a guard that compared the
        # name with "primary" stopped every reply the primary sent, which is
        # what these two checks hold apart.
        r = stop_with("Meta\n\nThe lock names the new image.", "readerslot",
                      slot="Bill", role="reader")
        check("a reader's reply that does not name its slot is handed back",
              r.returncode == 2 and "Bill" in r.stderr,
              f"exit {r.returncode}: {r.stderr[:200]}")
        r = stop_with("Meta Bill ===\n\nThe lock names the new image.", "readernamed",
                      slot="Bill", role="reader")
        check("a reader's reply that names its slot passes",
              r.returncode == 0, f"exit {r.returncode}: {r.stderr[:200]}")
        r = stop_with("Meta\n\nThe lock names the new image.", "primaryslot",
                      slot="Bob", role="primary")
        check("the primary's reply is not asked for its slot name",
              r.returncode == 0, f"exit {r.returncode}: {r.stderr[:200]}")

        r = subprocess.run([sys.executable, str(stop)], env=dict(os.environ),
                           capture_output=True, text=True,
                           input=json.dumps({"session_id": "notranscript" + run_id}))
        check("no transcript on stdin is not an error",
              r.returncode == 0, f"exit {r.returncode}: {r.stderr[:200]}")

        # An item's title is the first and often the only thing read of it, so
        # a title that would fit half the inbox is refused (the reader,
        # 2026-10-17).
        try:
            inbox.check_title("the fix")
            refused = False
        except SystemExit as exc:
            refused = "fits a whole class" in str(exc)
        check("an item titled the fix is refused", refused)
        try:
            inbox.check_title("the pMHC filter drops every canine allele")
            ok_title = True
        except SystemExit:
            ok_title = False
        check("a title that says what the item is about is accepted", ok_title)

    print(("FAILED: " + ", ".join(FAILED)) if FAILED else "all checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
