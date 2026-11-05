#!/usr/bin/env python3
"""What each blocking rule costs, counted from the transcripts.

A `Stop` hook cannot edit a reply: it refuses the message and hands the session the
findings, and the session then writes the whole reply again. So a rule that fires
often is paid for twice over in every session that trips it, and the reader reads
the reply twice. Nothing recorded which rule that was until this, and a rule nobody
can cost is a rule nobody can rewrite or move.

Every block is already in the transcripts: the hook's text arrives as a message, and
the reply above it is the one that had to be written again. This reads every agent's
sessions, groups the blocks by the rule that caused them, and gives each one the
characters it made an agent rewrite.

    rule_cost.py                     every agent, every session on disk
    rule_cost.py --days 7            only sessions touched in the last 7 days
    rule_cost.py --agent meta_agent  one agent
    rule_cost.py --sessions          one row per session, worst first
    rule_cost.py --emit FILE         one JSON row per event, for plotting

The characters are of the refused reply plus the hook's own message, which is what
the next turn reads before it can start. They are not tokens; four characters to a
token is the usual rule of thumb, and what matters here is the ranking.

Two of the guards report rather than refuse a sentence: an inbox item that arrived
while the session worked, and a note the user left. Those rows count the reply that
had to be written again after the work the item asked for, so they are the weaker
measurement; the style check's rows are a line rewritten for a line.
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from live_sessions import find_homes, label  # noqa: E402

# The agent trees: /managed in a Meta-Agent session, the directory those binds come
# from on the host (`--root`).
ROOT = pathlib.Path("/managed")

# The hook's own headings, one per guard, as it prints them. A heading is the rule in
# the reader's words; the finding kinds below say which part of the style rules fired.
GUARDS = [
    ("the style check: a place the reader cannot follow", "PLACES THE READER CANNOT FOLLOW"),
    ("an inbox item arrived and was not read", "INBOX ITEM"),
    ("the user left notes", "LEFT NOTES"),
    ("a reader session did not sign with its slot", "SLOT"),
]
# What the style check reported, as its own lines name it. One block can carry several.
KINDS = [
    "an id with no words before it",
    "a number that points into a list",
    "a time the reader has to convert",
    "a formulaic phrase to delete",
    "a block to run with no place named",
    "work inside an allocation the reader has to hold",
    "a line too long for the terminal",
    "a continuation the paste will not survive",
    "a block to run with the message going on after it",
    "something to run, with no block to paste",
    "a name that fits a whole class",
]


def text_of(row):
    c = (row.get("message") or {}).get("content")
    if isinstance(c, str):
        return c
    out = []
    for b in c or []:
        if isinstance(b, dict) and b.get("type") in (None, "text"):
            out.append(b.get("text") or "")
    return " ".join(out)


def blocks_in(path):
    """Each block in one transcript: (guard, [kinds], characters rewritten)."""
    try:
        rows = [json.loads(l) for l in path.open() if l.strip()]
    except Exception:
        return []
    out = []
    for i, r in enumerate(rows):
        if r.get("type") != "user":
            continue
        t = text_of(r)
        if "Stop hook feedback" not in t and "hook success" not in t:
            continue
        guard = next((name for name, mark in GUARDS if mark in t), None)
        if guard is None:
            continue
        # The reply above it is the one written again; a hook that only reports
        # (an inbox item, a note) blocks the turn's end rather than a message, and
        # the reply above it still has to be sent again.
        said = ""
        for prev in reversed(rows[:i]):
            if prev.get("type") == "assistant":
                said = text_of(prev)
                if said.strip():
                    break
        # How long the rewrite took: from the refusal to the reply that replaced it.
        seconds = 0.0
        after = next((x.get("timestamp") for x in rows[i + 1:]
                      if x.get("type") == "assistant" and text_of(x).strip()), "")
        if after and r.get("timestamp"):
            try:
                seconds = (dt.datetime.fromisoformat(after.replace("Z", "+00:00"))
                           - dt.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
                           ).total_seconds()
            except ValueError:
                seconds = 0.0
        out.append((r.get("timestamp") or "", guard,
                    [k for k in KINDS if k in t], len(said) + len(t), round(seconds, 1)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=0, help="only sessions written since")
    ap.add_argument("--agent", default="", help="one agent, by the name of its setup")
    ap.add_argument("--sessions", action="store_true", help="one row per session")
    ap.add_argument("--root", default=str(ROOT),
                    help="the directory holding the agent trees")
    ap.add_argument("--emit", metavar="PATH", default="",
                    help="write one JSON row per event for the Resource Audit to plot")
    a = ap.parse_args()
    cutoff = time.time() - a.days * 86400 if a.days else 0

    per_rule, per_kind, per_agent, per_session, rows = {}, {}, {}, [], []
    files = 0
    for setup, home in find_homes(pathlib.Path(a.root)):
        name = label(setup)
        if a.agent and a.agent not in str(setup):
            continue
        for path in sorted((home / ".claude" / "projects").glob("*/*.jsonl")):
            if cutoff and path.stat().st_mtime < cutoff:
                continue
            files += 1
            found = blocks_in(path)
            if not found:
                continue
            if a.emit:
                for when, guard, kinds, c, secs in found:
                    rows.append({"at": when, "agent": name, "session": path.stem,
                                 "what": "a reply written again", "cause": guard,
                                 "detail": kinds, "characters": c, "seconds": secs})
            chars = sum(row[3] for row in found)
            per_session.append((len(found), chars, name, path.stem[:8]))
            per_agent[name] = (per_agent.get(name, (0, 0))[0] + len(found),
                               per_agent.get(name, (0, 0))[1] + chars)
            for _when, guard, kinds, c, _secs in found:
                n, ch = per_rule.get(guard, (0, 0))
                per_rule[guard] = (n + 1, ch + c)
                if not guard.startswith("the style check"):
                    continue          # the other guards report; they name no kind
                for k in kinds or ["(a kind this tool does not know)"]:
                    kn, kch = per_kind.get(k, (0, 0))
                    per_kind[k] = (kn + 1, kch + c)

    def table(title, d):
        print(f"\n{title}")
        if not d:
            print("  none")
            return
        width = max(len(k) for k in d)
        for k, (n, ch) in sorted(d.items(), key=lambda kv: -kv[1][1]):
            print(f"  {k.ljust(width)}  {n:4d} block(s)  {ch // 1000:6d}k characters rewritten")

    blocks = sum(n for n, _ in per_rule.values())
    chars = sum(c for _, c in per_rule.values())
    print(f"{files} session file(s) read" + (f", {a.days:g} day(s) back" if a.days else "")
          + f": {blocks} block(s), {chars // 1000}k characters written a second time")
    table("By the rule that refused the reply", per_rule)
    table("By what the style check found (one block can carry several)", per_kind)
    table("By agent", per_agent)
    if a.emit:
        out = pathlib.Path(a.emit)
        out.parent.mkdir(parents=True, exist_ok=True)
        rows.sort(key=lambda r: r["at"])
        with out.open("w") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
        print(f"\n{len(rows)} event(s) written to {out}")
    if a.sessions:
        print("\nBy session, worst first")
        for n, ch, name, sid in sorted(per_session, reverse=True)[:25]:
            print(f"  {n:3d} block(s)  {ch // 1000:5d}k  {name}  {sid}")


if __name__ == "__main__":
    main()
