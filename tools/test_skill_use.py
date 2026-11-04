#!/usr/bin/env python3
"""What skill_use.py must find in a transcript, and what it must leave alone.

The rows are what the Resource Audit reads instead of the conversations, so a load
the walk misses is a cost nobody can see, and a row invented from a line that is not
a load is a cost that was never paid. Run it with `python3 tools/test_skill_use.py`;
it prints a line per case and exits non-zero when any fails.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill_use  # noqa: E402

bad = 0


def check(label, ok):
    global bad
    print(("ok   " if ok else "FAIL ") + label)
    bad += 0 if ok else 1


def turn(stamp, name, inp):
    return json.dumps({"timestamp": stamp, "message": {"content": [
        {"type": "tool_use", "name": name, "input": inp}]}})


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    root = tmp / "managed"
    skill = root / "agent_resources" / "skills" / "repo" / "core" / "communication-style"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("x" * 120)
    sessions = root / "rationale" / "claude_home" / ".claude" / "projects" / "-rationale"
    sessions.mkdir(parents=True)
    (sessions / "s1.jsonl").write_text("\n".join([
        turn("2026-10-07T15:11:58.412Z", "Skill", {"skill": "communication-style"}),
        turn("2026-10-07T16:00:00.000Z", "Skill", {"skill": "communication-style"}),
        turn("2026-10-07T16:30:00.000Z", "Read",
             {"file_path": "/skills/core/session-digest/SKILL.md"}),
        turn("2026-10-07T17:00:00.000Z", "Read", {"file_path": "/workspace/CLAUDE.md"}),
        turn("2026-10-07T17:30:00.000Z", "Bash", {"command": "ls /skills"}),
        '{"message": {"content": "a Skill mentioned in prose, not a call"}}',
        "{not json at all",
    ]) + "\n")
    empty = tmp / "components.yaml"
    empty.write_text("components: []\n")
    rows = skill_use.collect(root, 0, components=empty, projects=tmp / "no_projects.yaml")

    loaded = sorted((r["skill"], r["how"], r["nth_in_session"]) for r in rows)
    check("every load is found and nothing else is",
          loaded == [("communication-style", "skill tool", 1),
                     ("communication-style", "skill tool", 2),
                     ("session-digest", "a read", 1)])
    check("the load of a skill the session already had is marked as the second",
          [r["nth_in_session"] for r in rows if r["skill"] == "communication-style"] == [1, 2])
    check("a skill the collection holds carries its size in characters",
          all(r["chars"] == 120 for r in rows if r["skill"] == "communication-style"))
    check("a skill the collection does not hold carries no size",
          all(r["chars"] is None for r in rows if r["skill"] == "session-digest"))
    check("each row names the agent and the session",
          all(r["agent"] == "rationale" and r["session"] == "s1" for r in rows))
    check("the recorded time is given in Eastern beside it",
          [r["at_eastern"] for r in rows if r["at"].endswith("58.412Z")] == ["2026-10-07 11:11 am"])

    # The rows file is the record: a row written once survives a transcript that is
    # pruned or archived, and a second pass adds no duplicate of it.
    out = tmp / "skill_loads.jsonl"
    total, new = skill_use.merge(rows, out)
    check("a first write holds every row", (total, new) == (3, 3))
    total, new = skill_use.merge(rows, out)
    check("a second pass of the same loads adds none", (total, new) == (3, 0))
    (sessions / "s1.jsonl").rename(sessions / "s1.archived")
    gone = skill_use.collect(root, 0, components=empty, projects=tmp / "no_projects.yaml")
    check("an archived transcript yields no load", gone == [])
    total, new = skill_use.merge(gone, out)
    check("the rows stay once the transcript no longer yields them", (total, new) == (3, 0))
    check("the file holds one JSON object per line",
          all(json.loads(line)["skill"] for line in out.open()))

print(f"\n{bad} expectation(s) failed")
sys.exit(1 if bad else 0)
