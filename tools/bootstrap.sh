#!/usr/bin/env bash
# The first start of the Meta-Agent on a machine that holds nothing but this clone, and
# the start that recovers a machine whose folders were moved. It reads nothing but its own
# location, so nothing in it can go stale, and it binds one parent folder read-write: the
# folder that holds the agent definitions, the agents' work, the scratch space and the
# sign-ins, which is the folder two above this clone (<parent>/agent_work/meta).
#
# **On a login node**, or **On your Mac:** from anywhere.
#
#     bash tools/bootstrap.sh            # build the image where none is, then start
#     bash tools/bootstrap.sh --print    # print the start command, run nothing
#     bash tools/bootstrap.sh --check    # run the guard's checks, start nothing
#     bash tools/bootstrap.sh --build    # build the image and stop
#     bash tools/bootstrap.sh --force    # start although the machine is configured
#
# The session it starts follows the `machine-setup` skill: it reads what this script
# found on the host, asks what nothing on the machine can tell it, writes
# system/config.yaml with tools/setup_machine.py, and ends by saying how to start the
# ordinary way. The broad bind exists for that one session, so the sentinel that lets
# the guard accept it is removed when this script exits.
#
# The image is built from the recipe in this repository, under whichever runtime the
# machine has: Apptainer where it is on PATH, Docker otherwise. Under Apptainer the
# build is a batch job where sbatch exists (an hour; run this script again when it is
# done) and runs in the foreground where it does not. The built image lands where the
# ordinary start looks for it, versions/<VERSION>/agent_base.sif beside the recipes,
# exported from the commit this clone is at, which is what a release does.
#
# BOOTSTRAP_RUNTIME=apptainer|docker overrides the detection. AGENT_HOME overrides the
# Claude home, which is otherwise the one the ordinary start uses.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT="$(dirname "$HERE")"
PARENT="$(dirname "$ROOT")"
IMAGES="$HERE/agent_def/shared_resources/images"
SKILLS="$HERE/agent_def/shared_resources/skills"
VERSION="$(tr -d '[:space:]' < "$IMAGES/VERSION")"
# A release names its folder with a leading v and the VERSION file carries none.
TAG="v${VERSION#v}"
HOME_DIR="${AGENT_HOME:-$ROOT/system/homes/meta}"
CONFIG="$ROOT/system/config.yaml"

mode=start; force=0
case "${1:-}" in
    --print) mode=print; shift ;;
    --check) mode=check; shift ;;
    --build) mode=build; shift ;;
    --force) force=1; shift ;;
esac

[[ "$PARENT" != / ]] || {
    echo "this clone is at $HERE, whose parent's parent is /: put it at <parent>/agent_work/meta," >&2
    echo "so that the one folder bound read-write is a folder of yours and not the whole machine" >&2
    exit 65
}

runtime="${BOOTSTRAP_RUNTIME:-}"
if [[ -z "$runtime" ]]; then
    if command -v apptainer >/dev/null 2>&1; then runtime=apptainer
    elif command -v docker >/dev/null 2>&1; then runtime=docker
    else
        echo "neither apptainer nor docker is on PATH; install one, or load the module that provides apptainer" >&2
        exit 65
    fi
fi

# What the host shows about itself, handed to the session, which sees none of it from
# inside the container: the scheduler, its partitions, the runtime, and whether this
# is a machine with no settings yet or one whose settings name another place.
has_sbatch=0; partitions=""
if command -v sbatch >/dev/null 2>&1; then
    has_sbatch=1
    partitions="$(sinfo -h -o '%P' 2>/dev/null | tr -d '*' | sort -u | paste -sd, - || true)"
fi
state=new
if [[ -f "$CONFIG" ]]; then
    named="$(sed -n 's/^root: *//p' "$CONFIG" | head -1)"
    if [[ "$named" == "$ROOT" ]]; then state=configured; else state="moved from $named"; fi
fi
machine="${AGENT_MACHINE:-}"
[[ -n "$machine" || ! -f "$CONFIG" ]] || machine="$(sed -n 's/^machine: *//p' "$CONFIG" | head -1)"

# A configured machine needs no bootstrap session, and one started here would write the
# agent's folder beside the ordinary sessions without a slot of its own, so the start is
# refused with the ordinary command; --force starts it anyway, --print and --check still
# answer.
if [[ "$mode" == start && "$state" == configured && $force -eq 0 ]]; then
    echo "this machine is configured: $CONFIG names this root. Start the ordinary way:" >&2
    echo "    . $HERE/tools/bashrc_agents.sh && meta" >&2
    echo "bootstrap.sh --force starts the bootstrap session anyway." >&2
    exit 0
fi

