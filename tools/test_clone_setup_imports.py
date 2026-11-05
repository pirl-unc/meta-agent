#!/usr/bin/env python3
"""Checks that a reader's copy of its agent's rule file still reaches the rules.

    python3 test_clone_setup_imports.py

An agent's rule file imports its tiers, and three of the four forms in use are
relative to the folder that holds the file. The reader's copy sits in the reader's
own workspace, so a relative import has to be rewritten to the read-only mount of
the agent's folder or the session starts without its agent's rules.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, "/workspace/tools")   # clones.py, which clone_setup imports
sys.path.insert(0, str(HERE))            # the draft under test, ahead of the live copy

from clone_setup import at_the_mount

FAILED = []


def expect(ok: bool, what: str) -> None:
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILED.append(what)


LOKI = """# Loki

@/general_rules/ALL_AGENT_RULES.md
@rules/AGENT_TYPE_RULES.md
@/domain_rules/DOMAIN_TYPE_RULES.md
"""

MANAGER = """# Brudno In Vivo CAR-T 2026: Project Manager

@/general_rules/ALL_AGENT_RULES.md
@/agent_rules/AGENT_TYPE_RULES.md
@/project/PROJECT_RULES.md
@THIS_AGENTS_RULES.md
"""

PROSE = """* META-G01: Follow the skill. An address like @the_user or a line about
  @rules in prose is not an import.

Text that mentions @THIS_AGENTS_RULES.md mid-sentence stays as it is.
"""

out = at_the_mount(LOKI, "loki")
expect("@/loki/rules/AGENT_TYPE_RULES.md" in out,
       "a type-rules import relative to the agent's folder is rewritten to its mount")
expect("@/general_rules/ALL_AGENT_RULES.md" in out,
       "an import that already names an absolute path is left alone")
expect("@/loki/domain_rules" not in out,
       "and so is the domain tier, which a reader mounts at the same path")

out = at_the_mount(MANAGER, "project")
expect("@/project/THIS_AGENTS_RULES.md" in out,
       "an agent's own rules are rewritten to its mount")
expect(out.count("@/project/") == 2,
       "every absolute import of the manager's file survives unchanged")

out = at_the_mount(PROSE, "workspace")
expect("@the_user" in out and "@/workspace/the_user" not in out,
       "an address in the middle of a line is not an import and is not rewritten")
expect("mentions @THIS_AGENTS_RULES.md mid-sentence" in out,
       "nor is a file named mid-sentence")

out = at_the_mount("# Project Meta-Agent Specification\n\n"
                   "@/managed/agent_resources/skills/repo/core/"
                   "communication-style/SKILL.md\n", "workspace")
expect("@/managed/agent_resources/skills" in out,
       "the Meta-Agent's own rule file, whose one import is absolute, is unchanged")

print()
if FAILED:
    print(f"{len(FAILED)} checks failed")
    sys.exit(1)
print("every check passed")
