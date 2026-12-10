#!/usr/bin/env python3
"""Checks for dropbox_scope.py: each case pipes a synthesized PreToolUse
payload through the hook and expects allow (no output) or deny."""

import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "dropbox_scope.py")
ROOT = "/DSB_Notes/Arc/Claude_Work/Agent_State"
failures = []


# Without --project, the hook reads the project list from docs/projects.yaml in
# the session's working folder. The test carries its own list, so it passes in
# any container, including a project manager's, where the Meta-Agent's folder is
# not mounted; and it keeps an empty folder to show what the hook does without one.
_fixture = tempfile.TemporaryDirectory()
LISTED = os.path.join(_fixture.name, "listed")
UNLISTED = os.path.join(_fixture.name, "unlisted")
os.makedirs(os.path.join(LISTED, "docs"))
os.makedirs(UNLISTED)
with open(os.path.join(LISTED, "docs", "projects.yaml"), "w") as f:
    f.write("projects:\n"
            "  - name: SITC\n    status: active\n"
            "  - name: Hess_DH82_Neoantigen_2026\n    status: active\n")


def run(tool, tool_input, machine="longleaf", args=(), root=None):
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = root or LISTED
    env.pop("AGENT_MACHINE", None)
    if machine is not None:
        env["AGENT_MACHINE"] = machine
    payload = json.dumps({"tool_name": tool, "tool_input": tool_input})
    out = subprocess.run([sys.executable, HOOK, *args], input=payload, env=env,
                         capture_output=True, text=True)
    if out.returncode != 0:
        return "error", out.stderr
    if not out.stdout.strip():
        return "allow", ""
    decision = json.loads(out.stdout)["hookSpecificOutput"]
    return decision["permissionDecision"], decision["permissionDecisionReason"]


def expect(name, want, tool, tool_input, machine="longleaf", args=(), root=None):
    got, detail = run(tool, tool_input, machine, args, root)
    if got != want:
        failures.append(f"{name}: wanted {want}, got {got} ({detail})")


DBX = "mcp__claude_ai_Dropbox__"

expect("non-Dropbox tools pass through", "allow",
       "Bash", {"command": "ls /etc"})
expect("who_am_i needs no path", "allow", DBX + "who_am_i", {})
expect("read inside the bound folder", "allow",
       DBX + "list_folder", {"path": ROOT + "/Metas"})
expect("read outside it", "deny",
       DBX + "list_folder", {"path": "/DSB_Notes"})
expect("read of the account root", "deny",
       DBX + "list_folder", {"path": ""})
expect("ns_path in the home namespace, odd case", "allow",
       DBX + "list_folder",
       {"path": "ns:121384348//DSB_Notes/Arc/Claude_Work/Agent_state/Metas"})
expect("ns_path in a foreign namespace", "deny",
       DBX + "list_folder", {"path": "ns:999//" + ROOT[1:]})
expect("file id instead of a path", "deny",
       DBX + "get_file_metadata", {"path_or_file_id": "id:izK7abc"})
expect("search scoped inside", "allow",
       DBX + "search", {"query": "readme", "path": ROOT})
expect("search with no scope", "deny",
       DBX + "search", {"query": "readme"})
expect("cursor-only continuation", "allow",
       DBX + "list_folder", {"cursor": "opaque"})
expect("write inside Metas/Longleaf", "allow",
       DBX + "create_file",
       {"path": ROOT + "/Metas/Longleaf/state.md", "content": "x"})
expect("write elsewhere in the bound folder", "deny",
       DBX + "create_file", {"path": ROOT + "/Stories/state.md",
                             "content": "x"})
expect("delete inside Metas/Longleaf", "allow",
       DBX + "delete", {"path": ROOT + "/Metas/Longleaf/old.md"})
expect("delete elsewhere", "deny",
       DBX + "delete", {"path": ROOT + "/README.md"})
expect("copy from the read scope into the write scope", "allow",
       DBX + "copy", {"from_path": ROOT + "/README.md",
                      "to_path": ROOT + "/Metas/Longleaf/README.md"})
expect("copy out of the write scope", "deny",
       DBX + "copy", {"from_path": ROOT + "/Metas/Longleaf/a.md",
                      "to_path": ROOT + "/Stories/a.md"})
