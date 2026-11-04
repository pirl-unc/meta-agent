#!/usr/bin/env python3
"""Self-test for the context-load measurement, against a stand-in root.

What it pins is what the weekly pass reports on: the floor under every session of an
agent, the cost of a skill summed over the agents that carry it, and the one judgment
the tool offers, that an agent carries a skill its own rule file never names.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import context_load as cl

FAILED = []


def expect(cond, what):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        FAILED.append(what)


def agent(root, name, rules, skills, rollup=None, project=False, hook=None):
    ws = root / name / "workspace" if project else root / name
    (ws / ".claude" / "skills").mkdir(parents=True)
    (ws / "CLAUDE.md").write_text(rules)
    for skill, text in skills.items():
        d = ws / ".claude" / "skills" / skill
        d.mkdir()
        (d / "SKILL.md").write_text(text)
    home = (root / name) / "claude_home" / ".claude" / "projects" / "-workspace"
    home.mkdir(parents=True)
    if rollup is not None:
        (home / "rollup.md").write_text(rollup)
    if hook:
        hooks = ws / ".claude" / "hooks"
        hooks.mkdir(parents=True, exist_ok=True)
        (hooks / "start.sh").write_text(hook)
        (ws / ".claude" / "settings.json").write_text(json.dumps(
            {"hooks": {"SessionStart": [{"hooks": [
                {"type": "command", "command": f'bash "{hooks / "start.sh"}"'}]}]}}))
    return ws


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    root = tmp / "managed"
    root.mkdir()
    agent(root, "one", "* ONE-R01: it names style.\n", {"style": "s" * 3000}, rollup="r" * 1000)
    agent(root, "two", "* TWO-R01: it names nothing.\n", {"style": "s" * 3000, "charts": "c" * 9000})
    agent(root, "three", "* THR-R01: a project.\n", {"style": "s" * 3000}, project=True)

    # An agent whose rule file imports its skill, through a tier file that imports it in
    # turn, and whose session-start hook prints that same skill a second time.
    four = agent(root, "four", "* FOU-R01: it imports.\n@rules/TIER.md\n@.claude/skills/style/SKILL.md\n",
                 {"style": "s" * 3000, "charts": "c" * 9000}, rollup="r" * 500,
                 hook='cat "$AGENT/.claude/skills/style/SKILL.md"\n')
    (four / "rules").mkdir()
    (four / "rules" / "TIER.md").write_text("* TIE-R01: the tier.\n@../.claude/skills/style/SKILL.md\n")

    none = tmp / "no_components.yaml"
    none.write_text("components: []\n")
    rs = {r["agent"]: r for r in cl.rows(root, str(none))}
    expect(set(rs) == {"one", "two", "three", "four"},
           f"every agent setup under the root is measured, including a project's: {sorted(rs)}")
    expect(rs["one"]["rollup"] == 1000 and rs["two"]["rollup"] == 0,
           "the roll-up counts where there is one, and nothing where there is not")
    expect(rs["two"]["skills"] == 12000 and rs["one"]["skills"] == 3000,
           f"a skill the chain does not import is on call, not loaded: {rs['two']['skills']}")
    expect(rs["four"]["imports"] == 3000 + len("* TIE-R01: the tier.\n@../.claude/skills/style/SKILL.md\n"),
           f"an imported file counts once however many lines import it: {rs['four']['imports']}")
    expect(rs["four"]["skills"] == 9000,
           f"and what the chain carries is no longer counted as on call: {rs['four']['skills']}")
    chain = cl.import_chain(root / "four" / "CLAUDE.md")
    expect([r["repeat"] for r in chain] == [False, False, True],
           f"the second route to one file is marked a repeat: {[(r['line'], r['repeat']) for r in chain]}")
    expect(rs["three"]["rules"] > 0,
           "a project's rule file is found in its workspace, not beside its Claude home")
    expect(rs["one"]["unnamed"] == [] and rs["two"]["unnamed"] == ["charts", "style"],
           f"a skill the rule file never names is listed, and one it names is not: "
           f"{rs['two']['unnamed']}")

    out = subprocess.run([sys.executable, str(pathlib.Path(cl.__file__)), "--root", str(root),
                          "--components", str(none), "--skills"], capture_output=True, text=True)
    expect("style" in out.stdout and "9.0" in out.stdout,
           f"the per-skill view names each skill and its size: {out.stdout[:200]}")
    expect("two" in out.stdout, "and names the agents carrying one their rule file does not")

    sess = subprocess.run([sys.executable, str(pathlib.Path(cl.__file__)), "--session",
                           "--agent-dir", str(root / "four")], capture_output=True, text=True)
    expect("style/SKILL.md" in sess.stdout and "a second copy" in sess.stdout,
           f"the session view names each file of the chain and the hook that sends one twice:\n{sess.stdout}")
    expect("charts" in sess.stdout.split("on call")[1],
           "and lists the skills the session can still call for, apart from what it was handed")

    table = tmp / "state" / "context_load.tsv"
    for _ in range(2):
        subprocess.run([sys.executable, str(pathlib.Path(cl.__file__)), "--root", str(root),
                        "--components", str(none), "--append", str(table)],
                       capture_output=True, text=True)
    lines = table.read_text().splitlines()
    expect(lines[0].startswith("date\tagents") and len(lines) == 3,
           f"the weekly row is appended under one heading, once per run: {lines}")
    expect(lines[1].split("\t")[1] == "4",
           f"and carries the counts the pass is watching: {lines[1]}")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
