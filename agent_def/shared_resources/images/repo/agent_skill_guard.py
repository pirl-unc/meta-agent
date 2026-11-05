#!/usr/bin/env python3
"""Refuse a skill this session already holds, and keep the log of what it has loaded.

Installed in every agent image as /usr/local/bin/agent-skill-guard and registered by
/etc/claude-code/managed-settings.json, which no agent can edit. It serves two events:

    PreToolUse    the `Skill` tool, and a read of a `SKILL.md`. The load is refused
                  when this session's log already names that skill, and the log gains
                  the name when it does not.
    SessionStart  the log is cleared for a session that starts, is cleared, or has
                  just been compacted, and kept for one that is resumed, which keeps
                  the context it had.

A skill's text is in the context from the moment it is loaded, so a second load pays
for the same characters again and tells the session nothing new: the largest of them
costs 36,795 characters. The session that has genuinely lost the text, which is the
session whose context was compacted, gets its log cleared by the event above and is
not refused at all.

The log lives in the container's temporary directory, one file per session id, so two
sessions never read each other's and a container that ends takes its logs with it.
Any failure here lets the call through: this guard saves context, and may never cost
a session its work.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

# A session that keeps asking is let through on the third refusal: a guard that cannot
# be satisfied leaves a session unable to work, and the session is told nothing of this
# count, so it is a floor under the failure and not a retry to aim at.
REFUSALS_BEFORE_ALLOWING = 2
# A log older than this is from a container that has gone; it is removed when the guard
# next runs so a long-lived container does not collect them.
STALE_SECONDS = 2 * 24 * 3600


def log_path(session):
    safe = re.sub(r"[^A-Za-z0-9_-]", "", str(session)) or "nosession"
    tmp = Path(os.environ.get("TMPDIR") or "/tmp")
    return tmp / f".agent_skill_log_{safe}"


def read_log(path):
    """{skill: how many times its reload has been refused}."""
    held = {}
    try:
        for line in path.read_text().splitlines():
            name, _, count = line.rpartition("\t")
            if name:
                held[name] = int(count or 0)
    except (OSError, ValueError):
        return {}
    return held


def write_log(path, held):
    try:
        path.write_text("".join(f"{name}\t{count}\n" for name, count in held.items()))
    except OSError:
        pass


def drop_stale(path):
    try:
        now = time.time()
        for old in path.parent.glob(".agent_skill_log_*"):
            if old != path and now - old.stat().st_mtime > STALE_SECONDS:
                old.unlink()
    except OSError:
        pass


def skill_named(tool, params):
    """The skill a tool call would load, or None for a call that loads none.

    A skill reaches a session two ways, as the rows of skill loads record: the skill
    tool, and a read of the file itself. A read of one section through a shell command
    is neither, and stays open to a session that wants one requirement back.
    """
    if tool == "Skill":
        name = str(params.get("skill") or "").strip()
        return name.rpartition(":")[2] or None       # a plugin's skill is plugin:skill
    if tool in ("Read", "View"):
        path = str(params.get("file_path") or params.get("path") or "")
        if os.path.basename(path) == "SKILL.md":
            return os.path.basename(os.path.dirname(path)) or None
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0
    path = log_path(event.get("session_id"))

    if event.get("hook_event_name") == "SessionStart" or "--session-start" in sys.argv:
        # `resume` carries the context the session already had, so what it holds is
        # still held; every other start begins with a context that holds no skill.
        if str(event.get("source") or "startup") != "resume":
            try:
                path.unlink()
            except OSError:
                pass
        drop_stale(path)
        return 0

    name = skill_named(event.get("tool_name") or "", event.get("tool_input") or {})
    if not name:
        return 0
    held = read_log(path)
    if name not in held:
        held[name] = 0
        write_log(path, held)
        return 0

    held[name] += 1
    write_log(path, held)
    if held[name] > REFUSALS_BEFORE_ALLOWING:
        return 0
    print(f"{name} is already loaded in this session: its whole text is in your context "
          f"from the first load and nothing has changed it since, so a second copy costs "
          f"the same characters again and tells you nothing new. To check one requirement, "
          f"search the file with a shell command instead of loading it. If its text is "
          f"genuinely not in your context, say so in your reply and read the file that way.",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
