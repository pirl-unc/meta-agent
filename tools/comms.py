#!/usr/bin/env python3
"""Where an agent's channels live, for every tool that writes or reads one.

Each agent keeps one folder of channels in its writable workspace:

    comms/
      inbox/            work for this agent, with its decisions already made
        done/
      outbox/           what this agent needs judged (absent for the Meta-Agent, D-84)
        resolved/
      clones/
        <name>/         one folder per session slot of that agent
          claim.yaml    who holds the slot, and the home its activity is read from
          inbox/        messages for that session alone
      NOTES.md          the user's, read the moment a session would otherwise stop
      NOTES.done.md

The folder was called `meta_comms/` until 2026-10-17, when the name became wrong:
a project manager writes items into its project's agents, so a folder named after
the Meta-Agent held another agent's work. The channels are named by direction
instead, and each item says who it is from.

Every tool resolves the folder through `comms_dir()`, which prefers the new name
and falls back to the old one, so an agent that has not been moved yet keeps
working. `inbox.py <workspace> --migrate` moves one agent and rewrites its hooks.
"""
import pathlib

NEW = "comms"
OLD = "meta_comms"


def comms_dir(ws) -> pathlib.Path:
    """The agent's channel folder: `comms/`, or `meta_comms/` until it moves."""
    ws = pathlib.Path(ws)
    if (ws / NEW).is_dir():
        return ws / NEW
    if (ws / OLD).is_dir():
        return ws / OLD
    return ws / NEW            # a new agent is created under the new name


def inbox_dir(ws) -> pathlib.Path:
    return comms_dir(ws) / "inbox"


def outbox_dir(ws) -> pathlib.Path:
    return comms_dir(ws) / "outbox"


def clones_dir(ws) -> pathlib.Path:
    return comms_dir(ws) / "clones"


def notes_path(ws) -> pathlib.Path:
    return comms_dir(ws) / "NOTES.md"


def notes_done_path(ws) -> pathlib.Path:
    return comms_dir(ws) / "NOTES.done.md"


# The shell and the Python the hooks are generated from. A hook runs inside the
# container, where the workspace is always /workspace, and it resolves the name
# at run time so that moving an agent's folder does not need its hooks rewritten
# in the same breath.
SH_RESOLVE = ('C=/workspace/%s; [ -d "$C" ] || C=/workspace/%s' % (NEW, OLD))
PY_RESOLVE = (
    'COMMS = "/workspace/%s" if os.path.isdir("/workspace/%s") '
    'else "/workspace/%s"' % (NEW, NEW, OLD))


def glob_patterns(kind: str) -> list:
    """The globs that find one channel across every agent under a root.

    Both names, because the agents move one at a time. `kind` is "inbox",
    "outbox" or "clones".
    """
    out = []
    for folder in (NEW, OLD):
        out += [f"*/workspace/{folder}/{kind}", f"*/*/workspace/{folder}/{kind}",
                f"*/{folder}/{kind}", f"*/*/{folder}/{kind}"]
    return out
