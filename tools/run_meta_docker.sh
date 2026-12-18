#!/usr/bin/env bash
# Start a Meta-Agent session in Docker, for a machine with no Apptainer, which a Mac is.
#
# **On your Mac:** on the host, from the clone of this repository.
#
#     bash tools/run_meta_docker.sh                 # start a session under Codex
#     bash tools/run_meta_docker.sh --claude        # start it under Claude Code instead
#     bash tools/run_meta_docker.sh --continue      # pick up the newest session
#     bash tools/run_meta_docker.sh --resume ID     # pick up one session
#     bash tools/run_meta_docker.sh --sign-in       # sign this agent in to Codex, once
#     bash tools/run_meta_docker.sh --check         # run the guard's checks, start nothing
#     bash tools/run_meta_docker.sh --print         # print the docker command, run nothing
#     bash tools/run_meta_docker.sh --exec bash     # a shell in the image, after the checks
#     bash tools/run_meta_docker.sh --claude --continue   # and any argument the harness takes
#
# Codex is what an ordinary start runs here. It reads no managed settings and runs no
# hook, so the binds and its own sandbox are the boundary, the rule layers are assembled
# into AGENTS.md by tools/codex_start.py with the start checks written under them, and
# the sign-in is this agent's own, kept in its home outside every repository. --claude
# starts Claude Code instead, with the hooks, the deny hook and Remote Control it brings.
#
# An alias makes it one word. In ~/.zshrc, with this clone's own path:
#
#     alias meta='bash ~/agent_work/meta/tools/run_meta_docker.sh'
#
# A Claude Code session starts with Remote Control on, so it can be driven from
# claude.ai/code or the Claude app as well as from this terminal, which has to stay open.
# Anything after the script's own flags goes to the harness. REMOTE_NAME sets the name the
# session shows there, and Codex has no counterpart: a Codex session is reached from the
# terminal that started it. AGENT_HARNESS names the default for a machine that wants the
# other one.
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
#
# Each `*_agent_def` folder beside this clone is a domain's definition repository, which
# this agent writes, and it is bound at the same name under /managed. PROJECTS names the
# sibling folder holding that domain's projects, one repository each: `analyses` on the
# cluster, `stories` on a machine that writes stories. Nothing is bound for either where
# the folder is absent, so a machine with only this clone starts with the three binds
# above.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
images="$here/agent_def/shared_resources/images"
skills="$here/agent_def/shared_resources/skills"
version="$(tr -d '[:space:]' < "$images/VERSION")"
image="${AGENT_IMAGE:-agent_base:$version}"
home_dir="${AGENT_HOME:-$(cd "$here/.." && pwd)/system/homes/meta}"
root="$(cd "$here/.." && pwd)"
projects="${PROJECTS:-}"
reference="${REFERENCE:-}"

mode=""
harness="${AGENT_HARNESS:-codex}"
while [ $# -gt 0 ]; do
    case "$1" in
        --print)   mode=print; shift ;;
        --check)   mode=check; shift ;;
        --sign-in) mode=sign-in; harness=codex; shift ;;
        --claude)  harness=claude; shift ;;
        --codex)   harness=codex; shift ;;
        *) break ;;
    esac
done

args=(
    --rm -it
    -v "$here:/workspace:rw"
    -v "$home_dir:/claude_home:rw"
    -v "$skills:/managed/agent_resources/skills:ro"
)

# Whatever domains this machine carries, read-write because this agent writes a domain's
# definitions, and that domain's projects, each its own repository under the one folder,
# which is itself no repository. Each is collected here and its write marker is written
# further down, after --print has returned, so printing the command writes nothing.
# `writable` is the host side, which the write markers are written into; `inside` is
# the container side, which the Codex sandbox is given as the folders it may write.
writable=( "$here" )
inside=( /workspace )
for def in "$root"/*_agent_def "$root"/*-agent-def; do
    [ -d "$def" ] || continue
    writable+=( "$def" )
    inside+=( "/managed/$(basename "$def")" )
    args+=( -v "$def:/managed/$(basename "$def"):rw" )
done
# PROJECTS may name more than one folder, separated by commas or spaces, because a
# machine carries one folder of projects per domain and a session often works across
# two: the stories and the apps. A name with no folder behind it is skipped rather than
# refused, so a machine that has not made one yet still starts.
for one in ${projects//,/ }; do
    [ -d "$root/$one" ] || continue
    writable+=( "$root/$one" )
    inside+=( "/managed/$one" )
    args+=( -v "$root/$one:/managed/$one:rw" )
done

# Whatever this machine keeps as reference: a codebase, a site or a corpus that lives
# outside `agent_work` and that an agent reads and never writes. Each is bound read-only
# at /reference/<its folder's name>, and a path with nothing behind it is skipped rather
# than refused. The paths are this machine's and belong in its own settings or its shell
# profile, never in a rule file or a repository, because no other machine has them.
# Where the paths come from: this machine's own settings, because a folder one machine
# keeps is a fact about that machine rather than about the shell a command was typed in.
# REFERENCE overrides it for one run. A session started from a terminal that had exported
# nothing is the case that read nothing before this.
if [ -z "$reference" ] && [ -f "$root/system/config.yaml" ]; then
    reference=$(sed -n 's/^reference: *\(.\+\)$/\1/p;/^reference: *$/,/^[^ -]/s/^ *- *//p' \
        "$root/system/config.yaml" | tr -d '"'"'"'"' | tr '\n' ' ')
