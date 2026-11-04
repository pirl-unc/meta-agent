#!/usr/bin/env python3
"""Which rules are used, what each costs to carry, and what each costs when it fires.

Every requirement in an instruction file is read at the start of every session that
loads its file, so its text is paid for whether or not it ever changes what an agent
does. Three things can be counted from what is already on disk:

  carried   the characters of the requirement, and the agents whose files hold it
  cited     how often its id appears in the agents' sessions, in commit messages and
            in the documents, which is where a rule shows that it was consulted
  fired     for the requirements a hook enforces, the replies it refused, the
            characters written again and the seconds between the refusal and the
            reply that replaced it

A requirement that is carried by every agent, cited by none and enforced by nothing
is text every session pays for and nothing has ever used. That is the list this
tool exists to produce; it does not say the rule is wrong, it says nobody has
reached for it.

    rule_use.py                    every instruction file, citations over 14 days
    rule_use.py --days 60          a longer window for the citations
    rule_use.py --unused           only the requirements nothing cites or enforces
    rule_use.py --id COM-L17       one requirement, with where it is cited

Citation counts are a lower bound: a session that follows a rule without naming it
leaves no trace, which is most of the following that happens. Read them as "reached
for by name", never as "obeyed".
"""
import argparse
import collections
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from live_sessions import find_homes, find_setups  # noqa: E402

# The agent trees. In a Meta-Agent session they are bound at /managed; on the host
# they are the directory those binds come from, which `--root` names. Everything
# below is found under it, and this file's own repository from its own path, so one
# command runs in both places.
ROOT = pathlib.Path("/managed")
HERE = pathlib.Path(__file__).resolve().parents[1]
SKILLS_UNDER = "agent_resources/skills/repo"
EVENTS_UNDER = "auditing_agents/resources/redone_work/replies.jsonl"

# A requirement as an instruction file writes it: a bullet opening with its id.
RULE = re.compile(r"^\s*\*\s+(`?)([A-Z]{3,4}-[A-Z]?\d{1,3}[a-z]?)\1:\s", re.M)
# The same id anywhere else: a reply, a commit message, a document.
CITE = re.compile(r"\b([A-Z]{3,4}-[A-Z]?\d{1,3}[a-z]?)\b")

# What the style check's findings enforce, as its own docstring names them.
ENFORCED = {
    "an id with no words before it": ["COM-L06"],
    "a number that points into a list": ["COM-L10"],
    "a time the reader has to convert": ["COM-T01"],
    "a formulaic phrase to delete": ["COM-F14"],
    "a block to run with no place named": ["COM-C13"],
    "work inside an allocation the reader has to hold": ["COM-C21"],
    "a line too long for the terminal": ["COM-C07"],
    "a continuation the paste will not survive": ["COM-C22"],
    "a block to run with the message going on after it": ["COM-C12"],
    "something to run, with no block to paste": ["COM-C01"],
}


def instruction_files(root=ROOT, skills=None):
    """Every file whose requirements an agent reads: the rule files and the skills."""
    out = []
    for setup in find_setups(root):
        f = setup / "CLAUDE.md"
        if f.is_file():
            out.append(("rule file: " + setup.name, f))
    for f in sorted(HERE.glob("CLAUDE.md")):
        out.append(("rule file: meta_agent", f))
    for f in sorted(HERE.glob("docs/agent_architecture_spec.md")):
        out.append(("the architecture specification", f))
    for f in sorted((skills or root / SKILLS_UNDER).glob("*/*/SKILL.md")):
        out.append(("skill: " + f.parent.name, f))
    return out


def requirements(path):
    """{id: characters} for one file, a requirement running to the next bullet or heading."""
    text = path.read_text(errors="replace")
    marks = [(m.start(), m.group(2)) for m in RULE.finditer(text)]
    out = {}
    for i, (start, rid) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        out[rid] = out.get(rid, 0) + (end - start)
    return out


