#!/usr/bin/env bash
# Release the job system, without a long command to paste.
#
# IN AN INTERACTIVE SESSION, on the host and not in an agent's container:
#
#     cd <jobs>
#     bash release
#
# Not on a login node: the release runs release.sh inside an agent_base image, and a
# login node has no container runtime, so it refuses there (the communication-style
# skill's COM-C13 to COM-C20).
#
# `release` is a symlink to versions/current/tools/release_host.sh: the copy of this file
# in the version already released, which the user reviewed and the Meta-Agent cannot
# write. It runs the release.sh beside it, never the one in the source folder, so no code
# under review runs before the user has read it.
#
# It runs release.sh inside an agent_base image, because the release reads the repository
# that holds the job system's source folder and the cluster's own Git is older than the
# one the repositories are written by. The image folder is one the Meta-Agent can write,
# so the image is the one release_image.yaml beside this version names, and its checksum
# is checked before anything runs in it.
#
# The whole repository is bound into the container, not the jobs folder alone: the source
# folder is one folder inside it, and Git answers nothing about a folder whose repository
# it cannot see.
#
# This exists because the documented `apptainer exec ... \` command split into three
# commands when pasted, twice, and the third ran the release on the login node where Git
# cannot read the repository.
set -euo pipefail
# $0 is the symlink "release"; resolve it to this file, whose version folder holds the
# release.sh and release_image.yaml that belong with it.
SELF="$(readlink -f "$0" 2>/dev/null || echo "$0")"
CODE="$(cd "$(dirname "$SELF")/.." && pwd)"
# The jobs folder is the nearest ancestor holding both versions/ and the source folder,
# which is source/ where it has been renamed and repo/ while it carries the name it had
# as a repository of its own: two levels up from the source folder's tools/, three from
# versions/vX.Y.Z/tools.
JOBS="$CODE"
while [[ "$JOBS" != / ]]; do
    [[ -d "$JOBS/versions" && ( -d "$JOBS/source" || -d "$JOBS/repo" ) ]] && break
    JOBS="$(dirname "$JOBS")"
done
[[ "$JOBS" != / ]] || { echo "cannot find the jobs folder above $CODE" >&2; exit 1; }
# The repository that holds the jobs folder, which is what the release reads and writes:
# the nearest ancestor with a .git of its own. Where there is none, the jobs folder alone
# is bound and release.sh says what it cannot read.
TOP="$JOBS"
while [[ "$TOP" != / && ! -e "$TOP/.git" ]]; do TOP="$(dirname "$TOP")"; done
[[ "$TOP" != / ]] || TOP="$JOBS"
RESOURCES="$(dirname "$JOBS")"
PIN="$CODE/release_image.yaml"
[[ -f "$PIN" ]] || { echo "$PIN is missing; this version cannot say which image to trust" >&2; exit 1; }
field() { sed -n "s/^$1:[[:space:]]*//p" "$PIN" | head -1 | tr -d '[:space:]'; }
IMAGE="$RESOURCES/images/versions/$(field version)/$(field file)"
WANT="$(field sha256)"
[[ -f "$IMAGE" ]] || { echo "no image at $IMAGE (named by $PIN)" >&2; exit 1; }
if ! command -v apptainer >/dev/null 2>&1; then
    echo "apptainer is not on PATH: run this in an interactive session on the host" >&2
    echo "(srun --pty -p interact), not on a login node and not in a container" >&2
    exit 1
fi
echo "jobs:  $JOBS"
echo "repo:  $TOP"
echo "code:  $CODE"
echo "image: $IMAGE (checking its checksum)"
GOT="$(sha256sum "$IMAGE" | cut -d' ' -f1)"
if [[ "$GOT" != "$WANT" ]]; then
    echo "the image's checksum is $GOT, not the $WANT that $PIN names; not releasing" >&2
    exit 1
fi
# The machine's system/config.yaml, bound read-only at its own path, so the registry the
# release checks fills site.yaml's {root} and the projects' data from it (sitefile.py).
CONFIG=()
TREE="$TOP"
while [[ "$TREE" != / && ! -f "$TREE/system/config.yaml" ]]; do TREE="$(dirname "$TREE")"; done
if [[ "$TREE" != / ]]; then
    CONFIG=(--bind "$TREE/system/config.yaml:$TREE/system/config.yaml:ro")
    export APPTAINERENV_AGENT_TREE="$TREE"
    echo "config: $TREE/system/config.yaml"
fi
exec apptainer exec --bind "$TOP" "${CONFIG[@]}" "$IMAGE" bash "$CODE/tools/release.sh" --jobs "$JOBS" "$@"
