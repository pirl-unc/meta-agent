#!/usr/bin/env python3
"""Which written rules a mechanism already enforces, and which are prose alone.

    python3 rule_mechanisms.py                       # the counts per instruction file
    python3 rule_mechanisms.py --list linked         # rules a hook, test or validator names
    python3 rule_mechanisms.py --list mechanics      # rules that carry a command in their text
    python3 rule_mechanisms.py --list prose          # rules with no mechanism anywhere
    python3 rule_mechanisms.py --list orphans        # checking code that names no rule

Every agent's rule file and every shared skill states its requirements as bullets with
an id (`* META-D01: ...`). Hooks, guards, validators and tests are the mechanisms. This
reads both sides and sorts each requirement into one of three classes:

  linked     some mechanism names the id, so the rule is enforced as well as written. The
             rule can often shrink to a pointer, or go, which is what the
             instruction-file-maintenance skill weighs before anything is removed.
  mechanics  the rule's own text carries a command, path or flag. The mechanism exists;
             the rule is carrying its documentation, which belongs with the tool.
  prose      no mechanism anywhere names it. Either judgment that has to stay prose, or a
             place where a mechanism is worth building so the sentence can go.

What this is not: proof. A mechanism naming an id proves a link, not that the check is
right or complete; the absence of a mention proves only that nothing names it. The output
is a shortlist for someone reading the two sides together, never a verdict, and nothing
here should be deleted on this report alone.
"""
import argparse
import pathlib
import re
import sys

RULE = re.compile(r"^\*\s+([A-Z][A-Z0-9]{1,9}-[A-Za-z0-9]{1,6}):\s*(.*)$")
# Carried mechanics: a command to type, a flag, or an absolute path. Naming the tool
# that holds a rule is a pointer, not carried documentation, and counting the two
# together made six rules trimmed to pointers on 2026-10-17 come out in the same class
# as before, which is not what this measure is for.
MECHANICS = re.compile(r"`[^`]*(?:python3 |bash |--[a-z]|\s/|^/|`/)[^`]*`|`/[^`]*`")
CODE_SUFFIX = {".py", ".sh", ".R", ".r", ".pl", ".yaml", ".yml"}
CODE_NAME = ("hook", "guard", "check", "test", "validate", "verify")


def kind_of(path):
    """How strongly this file could enforce something, by what it is."""
    n, parts = path.name.lower(), set(path.parts)
    if "hooks" in parts or "hook" in n:
        return "hook"
    if "guard" in n:
        return "guard"
    if n.startswith("check") or "check" in n:
        return "checker"
    if n.startswith("test"):
        return "test"
    return "tool"


def rule_files(roots):
    for r in roots:
        r = pathlib.Path(r)
        if r.is_file():
            yield r
            continue
        for p in sorted(r.rglob("CLAUDE.md")):
            # Loki's mutated copies of a project and a reader session's workspace hold
            # copies of instruction files, not instruction files.
            if not ({".trash", "clones", "mutated_data"} & set(p.parts)):
                yield p
        for p in sorted(r.rglob("SKILL.md")):
            if ".trash" not in p.parts:
                yield p


def mechanism_files(roots):
    """Code that could enforce something: hooks, guards, checkers, tests, tools."""
    out = []
    for r in roots:
        r = pathlib.Path(r)
        if r.is_file():
            out.append(r)
            continue
        for p in r.rglob("*"):
            if not p.is_file() or {".trash", "__pycache__", "mutated_data"} & set(p.parts):
                continue
            if p.suffix not in CODE_SUFFIX:
                continue
            if any(k in p.name.lower() for k in CODE_NAME) or "hooks" in p.parts or "tools" in p.parts or "lib" in p.parts:
                out.append(p)
    return out


def rules_of(path):
    """Every requirement in one instruction file, with the text of its bullet."""
    out, cur = [], None
    for line in path.read_text(errors="replace").splitlines():
        m = RULE.match(line)
        if m:
            cur = [m.group(1), m.group(2)]
            out.append(cur)
        elif cur is not None and line.startswith("  ") and line.strip():
            cur[1] += " " + line.strip()
        elif not line.strip():
            cur = None
    return out


