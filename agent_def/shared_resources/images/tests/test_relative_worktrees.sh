#!/usr/bin/env bash
# The image's Git keeps a worktree's links relative, which the shared resources need.
#
# A versioned resource is a linked worktree of its own repository, and a container may
# mount it at a different path than the host has it at, so the links between the
# repository and its worktrees have to be relative: `git worktree add --relative-paths`,
# which sets `extensions.relativeWorktrees`. Git first understood that extension in
# 2.48. The cluster's own Git is older and refuses every command in such a repository,
# which is why this runs inside the image.
#
# It makes a repository, adds a worktree with relative links, and reads the extension
# back, rather than looking for the flag in a usage message: `git worktree -h` prints a
# summary that has never named it, so the check that grepped for it there said nothing
# about the image for as long as it existed.
#
#     bash tests/test_relative_worktrees.sh       # outside an image, on any machine
#     bash /opt/agent/test_relative_worktrees.sh  # inside the image, from the checks
set -u

fail=0
probe="$(mktemp -d)"

git init -q "$probe/repo"
git -C "$probe/repo" -c user.email=image@test -c user.name=image \
    commit -q --allow-empty -m probe

if git -C "$probe/repo" worktree add --relative-paths --detach "$probe/wt" HEAD \
        > "$probe/out" 2>&1; then
    echo "ok   git worktree add --relative-paths is accepted"
else
    echo "FAIL git worktree add --relative-paths failed:"
    cat "$probe/out"
    fail=$((fail + 1))
fi

extension="$(git -C "$probe/repo" config --get extensions.relativeWorktrees || true)"
if [ "$extension" = true ]; then
    echo "ok   the repository records extensions.relativeWorktrees"
else
    echo "FAIL extensions.relativeWorktrees is '${extension:-unset}', not true"
    fail=$((fail + 1))
fi

# A worktree reached through its relative link, which is what the resources rely on.
if git -C "$probe/wt" rev-parse --is-inside-work-tree > /dev/null 2>&1; then
    echo "ok   the worktree answers through its relative link"
else
    echo "FAIL the worktree does not answer through its link"
    fail=$((fail + 1))
fi

# Nothing is left behind: a Docker build keeps every byte a layer wrote.
find "$probe" -delete

echo "$fail expectation(s) failed"
exit $fail
