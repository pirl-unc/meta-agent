#!/usr/bin/env python3
"""Which project handoffs a Meta session still has to upload to Dropbox.

Unattended sessions cannot reach the Dropbox connector, so a session the user
drives uploads the handoffs instead. This tool keeps the record of what was
last uploaded and says what changed since:

    python3 tools/handoff_sync.py --pending        # project<TAB>host path, one per line
    python3 tools/handoff_sync.py --hook           # the session-start notice, or nothing
    python3 tools/handoff_sync.py --mark PROJECT   # record PROJECT's handoff as uploaded

A project is read from docs/projects.yaml; its handoff is <mount>/handoff.md,
and an empty or missing one is never pending. The record is a machine-local
file beside this repository's root, ignored by Git. A handoff its project
manager uploaded itself, from a session the user drives, is not pending either:
the manager writes the digest of what it uploaded to
project_manager/comms/handoff_uploaded.sha256 (the project-handoff skill).
"""
import argparse
import hashlib
import json
import pathlib
import sys

import yaml
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from work_area import mac_without_config, read_yaml  # noqa: E402  '{root}' filled from system/config.yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "docs" / "projects.yaml"
STATE = ROOT / ".handoff_sync.json"
STAMP = "project_manager/comms/handoff_uploaded.sha256"
DROPBOX = "/DSB_Notes/Arc/Claude_Work/Agent_State/Analyses"


def projects(listing=PROJECTS):
    """[(name, handoff path)] for every project the listing names."""
    doc = read_yaml(listing)
    return [(p["name"], pathlib.Path(p["mount"]) / "handoff.md")
            for p in doc.get("projects") or [] if p.get("name") and p.get("mount")]


def digest(path):
    """The handoff's sha256, or None when it is missing, unreadable or empty."""
    try:
        text = path.read_text()
    except OSError:
        return None
    return hashlib.sha256(text.encode()).hexdigest() if text.strip() else None


def stamp(handoff):
    """The digest a project manager recorded when it uploaded this handoff itself,
    from an interactive session (the project-handoff skill), or None."""
    try:
        return (handoff.parent / STAMP).read_text().split()[0]
    except (OSError, IndexError):
        return None


def load(state=STATE):
    try:
        return json.loads(pathlib.Path(state).read_text())
    except (OSError, ValueError):
        return {}


def pending(listing=PROJECTS, state=STATE):
    """[(name, path)] whose handoff differs from what was last uploaded."""
    done = load(state)
    out = []
    for name, path in projects(listing):
        h = digest(path)
        if h and done.get(name) != h and stamp(path) != h:
            out.append((name, path))
    return out


def mark(name, listing=PROJECTS, state=STATE):
    """Record the project's current handoff as uploaded; False if it has none."""
    for n, path in projects(listing):
        if n == name:
            h = digest(path)
            if not h:
                return False
            done = load(state)
            done[name] = h
            pathlib.Path(state).write_text(json.dumps(done, indent=1, sort_keys=True) + "\n")
            return True
    return False


def notice(items):
    if not items:
        return ""
    names = ", ".join(n for n, _ in items)
    return (f"PROJECT HANDOFFS TO UPLOAD TO DROPBOX: {names}.\n"
            f"For each, read its handoff.md (python3 tools/handoff_sync.py --pending gives the paths), "
            f"then in {DROPBOX}/<project>/: create the folder if it is missing, delete the old "
            f"handoff.md if there is one, create handoff.md with the file's text, and run "
            f"python3 tools/handoff_sync.py --mark <project>. Do it before other work, and say in "
            f"the first reply which projects were uploaded.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--pending", action="store_true")
    group.add_argument("--hook", action="store_true")
    group.add_argument("--mark", metavar="PROJECT")
    args = ap.parse_args()
    if args.hook and mac_without_config():
        print("Project handoffs could not be checked. This Mac session cannot read system/config.yaml.")
        return 0
    if args.pending:
        for name, path in pending():
            print(f"{name}\t{path}")
    elif args.hook:
        text = notice(pending())
        if text:
            print(text)
    else:
        if not mark(args.mark):
            sys.exit(f"{args.mark}: no such project, or its handoff.md is empty")
        print(f"marked {args.mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
