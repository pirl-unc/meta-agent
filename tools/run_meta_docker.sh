#!/usr/bin/env bash
# Start a Meta-Agent session in Docker, for a machine with no Apptainer, which a Mac is.
#
# **On your Mac:** on the host, from the clone of this repository.
#
#     bash tools/run_meta_docker.sh                 # start a session
#     bash tools/run_meta_docker.sh --check         # run the guard's checks, start nothing
#     bash tools/run_meta_docker.sh --print         # print the docker command, run nothing
#     bash tools/run_meta_docker.sh --exec bash     # a shell in the image, after the checks
#     bash tools/run_meta_docker.sh --continue      # and any other Claude Code argument
#
# An alias makes it one word. In ~/.zshrc, with this clone's own path:
#
#     alias meta='bash ~/agent_work/meta/tools/run_meta_docker.sh'
#
# It is the counterpart of tools/start_agent.sh, which is the cluster's route and builds
# its command from the agent's registry row. This builds the smallest command that gives
# a session the same shape: this repository at /workspace, a Claude home that persists
# between sessions, and the skills collection where every agent's skill links point.
#
# What it does not do, because a Mac has none of it: no project, no contract, no image
# version checked against a lock, and no job system, the broker calling sbatch, squeue,
# sacct and scancel and refusing to start without them.
#
# AGENT_HOME is where Claude's login and this agent's transcripts are kept, outside the
# repository so a clone carries no session state. The default sits beside the clone, in
# the same place the cluster keeps every agent's home.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
images="$here/agent_def/shared_resources/images"
skills="$here/agent_def/shared_resources/skills"
version="$(tr -d '[:space:]' < "$images/VERSION")"
image="${AGENT_IMAGE:-agent_base:$version}"
home_dir="${AGENT_HOME:-$(cd "$here/.." && pwd)/system/homes/meta}"

mode=""
case "${1:-}" in
    --print) mode=print; shift ;;
    --check) mode=check; shift ;;
esac

args=(
    --rm -it
    -v "$here:/workspace:rw"
    -v "$home_dir:/claude_home:rw"
    -v "$skills:/managed/agent_resources/skills:ro"
    -w /workspace
    "$image"
)

# --print comes before anything that needs Docker or writes a file, so the command can
# be read, copied or put in an alias from any machine, this cluster included.
if [ "$mode" = print ]; then
    printf 'docker run'
    printf ' %q' "${args[@]}" "$@"
    printf '\n'
    exit 0
fi

command -v docker >/dev/null \
    || { echo "docker is not on PATH: install Docker Desktop, or start it" >&2; exit 1; }

if ! docker image inspect "$image" >/dev/null 2>&1; then
    echo "No image $image. Build it first:" >&2
    echo "    cd $images && docker build -t $image ." >&2
    exit 1
fi

# The guard refuses to start when a writable bind carries no .allow_agent_work, which is
# the write boundary and not a formality: it is how a container says this folder is the
# agent's to write. /claude_home is exempt, holding Claude's own state.
[ -f "$here/.allow_agent_work" ] || touch "$here/.allow_agent_work"
mkdir -p "$home_dir"

if [ "$mode" = check ]; then
    # The guard's own check: it reports what it would refuse and what it cannot verify,
    # and exits 0 when the agent would start, 64 when it would not. It takes no other
    # argument, so anything else passed with --check is dropped here deliberately.
    exec docker run "${args[@]}" --check
fi
exec docker run "${args[@]}" "$@"
