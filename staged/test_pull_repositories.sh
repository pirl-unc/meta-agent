#!/bin/bash
# Self-test for pull_repositories.sh, against local repositories rather than GitHub.
#
# Every case below uses a bare repository on disk as the remote, so the whole script
# runs here, in a container with no ssh: what GitHub adds is the transport, and the
# decisions this pins are the ones made after the fetch. The five states a repository
# can be in are each built and read back.
#
#     bash /workspace/staged/test_pull_repositories.sh
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$HERE/pull_repositories.sh"
FAILED=0
ok()   { echo "ok    $1"; }
fail() { echo "FAIL  $1${2:+: $2}"; FAILED=$((FAILED + 1)); }
has()  { case "$2" in *"$3"*) ok "$1" ;; *) fail "$1" "$2" ;; esac; }

T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com

# A bare remote with one commit, and a clone of it; $1 names both.
make_pair() {
    local n=$1
    git init -q --bare "$T/remotes/$n.git"
    git clone -q "$T/remotes/$n.git" "$T/work/$n" 2>/dev/null
    printf 'one\n' > "$T/work/$n/file.txt"
    git -C "$T/work/$n" add file.txt
    git -C "$T/work/$n" commit -qm "first"
    git -C "$T/work/$n" push -q origin HEAD:refs/heads/master
    git -C "$T/work/$n" branch -q -M master
    git -C "$T/work/$n" branch -q --set-upstream-to=origin/master master 2>/dev/null
}

# A commit on the remote that the clone does not have, made through a second clone.
commit_on_remote() {
    local n=$1 text=$2
    rm -rf "$T/other"
    git clone -q "$T/remotes/$n.git" "$T/other"
    printf '%s\n' "$text" > "$T/other/from_the_remote.txt"
    git -C "$T/other" add from_the_remote.txt
    git -C "$T/other" commit -qm "a commit from elsewhere"
    git -C "$T/other" push -q origin HEAD:master
}

mkdir -p "$T/remotes" "$T/work" "$T/root/analyses"

# 1. behind: one commit on the remote, none here, a clean working tree.
make_pair behind
commit_on_remote behind "arrived"
mv "$T/work/behind" "$T/root/meta"

# 2. diverged: a commit on each side.
make_pair diverged
commit_on_remote diverged "arrived"
printf 'mine\n' > "$T/work/diverged/mine.txt"
git -C "$T/work/diverged" add mine.txt
git -C "$T/work/diverged" commit -qm "a commit of my own"
mv "$T/work/diverged" "$T/root/analysis_agent_def"

# 3. up to date, with one commit of its own waiting to be pushed.
make_pair level
printf 'mine\n' > "$T/work/level/mine.txt"
git -C "$T/work/level" add mine.txt
git -C "$T/work/level" commit -qm "a commit of my own"
mv "$T/work/level" "$T/root/analyses/level"

# 4. behind, and the working tree holds a change the incoming commit would overwrite.
make_pair dirty
commit_on_remote dirty "arrived"
printf 'uncommitted\n' > "$T/work/dirty/from_the_remote.txt"
mv "$T/work/dirty" "$T/root/analyses/dirty"

# 5. a repository with no remote, and a folder that is not a repository at all.
git init -q "$T/root/analyses/no_remote"
printf 'x\n' > "$T/root/analyses/no_remote/file.txt"
git -C "$T/root/analyses/no_remote" add file.txt
git -C "$T/root/analyses/no_remote" commit -qm "first"
mkdir -p "$T/root/analyses/not_a_repo"

out="$(ROOT="$T/root" RAFT="$T/root/analyses/not_a_repo" bash "$SCRIPT" 2>&1)"

has "a clone behind its remote is brought down" "$out" "pulled     meta (master): 1 commit(s)"
[ -f "$T/root/meta/from_the_remote.txt" ] \
    && ok "and the file the remote added is in the working tree" \
    || fail "the merged file is not there"
has "a clone with commits on both sides is left to a session" "$out" "DIVERGED   analysis_agent_def"
[ ! -f "$T/root/analysis_agent_def/from_the_remote.txt" ] \
    && ok "and nothing of the remote's is merged into it" \
    || fail "the diverged clone was merged anyway"
has "a clone level with its remote says how many it has to push" "$out" \
    "up to date level (master): 1 commit(s) here to push"
has "a clone whose working tree is in the way is refused by Git's own check" "$out" \
    "MERGE REFUSED  dirty (master)"
has "and what Git said is printed" "$out" "Git said:"
printf 'uncommitted\n' | cmp -s - "$T/root/analyses/dirty/from_the_remote.txt" \
    && ok "and the uncommitted work is untouched" \
    || fail "the uncommitted file was overwritten"
has "a repository with no remote is named and left alone" "$out" "no remote  no_remote"
has "a folder that is not a repository is named and left alone" "$out" \
    "skipped    not_a_repo (not a repository)"
has "the count at the end is of what was brought down" "$out" "1 repository(ies) brought down"

# The branch each repository has checked out, not a branch named in the script.
git -C "$T/root/meta" branch -q -m master main 2>/dev/null
git -C "$T/root/meta" branch -q --set-upstream-to=origin/master main 2>/dev/null
commit_on_remote behind "arrived again"
git -C "$T/root/meta" fetch -q origin 'refs/heads/master:refs/remotes/origin/main' 2>/dev/null
out="$(ROOT="$T/root" RAFT="$T/root/analyses/not_a_repo" bash "$SCRIPT" 2>&1)"
has "the branch the clone has checked out is the one compared" "$out" "meta (main)"

echo
[ "$FAILED" -eq 0 ] && echo "every check passed" || echo "$FAILED check(s) failed"
exit $((FAILED > 0))
