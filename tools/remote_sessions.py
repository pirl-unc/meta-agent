#!/usr/bin/env python3
"""Every agent session you can drive from a phone, with the address that reaches it.

A session started with Remote Control prints its address once, in the terminal that
started it, and records it in its own transcript and nowhere else. A session the broker
started prints it into a log nobody reads, and an interactive one prints it into a tmux
window you may have detached from. So the one thing needed to drive the session is the
hardest thing to find, which is what this prints.

    remote_sessions.py                  every agent, newest first
    remote_sessions.py --all            including sessions whose bridge has gone quiet
    remote_sessions.py --root DIR       the directory holding the agent trees

It reads each agent's own session files, never a conversation: the bridge row carries the
session id and the address, and nothing else is taken from the transcript.
"""
import argparse
import datetime
import json
import pathlib
import sys
import time
import zoneinfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from live_sessions import find_homes  # noqa: E402

ROOT = pathlib.Path("/managed")


def bridges(path):
    """(address, session id, when the file was last written) for one transcript, or None."""
    url, sid = "", ""
    try:
        for line in path.open(errors="replace"):
            if '"bridge' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("subtype") == "bridge_status":
                for word in str(row.get("content") or "").split():
                    if word.startswith("https://"):
                        url = word.rstrip(".,")
            if row.get("type") == "bridge-session":
                sid = row.get("sessionId") or sid
    except OSError:
        return None
    if not url and not sid:
        return None
    return url, sid, path.stat().st_mtime


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="include sessions quiet for over an hour")
    ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args()
    rows = []
    for setup, home in find_homes(pathlib.Path(a.root)):
        for path in (home / ".claude" / "projects").glob("*/*.jsonl"):
            if time.time() - path.stat().st_mtime > 7 * 86400:
                continue
            hit = bridges(path)
            if hit:
                # The folder above says which of two agents of one name this is: a
                # project's own agent and its manager share the project's name.
                rows.append((hit[2], f"{setup.parent.name}/{setup.name}", hit[0], hit[1]))
    rows.sort(reverse=True)
    shown = 0
    for when, agent, url, sid in rows:
        quiet = (time.time() - when) / 60
        if quiet > 60 and not a.all:
            continue
        shown += 1
        # The reader's clock: this container may keep UTC, and a time they have to
        # convert is a time written wrong.
        seen = datetime.datetime.fromtimestamp(
            when, zoneinfo.ZoneInfo("America/New_York")).strftime("%-I:%M %p").lower()
        print(f"{agent}\n  last written {seen} ({quiet:.0f} min ago), session {sid[:8]}\n  {url}")
    if not shown:
        print("no agent session has a Remote Control address" + ("" if a.all else " from the last hour")
              + ": nothing to drive from a phone")


if __name__ == "__main__":
    main()
