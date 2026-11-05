#!/usr/bin/env bash
# Check what the host side of the release resolves: the jobs folder, the repository that
# holds it, and the command it hands to the container.
#
# IN AN AGENT SESSION: bash test_jobs_release_host.sh
#
# It stands in a fake layout with a stub apptainer on PATH, so nothing real runs.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
pass=0; fail=0
check() { if [[ "$2" == "$3" ]]; then printf 'ok    %s\n' "$1"; pass=$((pass+1));
          else printf 'FAIL  %s (got "%s", wanted "%s")\n' "$1" "$2" "$3"; fail=$((fail+1)); fi; }

TMP="$(mktemp -d)"
TOP="$TMP/meta"
JOBS="$TOP/agent_def/shared_resources/jobs"
VER=v0.2.89
mkdir -p "$JOBS/versions/$VER/tools" "$JOBS/repo/tools" "$TOP/.git" \
         "$TMP/shared_resources/images/versions/v0.1.21"
# The jobs folder sits beside the images folder, as it does on the host.
mkdir -p "$(dirname "$JOBS")/images/versions/v0.1.21"
IMG="$(dirname "$JOBS")/images/versions/v0.1.21/agent_base.sif"
echo "not a real image" > "$IMG"
cp "$HERE/../tools/release_host.sh" "$JOBS/versions/$VER/tools/release_host.sh"
echo 'echo "release.sh ran with: $*"' > "$JOBS/versions/$VER/tools/release.sh"
cat > "$JOBS/versions/$VER/release_image.yaml" <<YAML
version: v0.1.21
file: agent_base.sif
sha256: $(sha256sum "$IMG" | cut -d' ' -f1)
YAML
ln -sfn "$VER" "$JOBS/versions/current"
ln -sfn versions/current/tools/release_host.sh "$JOBS/release"

# A stub apptainer that prints what it was asked to run.
mkdir -p "$TMP/bin"
printf '#!/usr/bin/env bash\necho "apptainer $*"\n' > "$TMP/bin/apptainer"
chmod +x "$TMP/bin/apptainer"

out="$(cd "$JOBS" && PATH="$TMP/bin:$PATH" bash release --yes 2>&1)"
rc=$?
check "it runs" "$rc" 0
check "it found the jobs folder" "$(grep -m1 '^jobs:' <<< "$out" | awk '{print $2}')" "$JOBS"
check "it found the repository that holds it" "$(grep -m1 '^repo:' <<< "$out" | awk '{print $2}')" "$TOP"
check "it ran the release.sh of the released version" \
  "$(grep -o "bash $JOBS/versions/$VER/tools/release.sh" <<< "$out" | head -1)" \
  "bash $JOBS/versions/$VER/tools/release.sh"
check "it bound the repository, not the jobs folder alone" \
  "$(grep -o -- "--bind $TOP " <<< "$out" | head -1)" "--bind $TOP "
check "it passed the jobs folder and the answer through" \
  "$(grep -o -- "--jobs $JOBS --yes" <<< "$out" | head -1)" "--jobs $JOBS --yes"

# A source folder named source/ is found the same way.
mv "$JOBS/repo" "$JOBS/source"
out="$(cd "$JOBS" && PATH="$TMP/bin:$PATH" bash release 2>&1)"
check "a source/ folder is found too" "$(grep -m1 '^jobs:' <<< "$out" | awk '{print $2}')" "$JOBS"

echo
echo "$pass passed, $fail failed"
python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)" "$TMP"
[[ "$fail" == 0 ]]
