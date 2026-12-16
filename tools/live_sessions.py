#!/usr/bin/env python3
"""List agent sessions on this host that may be running right now.

Every agent setup keeps its runtime state in a claude_home/ directory. A live
session has a claude_home/.claude/sessions/<pid>.json with a status and an
updatedAt time, and writes its transcript
(claude_home/.claude/projects/<slug>/<sessionId>.jsonl) on every tool call.
The Meta-Agent runs this before removing a worktree, editing a project's rule
files, or rebuilding an image that a running container may be using.

Usage: live_sessions.py [--root /managed] [--minutes 30]
Exit status 1 when any session looks live within the window.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import yaml
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from work_area import read_yaml  # noqa: E402  '{root}' filled from system/config.yaml

COMPONENTS = Path(__file__).resolve().parents[1] / "docs" / "components.yaml"
PROJECTS = Path(__file__).resolve().parents[1] / "docs" / "projects.yaml"


def find_homes(root, components=COMPONENTS, projects=PROJECTS):
    """[(what to call it, its Claude home)] for every agent whose state this host keeps.

    An agent of the older layout keeps its home inside its setup, as `claude_home/`. A
    tree built in the one-folder-per-agent layout keeps every home together in its
    machine folder instead, so no setup holds one and globbing for `claude_home` finds
    none of them: `layout_homes` in docs/projects.yaml names those directories, and each
    child of one is an agent's home.

    A session that is not its agent's primary writes a home of its own, in its slot
    folder rather than the machine folder (ARC-CM19), so those are collected too: a
    reader binds the shared resources and a project read-only, and a change to anything
    it holds open is the change META-V03 refuses.
    """
    out = [(setup, setup / "claude_home") for setup in find_setups(root, components)]
    try:
        doc = read_yaml(projects)
    except (OSError, ValueError, yaml.YAMLError):
        doc = {}
    for directory in doc.get("layout_homes") or []:
        d = Path(directory)
        if not d.is_dir():
            continue
        for home in sorted(x for x in d.iterdir() if x.is_dir()):
            out.append((home, home))
    for home in sorted(slot_homes(doc)):
        out.append((home.parent, home))
    return out


def label(setup):
    """What to call an agent whose home this is, for a row or a listing.

    A reader session's folder is `<agent folder>/comms/clones/<slot>`, so its last part
    is the slot's name and the same slot name is used under every agent: taking the last
    part alone filed every reader's rows under one name, and taking the home's folder
    filed them under `claude_home`. A reader is named for its agent and its slot, and
    every other setup for its own folder."""
    setup = Path(setup)
    parts = setup.parts
    if len(parts) > 3 and parts[-2] == "clones" and parts[-3] == "comms":
        return f"{parts[-4]} ({setup.name})"
    return setup.name


def slot_homes(projects_doc):
    """Every reader session's own Claude home: `comms/clones/<slot>/claude_home` under an
    agent's folder. The agents live under each project in `projects`, and beside those
    projects for the agents that belong to none, so both are searched two levels deep."""
    roots = []
    for entry in projects_doc.get("projects") or []:
        mount = entry.get("mount") or entry.get("host")
        if mount:
            roots.append(Path(mount))
            if Path(mount).parent.parent.is_dir():
                roots.append(Path(mount).parent.parent)
    found = set()
    for r in roots:
        if not r.is_dir():
            continue
        for pattern in ("*/comms/clones/*/claude_home", "*/*/comms/clones/*/claude_home"):
            found.update(p for p in r.glob(pattern) if p.is_dir())
    return found


def find_setups(root, components=COMPONENTS):
    """Every agent setup that keeps a Claude home: the ones under `root`, and every
    location `docs/components.yaml` names. Globbing one root missed the three setups
    bound outside it — the Presenter, the RAFT assistant and the Gamer Agent — so this
    tool reported "nothing live" while one of them was running (D-189)."""
    found = sorted(p.parent for p in root.glob("*/claude_home")) + sorted(
        p.parent for p in root.glob("*/*/claude_home")
    )
    for setup in component_setups(components, root):
        if (setup / "claude_home").is_dir() and setup not in found:
            found.append(setup)
    return sorted(set(found))


def component_setups(components, root):
    """The setup directory of every component the architecture defines: absolute as
    given, else under `root` (docs/components.yaml says which)."""
    try:
        doc = yaml.safe_load(Path(components).read_text()) or {}
    except (OSError, ValueError, yaml.YAMLError):
        return []
    out = []
    for c in doc.get("components") or []:
        s = c.get("setup")
        if not s:
            continue
        p = Path(s)
        base = p if p.is_absolute() else Path(root) / s
        # `projects` names a directory of setups, one per project.
        out.extend(sorted(x for x in base.iterdir() if x.is_dir()) if base.is_dir()
                   and not (base / "claude_home").is_dir() else [base])
    return out


def sessions(setup, home=None):
    """Every session file in that agent's Claude home, wherever the home is."""
    home = (setup / "claude_home") if home is None else Path(home)
    sdir = home / ".claude" / "sessions"
    for f in sorted(sdir.glob("*.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        sid = d.get("sessionId", "")
        transcripts = list((home / ".claude" / "projects").glob(f"*/{sid}.jsonl"))
        tmtime = max((t.stat().st_mtime for t in transcripts), default=None)
        yield {
            "setup": setup,
            "pid": d.get("pid"),
            "status": d.get("status", "?"),
            "updated": d.get("updatedAt", 0) / 1000,
            "transcript_mtime": tmtime,
            "session": sid[:8],
        }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default="/managed")
    ap.add_argument("--minutes", type=float, default=30, help="activity window")
    ap.add_argument("--components", default=str(COMPONENTS),
                    help="the components file naming the setups and the trees to read; "
                         "a caller testing against a fixture passes its own, so that "
                         "this host's own live sessions do not answer for it")
    ap.add_argument("--projects", default=str(PROJECTS),
                    help="the projects file naming where a tree keeps its Claude homes")
    args = ap.parse_args()
    now = time.time()
    live = 0
    for setup, home in find_homes(Path(args.root), Path(args.components), Path(args.projects)):
        for s in sessions(setup, home):
            last = max(filter(None, [s["updated"], s["transcript_mtime"]]), default=0)
            age = (now - last) / 60
            flag = "LIVE" if age <= args.minutes else "old "
            live += flag == "LIVE"
            print(
                f"{flag}  {s['setup']}  pid {s['pid']}  {s['status']:<5}  "
                f"session {s['session']}  last activity {age:6.1f} min ago"
            )
    if live:
        print(f"\n{live} session(s) active in the last {args.minutes:g} min. "
              "Do not remove or replace anything their containers bind.")
    return 1 if live else 0


if __name__ == "__main__":
    sys.exit(main())
