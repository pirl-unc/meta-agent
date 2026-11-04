#!/usr/bin/env python3
"""Turn the phone pushes on in every agent's Claude home.

    push_settings.py [--homes DIR] [--dry-run]

A session's push reaches the phone only when its own Claude home has both settings on:
`agentPushNotifEnabled`, which the app calls "Push when Claude decides", and
`inputNeededNotifEnabled`, "Push when actions required". The user turns them on with
`/config` in a session, which writes that session's home alone, so an agent whose home
was never opened that way pushes into nothing while reporting that it asked.

Every home in the tree gets both, and a home with no `settings.json` gets one holding
them. Nothing else in a home is touched: the file is read, the two keys are set, and it
is written back with its own formatting, so a home's model, theme and auto-mode notes
stay as they are.

The rule that makes a session call for a push at all is `GEN-S02` in
`meta/agent_def/shared_resources/rules/ALL_AGENT_RULES.md`; this is the half of it that lives in the
machine rather than in a rule file.
"""
import argparse
import json
import pathlib
import sys

KEYS = ("agentPushNotifEnabled", "inputNeededNotifEnabled")
HOMES = pathlib.Path("/proj/bgvincentlab/users/dbortone/agent_work/system/homes")


def settings_of(home: pathlib.Path) -> pathlib.Path:
    return home / ".claude" / "settings.json"


def update(home: pathlib.Path, dry_run: bool = False):
    """(what changed, what it says now) for one home."""
    path = settings_of(home)
    if path.is_file():
        try:
            doc = json.loads(path.read_text())
        except (OSError, ValueError) as e:
            return f"unreadable, left alone: {e}", None
        if not isinstance(doc, dict):
            return "settings.json is not an object, left alone", None
    else:
        doc = {}
    missing = [k for k in KEYS if doc.get(k) is not True]
    if not missing:
        return None, doc
    if not dry_run:
        doc.update({k: True for k in KEYS})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, indent=2) + "\n")
    return ("would set " if dry_run else "set ") + ", ".join(missing), doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--homes", type=pathlib.Path, default=HOMES,
                    help=f"the folder of Claude homes, {HOMES} by default")
    ap.add_argument("--dry-run", action="store_true", help="say what would change and change nothing")
    a = ap.parse_args(argv)
    if not a.homes.is_dir():
        sys.stderr.write(f"push_settings: no such folder: {a.homes}\n")
        return 64
    changed = 0
    for home in sorted(d for d in a.homes.iterdir() if d.is_dir()):
        what, _ = update(home, a.dry_run)
        if what:
            changed += 1
            print(f"{home.name}: {what}")
    print(f"\n{changed} home(s) changed of {sum(1 for d in a.homes.iterdir() if d.is_dir())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