def main():
    ap = argparse.ArgumentParser()
    # This agent's own repository is wherever this file is, which differs between the
    # primary session (/workspace) and a reader (/meta_agent, read-only). Every other
    # root is skipped when it is not mounted, so the tool runs in any session and says
    # what it could see.
    here = pathlib.Path(__file__).resolve().parent.parent
    rules = [here / "CLAUDE.md", "/managed/auditing_agents", "/managed/project_managers",
             "/presenter_agent", "/raft_assistant_agent", "/gamer_agent",
             "/managed/projects", "/managed/agent_resources/skills/repo"]
    mechanisms = [here / ".claude", here / "tools",
                  "/managed/auditing_agents", "/managed/project_managers",
                  "/presenter_agent", "/raft_assistant_agent", "/gamer_agent",
                  "/managed/agent_resources/skills/repo",
                  "/managed/agent_resources/images/repo/agent_guard.sh",
                  "/managed/agent_resources/jobs/versions/current"]
    ap.add_argument("--rules", nargs="*",
                    default=[str(p) for p in rules if pathlib.Path(p).exists()])
    ap.add_argument("--mechanisms", nargs="*",
                    default=[str(p) for p in mechanisms if pathlib.Path(p).exists()])
    ap.add_argument("--append", type=pathlib.Path,
                    help="append one dated row of counts to this table and print it, so a "
                         "weekly run shows whether the instruction set is growing or shrinking")
    ap.add_argument("--list", dest="which",
                    choices=["linked", "mechanics", "prose", "orphans"])
    a = ap.parse_args()

    mechs = mechanism_files(a.mechanisms)
    text = {}
    for p in mechs:
        try:
            text[p] = p.read_text(errors="replace")
        except OSError:
            continue

    rows, orphan_hits = [], {p: 0 for p in text}
    for f in rule_files(a.rules):
        for rid, body in rules_of(f):
            where = [p for p, t in text.items() if rid in t and p != f]
            for p in where:
                orphan_hits[p] += 1
            if where:
                cls = "linked"
            elif MECHANICS.search(body):
                cls = "mechanics"
            else:
                cls = "prose"
            rows.append((f, rid, cls, body, where))

    if not rows:
        sys.exit("no requirements found; check --rules")

    if a.which == "orphans":
        print("checking code that names no requirement (a mechanism nobody linked to a rule):")
        for p, n in sorted(orphan_hits.items()):
            if n == 0 and any(k in p.name.lower() for k in ("hook", "guard", "check")):
                print(f"  {p}")
        return 0
    if a.which:
        for f, rid, cls, body, where in rows:
            if cls != a.which:
                continue
            print(f"{rid}  ({f})")
            print(f"    {body[:160]}")
            for p in where[:3]:
                print(f"    named by the {kind_of(p)}: {p}")
        return 0

    if a.append:
        import datetime
        tot = {k: sum(1 for r in rows if r[2] == k) for k in ("linked", "mechanics", "prose")}
        head = "date\tfiles\trules\tlinked\tmechanics\tprose\tbytes"
        size = sum(f.stat().st_size for f in dict.fromkeys(r[0] for r in rows))
        row = "\t".join(str(x) for x in [
            datetime.date.today().isoformat(), len({r[0] for r in rows}), len(rows),
            tot["linked"], tot["mechanics"], tot["prose"], size])
        new = not a.append.exists()
        with a.append.open("a") as fh:
            if new:
                fh.write(head + "\n")
            fh.write(row + "\n")
        print(head)
        print(row)
        return 0

    width = max(len(str(f)) for f, *_ in rows)
    print(f"{'instruction file':{width}}  rules  linked  mechanics  prose")
    files = []
    for f in dict.fromkeys(r[0] for r in rows):
        mine = [r for r in rows if r[0] == f]
        c = {k: sum(1 for r in mine if r[2] == k) for k in ("linked", "mechanics", "prose")}
        files.append((f, len(mine), c))
    for f, n, c in sorted(files, key=lambda x: -x[2]["prose"]):
        print(f"{str(f):{width}}  {n:5}  {c['linked']:6}  {c['mechanics']:9}  {c['prose']:5}")
    tot = {k: sum(1 for r in rows if r[2] == k) for k in ("linked", "mechanics", "prose")}
    kinds = {}
    for *_, where in [r for r in rows if r[2] == "linked"]:
        best = sorted({kind_of(p) for p in where})
        kinds[", ".join(best)] = kinds.get(", ".join(best), 0) + 1
    print(f"\n{len(rows)} requirements in {len(files)} files: "
          f"{tot['linked']} linked to a mechanism, {tot['mechanics']} carrying mechanics in their text, "
          f"{tot['prose']} prose alone.")
    print("what names the linked ones: " + "; ".join(f"{k} ({n})" for k, n in sorted(kinds.items(), key=lambda x: -x[1])))
    print("A rule named only by a tool may be cited in a comment rather than enforced, which is why")
    print("a linked rule is a candidate for shortening and never for deleting on this report alone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