fi
bound_reference=0
for one in ${reference//,/ }; do
    [ -d "$one" ] || continue
    args+=( -v "$one:/reference/$(basename "$one"):ro" )
    bound_reference=$((bound_reference + 1))
done
if [ "$bound_reference" = 0 ] && [ -n "$reference" ]; then
    echo "note: nothing named as reference is a folder on this machine: $reference" >&2
fi

# This machine's name, which the session-start hook reads to tell an item in this
# agent's inbox that is for this machine from one that is for another: the inbox is
# tracked in a repository every machine clones, so one queue reaches them all. A fact
# true of one machine is a setting, so it comes from the machine's own settings file,
# and an exported variable wins for a one-off.
machine="${AGENT_MACHINE:-}"
if [ -z "$machine" ] && [ -f "$root/system/config.yaml" ]; then
    machine=$(sed -n 's/^machine: *//p' "$root/system/config.yaml" | head -1)
fi
if [ -n "$machine" ]; then
    args+=( -e "AGENT_MACHINE=$machine" )
else
    echo "warning: this machine has no name, so the session reads every inbox item," >&2
    echo "         including those only another machine can do. Give it one:" >&2
    echo "         echo 'machine: mac' >> $root/system/config.yaml" >&2
fi

# The name this session shows on the phone and at claude.ai. It leads with the machine,
# because this agent runs on every machine and two of its sessions in one list are told
# apart by nothing else; a machine with no name gives the short name alone.
remote=(--remote-control "${REMOTE_NAME:-${machine:+$machine-}Meta}")

# What a Codex session needs and a Claude Code session does not. Docker's default
# seccomp profile refuses syscalls the sandbox Codex builds for itself uses, so a
# session under it stops before it starts without this. CODEX_HOME names the folder
# holding the sign-in and the session files, inside the home bind and outside every
# repository. The writable roots are every bind this run marked writable, because the
# sandbox otherwise holds every write to the one folder the session works in and this
# agent writes each domain definition bound beside it.
start=( "${remote[@]}" )
if [ "$harness" = codex ]; then
    roots="$(IFS=:; printf '%s' "${inside[*]}"):/claude_home"
    args+=( --security-opt seccomp=unconfined
            -e CODEX_HOME=/claude_home/codex
            -e "AGENT_WRITABLE_ROOTS=$roots" )
    # A program named with --exec is the caller's own, so the start program is added
    # only where the run is an ordinary session.
    if [ "${1:-}" != "--exec" ]; then
        start=( --exec python3 /workspace/tools/codex_start.py )
    else
        start=()
    fi
fi

args+=( -w /workspace "$image" )

# --print comes before anything that needs Docker or writes a file, so the command can
# be read, copied or put in an alias from any machine, this cluster included.
if [ "$mode" = print ]; then
    printf 'docker run'
    printf ' %q' "${args[@]}" "${start[@]}" "$@"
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
for dir in "${writable[@]}"; do
    [ -f "$dir/.allow_agent_work" ] || touch "$dir/.allow_agent_work"
done
mkdir -p "$home_dir"
# Codex reads CODEX_HOME before it does anything else and stops where that folder is
# not there, with no session and nothing written, so it is made out here rather than
# left to the first start inside the container.
if [ "$harness" = codex ]; then
    mkdir -p "$home_dir/codex"
fi

if [ "$mode" = check ]; then
    # The guard's own check: it reports what it would refuse and what it cannot verify,
    # and exits 0 when the agent would start, 64 when it would not. It takes no other
    # argument, so anything else passed with --check is dropped here deliberately.
    exec docker run "${args[@]}" --check
fi
# The sign-in is one per home and needs a person: `codex login --device-auth` prints a
# link and a code for the user to answer, and the credential lands in CODEX_HOME.
if [ "$mode" = sign-in ]; then
    exec docker run "${args[@]}" --exec codex login --device-auth
fi
exec docker run "${args[@]}" "${start[@]}" "$@"
