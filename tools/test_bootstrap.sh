#!/usr/bin/env bash
# Checks for bootstrap.sh, on a fixture in a temporary folder, through --print, which
# runs nothing and writes nothing. It covers both runtimes and the refusals.
#
#     bash tools/test_bootstrap.sh
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FAILED=0
ok()   { echo "ok    $1"; }
fail() { echo "FAIL  $1"; [ -z "${2:-}" ] || printf '      %s\n' "$2"; FAILED=$((FAILED + 1)); }
has()  { case "$2" in *"$3"*) ok "$1" ;; *) fail "$1" "$2" ;; esac; }
hasnt() { case "$2" in *"$3"*) fail "$1" "$2" ;; *) ok "$1" ;; esac; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
parent="$tmp/me"
meta="$parent/agent_work/meta"
mkdir -p "$meta/tools" "$meta/agent_def/shared_resources/images" "$meta/agent_def/shared_resources/skills"
cp "$HERE/bootstrap.sh" "$meta/tools/"
echo 9.9.9 > "$meta/agent_def/shared_resources/images/VERSION"
# A fake host: no sbatch, a fake apptainer and docker on PATH, and nothing else.
bin="$tmp/bin"; mkdir -p "$bin"
printf '#!/bin/sh\nexit 0\n' > "$bin/apptainer"; chmod +x "$bin/apptainer"
printf '#!/bin/sh\nexit 0\n' > "$bin/docker"; chmod +x "$bin/docker"
P="PATH=$bin:/usr/bin:/bin"

out="$(env -i $P bash "$meta/tools/bootstrap.sh" --print 2>&1)"
has "apptainer is chosen where it is on PATH" "$out" "apptainer run"
has "the parent folder is bound read-write at its own path" "$out" "--bind $parent:$parent:rw"
has "the clone is bound at /workspace" "$out" "--bind $meta:/workspace:rw"
has "the skills collection is bound where the rule file's import points" "$out" "/managed/agent_resources/skills:ro"
has "the image is the version folder's, with the v a release adds, where the ordinary start looks" "$out" "images/versions/v9.9.9/agent_base.sif"
has "the session is told it is a bootstrap" "$out" "AGENT_BOOTSTRAP=$parent"
has "a machine with no settings is reported new" "$out" "AGENT_BOOTSTRAP_STATE=new"
has "no sbatch is reported" "$out" "AGENT_HOST_SBATCH=0"
has "the first message names the skill" "$out" "machine-setup"
[ -e "$parent/.allow_agent_work" ] && fail "--print writes no sentinel" || ok "--print writes no sentinel"

out="$(env -i $P BOOTSTRAP_RUNTIME=docker bash "$meta/tools/bootstrap.sh" --print 2>&1)"
has "docker when asked for" "$out" "docker run"
has "docker binds the parent the same way" "$out" "-v $parent:$parent:rw"
has "the docker image is tagged as the Mac launcher tags it, the VERSION file as it is" "$out" "agent_base:9.9.9"

mkdir -p "$parent/agent_work/system"
printf 'root: /old/place/agent_work\nmachine: box\n' > "$parent/agent_work/system/config.yaml"
out="$(env -i $P bash "$meta/tools/bootstrap.sh" --print 2>&1)"
has "a settings file naming another root is reported as moved" "$out" "AGENT_BOOTSTRAP_STATE=moved\\ from\\ /old/place/agent_work"
has "the machine's name is passed" "$out" "AGENT_MACHINE=box"
has "the remote name leads with the machine" "$out" "box-Meta-setup"

printf 'root: %s\n' "$parent/agent_work" > "$parent/agent_work/system/config.yaml"
out="$(env -i $P bash "$meta/tools/bootstrap.sh" --print 2>&1)"
has "a settings file naming this root is reported configured" "$out" "AGENT_BOOTSTRAP_STATE=configured"
out="$(env -i $P bash "$meta/tools/bootstrap.sh" 2>&1)"
has "a configured machine is refused a start, with the ordinary command" "$out" "Start the ordinary way"
[ -e "$parent/.allow_agent_work" ] && fail "the refusal writes no sentinel" || ok "the refusal writes no sentinel"
out="$(env -i $P bash "$meta/tools/bootstrap.sh" --force 2>&1)"
hasnt "--force starts it anyway" "$out" "Start the ordinary way"
[ -e "$parent/.allow_agent_work" ] && fail "the sentinel goes when the script exits" || ok "the sentinel goes when the script exits"

out="$(env -i PATH=/usr/bin:/bin bash "$meta/tools/bootstrap.sh" --print 2>&1)"; rc=$?
has "no runtime is a refusal naming both" "$out" "neither apptainer nor docker"
[ "$rc" -ne 0 ] && ok "and exits non-zero" || fail "and exits non-zero" "$rc"

echo "$FAILED expectation(s) failed"
exit $(( FAILED > 0 ))
