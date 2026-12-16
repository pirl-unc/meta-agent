#!/usr/bin/env bash
# Archive the layout that ran before the one-folder-per-agent tree: rename its five
# folders into one archive folder, leave a symlink where each stood so nothing that
# still names the old path breaks, repoint this agent's records, and commit them.
#
# ON A LOGIN NODE, on the host and not in an agent session:
#
#     bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/tools/archive_old_layout.sh
#
# It prints every live session first and refuses while a Meta-Agent session is open,
# because that session binds all five folders (META-V03). End that session, run this,
# then start the agent again.
#
# The five folders and the archive sit in one directory, so each move is a rename: no
# bytes are copied, 265 GB stays where it is, and `mv` back undoes it.
#
# The symlinks keep the job system's site.yaml working, which still names the old paths
# for the periodic passes, the older agents' setups and Loki's older run copies. Once
# that file is repointed and released, this removes them:
#
#     bash .../archive_old_layout.sh --unlink
#
# PARENT, TREE and ARCHIVE can be set in the environment to rehearse this somewhere else.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PARENT=${PARENT:-$(cd "$HERE/../../.." && pwd)}
TREE=${TREE:-$PARENT/agent_work/meta}
ARCHIVE=${ARCHIVE:-$PARENT/archive/pre_tree_layout}
FOLDERS=(analyses auditing_agents project_managers presenter_agent meta_agent)

if [ "${1:-}" = --unlink ]; then
    for f in "${FOLDERS[@]}"; do
        if [ -L "$PARENT/$f" ]; then
            rm "$PARENT/$f"
            echo "removed the link $PARENT/$f"
        elif [ -e "$PARENT/$f" ]; then
            echo "$PARENT/$f is still there and is not a link, so it is left alone"
        else
            echo "nothing at $PARENT/$f: its link is already gone"
        fi
    done
    exit 0
fi

# META-V03: read every live row in the same command as the change. The tool needs
# PyYAML, which a login node's python3 may not carry, and on 2026-10-30 this guard let a
# run through while a session was open because the tool printed nothing. So the refusal
# rests on a check that needs nothing but the filesystem, and it refuses when it cannot
# tell.
echo "== sessions that look live"
python3 "$TREE/tools/live_sessions.py" \
    || echo "(live_sessions.py could not run here; the check below does not need it)"
echo
SESSIONS=${SESSIONS:-$PARENT/agent_work/system/homes/meta/.claude/sessions}
if [ ! -d "$SESSIONS" ]; then
    echo "$SESSIONS is not there, so whether a Meta-Agent session is open cannot be told" >&2
    exit 1
fi
if find "$SESSIONS" -maxdepth 1 -name '*.json' -newermt '-30 minutes' | grep -q .; then
    echo "A Meta-Agent session wrote its record in the last 30 minutes, and such a" >&2
    echo "session binds all five folders. End it and run this again." >&2
    exit 1
fi

mkdir -p "$ARCHIVE"
for f in "${FOLDERS[@]}"; do
    src="$PARENT/$f"
    if [ -L "$src" ]; then
        echo "$f is already a link, so it has been archived"
        continue
    fi
    if [ ! -d "$src" ]; then
        echo "$src is not a directory; nothing here to archive" >&2
        exit 1
    fi
    if [ -e "$ARCHIVE/$f" ]; then
        echo "$ARCHIVE/$f exists already; not moving $f onto it" >&2
        exit 1
    fi
    mv "$src" "$ARCHIVE/$f"
    ln -s "$ARCHIVE/$f" "$src"
    echo "archived $f, and left a link where it stood"
done

echo
python3 "$TREE/tools/repoint_old_layout.py" --archive "$ARCHIVE"
git -C "$TREE" add agent_registry.yaml docs/projects.yaml docs/agent_registry.md
if git -C "$TREE" diff --cached --quiet; then
    echo "the records already pointed at the archive; nothing to commit"
else
    git -C "$TREE" commit -q -m "The older layout is archived, and this agent's records point at it

Its five folders were renamed into $ARCHIVE, with a symlink left where each stood
until the job system's site.yaml is repointed and released.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
    echo "committed the repointed records in $TREE"
fi

cat <<NEXT

Done. What is left, in order:
  1. The job system's site.yaml still names the old paths (the periodic passes, the
     older agents' setups, Loki's older run copies). The Meta-Agent repoints it in
     the source folder and raises VERSION; you run \`bash release\` in the jobs folder.
  2. Then: bash $0 --unlink
NEXT
