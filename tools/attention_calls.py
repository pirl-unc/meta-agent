#!/usr/bin/env python3
"""How often the agents call on the user, and how many turns the user spends.

The user's attention is the one resource the system cannot allocate more of, and
every call on it is already on disk. A session's transcript records what the agent
said and every tool it called, so three occasions can be counted without any agent
doing anything new.

  a command to run      a block the agent handed over, which the writing rules make
                        exact: every such block opens with one of five bold labels
                        naming where it runs (`COM-C13`, `COM-C14`)
  a push to the phone    a `PushNotification` call, which interrupts the user by design
  a turn the user took   a message the user typed, whether at the prompt or sent while
                        the agent was working

Only what the agent itself said and did is read: the assistant entries' text and
tool calls. The request blobs a transcript also holds carry the rule files, and the
writing rules quote all five labels, so a naive text search over a transcript counts
the rules instead of the replies. Over the same fourteen days that search finds
4,478 labels and this walk finds 136.

One row per occasion goes to `docs/measured/attention_calls.jsonl`, whose README
names every field. Rows already there are kept, so a transcript pruned or archived
later takes no row with it. The Resource Audit reads the rows and not the
conversations, as it does the skill loads and the refused replies.

    attention_calls.py                   # the last 14 days, printed, nothing written
    attention_calls.py --days 60         # a longer window
    attention_calls.py --agent meta      # one agent
    attention_calls.py --write           # merge every occasion found into the rows
    attention_calls.py --root DIR        # the directory holding the agent setups

A count here is what was asked of the user, never whether it had to be asked. That
reading is the Resource Audit's, from the rows beside what the session was doing.
"""
import argparse
import collections
import datetime as dt
import json
import pathlib
import sys
import time
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from live_sessions import COMPONENTS, PROJECTS, find_homes, label  # noqa: E402

ROOT = pathlib.Path("/managed")
ROWS = pathlib.Path(__file__).resolve().parent.parent / "docs" / "measured" / "attention_calls.jsonl"

# The five places a handed-over block names, as `COM-C14` fixes their wording. The
# label is matched whole, so a sentence that merely says "on a login node" is not a
# block the user was handed.
PLACES = {
    "**On a login node:**": "on a login node",
    "**In an interactive session:**": "in an interactive session",
    "**As a batch job:**": "as a batch job",
    "**In an agent session:**": "in an agent session",
    "**On your Mac:**": "on your Mac",
}
COMMAND, PUSH, TURN = "a command to run", "a push to the phone", "a turn the user took"


def eastern(stamp):
    """The transcript's UTC stamp in US Eastern with am or pm, which is the only form
    the user reads (`COM-T01`). Empty where the stamp cannot be parsed."""
    try:
        when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return ""
    local = when.astimezone(ZoneInfo("America/New_York"))
    return local.strftime("%Y-%m-%d %-I:%M %p").replace("AM", "am").replace("PM", "pm")


def typed_turn(entry):
    """True where a `user` entry is something the user typed, rather than a tool's
    result or a reminder the harness inserted."""
    content = entry.get("message", {}).get("content")
    if isinstance(content, str):
        return bool(content.strip())
    if isinstance(content, list):
        return any(isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip()
                   for b in content)
    return False


def sent_while_working(entry):
    """True where an `attachment` entry is a message the user sent while the agent was
    working. Such a message arrives as a queued command carrying its words; a machine
    notification arrives the same way and opens with its own tag, which is what tells
    the two apart."""
    attached = entry.get("attachment")
    if not isinstance(attached, dict) or attached.get("type") != "queued_command":
        return False
    prompt = (attached.get("prompt") or "").strip()
    return bool(prompt) and not prompt.startswith("<")


