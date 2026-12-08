#!/usr/bin/env python3
"""Furnish a reader session's workspace, so nothing about it is kept by hand.

A reader session of an agent works in a small workspace of its own: the agent's
repository is bound beside it read-only, and the only things it may write are
this workspace, its own Claude home, and the inboxes it posts into. That
workspace needs three things before it starts, and all three are generated here
so they cannot drift from the agent they belong to:

  * `CLAUDE.md`, saying which agent and which session this is, where the real
    rule file is, and what this session may and may not do;
  * the hooks and the skill links every session of this system has, which
    `inbox.py --install` writes;
  * the sentinel the image's guard requires of a writable mount.

    clone_setup.py <agent setup> <clone workspace> --name <slot> --agent Meta
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from comms import inbox_dir          # noqa: E402  (after sys.path)
from clones import workspace_of      # noqa: E402

RULES = """# {agent} {name}: a reader session

You are {agent}, in the session called **{name}**. Several sessions of this
agent can be open at once. The first one open is the primary and does the work;
this one is not it.

* CLN-R02: Read the agent's own rule file at `/{mount}/CLAUDE.md` before
  anything else, and follow it. Everything it says about what this agent is for
  still holds; what differs is what this session may write.
* CLN-R03: Write nothing but this workspace, your own inbox folder, and the
  inboxes of the agents you may post to. Everything else is mounted read-only,
  which is the boundary itself rather than a rule you are asked to keep.
* CLN-R04: Where the work needs a write you cannot make, write it as an inbox
  item for the agent that can, and say in the item that it came from this
  session. Every path you may write is listed under **What this session may
  write** below. Nothing under `/{mount}` is writable, including the inbox
  inside it: an inbox is bound at its host path, so the path that works here is
  the host path.
* CLN-R05: Start no session and submit no job. The job spool is read-only here,
  so what you queue runs when a person or the primary starts that agent.
* CLN-R07: Follow the `reader-clone` skill, which is listed among this session's
  skills and linked under `.claude/skills/` here. It states what this session
  does itself: every step of a request these binds allow, including clarifying
  and refining the options, so that what reaches the primary under CLN-R04 is
  only the writes you cannot make.

Your own messages arrive in `comms/inbox/` here, which is how the primary
answers you.

## What this session may write

Written by the launcher from the binds it made, so this list is what the
container actually allows rather than what anyone believed it would allow.

<!-- clone-writable: the launcher did not write the list; the inbox of this agent's primary session is `{primary_inbox}` on the host, which is also its path here. -->
"""


WRITER_RULES = """# {agent} {name}: a clone that writes

You are {agent}, in the session called **{name}**. Several sessions of this
agent can be open at once, and each writes the agent's own folder at `/{mount}`.
The first one open is the primary; this one is not it.

* CLN-R02: Read the agent's own rule file at `/{mount}/CLAUDE.md` before
  anything else, and follow it. Everything it says about what this agent is for
  still holds; what differs is what this session may write.
* CLN-W01: Follow the `session-checkouts` skill: check out a path in `/{mount}`
  before you change it, and release it when the change is finished.
* CLN-W02: Draft and test in this workspace, and check out only to install,
  test and commit the finished change.
* CLN-W03: Write nothing but `/{mount}`, this workspace, your own Claude home and
  the inboxes you may post to. Everything else is mounted read-only.
* CLN-R05: Start no session and submit no job. The job spool is read-only here,
  so what you queue runs when a person or the primary starts that agent.
* CLN-W04: Leave to the primary a job, a release and an edit of a project's lock.
  Where the work needs one, write an inbox item for the primary and say in the
  item that it came from this session.
* CLN-R07: Follow the `reader-clone` skill for what you hand to the primary: every
  step of a request these binds allow is yours, and only what they do not allow
  goes to it.

Your own messages arrive in `comms/inbox/` here, which is how the primary
answers you.

## What this session may write

Written by the launcher from the binds it made, so this list is what the
container actually allows rather than what anyone believed it would allow.