expect("move whose source is outside the write scope", "deny",
       DBX + "move", {"from_path": ROOT + "/Stories/a.md",
                      "to_path": ROOT + "/Metas/Longleaf/a.md"})
expect("an outbox item under Metas/Longleaf", "allow",
       DBX + "create_file",
       {"path": ROOT + "/Metas/Longleaf/outbox/Item.md", "content": "x"})
expect("closing an outbox item into done beside it", "allow",
       DBX + "move", {"from_path": ROOT + "/Metas/Longleaf/outbox/Item.md",
                      "to_path": ROOT + "/Metas/Longleaf/outbox/done/Item.md"})
expect("the vault agent's own outbox", "deny",
       DBX + "create_file",
       {"path": ROOT + "/Obsidian/outbox/Item.md", "content": "x"})
expect("paper tools are not checkable", "deny",
       DBX + "paper_create_document", {"title": "t", "content": "c"})
expect("shared link by URL", "deny",
       DBX + "get_shared_link_metadata",
       {"url": "https://www.dropbox.com/s/abc"})
expect("write with AGENT_MACHINE unset", "deny",
       DBX + "create_folder", {"path": ROOT + "/Metas/Longleaf/x"},
       machine=None)
expect("read with AGENT_MACHINE unset", "allow",
       DBX + "list_folder", {"path": ROOT}, machine=None)

A = ROOT + "/Analyses"
expect("create a listed project's handoff folder", "allow",
       DBX + "create_folder", {"path": A + "/Hess_DH82_Neoantigen_2026"})
expect("write a listed project's handoff", "allow",
       DBX + "create_file", {"path": A + "/SITC/handoff.md", "content": "x"})
expect("delete a listed project's handoff to replace it", "allow",
       DBX + "delete", {"path": A + "/SITC/handoff.md"})
expect("any other file in a project's folder", "deny",
       DBX + "create_file", {"path": A + "/SITC/notes.md", "content": "x"})
expect("a project folder not in the list", "deny",
       DBX + "create_folder", {"path": A + "/Not_A_Project"})
expect("deleting a whole project folder", "deny",
       DBX + "delete", {"path": A + "/SITC/handoff.md/../"})
expect("moving into a project's folder", "deny",
       DBX + "move", {"from_path": ROOT + "/Metas/Longleaf/a.md",
                      "to_path": A + "/SITC/handoff.md"})
expect("deleting a listed project's whole folder", "deny",
       DBX + "delete", {"path": A + "/SITC"})
expect("the Analyses folder itself", "deny",
       DBX + "create_folder", {"path": A})
expect("a listed project's handoff where no project list is reachable", "deny",
       DBX + "create_file", {"path": A + "/SITC/handoff.md", "content": "x"},
       root=UNLISTED)

# A project manager's session: --project names the one folder it writes.
MGR = ("--project", "SITC")
expect("manager writes its own handoff", "allow",
       DBX + "create_file", {"path": f"{ROOT}/Analyses/SITC/handoff.md",
                             "content": "x"}, machine=None, args=MGR)
expect("manager creates its own folder", "allow",
       DBX + "create_folder", {"path": f"{ROOT}/Analyses/SITC"},
       machine=None, args=MGR)
expect("manager deletes its own handoff to replace it", "allow",
       DBX + "delete", {"entries": [{"source_path": f"{ROOT}/Analyses/SITC/handoff.md"}]},
       machine=None, args=MGR)
expect("manager writes another project's handoff", "deny",
       DBX + "create_file", {"path": f"{ROOT}/Analyses/Brudno_InVivoCART_2026/handoff.md",
                             "content": "x"}, machine=None, args=MGR)
expect("manager writes into Metas", "deny",
       DBX + "create_file", {"path": f"{ROOT}/Metas/Longleaf/x.md", "content": "x"},
       args=MGR)
expect("manager writes another file in its own folder", "deny",
       DBX + "create_file", {"path": f"{ROOT}/Analyses/SITC/TASKS.md", "content": "x"},
       machine=None, args=MGR)
expect("manager reads outside Agent_State", "deny",
       DBX + "fetch", {"id": "/DSB_Notes/private.md"}, args=MGR)

if failures:
    print("\n".join(failures))
    print(f"{len(failures)} expectation(s) failed")
    sys.exit(1)
print("0 expectation(s) failed")