def calls_in(path, fallback=""):
    """[(stamp, kind, place, exact)] for one transcript, in the order they happened."""
    out = []
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return out
    last = ""
    for line in lines:
        try:
            entry = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        stamp = entry.get("timestamp") or ""
        exact = bool(stamp)
        if stamp:
            last = stamp
        here = stamp or last or fallback
        kind = entry.get("type")
        if kind == "assistant":
            for block in entry.get("message", {}).get("content", []):
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text":
                    text = block.get("text") or ""
                    for label, place in PLACES.items():
                        for _ in range(text.count(label)):
                            out.append((here, COMMAND, place, exact))
                elif block.get("type") == "tool_use" and block.get("name") == "PushNotification":
                    out.append((here, PUSH, "", exact))
        elif kind == "user" and typed_turn(entry):
            out.append((here, TURN, "", exact))
        elif kind == "attachment" and sent_while_working(entry):
            out.append((here, TURN, "", exact))
    return out


def collect(root, days=0, agent="", components=COMPONENTS, projects=PROJECTS):
    """Every occasion in every agent's transcripts, as rows. `days` drops the
    transcripts whose file has not changed inside the window; `agent` keeps one
    agent's. The two files that say where the setups and the homes are are arguments,
    so a test can point them at its own fixture."""
    cutoff = time.time() - days * 86400 if days else 0
    rows = []
    for setup, home in find_homes(pathlib.Path(root), components, projects):
        name = label(setup)
        if agent and name != agent:
            continue
        for path in (home / ".claude" / "projects").glob("*/*.jsonl"):
            try:
                if cutoff and path.stat().st_mtime < cutoff:
                    continue
                fallback = dt.datetime.fromtimestamp(
                    path.stat().st_mtime, dt.timezone.utc).isoformat()
            except OSError:
                continue
            seen = collections.Counter()
            for stamp, kind, place, exact in calls_in(path, fallback):
                seen[kind] += 1
                rows.append({
                    "at": stamp,
                    "at_eastern": eastern(stamp),
                    "at_exact": exact,
                    "agent": name,
                    "session": path.stem,
                    "kind": kind,
                    "place": place,
                    "nth_in_session": seen[kind],
                })
    return rows


def key(row):
    """What makes a row the same occasion, so a second run adds nothing."""
    return (row["agent"], row["session"], row["at"], row["kind"],
            row["place"], row["nth_in_session"])


def merge(rows, out=ROWS):
    """Add the rows this walk found to the file, keeping every row already there.
    Returns (rows in the file, rows added)."""
    held = {}
    if out.exists():
        for line in out.read_text().splitlines():
            try:
                row = json.loads(line)
            except (json.JSONDecodeError, ValueError):
                continue
            held[key(row)] = row
    added = 0
    for row in rows:
        if key(row) not in held:
            held[key(row)] = row
            added += 1
    ordered = sorted(held.values(), key=lambda r: (r["at"], r["agent"], r["session"], r["kind"]))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r) + "\n" for r in ordered))
    return len(ordered), added


def report(rows, days):
    """What the walk found, for a person reading it now."""
    calls = [r for r in rows if r["kind"] != TURN]
    turns = [r for r in rows if r["kind"] == TURN]
    sessions = {(r["agent"], r["session"]) for r in calls}
    window = f"the last {days} days" if days else "every transcript"
    print(f"{len(calls)} call(s) on the user over {window}, in {len(sessions)} session(s), "
          f"beside {len(turns)} turn(s) the user took")
    if days:
        print(f"{len(calls) / days:.1f} call(s) a day")
    print()
    by_kind = collections.Counter(
        r["kind"] if r["kind"] != COMMAND else f"{COMMAND} {r['place']}" for r in calls)
    for what, n in by_kind.most_common():
        print(f"  {n:5d}  {what}")
    print()
    print("by agent, calls then turns:")
    agents = collections.Counter(r["agent"] for r in calls)
    spent = collections.Counter(r["agent"] for r in turns)
    for name, n in agents.most_common():
        print(f"  {n:5d}  {name:42s} {spent[name]:5d} turn(s)")
    quiet = sorted(set(spent) - set(agents))
    if quiet:
        print(f"\ncalled on the user not once: {', '.join(quiet)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--agent", default="")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--root", default=str(ROOT), help="the directory holding the agent setups")
    ap.add_argument("--out", default=str(ROWS))
    a = ap.parse_args()
    rows = collect(a.root, a.days, a.agent)
    report(rows, a.days)
    if a.write:
        total, added = merge(rows, pathlib.Path(a.out))
        print(f"\n{added} row(s) added, {total} in {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
