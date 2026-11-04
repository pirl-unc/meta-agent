#!/usr/bin/env python3
"""Point this agent's records at the archived copy of the pre-tree layout.

The five folders of the layout that ran before the one-folder-per-agent tree
(`analyses/`, `auditing_agents/`, `project_managers/`, `presenter_agent/` and
`meta_agent/`) are archived by renaming them into one folder, which
`tools/archive_old_layout.sh` does on the host. This rewrites the host side of
every record here that names them, and nothing else: the container paths stay as
they are, so every tool, document and bind that uses `/managed/projects/...`,
`/managed/auditing_agents` or `/meta_agent` keeps working.

    python3 tools/repoint_old_layout.py --archive <folder> [--dry-run]

The Resource Audit's rows for those agents' session records are removed rather
than repointed, which is what the note above them in `agent_registry.yaml` says
happens when the layout is archived. Every other path is repointed.

It refuses unless every rewritten host path exists, so it cannot leave a bind
whose source is missing: Apptainer fails such a start.
"""
import argparse
import pathlib
import re
import sys

OLD_PARENT = "/proj/bgvincentlab/users/dbortone"
FOLDERS = ("analyses", "auditing_agents", "project_managers", "presenter_agent", "meta_agent")
FILES = ("agent_registry.yaml", "docs/projects.yaml", "docs/agent_registry.md")


# A row the Resource Audit reads one older agent's session records through, which goes
# with the archive rather than following it (the note above those rows in the registry).
SESSION_ROW = re.compile(r"^\s*- \{at: /agents/[A-Za-z0-9_]+/sessions,\s*from: "
                         + re.escape(OLD_PARENT) + r"/[^,]+,\s*mode: ro\}\s*$")


def rewrite(text, archive):
    """Every <old parent>/<folder> becomes <archive>/<folder>, folder names kept.

    Returns the new text, how many paths were repointed, and the rows dropped."""
    kept, dropped = [], []
    for line in text.splitlines(keepends=True):
        if SESSION_ROW.match(line.rstrip("\n")):
            dropped.append(line.strip())
        else:
            kept.append(line)
    out, hits = "".join(kept), 0
    for folder in FOLDERS:
        old = f"{OLD_PARENT}/{folder}"
        new = f"{archive}/{folder}"
        # Only a path, never a longer word: agent_work/ and archive/ are not touched,
        # and a path already pointing at the archive is left alone.
        pattern = re.compile(re.escape(old) + r"(?=[/\s\"',:]|$)", re.MULTILINE)
        out, n = pattern.subn(new, out)
        hits += n
    return out, hits, dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True,
                    help="the folder the five now sit in, e.g. "
                         f"{OLD_PARENT}/archive/pre_tree_layout")
    ap.add_argument("--tree", default=str(pathlib.Path(__file__).resolve().parent.parent),
                    help="this agent's repository (default: the one holding this file)")
    ap.add_argument("--dry-run", action="store_true", help="say what would change and write nothing")
    a = ap.parse_args()

    archive = a.archive.rstrip("/")
    missing = [f"{archive}/{f}" for f in FOLDERS if not pathlib.Path(f"{archive}/{f}").exists()]
    if missing and not a.dry_run:
        print("not rewriting: these are not there yet, so a start would fail on them:", file=sys.stderr)
        for m in missing:
            print(f"  {m}", file=sys.stderr)
        return 2
    for m in missing:
        print(f"note: {archive} does not hold {pathlib.Path(m).name} yet")

    tree = pathlib.Path(a.tree)
    changed = 0
    for name in FILES:
        p = tree / name
        if not p.exists():
            print(f"{name}: not here", file=sys.stderr)
            return 2
        text = p.read_text()
        new, hits, dropped = rewrite(text, archive)
        if hits == 0 and not dropped:
            print(f"{name}: nothing to repoint")
            continue
        changed += hits
        suffix = " (dry run)" if a.dry_run else ""
        print(f"{name}: {hits} path(s) repointed, {len(dropped)} row(s) dropped{suffix}")
        for row in dropped:
            print(f"    dropped: {row}")
        if not a.dry_run:
            p.write_text(new)
    print(f"{changed} path(s) in all")
    return 0


if __name__ == "__main__":
    sys.exit(main())
