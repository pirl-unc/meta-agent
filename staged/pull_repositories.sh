#!/bin/bash
# Brings down every repository of this tree that is behind its GitHub remote, by
# fetching and fast-forwarding the branch each one has checked out. The mirror of
# push_repositories.sh beside it: that one sends what is ahead, this one takes what is
# behind, and neither ever rewrites history in a shared repository.
#
# What it refuses to do, and why. A repository with commits on both sides is reported
# and left alone: joining them is a merge commit, which belongs to a session that can
# say what the two sides touched and whether any file was touched by both, not to a
# script. A repository whose working tree holds a change the incoming commits would
# overwrite is left alone too, by Git's own check, and what Git said is printed.
#
# **On a login node:** on the host, not in an agent session. An agent image carries no
# ssh, so a container cannot reach GitHub at all. It prints one line per repository and
# ends with the count brought down.
#
# Takes no argument. ROOT overrides where the tree is, RAFT the RAFT assistant's folder.
set -uo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}
RAFT=${RAFT:-/vast/som/bgvincentlab/users/dbortone/raft_assistant_agent}

pulled=0
pull_one() {                           # $1 the repository's folder
    local r=$1 name branch ahead behind out
    name=$(basename "$r")
    [ -d "$r/.git" ] || { echo "skipped    $name (not a repository)"; return; }
    if ! git -C "$r" remote get-url origin >/dev/null 2>&1; then
        echo "no remote  $name"
        return
    fi
    branch=$(git -C "$r" rev-parse --abbrev-ref HEAD)
    if ! git -C "$r" fetch --quiet origin 2>/dev/null; then
        echo "FETCH FAILED  $name: leaving it alone"
        return
    fi
    ahead=$(git -C "$r" rev-list --count "origin/$branch..HEAD" 2>/dev/null || echo 0)
    behind=$(git -C "$r" rev-list --count "HEAD..origin/$branch" 2>/dev/null || echo 0)
    if [ "$behind" -eq 0 ]; then
        echo "up to date $name ($branch): $ahead commit(s) here to push"
        return
    fi
    if [ "$ahead" -gt 0 ]; then
        echo "DIVERGED   $name ($branch): $behind commit(s) on the remote and $ahead"\
             "here. A session merges it, so that what both sides touched is read first."
        return
    fi
    if out=$(git -C "$r" merge --ff-only --quiet "origin/$branch" 2>&1); then
        echo "pulled     $name ($branch): $behind commit(s)"
        pulled=$((pulled + 1))
    else
        echo "MERGE REFUSED  $name ($branch): $behind commit(s) still on the remote."\
             "Git said: $(printf '%s' "$out" | head -1)"
    fi
}

pull_one "$ROOT/meta"
pull_one "$ROOT/analysis_agent_def"
for p in "$ROOT"/analyses/*/; do
    pull_one "${p%/}"
done
pull_one "$RAFT"

echo "$pulled repository(ies) brought down"
