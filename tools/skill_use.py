#!/usr/bin/env python3
"""Which skills the agents load, when, how often, and what each load costs.

A skill is a file an agent reads into its context mid-session, so every load is
paid for in tokens whether or not it changed what the agent did. Every load is
already on disk: a session's transcript records each tool call it made, and a
skill arrives through one of two, so nothing an agent does has to change for the
record to exist.

  the skill tool   `Skill(skill="communication-style")`, the ordinary load
  a read           `Read` of a `SKILL.md`, which is the same load made by hand

The communication-style skill that the session-start hook prints into every
session is not counted: the hook loads it, not the agent, and a row per session
for a load nobody chose would bury the ones that were chosen.

One row per load goes to `docs/measured/skill_loads.jsonl`, whose README names
every field. Rows already in the file are kept, so a transcript that is pruned
or archived later takes no row with it (`prune_transcripts.py` keeps every tool
call, so a pruned transcript still yields its loads). The Resource Audit reads
the rows and not the conversations, as it does the refused replies.

    skill_use.py                     # the last 14 days, printed, nothing written
    skill_use.py --days 60           # a longer window
    skill_use.py --agent meta        # one agent
    skill_use.py --write             # merge every load found into the rows file
    skill_use.py --root DIR          # the directory holding the agent setups

A count here is what was loaded, never whether it was needed: that reading is
the Resource Audit's, from the rows beside what the session was doing.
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

# In a Meta-Agent session the agent trees are bound at /managed; on the host they are
# the directory those binds come from, which `--root` names.
ROOT = pathlib.Path("/managed")
HERE = pathlib.Path(__file__).resolve().parents[1]
SKILLS_UNDER = "agent_resources/skills/repo"
ROWS = HERE / "docs" / "measured" / "skill_loads.jsonl"
EASTERN = ZoneInfo("America/New_York")


def eastern(stamp):
    """The transcript's UTC timestamp as the reader's own clock time, or "" if it
    cannot be read. Every time in a report is Eastern, so the conversion is done once
    here rather than in each tool that reads the rows."""
    try:
        when = dt.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return ""
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    when = when.astimezone(EASTERN)
    return f"{when:%Y-%m-%d} {when.hour % 12 or 12}:{when:%M} {'am' if when.hour < 12 else 'pm'}"


def skill_sizes(skills):
    """{skill name: characters of its SKILL.md} for the shared collection. A skill the
    collection does not hold, such as one that ships with the client, has no size here
    and its rows carry none."""
    out = {}
    for path in pathlib.Path(skills).glob("*/*/SKILL.md"):
        try:
            out[path.parent.name] = len(path.read_text(errors="replace"))
        except OSError:
            continue
    return out


def loads_in(path, fallback=""):
    """[(timestamp, skill, how, exact)] for one transcript, oldest first.

    Some entries carry no timestamp of their own, so a load in one is dated from the
    last load before it in the same transcript, or from the file itself, and the row
    says the time is approximate rather than leaving it blank."""
    found = []
    last = ""
    try:
        lines = path.open(errors="replace")
    except OSError:
        return found
    with lines:
        for line in lines:
            if '"Skill"' not in line and "SKILL.md" not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            content = (row.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                asked = block.get("input") or {}
                stamp = row.get("timestamp") or ""
                last = stamp or last
                when, exact = (stamp, True) if stamp else (last or fallback, False)
                if block.get("name") == "Skill" and asked.get("skill"):
                    found.append((when, str(asked["skill"]), "skill tool", exact))
                elif block.get("name") == "Read" and str(asked.get("file_path", "")).endswith("SKILL.md"):
                    name = pathlib.PurePath(str(asked["file_path"])).parent.name
                    found.append((when, name, "a read", exact))
    return found


def collect(root, days=0, agent="", components=COMPONENTS, projects=PROJECTS):
    """Every load in every agent's transcripts, as rows. `days` drops the transcripts
    whose file has not changed inside the window; `agent` keeps one agent's. The two
    files that say where the setups and the homes are are arguments, so a test can
    point them at its own fixture."""
    cutoff = time.time() - days * 86400 if days else 0
    sizes = skill_sizes(pathlib.Path(root) / SKILLS_UNDER)
    rows = []
    for setup, home in find_homes(pathlib.Path(root), components, projects):
        name = label(setup)
        if agent and name != agent:
            continue
        for path in (home / ".claude" / "projects").glob("*/*.jsonl"):
            try:
                if cutoff and path.stat().st_mtime < cutoff:
                    continue
            except OSError:
                continue
            seen = collections.Counter()
            stat = path.stat()
            fallback = dt.datetime.fromtimestamp(stat.st_mtime, dt.timezone.utc).isoformat()
            for stamp, skill, how, exact in loads_in(path, fallback):
                seen[skill] += 1
                rows.append({
                    "at": stamp,
                    "at_eastern": eastern(stamp),
                    "agent": name,
                    "session": path.stem,
                    "skill": skill,
                    "how": how,
                    "at_exact": exact,
                    "chars": sizes.get(skill),
                    "nth_in_session": seen[skill],
                })
    return rows


def key(row):
    """What makes a load one load. Two loads of one skill can share a time, because an
    entry with no time of its own is dated from the load before it, so the count within
    the session is part of the key or the second of them is lost."""
    return (row.get("agent"), row.get("session"), row.get("at"), row.get("skill"),
            row.get("how"), row.get("nth_in_session"))


def merge(rows, out=ROWS):
    """The rows already in the file, plus these, written oldest first. Returns
    (written, new). A row is kept once its transcript is gone, so the file is the
    record and the transcripts are only where it came from."""
    held = {}
    if out.is_file():
        for line in out.open(errors="replace"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            held[key(row)] = row
    before = len(held)
    for row in rows:
        held[key(row)] = row
    ordered = sorted(held.values(), key=lambda r: (str(r.get("at")), str(r.get("agent")), str(r.get("skill"))))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        for row in ordered:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    return len(ordered), len(ordered) - before


def report(rows):
    """What was loaded, by whom, and what the loads cost in characters of context."""
    if not rows:
        print("no skill load in the window")
        return
    per = collections.defaultdict(lambda: {"loads": 0, "sessions": set(), "agents": set(),
                                           "repeats": 0, "chars": None})
    for row in rows:
        one = per[row["skill"]]
        one["loads"] += 1
        one["sessions"].add((row["agent"], row["session"]))
        one["agents"].add(row["agent"])
        one["repeats"] += 1 if row["nth_in_session"] > 1 else 0
        one["chars"] = row.get("chars") if row.get("chars") is not None else one["chars"]
    print(f"{'skill':34} {'loads':>5} {'sessions':>8} {'agents':>6} {'again':>5} {'chars each':>10} {'chars all':>10}")
    for skill, one in sorted(per.items(), key=lambda kv: -kv[1]["loads"]):
        chars = one["chars"]
        print(f"{skill:34} {one['loads']:5} {len(one['sessions']):8} {len(one['agents']):6} "
              f"{one['repeats']:5} {chars if chars else '':>10} "
              f"{chars * one['loads'] if chars else '':>10}")
    agents = collections.Counter(row["agent"] for row in rows)
    print("\nby agent: " + ", ".join(f"{name} {count}" for name, count in agents.most_common()))
    again = [row for row in rows if row["nth_in_session"] > 1]
    if again:
        print(f"\n{len(again)} load(s) of a skill a session had already loaded, which is "
              f"context paid for twice:")
        for row in again[:20]:
            print(f"  {row['at_eastern']}  {row['agent']:22} {row['skill']} "
                  f"(load {row['nth_in_session']} of that session)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=14, help="0 for every transcript")
    ap.add_argument("--agent", default="", help="one agent's setup name")
    ap.add_argument("--write", action="store_true", help="merge into the rows file")
    ap.add_argument("--out", default=str(ROWS))
    ap.add_argument("--root", default=str(ROOT), help="the directory holding the agent setups")
    args = ap.parse_args()

    root = pathlib.Path(args.root)
    if not root.is_dir():
        raise SystemExit(f"{root} is not there: give --root the directory holding the agent setups")
    if args.write:
        # Every transcript, not the window: the file is the whole record.
        rows = collect(root, 0, args.agent)
        total, new = merge(rows, pathlib.Path(args.out))
        print(f"{args.out}: {total} row(s), {new} new")
        report([r for r in rows if not args.days or r["at_eastern"]])
        return 0
    report(collect(root, args.days, args.agent))
    return 0


if __name__ == "__main__":
    sys.exit(main())
