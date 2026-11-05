#!/usr/bin/env bash
# Exercise the folded-layout release of the job system in a simulated repository.
#
# IN AN AGENT SESSION: bash test_release_from_one_folder.sh
#
# It builds a repository that holds the job system as one folder, releases twice, and
# checks what each release refuses and what it writes. It touches nothing real: the
# source it copies is the committed content of the job system's proposed/ folder.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPT="$HERE/../tools/release.sh"
SRC="$(cd "$HERE/.." && pwd)"          # this source folder, copied into the simulated layout
pass=0; fail=0
ok()   { printf 'ok    %s\n' "$1"; pass=$((pass+1)); }
bad()  { printf 'FAIL  %s\n' "$1"; fail=$((fail+1)); }
check() { if [[ "$2" == "$3" ]]; then ok "$1"; else bad "$1 (got '$2', wanted '$3')"; fi; }

TMP="$(mktemp -d)"
TOP="$TMP/top"
JOBS="$TOP/agent_def/shared_resources/jobs"
mkdir -p "$JOBS/versions" "$JOBS/spool"
cp -a "$SRC" "$JOBS/repo"
cp "$SRC/../site.yaml" "$JOBS/repo/site.yaml" 2>/dev/null || cp "$JOBS/repo/site.example.yaml" "$JOBS/repo/site.yaml"
python3 - "$JOBS/repo" <<'PY'
import os, shutil, sys
repo = sys.argv[1]
shutil.rmtree(os.path.join(repo, ".git"), ignore_errors=True)
for root, dirs, files in os.walk(repo):
    for d in list(dirs):
        if d == "__pycache__":
            shutil.rmtree(os.path.join(root, d), ignore_errors=True)
            dirs.remove(d)
PY
echo "0.9.0" > "$JOBS/repo/VERSION"
git -C "$TOP" init -q
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "the job system as one folder"

run() { bash "$SCRIPT" --jobs "$JOBS" --yes "$@" > "$TMP/out.txt" 2>&1; echo $?; }

# 1. The first release from the folder.
rc="$(run)"
check "the first release succeeds" "$rc" 0
check "it exported the committed source" "$(test -f "$JOBS/versions/v0.9.0/jobs.py" && echo yes)" yes
check "versions/current points at it" "$(readlink "$JOBS/versions/current")" v0.9.0
check "RELEASE_COMMIT names the commit" "$(cat "$JOBS/versions/v0.9.0/RELEASE_COMMIT")" "$(git -C "$TOP" rev-parse HEAD)"
check "the tag names the resource and the version" "$(git -C "$TOP" tag --list)" jobs-v0.9.0
check "the release symlink points into the released copy" "$(readlink "$JOBS/release")" versions/current/tools/release_host.sh

# 2. The same version is released once.
rc="$(run)"
check "releasing the same version refuses" "$rc" 1
grep -q "already exists" "$TMP/out.txt" && ok "and says the version folder is there" || bad "no message about the existing version"

# 3. An uncommitted change in the source folder refuses, naming the file.
echo "# an edit" >> "$JOBS/repo/jobs.py"
echo "0.9.1" > "$JOBS/repo/VERSION"
rc="$(run)"
check "an uncommitted source refuses" "$rc" 1
grep -q "jobs.py" "$TMP/out.txt" && ok "and names the uncommitted file" || bad "the refusal does not name the file"

# 4. An untracked file in the source folder refuses too: it would not be in the export.
git -C "$TOP" checkout -q -- "agent_def/shared_resources/jobs/repo/jobs.py"
echo "0.9.1" > "$JOBS/repo/VERSION"
touch "$JOBS/repo/a_new_tool.py"
rc="$(run)"
check "an untracked file in the source refuses" "$rc" 1
grep -q "a_new_tool.py" "$TMP/out.txt" && ok "and names it" || bad "the refusal does not name the untracked file"
rm -f "$JOBS/repo/a_new_tool.py"

# 5. The second release reviews against the released copy and keeps two copies.
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "raise the version"
rc="$(run)"
check "the second release succeeds" "$rc" 0
check "versions/current moved" "$(readlink "$JOBS/versions/current")" v0.9.1
check "the copy it replaced is kept" "$(test -d "$JOBS/versions/v0.9.0" && echo yes)" yes
grep -q "VERSION" "$TMP/out.txt" && ok "the review names the changed file" || bad "the review does not show the change"

# 6. A third release prunes to the two most recent copies.
echo "0.9.2" > "$JOBS/repo/VERSION"
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "raise again"
rc="$(run)"
check "the third release succeeds" "$rc" 0
check "only the new copy and the one it replaced are left" \
  "$(cd "$JOBS/versions" && ls -d v* | sort | tr '\n' ' ')" "v0.9.1 v0.9.2 "
grep -q "removed the released copies older than v0.9.1: v0.9.0" "$TMP/out.txt" && ok "and it says which copy it removed" || bad "no message about the removed copy"

# 7. A released copy whose commit no longer resolves is reported, not fatal.
echo "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef" > "$JOBS/versions/v0.9.2/RELEASE_COMMIT"
echo "0.9.3" > "$JOBS/repo/VERSION"
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "raise once more"
rc="$(run)"
check "a dangling release commit still releases" "$rc" 0
grep -q "which this repository does" "$TMP/out.txt" && ok "and the review says the commit is gone" || bad "no report about the missing commit"

# 8. --keep-all leaves the older copies alone.
echo "0.9.4" > "$JOBS/repo/VERSION"
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "and again"
rc="$(run --keep-all)"
check "--keep-all releases" "$rc" 0
check "and keeps every copy" "$(cd "$JOBS/versions" && ls -d v* | wc -l)" 3

# 9. The review shows every changed line of code, and an answer of no changes nothing.
# Both were checked against the proposed/ clone the fold retired (tests/test_release.py,
# removed with it); they are properties of the release, not of that clone.
echo "# MARKER-CODE-LINE" >> "$JOBS/repo/jobs.py"
echo "0.9.5" > "$JOBS/repo/VERSION"
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "a line of code"
before="$(readlink "$JOBS/versions/current")"
printf 'n\n' | bash "$SCRIPT" --jobs "$JOBS" > "$TMP/out.txt" 2>&1 && rc=0 || rc=$?
check "a release answered no is refused" "$rc" 1
check "and versions/current did not move" "$(readlink "$JOBS/versions/current")" "$before"
check "and no version folder was written" "$(test -d "$JOBS/versions/v0.9.5" && echo yes || echo no)" no
if grep -q "MARKER-CODE-LINE" "$TMP/out.txt"; then
    ok "the review shows every changed line of code, not a summary"
else
    bad "the review did not show the changed line"
fi
if grep -q "not released; nothing was changed" "$TMP/out.txt"; then
    ok "and it says that nothing was changed"
else
    bad "no message about nothing being changed"
fi

echo
echo "$pass passed, $fail failed"
python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)" "$TMP"
[[ "$fail" == 0 ]]