def citations(days, root=ROOT, skills=None):
    """{id: (count, last seen, {where})} from the sessions, the commits and the documents."""
    cutoff = time.time() - days * 86400 if days else 0
    found = collections.defaultdict(lambda: [0, "", set()])

    def add(rid, when, where):
        row = found[rid]
        row[0] += 1
        row[1] = max(row[1], when)
        row[2].add(where)

    for setup, home in find_homes(root):
        for path in (home / ".claude" / "projects").glob("*/*.jsonl"):
            if cutoff and path.stat().st_mtime < cutoff:
                continue
            when = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
            try:
                for line in path.open():
                    # A hook's own feedback names every rule it enforces, every time it
                    # fires. Counting those would make the enforced rules look like the
                    # ones agents reach for, when it is the check quoting itself.
                    if "Stop hook feedback" in line or "hook success" in line:
                        continue
                    ids = set(CITE.findall(line))
                    # A message naming twenty rules is a file printed into the session,
                    # such as the skill the session-start hook prints, not a citation.
                    if len(ids) > 20:
                        continue
                    for rid in ids:
                        add(rid, when, "a session of " + setup.name)
            except OSError:
                continue
    for doc in list(HERE.glob("docs/*.md")) + list((skills or root / SKILLS_UNDER).glob("CHANGELOG.md")):
        when = time.strftime("%Y-%m-%d", time.localtime(doc.stat().st_mtime))
        for rid in CITE.findall(doc.read_text(errors="replace")):
            add(rid, when, "the documents")
    return found


def fired(events):
    """{id: (blocks, characters, seconds)} from the refused-reply log."""
    out = collections.defaultdict(lambda: [0, 0, 0.0])
    if not events.is_file():
        return out
    for line in events.open():
        row = json.loads(line)
        for kind in row.get("detail") or []:
            for rid in ENFORCED.get(kind, []):
                r = out[rid]
                r[0] += 1
                r[1] += row.get("characters") or 0
                r[2] += row.get("seconds") or 0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=14)
    ap.add_argument("--unused", action="store_true")
    ap.add_argument("--id", default="")
    ap.add_argument("--root", default=str(ROOT),
                    help="the directory holding the agent trees: /managed in a session, "
                         "the directory those binds come from on the host")
    a = ap.parse_args()
    root = pathlib.Path(a.root)
    skills = root / SKILLS_UNDER
    events = root / EVENTS_UNDER
    if not skills.is_dir():
        raise SystemExit(f"{skills} is not there: give --root the directory holding "
                         "agent_resources/ and the agents' own folders")

    carried, where = {}, collections.defaultdict(set)
    for label, path in instruction_files(root, skills):
        for rid, chars in requirements(path).items():
            carried[rid] = max(carried.get(rid, 0), chars)
            where[rid].add(label)
    cited = citations(a.days, root, skills)
    hit = fired(events)

    if a.id:
        rid = a.id
        n, last, places = cited.get(rid, (0, "", set()))
        print(f"{rid}: {carried.get(rid, 0)} characters, in {', '.join(sorted(where[rid])) or 'no file'}")
        print(f"  cited {n} time(s) over {a.days:g} day(s), last {last or 'never'}")
        for p in sorted(places):
            print(f"    {p}")
        b, ch, secs = hit.get(rid, (0, 0, 0))
        print(f"  refused {b} reply/replies, {ch // 1000}k characters and "
              f"{secs / 60:.0f} minutes written again")
        return

    rows = []
    for rid, chars in carried.items():
        n = cited.get(rid, [0])[0]
        b = hit.get(rid, [0, 0])[0]
        rows.append((chars, n, b, rid))
    total = sum(c for c, *_ in rows)
    print(f"{len(rows)} requirement(s) in the instruction files, {total // 1000}k characters in all")
    print(f"citations counted over {a.days:g} day(s); a rule followed without being named leaves no trace")

    quiet = [r for r in rows if r[1] == 0 and r[2] == 0]
    print(f"\n{len(quiet)} requirement(s) neither cited nor enforced, {sum(r[0] for r in quiet) // 1000}k characters")
    for chars, _, _, rid in sorted(quiet, reverse=True)[: 200 if a.unused else 15]:
        print(f"  {rid:10s} {chars:5d} characters  {', '.join(sorted(where[rid]))[:70]}")
    if a.unused:
        return

    print("\nMost cited")
    for chars, n, b, rid in sorted(rows, key=lambda r: -r[1])[:12]:
        print(f"  {rid:10s} {n:5d} citation(s)  {chars:5d} characters")
    print("\nMost refusals")
    for chars, n, b, rid in sorted(rows, key=lambda r: -r[2])[:8]:
        if b:
            print(f"  {rid:10s} {b:5d} refusal(s)  {hit[rid][1] // 1000:4d}k characters  "
                  f"{hit[rid][2] / 60:5.0f} minutes")


if __name__ == "__main__":
    main()
