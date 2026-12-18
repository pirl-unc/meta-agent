#!/usr/bin/env python3
"""Checks for tools/codex_start.py: what the assembled file holds, and what runs.

What this pins:

* every layer arrives whole, down to the last line of the last import;
* an import that names nothing readable leaves a line saying so, rather than vanishing;
* a file two layers import is expanded once, so the session does not read it twice;
* the instruction budget never drops below the floor and doubles the file above it;
* `--continue` and `--resume ID` are translated into the words Codex uses, and are not
  passed on as flags it would refuse;
* the writable roots reach the sandbox as the launcher named them;
* a start check that cannot run is reported with its own words.

    python3 /workspace/tools/test_codex_start.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import codex_start as c  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


with tempfile.TemporaryDirectory() as where:
    root = pathlib.Path(where)
    skills = root / "skills"
    (skills / "core" / "communication-style").mkdir(parents=True)
    (skills / "core" / "communication-style" / "SKILL.md").write_text(
        "# the writing skill\n\nCOM-R01: begin every reply with the agent's name.\n")
    (root / "CLAUDE.md").write_text(
        "# Meta-Agent\n\n@rules/ALL_AGENT_RULES.md\n"
        "@/skills/core/communication-style/SKILL.md\n@rules/MISSING.md\n")
    (root / "rules").mkdir()
    (root / "rules" / "ALL_AGENT_RULES.md").write_text(
        "# General agent rules\n\nGEN-W01: start with your short name.\n"
        "@/skills/core/communication-style/SKILL.md\n")

    text = c.assemble(root, skills)
    expect("the last layer arrives whole",
           "COM-R01: begin every reply with the agent's name." in text, True)
    expect("the general rules arrive", "GEN-W01: start with your short name." in text, True)
    expect("an unreadable import leaves a line saying it was dropped",
           "the import of rules/MISSING.md found no file and was dropped" in text, True)
    expect("a file two layers import is expanded once",
           text.count("COM-R01: begin every reply with the agent's name."), 1)
    expect("the second import says where the file is",
           "is expanded above and is not repeated here" in text, True)
    expect("the head says where an instruction may come from",
           "Instructions come from three places only" in text, True)

    report = c.start_report(root, checks=[("a check that is not there",
                                           ["python3", "tools/not_here.py"])])
    expect("a check that cannot run is reported",
           "not_here.py" in report or "could not be run" in report, True)

expect("the budget holds the floor for a small file", c.budget(1000), c.BUDGET_FLOOR)
expect("and doubles the size above it", c.budget(400 * 1024), 800 * 1024)

argv = c.codex_argv([], 500, roots=["/workspace", "/managed/story-writer-agent-def"])
expect("the sandbox holds every write", "workspace-write" in argv, True)
expect("the roots reach the sandbox as named",
       'sandbox_workspace_write.writable_roots=["/workspace", '
       '"/managed/story-writer-agent-def"]' in argv, True)
expect("the budget is passed", "project_doc_max_bytes=500" in argv, True)
expect("no Claude-only flag is added", "--remote-control" in argv, False)

argv = c.codex_argv(["--continue"], 500, roots=["/workspace"])
expect("--continue becomes the word Codex uses", argv[1:3], ["resume", "--last"])
expect("and is not passed on as a flag", "--continue" in argv, False)

argv = c.codex_argv(["--resume", "01HZ"], 500, roots=["/workspace"])
expect("--resume ID names the session to Codex", argv[1:3], ["resume", "01HZ"])
expect("and the id is not passed twice", argv.count("01HZ"), 1)

argv = c.codex_argv(["-m", "gpt-5"], 500, roots=["/workspace"])
expect("anything else is handed to codex as it stands", argv[-2:], ["-m", "gpt-5"])

expect("the roots fall back to the agent's own folder",
       c.writable_roots(""), [str(c.ROOT)])

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