# The image, built where none is. Under Apptainer the version folder is exported from
# the commit this clone is at, as a release exports it, so the ordinary start finds the
# image at the path its registry row names.
if [[ "$runtime" == apptainer ]]; then
    image="$IMAGES/versions/$TAG/agent_base.sif"
    image_dir="$(dirname "$image")"
    build() {
        if [[ ! -f "$image_dir/agent_base.def" ]]; then
            mkdir -p "$image_dir"
            git -C "$HERE" archive HEAD:agent_def/shared_resources/images | tar -x -C "$image_dir"
            git -C "$HERE" rev-parse HEAD > "$image_dir/RELEASE_COMMIT"
            [[ -z "$(git -C "$HERE" status --porcelain -- agent_def/shared_resources/images)" ]] \
                || echo "note: the images folder has uncommitted changes; the build is from the commit, not from them" >&2
        fi
        if (( has_sbatch )); then
            local out
            out="$(sbatch --chdir="$IMAGES" "$image_dir/tools/build.sbatch" "$image_dir" agent_base)"
            echo "$out"
            echo "The image build is a batch job of about an hour. Its log is $IMAGES/agent_image-<job id>.log,"
            echo "and it ends with a line beginning 'Done:'. Run this script again then."
            exit 0
        fi
        echo "Building $image in the foreground; no sbatch here, so this is the shell's work for an hour or so." >&2
        (cd "$image_dir" && apptainer build --force agent_base.sif agent_base.def && apptainer test agent_base.sif \
            && apptainer exec agent_base.sif cat /etc/agent_software.yaml > agent_base.software.yaml)
    }
    exists() { [[ -f "$image" ]]; }
else
    image="agent_base:$VERSION"
    build() {
        echo "Building $image with Docker from $IMAGES; it needs the network and has not been timed on a Mac." >&2
        docker build -t "$image" "$IMAGES"
    }
    exists() { docker image inspect "$image" >/dev/null 2>&1; }
fi

if [[ "$mode" == build ]]; then build; exit 0; fi
if [[ "$mode" != print ]] && ! exists; then build; fi

tmp="$ROOT/system/scratch/agent_tmp/bootstrap"
env=(
    "AGENT_WORKDIR=/workspace"
    "AGENT_WORK_TREE=$ROOT"
    "AGENT_BOOTSTRAP=$PARENT"
    "AGENT_BOOTSTRAP_STATE=$state"
    "AGENT_HOST_SBATCH=$has_sbatch"
    "AGENT_HOST_PARTITIONS=$partitions"
    "AGENT_HOST_RUNTIME=$runtime"
)
[[ -z "$machine" ]] || env+=( "AGENT_MACHINE=$machine" )

# The parent folder at its own host path, so every path the session writes into
# system/config.yaml is one the host resolves; this clone at /workspace, the path its
# rule file and tools name; the Claude home; and the skills collection where the rule
# file's import and the skill links point.
binds=(
    "$PARENT:$PARENT:rw"
    "$HERE:/workspace:rw"
    "$HOME_DIR:/claude_home:rw"
    "$SKILLS:/managed/agent_resources/skills:ro"
)

prompt="This is a bootstrap session started by tools/bootstrap.sh on a machine whose state is: $state. Follow the machine-setup skill."
remote=( --remote-control "${REMOTE_NAME:-${machine:-new}-Meta-setup}" )

cmd=()
if [[ "$runtime" == apptainer ]]; then
    # The node's resolver files, as launch_agent.py binds them: without bind-paths the
    # container's resolv.conf is empty on a batch node and nothing resolves.
    cmd=( apptainer run --containall --cleanenv --no-mount home,cwd,hostfs,bind-paths
          --bind /etc/resolv.conf:/etc/resolv.conf:ro --bind /etc/hosts:/etc/hosts:ro
          --pwd /workspace --workdir "$tmp" )
    for e in "${env[@]}"; do cmd+=( --env "$e" ); done
    for b in "${binds[@]}"; do cmd+=( --bind "$b" ); done
    cmd+=( "$image" )
else
    cmd=( docker run --rm -it -w /workspace )
    for e in "${env[@]}"; do cmd+=( -e "$e" ); done
    for b in "${binds[@]}"; do cmd+=( -v "$b" ); done
    cmd+=( "$image" )
fi

if [[ "$mode" == print ]]; then
    printf '%q ' "${cmd[@]}" "${remote[@]}"; printf '%q\n' "$prompt"
    exit 0
fi

# The guard accepts a read-write bind only where its root carries .allow_agent_work.
# The parent's is for this session alone and goes when the script exits; this clone's
# is the one every ordinary start of this agent already relies on.
mkdir -p "$HOME_DIR" "$tmp"
touch "$HERE/.allow_agent_work"
if [[ ! -f "$PARENT/.allow_agent_work" ]]; then
    touch "$PARENT/.allow_agent_work"
    trap 'rm -f "$PARENT/.allow_agent_work"' EXIT
fi

# Not exec: the trap above has to run after the session ends.
echo "bootstrap: $runtime, image $image, parent $PARENT bound read-write, machine state: $state" >&2
if [[ "$mode" == check ]]; then
    "${cmd[@]}" --check
elif (( $# )); then
    "${cmd[@]}" "${remote[@]}" "$@"
else
    "${cmd[@]}" "${remote[@]}" "$prompt"
fi
