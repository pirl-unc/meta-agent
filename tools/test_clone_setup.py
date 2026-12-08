#!/usr/bin/env python3
"""Checks for clone_setup.py: a reader inherits the connector fences of its agent.

* a PreToolUse entry whose matcher names a connector tool is copied, with the
  agent's folder rewritten to the reader's mount;
* an entry on a local tool (Write, Bash) is not copied, because the installer
  already wires the reader's own;
* a second run adds nothing;
* an agent with no settings file leaves the reader's settings as they were.
"""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import clone_setup as cs  # noqa: E402

failures = []


def expect(name, got, want):
    if got != want:
        failures.append(f"{name}: wanted {want!r}, got {got!r}")
    print(("ok   " if got == want else "FAIL ") + name)


FENCE = ("python3 \"${CLAUDE_PROJECT_DIR:-/workspace}/agent_def/shared_resources/skills/"
         "repo/core/project-handoff/dropbox_scope.py\"")
LOCAL = "python3 \"${CLAUDE_PROJECT_DIR:-/workspace}/.claude/hooks/session_checkout.py\" edit"

with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    agent = tmp / "agent" / ".claude"
    agent.mkdir(parents=True)
    (agent / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "mcp__claude_ai_Dropbox__.*",
         "hooks": [{"type": "command", "command": FENCE, "onFailure": "block"}]},
        {"matcher": "Write|Edit|NotebookEdit",
         "hooks": [{"type": "command", "command": LOCAL}]},
    ]}}))
    ws = tmp / "reader"
    (ws / ".claude").mkdir(parents=True)
    (ws / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Write|Edit|NotebookEdit",
         "hooks": [{"type": "command", "command": LOCAL}]}]}}))

    added = cs.inherit_fences(ws, agent, "workspace")
    want = FENCE.replace("${CLAUDE_PROJECT_DIR:-/workspace}", "/workspace")
    expect("the connector fence is added with the agent's folder at the mount", added, [want])
    data = json.loads((ws / ".claude" / "settings.json").read_text())
    entries = data["hooks"]["PreToolUse"]
    expect("the reader's own local hook is kept once and the local one of the agent is not copied",
           [e["matcher"] for e in entries], ["Write|Edit|NotebookEdit", "mcp__claude_ai_Dropbox__.*"])
    expect("the fence keeps its failure mode", entries[1]["hooks"][0].get("onFailure"), "block")
    expect("a second run adds nothing", cs.inherit_fences(ws, agent, "workspace"), [])
    expect("an agent with no settings leaves the reader alone",
           cs.inherit_fences(ws, tmp / "nowhere", "workspace"), [])

print(f"{len(failures)} expectation(s) failed")
for f in failures:
    print("  " + f)
sys.exit(1 if failures else 0)
