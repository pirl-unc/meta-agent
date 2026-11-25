#!/usr/bin/env bash
# Release the agent images, and build them.
#
# IN AN INTERACTIVE SESSION, on the host and not in an agent's container:
#
#     cd <agent_resources>/images
#     bash release                  # review the committed definitions, release, and build
#     bash release --build vX.Y.Z   # build a version already released
#     bash release --remove vX.Y.Z  # remove a released version and its images
#
# Not on a login node: the Git steps run inside an agent_base image and a login node has
# no container runtime (the communication-style skill's COM-C13 to COM-C20).
#
# `release` in the images folder is a symlink to this file in the job system's released
# version (jobs/versions/current/tools/), which the user reviewed and the Meta-Agent
# cannot write. The Meta-Agent writes image definitions in the source folder, one folder
# of the repository that holds them, and sees `versions/` read-only. A definition is code
# the host runs: `apptainer build` runs a %setup section on the host as the user, and
# %files copies host files into the image. So nothing is built or run until the user
# installs it, which is the barrier: the reading is theirs to do or skip, and `--yes`
# skips it (D-106).
#
# The Git steps run inside the image the job system's release_image.yaml names, checked
# by checksum, because the release reads the repository that holds the definitions and the
# cluster's own Git is older than the one those repositories are written by. The whole
# repository is bound into the container, not the images folder alone: the definitions are
# one folder inside it, and Git answers nothing about a folder whose repository it cannot
# see. The builds run on the host, as one Slurm job per image, from the build script of
# the version just released, which the review showed.
set -euo pipefail
SELF="$(readlink -f "$0" 2>/dev/null || echo "$0")"
CODE="$(cd "$(dirname "$SELF")/.." && pwd)"
# The source folder of either resource is `source/` where it has been renamed and `repo/`
# while it carries the name it had as a repository of its own.
JOBS="$CODE"
while [[ "$JOBS" != / ]]; do
    [[ -d "$JOBS/versions" && ( -d "$JOBS/source" || -d "$JOBS/repo" ) ]] && break
    JOBS="$(dirname "$JOBS")"
done
[[ "$JOBS" != / ]] || { echo "cannot find the jobs folder above $CODE" >&2; exit 1; }
RESOURCES="$(dirname "$JOBS")"
IMAGES="$RESOURCES/images"
[[ -d "$IMAGES/source" || -d "$IMAGES/repo" || -f "$IMAGES/VERSION" ]] || { echo "no image definitions at $IMAGES (source/, repo/, or VERSION in the folder itself)" >&2; exit 1; }
# The repository that holds the images folder, which is what the release reads and writes:
# the nearest ancestor with a .git of its own. Where there is none, the images folder
# alone is bound and images_release.sh says what it cannot read.
TOP="$IMAGES"
while [[ "$TOP" != / && ! -e "$TOP/.git" ]]; do TOP="$(dirname "$TOP")"; done
[[ "$TOP" != / ]] || TOP="$IMAGES"

build() {
    local v="$1" dir="$IMAGES/versions/$1"
    [[ -f "$dir/tools/build.sbatch" ]] || { echo "$v is not a released version (no $dir/tools/build.sbatch)" >&2; exit 1; }
    command -v sbatch >/dev/null 2>&1 || { echo "sbatch is not on PATH; run this on a node with Slurm" >&2; exit 1; }
    for image in agent_base agent_r; do
        sbatch --chdir="$IMAGES" "$dir/tools/build.sbatch" "$dir" "$image"
    done
    echo "Each job's log is $IMAGES/agent_image-<job id>.log, ending in 'Done' when its image is built."
}

if [[ "${1:-}" == "--build" ]]; then
    [[ -n "${2:-}" ]] || { echo "usage: bash release --build vX.Y.Z" >&2; exit 2; }
    build "$2"; exit 0
fi

PIN="$CODE/release_image.yaml"
[[ -f "$PIN" ]] || { echo "$PIN is missing; this version cannot say which image to trust" >&2; exit 1; }
field() { sed -n "s/^$1:[[:space:]]*//p" "$PIN" | head -1 | tr -d '[:space:]'; }
IMAGE="$IMAGES/versions/$(field version)/$(field file)"
[[ -f "$IMAGE" ]] || { echo "no image at $IMAGE (named by $PIN)" >&2; exit 1; }
command -v apptainer >/dev/null 2>&1 || { echo "apptainer is not on PATH: run this in an interactive session on the host (srun --pty -p interact), not on a login node and not in a container" >&2; exit 1; }
echo "images: $IMAGES"
echo "repo:   $TOP"
echo "tool:   $CODE"
echo "image:  $IMAGE (checking its checksum)"
GOT="$(sha256sum "$IMAGE" | cut -d' ' -f1)"
[[ "$GOT" == "$(field sha256)" ]] || { echo "the image's checksum is $GOT, not the one $PIN names; stopping" >&2; exit 1; }

OUT="$(mktemp)"; trap 'rm -f "$OUT"' EXIT
# Both trees are bound: the repository that holds the images folder the script works on,
# and the job system's folder, which holds the script itself. Binding only the first left
# the inner script unreachable inside the container, which the real apptainer reported as
# "No such file or directory" on the script's own path (2026-10-02). Where one repository
# holds both, the second bind is the same tree and costs nothing.
apptainer exec --bind "$TOP" --bind "$JOBS" "$IMAGE" bash "$CODE/tools/images_release.sh" --images "$IMAGES" --out "$OUT" "$@"
released="$(cat "$OUT")"
[[ -n "$released" ]] || exit 0
if [[ "${1:-}" == "--yes" ]]; then ok=y; else read -r -p "Build agent_base and agent_r for $released now? [y/N] " ok; fi
if [[ "$ok" == y ]]; then build "$released"; else echo "not built; 'bash release --build $released' builds it later"; fi
