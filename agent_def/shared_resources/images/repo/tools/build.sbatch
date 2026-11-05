#!/bin/bash
# Build one agent image inside a version's worktree, as a batch job. One job per
# image, so the two images build at the same time and one failure does not hide
# the other:
#
#     sbatch tools/build.sbatch <path to images/versions/vX.Y.Z> agent_base
#     sbatch tools/build.sbatch <path to images/versions/vX.Y.Z> agent_r
#
# Builds <image>.sif from <image>.def in that worktree, runs the image's
# self-test, and leaves the image's software record beside it
# (<image>.software.yaml, what pin_image.py reads). The job's log is
# agent_image-<jobid>.log in the directory sbatch was run from. Needs no Git,
# so it runs on the host.
#SBATCH --job-name=agent_image
#SBATCH --partition=general
#SBATCH --time=8:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16g
#SBATCH --output=%x-%j.log
set -euo pipefail

usage="usage: sbatch tools/build.sbatch <path to images/versions/vX.Y.Z> <agent_base|agent_r|agent_raft>"
worktree="${1:?$usage}"
image="${2:?$usage}"
[[ "$image" == agent_base || "$image" == agent_r || "$image" == agent_raft ]] || { echo "$usage" >&2; exit 2; }
cd "$worktree"
[[ -r VERSION && -r "$image.def" ]] \
    || { echo "$worktree does not hold VERSION and $image.def" >&2; exit 2; }
echo "Building $image v$(cat VERSION) in $worktree on $(hostname), $(date -Is)"

apptainer build --force "$image.sif" "$image.def"
apptainer test "$image.sif"
apptainer exec "$image.sif" cat /etc/agent_software.yaml > "$image.software.yaml"
echo "Done: $image.sif ($(du -h "$image.sif" | cut -f1)), software record $(sha256sum "$image.software.yaml" | cut -c1-12), $(date -Is)"
