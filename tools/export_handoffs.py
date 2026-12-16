#!/usr/bin/env python3
"""Mirror each project's handoff.md into one export folder, and
push that folder to the user's Dropbox when rclone is set up.

Runs on the host, from the job system's periodic pass. Each non-empty
analyses/<project>/handoff.md is copied to
<export>/Analyses/<project>/handoff.md, named by the project folder itself
so every vault folder carries the full project name and no handoff can
land in another project's folder, whatever its frontmatter says. A file is
rewritten only when its content changed, so the push moves nothing when
nothing moved.

The push runs only when an rclone binary and a `dropbox:` remote both
exist; until then the export folder is still kept current, so a machine
that mounts Dropbox itself can mirror that one folder instead.
"""

import argparse
import pathlib
import shutil
import subprocess
import sys


def export(tree, dest, source="analyses", into="Analyses"):
    """Copy changed handoffs under dest/<into>/; return the names written.

    `source` is the folder of projects under the tree and `into` the folder they land
    in. The analysis projects are the default; a machine that holds another domain's
    projects names its own pair, so one tool serves every layout.
    """
    written = []
    analyses = tree / source
    if not analyses.is_dir():
        return written
    for project in sorted(p for p in analyses.iterdir() if p.is_dir()):
        handoff = project / "handoff.md"
        if not handoff.is_file():
            continue
        text = handoff.read_text()
        if not text.strip():
            continue
        target = dest / into / project.name / "handoff.md"
        if target.is_file() and target.read_text() == text:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        written.append(project.name)
    return written


def find_rclone(tree):
    """rclone from PATH, or the copy kept in the machine's system tools."""
    path = shutil.which("rclone")
    if path:
        return path
    kept = tree / "system" / "tools" / "rclone"
    if kept.is_file():
        return str(kept)
    return None


def push(rclone, dest, remote):
    """Mirror the export folder to the remote; return rclone's exit code."""
    result = subprocess.run(
        [rclone, "copy", "--quiet", str(dest), remote],
        capture_output=True, text=True)
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
    return result.returncode


def main():
    here = pathlib.Path(__file__).resolve()
    default_tree = here.parent.parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", type=pathlib.Path, default=default_tree,
                        help="the agent_work folder (default: two above this script)")
    parser.add_argument("--dest", type=pathlib.Path, default=None,
                        help="export folder (default: <tree>/system/handoff_export)")
    parser.add_argument("--remote", default="dropbox:DSB_Notes/Arc/Claude_Work/Agent_State",
                        help="rclone destination; empty string stages only")
    parser.add_argument("--from", dest="source", default="analyses", metavar="FOLDER",
                        help="the folder of projects under the tree (default: analyses)")
    parser.add_argument("--into", default="Analyses", metavar="FOLDER",
                        help="the folder they land in under the export (default: "
                             "Analyses)")
    args = parser.parse_args()
    dest = args.dest or args.tree / "system" / "handoff_export"

    written = export(args.tree, dest, args.source, args.into)
    for name in written:
        print(f"updated {name}")
    if not args.remote:
        return 0
    rclone = find_rclone(args.tree)
    if rclone is None:
        print("staged only, nothing pushed: no rclone on PATH and no "
              f"{args.tree}/system/tools/rclone")
        return 0
    config = subprocess.run([rclone, "listremotes"],
                            capture_output=True, text=True)
    remote_name = args.remote.split(":", 1)[0] + ":"
    if remote_name not in config.stdout.split():
        print(f"staged only, nothing pushed: no '{remote_name}' remote is "
              "signed in (rclone config create)")
        return 0
    return push(rclone, dest, args.remote)


if __name__ == "__main__":
    sys.exit(main())
