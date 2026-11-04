#!/usr/bin/env python3
"""Self-test for the rule and mechanism cross-reference.

    python3 test_rule_mechanisms.py
"""
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "rule_mechanisms.py"
FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what + (f"  [{detail}]" if not ok and detail else ""))
    if not ok:
        FAILED.append(what)


def run(*args):
    r = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True)
    return r.stdout + r.stderr


def main():
    t = pathlib.Path(tempfile.mkdtemp())
    agent = t / "agent"
    (agent / "tools").mkdir(parents=True)
    (agent / ".claude" / "hooks").mkdir(parents=True)
    (agent / "CLAUDE.md").write_text(
        "# rules\n\n"
        "* TST-A01: the hook refuses a reply without the name line.\n"
        "* TST-B01: run `python3 /workspace/tools/thing.py --check` before the release.\n"
        "* TST-C01: weigh correctness before elegance, which no program can do\n"
        "  for you, and say which you chose.\n"
        "* TST-D01: shrink the old transcripts with `tools/prune_thing.py`, which is\n"
        "  this agent's maintenance.\n")
    (agent / ".claude" / "hooks" / "session_stop.py").write_text("# enforces TST-A01\n")
    (agent / "tools" / "test_thing.py").write_text("# pins TST-A01\n")
    # A copy of an instruction file is not an instruction file.
    for sub in ("mutated_data/run/project", "comms/clones/Reader/workspace"):
        d = agent / sub
        d.mkdir(parents=True)
        (d / "CLAUDE.md").write_text("* TST-Z01: a copy nobody follows.\n")

    rules, mechs = str(agent / "CLAUDE.md"), str(agent)
    out = run("--rules", str(agent), "--mechanisms", mechs)
    expect("4 requirements in 1 files" in out, "it counts the requirements of one file")
    expect("TST-Z01" not in run("--rules", str(agent), "--mechanisms", mechs, "--list", "prose"),
           "a copied instruction file is skipped")

    linked = run("--rules", rules, "--mechanisms", mechs, "--list", "linked")
    expect("TST-A01" in linked, "a rule a hook names is linked")
    expect("named by the hook" in linked, "and the output says a hook names it")
    expect("named by the test" in linked, "and that a test names it as well")

    mech = run("--rules", rules, "--mechanisms", mechs, "--list", "mechanics")
    expect("TST-B01" in mech, "a rule carrying a command is in the mechanics class")
    expect("TST-A01" not in mech, "and a linked rule is not counted twice")

    prose = run("--rules", rules, "--mechanisms", mechs, "--list", "prose")
    expect("TST-C01" in prose, "a rule no mechanism names is prose")
    expect("which no program can do for you" in prose,
           "and a rule's continuation line belongs to that rule")

    table = t / "load.tsv"
    first = run("--rules", rules, "--mechanisms", mechs, "--append", str(table))
    second = run("--rules", rules, "--mechanisms", mechs, "--append", str(table))
    lines = table.read_text().strip().splitlines()
    expect(lines[0].startswith("date\t"), "the table gets a header")
    expect(len(lines) == 3, "and one row per run", f"{len(lines)} lines")
    expect("\t4\t" in first and "\t4\t" in second, "each row carries the requirement count")

    expect("TST-D01" not in run("--rules", rules, "--mechanisms", mechs,
                                "--list", "mechanics"),
           "naming the tool that holds a rule is a pointer, not carried mechanics")
    expect("TST-D01" in run("--rules", rules, "--mechanisms", mechs,
                            "--list", "prose"),
           "so such a rule is judgment plus a pointer, and counted as prose")

    print()
    print("every check passed" if not FAILED else f"{len(FAILED)} check(s) failed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