<!-- clone-writable: the launcher did not write the list; the inbox of this agent's primary session is `{primary_inbox}` on the host, which is also its path here. -->
"""


def at_the_mount(text: str, mount: str) -> str:
    """The agent's own imports, rewritten to the mount a reader has for them.

    An agent's rule file imports its tiers with lines like `@rules/AGENT_TYPE_RULES.md`
    and `@THIS_AGENTS_RULES.md`, resolved against the folder of the file that holds
    them. A reader's copy sits in the reader's own workspace, where none of those
    paths exists, so a relative import left as it is reaches nothing and the session
    starts without its agent's own rules. Each one is rewritten to the read-only mount
    of the agent's folder, which holds the same files. An absolute import is left
    alone: it already names a path a reader mounts.
    """
    return re.sub(r"(?m)^@(?!/)(\S+)",
                  lambda m: "@/%s/%s" % (mount.strip("/"), m.group(1)), text)


def inherit_fences(ws: pathlib.Path, agent_claude: pathlib.Path, mount: str) -> list:
    """Give the reader every fence its agent's own settings put on a connector.

    A connector such as Dropbox reaches its service over the network, so the binds that
    limit a reader's filesystem never see it, and the one limit is a PreToolUse hook in
    the agent's own `settings.json`. `inbox.py --install` writes the hooks every session
    has and knows nothing of an agent's own, so a reader started without this step held
    the connector with no fence. Each PreToolUse entry whose matcher names a connector
    tool (`mcp__...`) is copied into the reader's settings, with the agent's folder, which
    its command names as `${CLAUDE_PROJECT_DIR:-/workspace}`, rewritten to the mount the
    reader has for it: in a reader that variable is the reader's own workspace, where
    the hook's script does not exist. Returns the commands added; a command already
    present is left alone, so the step is idempotent.
    """
    try:
        theirs = json.loads((agent_claude / "settings.json").read_text())
        theirs = theirs.get("hooks", {}).get("PreToolUse", [])
    except (OSError, ValueError):
        return []
    settings = ws / ".claude" / "settings.json"
    try:
        data = json.loads(settings.read_text())
    except (OSError, ValueError):
        data = {}
    mine = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
    have = {h.get("command") for e in mine for h in e.get("hooks", [])}
    added = []
    for entry in theirs:
        if not str(entry.get("matcher", "")).startswith("mcp__"):
            continue
        hooks = []
        for h in entry.get("hooks", []):
            cmd = h.get("command", "").replace("${CLAUDE_PROJECT_DIR:-/workspace}",
                                               "/" + mount.strip("/"))
            if cmd in have:
                continue
            hooks.append({**h, "command": cmd})
            have.add(cmd)
            added.append(cmd)
        if hooks:
            mine.append({**entry, "hooks": hooks})
    if added:
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps(data, indent=2) + "\n")
    return added


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("setup", type=pathlib.Path)
    ap.add_argument("workspace", type=pathlib.Path)
    ap.add_argument("--name", required=True)
    ap.add_argument("--agent", required=True,
                    help="the agent's short name, as it signs a reply")
    ap.add_argument("--mount", default="meta_agent",
                    help="where the agent's repository is bound in the reader")
    ap.add_argument("--writes", action="store_true",
                    help="this session writes the agent's folder by check-out")
    ap.add_argument("--memory-at", type=pathlib.Path,
                    help="the mount point this session's Claude home needs for "
                         "the primary's memory folder, created here so the "
                         "read-only bind has somewhere to land")
    a = ap.parse_args(argv)

    ws = a.workspace
    (ws / "comms" / "inbox" / "done").mkdir(parents=True, exist_ok=True)
    (ws / ".allow_agent_work").touch()

    # The agent's own rules, inlined rather than pointed at. A session loads the
    # `CLAUDE.md` of the workspace it starts in, and a reader's workspace is its
    # own, so pointing at the real file would leave the rules to a sentence the
    # session might not act on first. Written at every start from the file
    # itself, so the copy cannot drift from what the primary follows.
    own = a.setup / "CLAUDE.md"
    # The primary's inbox by its host path, which is the path a reader has for
    # it: `clone_writable()` binds each inbox at its own host path, because a
    # writable bind inside the read-only mount of the agent's tree is refused.
    # This is only the fallback; the launcher replaces the marker with every
    # path it bound (a reader session of this agent, 2026-10-17).
    rules = (WRITER_RULES if a.writes else RULES).format(agent=a.agent, name=a.name, mount=a.mount.strip("/"),
                         primary_inbox=inbox_dir(workspace_of(a.setup)))
    if own.exists():
        rules += ("\n---\n\n# The agent's own rules, as the primary follows them\n\n"
                  "Copied from this agent's `CLAUDE.md` when this session started.\n"
                  "Everything below holds here too, except that this session writes\n"
                  "only what the rules above allow.\n\n"
                  + at_the_mount(own.read_text(), a.mount))
    else:
        rules += ("\n> This agent's own `CLAUDE.md` was not readable when this\n"
                  "> session started, so the rules above are all you have. Say so\n"
                  "> rather than guessing at the rest.\n")
    (ws / "CLAUDE.md").write_text(rules)

    # What the user has told this agent before. The memory folder is the
    # primary's, bound read-only by the launcher; the directory has to exist in
    # this session's own Claude home for that mount to land.
    if a.memory_at:
        a.memory_at.mkdir(parents=True, exist_ok=True)

    # The same hooks every session of this system has. Written every start:
    # this workspace is generated, so nothing in it is kept by hand.
    r = subprocess.run([sys.executable, str(HERE / "inbox.py"), str(ws),
                        "--install", "--no-outbox"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        return r.returncode

    # The fences the agent's own settings put on a connector, which the installer above
    # does not know about and which no bind can stand in for.
    fenced = inherit_fences(ws, a.setup / ".claude", a.mount)
    if fenced:
        print("fences inherited from the agent's settings: " + ", ".join(fenced))

    # The skills the agent has, linked to the same place its own workspace
    # links them. They are read from the shared collection, which a reader
    # mounts read-only like everything else, so the link resolves unchanged.
    src = (a.setup / "workspace" / ".claude" / "skills"
           if (a.setup / "workspace" / ".claude" / "skills").is_dir()
           else a.setup / ".claude" / "skills")
    dst = ws / ".claude" / "skills"
    dst.mkdir(parents=True, exist_ok=True)
    for link in sorted(src.iterdir()) if src.is_dir() else []:
        target = str(link.resolve()) if not link.is_symlink() else os.readlink(link)
        here = dst / link.name
        if here.is_symlink() and os.readlink(here) == target:
            continue
        if here.is_symlink() or here.exists():
            os.replace(here, dst / (link.name + ".previous"))
        os.symlink(target, here)
    print(f"reader workspace ready: {ws}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
