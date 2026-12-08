#!/usr/bin/env python3
"""PreToolUse hook: scope the Dropbox connector to the folders this agent is bound to.

The Dropbox connector reaches the whole account over the network, so the
container's bind mounts cannot limit it. This hook is the bind's analog: it
reads the tool call from stdin and refuses, with a deny decision, every
Dropbox call that reaches outside

    read scope:   /DSB_Notes/Arc/Claude_Work/Agent_State
    write scope:  /DSB_Notes/Arc/Claude_Work/Agent_State/Metas/<AGENT_MACHINE>
                  and, for each project docs/projects.yaml names, exactly
                  Agent_State/Analyses/<project> and its handoff.md

With --project NAME, which is how a project manager runs it, the write scope
is only Agent_State/Analyses/NAME and its handoff.md, and Metas is refused:

    python3 /skills/core/project-handoff/dropbox_scope.py --project SITC

Without it, the project list is read from docs/projects.yaml in the session's
working folder ($CLAUDE_PROJECT_DIR, else /workspace), which is the
Meta-Agent's.

AGENT_MACHINE is set by the launcher from system/config.yaml, so each
machine's sessions write their own subfolder. With it unset, reads still
work and every write is refused.

Fail closed: a tool this script does not know, a file id (id:...), a URL, a
foreign namespace, or a call with no checkable path is refused. An allowed
call produces no output, so the ordinary permission flow still applies.
"""

import json
import os
import re
import sys
import unicodedata

PREFIX = "mcp__claude_ai_Dropbox__"
READ_ROOT = "/dsb_notes/arc/claude_work/agent_state"

# The home namespace of the intentionally connected account
# (angelabortone@gmail.com). An ns_path under any other namespace points at
# another tree and is refused.
HOME_NAMESPACE = "121384348"

# Tools with no path arguments that read nothing from the file tree.
NO_PATH_TOOLS = {"who_am_i", "check_job_status"}

# Tools that only read. Each call must name at least one path, every path
# must sit inside the read scope.
READ_TOOLS = {
    "list_folder",
    "get_file_metadata",
    "fetch",
    "file_preview",
    "download_link",
    "search",
    "list_shared_links",
}

# Tools that create, change, share or remove. Every path must sit inside the
# write scope. copy is special-cased: its source only needs the read scope.
WRITE_TOOLS = {
    "create_file",
    "create_folder",
    "delete",
    "move",
    "copy",
    "create_shared_link",
    "create_file_request",
}

# Keys that carry a file reference. Everything else (query, content, title,
# cursor) is never interpreted as a path.
REFERENCE_KEY = re.compile(r"path|^id$|^file_id$|url", re.IGNORECASE)


def deny(reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(0)


def normalize(value):
    """Return a lowercase fq_path, or None when the value is not one."""
    v = unicodedata.normalize("NFC", value).strip().lower()
    m = re.match(r"^ns:([0-9]+)/(/.*)$", v)
    if m:
        if m.group(1) != HOME_NAMESPACE:
            return None
        v = m.group(2)
    if not v.startswith("/"):
        return None
    while len(v) > 1 and v.endswith("/"):
        v = v[:-1]
    return v


def under(root, value):
    v = normalize(value)
    return v is not None and (v == root or v.startswith(root + "/"))


def own_project():
    """The project named by --project, lowercased, or None."""
    args = sys.argv[1:]
    if "--project" in args and args.index("--project") + 1 < len(args):
        return args[args.index("--project") + 1].strip().lower()
    return None


def project_names():
    """The lowercase project folder names this session may write a handoff for."""
    if own_project():
        return {own_project()}
    root = os.environ.get("CLAUDE_PROJECT_DIR") or "/workspace"
    listing = os.path.join(root, "docs", "projects.yaml")
    try:
        with open(listing) as f:
            return {m.group(1).strip().lower()
                    for m in re.finditer(r"^\s*-\s*name:\s*(\S+)", f.read(), re.M)}
    except OSError:
        return set()


def is_handoff_target(value, file_only=False):
    """True for Analyses/<project>/handoff.md of a listed project, and for the
    project's folder itself unless file_only."""
    v = normalize(value)
    if v is None or not v.startswith(READ_ROOT + "/analyses/"):
        return False
    parts = v[len(READ_ROOT + "/analyses/"):].split("/")
    if parts[0] not in project_names():
        return False
    if len(parts) == 2 and parts[1] == "handoff.md":
        return True
    return len(parts) == 1 and not file_only


def references(obj):
    """Yield (key, value) for every reference-like string in the input."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, (dict, list)):
                yield from references(value)
            elif isinstance(value, str) and REFERENCE_KEY.search(key):
                yield key, value
    elif isinstance(obj, list):
        for item in obj:
            yield from references(item)


def main():
    event = json.load(sys.stdin)
    tool_name = event.get("tool_name", "")
    if not tool_name.startswith(PREFIX):
        return
    tool = tool_name[len(PREFIX):]
    tool_input = event.get("tool_input") or {}

    if tool in NO_PATH_TOOLS:
        return

    refs = list(references(tool_input))
    for key, value in refs:
        if re.match(r"^id:", value, re.IGNORECASE) or "url" in key.lower():
            deny(f"{key}={value!r}: a file id or URL cannot be checked "
                 f"against the bound folder. Use the full path under "
                 f"/DSB_Notes/Arc/Claude_Work/Agent_State instead.")

    if tool in READ_TOOLS:
        if not refs:
            # A cursor continues a listing that already passed this check.
            if set(tool_input.keys()) == {"cursor"}:
                return
            deny(f"{tool}: name a path under "
                 f"/DSB_Notes/Arc/Claude_Work/Agent_State; a call with no "
                 f"path reads the whole account.")
        for key, value in refs:
            if not under(READ_ROOT, value):
                deny(f"{key}={value!r} is outside the folder this agent "
                     f"reads, /DSB_Notes/Arc/Claude_Work/Agent_State.")
        return

    if tool in WRITE_TOOLS and own_project():
        if not refs:
            deny(f"{tool}: no path to check.")
        for key, value in refs:
            if tool in ("create_file", "create_folder", "delete") \
                    and is_handoff_target(value, file_only=(tool == "delete")):
                continue
            deny(f"{key}={value!r}: this session writes only "
                 f"/DSB_Notes/Arc/Claude_Work/Agent_State/Analyses/"
                 f"{own_project()}/handoff.md and that folder.")
        return

    if tool in WRITE_TOOLS:
        machine = os.environ.get("AGENT_MACHINE", "").strip().lower()
        if not machine:
            deny(f"{tool}: AGENT_MACHINE is unset, so the write folder "
                 f"Metas/<machine> cannot be resolved. Reads still work.")
        write_root = f"{READ_ROOT}/metas/{machine}"
        if not refs:
            deny(f"{tool}: no path to check.")
        for key, value in refs:
            if tool in ("create_file", "create_folder", "delete") \
                    and is_handoff_target(value, file_only=(tool == "delete")):
                continue
            root = READ_ROOT if (tool == "copy" and key == "from_path") \
                else write_root
            if not under(root, value):
                deny(f"{key}={value!r} is outside the folder this agent "
                     f"writes, /DSB_Notes/Arc/Claude_Work/Agent_State/"
                     f"Metas/{machine.capitalize()}.")
        return

    deny(f"{tool}: not in this agent's Dropbox allowlist (paper, sign, "
         f"file-request and shared-link-by-URL tools reach content that "
         f"cannot be checked against the bound folder).")


if __name__ == "__main__":
    main()
