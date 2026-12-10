#!/bin/bash
# Pushes every repository of this tree that is ahead of its GitHub remote. Nothing here
# writes a working tree: it fetches, compares, and pushes the branch each repository has
# checked out. A repository with no remote, or one that is behind its remote, is reported
# and left alone, because a push that is not a fast-forward is refused by the remote and
# history is never rewritten in a shared repository.
#
# This one only sends. What brings down what another machine pushed is
# pull_repositories.sh beside it, and four turns of the user's time went on this script
# being handed over for that job.
#
# **On a login node:** on the host, not in an agent session. An agent image carries no
# ssh, so a container cannot reach GitHub at all. It prints one line per repository and
# ends with the count pushed.
#
# Takes no argument. ROOT overrides where the tree is.
set -uo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}
RAFT=${RAFT:-/vast/som/bgvincentlab/users/dbortone/raft_assistant_agent}

pushed=0
push_one() {                           # $1 the repository's folder
    local r=$1 name branch ahead behind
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
    if [ "$behind" -gt 0 ]; then
        echo "BEHIND     $name ($branch): $behind commit(s) on the remote this"\
             "clone does not have, $ahead here. Merge or rebase it yourself first."
        return
    fi
    if [ "$ahead" -eq 0 ]; then
        echo "up to date $name ($branch)"
        return
    fi
    if git -C "$r" push --quiet origin "$branch"; then
        echo "pushed     $name ($branch): $ahead commit(s)"
        pushed=$((pushed + 1))
    else
        echo "PUSH FAILED  $name ($branch): $ahead commit(s) still here"
    fi
}

push_one "$ROOT/meta"
push_one "$ROOT/analysis_agent_def"
for p in "$ROOT"/analyses/*/; do
    push_one "${p%/}"
done
push_one "$RAFT"

echo "$pushed repository(ies) pushed"
