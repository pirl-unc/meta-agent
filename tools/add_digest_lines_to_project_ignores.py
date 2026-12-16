#!/usr/bin/env python3
"""Add the two tracking exceptions for an agent's digests to each project's .gitignore.

Run on a login node, on the host, not in an agent session:

    python3 /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/add_digest_lines_to_project_ignores.py

A project's `.gitignore` sits at the root of its folder, which is bound read-only to
every agent of that project and to the Meta-Agent, so no session can make this change
and three managers answered the item asking for it by saying so (2026-11-10). The two
lines let Git keep what each agent's sessions have read of their own past: one digest
per session and the one roll-up over them, neither of which anything regenerates
(session-digest SDG-W13).

The lines go in before the file's last block, which is written last on purpose so that
the sentinel and the trash folder win over the exceptions above them. A project that
already carries them is left alone, so running this twice changes nothing.

    --root DIR    the folder holding the projects (for the tests)
"""
from __future__ import annotations

import argparse
import pathlib
import sys

ANCHOR = "!/*/digests/**"
BLOCK = """# What each agent's sessions have read of their own past: one page per session and the
# one roll-up over them. Nothing regenerates either (session-digest SDG-W13).
!/*/digests/**
!/*/rollup.md

"""
LAST = "# Last, so these win over the lines above"


def add(path: pathlib.Path) -> str:
    text = path.read_text(encoding="utf-8")
    if ANCHOR in text:
        return "already there"
    if LAST in text:
        head, _, tail = text.partition(LAST)
        text = head + BLOCK + LAST + tail
    else:
        text = text.rstrip("\n") + "\n\n" + BLOCK.rstrip("\n") + "\n"
    path.write_text(text, encoding="utf-8")
    return "added"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/proj/bgvincentlab/users/dbortone/"
                                     "agent_work/analyses")
    a = ap.parse_args(argv)
    found = sorted(pathlib.Path(a.root).glob("*/.gitignore"))
    if not found:
        print(f"no project .gitignore under {a.root}", file=sys.stderr)
        return 1
    for path in found:
        print(f"{add(path):13} {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
