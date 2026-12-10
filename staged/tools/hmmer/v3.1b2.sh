#!/usr/bin/env bash
# HMMER 3.1b2 and Easel, as the prebuilt linux-intel-x86_64 binaries Eddy's lab
# publishes. The CDR3 motif signatures project's chain calls hmmbuild on the seed
# alignment, hmmalign to align a cohort's sequences against that profile, and
# esl-reformat to turn the Stockholm output into aligned FASTA. 3.1b2 is the version
# the earlier work used, which is why this project pins it rather than a current one.
#
# Nothing is compiled here, so this recipe does not have to run inside the image the
# tool will later run in. It is run there anyway, so that the check at the end proves
# the binaries start in the image the project pins:
#   TOOLS=/vast/som/bgvincentlab/users/dbortone/agent_work/system/tools
#   IMG=/vast/som/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/images/versions/v0.1.21/agent_r.sif
#   apptainer exec --bind "$TOOLS:$TOOLS" "$IMG" bash "$TOOLS/hmmer/v3.1b2.sh" <sha256-of-the-tarball>
# The bind is required and read-write: apptainer does not bind /proj by default, and
# the recipe writes the installation into versions/ in the store.
#
# The expected checksum is an argument, not a constant: nobody should write a
# checksum they have not read. The publisher gives no digest, so this one was taken
# from the tarball as fetched on 2026-11-25 and is quoted in the command that runs
# this recipe.
set -euo pipefail

WANT="${1:-}"
if [ -z "$WANT" ]; then
    echo "usage: $0 <sha256-of-hmmer-3.1b2-linux-intel-x86_64.tar.gz>" >&2
    exit 2
fi

V=3.1b2
TOOL="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"        # .../tools/hmmer
DEST="$TOOL/versions/v$V"
URL="http://eddylab.org/software/hmmer3/$V/hmmer-$V-linux-intel-x86_64.tar.gz"

if [ -e "$DEST/BUILD.yaml" ]; then
    echo "$DEST is already built, and a tool version is immutable." >&2
    exit 1
fi
for need in tar curl sha256sum; do
    command -v "$need" >/dev/null 2>&1 || { echo "no $need in this container" >&2; exit 1; }
done

mkdir -p "$DEST/src"
curl -fsSL -o "$DEST/src/hmmer-$V.tar.gz" "$URL"
GOT=$(sha256sum "$DEST/src/hmmer-$V.tar.gz" | cut -d' ' -f1)
if [ "$GOT" != "$WANT" ]; then
    echo "checksum mismatch at $DEST/src/hmmer-$V.tar.gz" >&2
    echo "  got      $GOT" >&2
    echo "  expected $WANT" >&2
    echo "Nothing was removed and no BUILD.yaml was written, so this is not a build." >&2
    echo "Delete $DEST yourself once you have checked which value is wrong." >&2
    exit 1
fi
tar -xzf "$DEST/src/hmmer-$V.tar.gz" -C "$DEST/src"

mkdir -p "$DEST/bin"
cp -p "$DEST/src/hmmer-$V-linux-intel-x86_64/binaries/"* "$DEST/bin/"
chmod 0755 "$DEST/bin/"*

IMAGE="${APPTAINER_CONTAINER:-${SINGULARITY_CONTAINER:-unknown}}"
{
    echo "tool: hmmer"
    echo "version: v$V"
    echo "date: $(date -u +%Y-%m-%d)"
    echo "requested_by: dantebortone@gmail.com"
    echo "requested_for:"
    echo "  project: CDR3_Motif_Signatures"
    echo "  step: >-"
    echo "    The alignment of a cohort's rearranged receptor sequences against the"
    echo "    earlier recipe's seed profile: hmmbuild on the seed alignment, hmmalign"
    echo "    against the profile, esl-reformat to aligned FASTA for the phylogeny"
    echo "    (CDR-P01, MQ162). 3.1b2 is the version the earlier work used."
    echo "source: $URL"
    echo "source_sha256: $GOT"
    echo "built_in: >-"
    echo "    not built: the publisher's prebuilt linux-intel-x86_64 binaries"
    echo "runs_with: >-"
    echo "    any image on this architecture: these are the publisher's static builds,"
    echo "    and the check below ran them in the image named at the end of this file."
    echo "commands:"
    echo "  - cp binaries/* <this directory>/bin/"
    echo "files:"
    TOTAL=0
    for f in "$DEST"/bin/*; do
        [ -f "$f" ] || continue
        S=$(stat -c %s "$f")
        TOTAL=$((TOTAL + S))
        echo "  - name: bin/$(basename "$f")"
        echo "    sha256: $(sha256sum "$f" | cut -d' ' -f1)"
        echo "    size_bytes: $S"
    done
    echo "total_size_bytes: $TOTAL"
    echo "checked_in_image: $IMAGE"
} > "$DEST/BUILD.yaml"

# The record is read back before the recipe says it is done: a record the store's index
# cannot load, or one that lists no file, is a tool nothing can be pinned to.
python3 - "$DEST/BUILD.yaml" <<'CHECK'
import sys
import yaml
record = yaml.safe_load(open(sys.argv[1]))
assert record["files"], "the record lists no file"
total = sum(f["size_bytes"] for f in record["files"])
assert record["total_size_bytes"] == total, f"total_size_bytes is not {total}"
print(f"{len(record['files'])} file(s) recorded, {total} bytes")
CHECK
echo "wrote $DEST/BUILD.yaml, and it reads back"
"$DEST/bin/hmmbuild" -h | head -2
"$DEST/bin/hmmalign" -h | head -2
"$DEST/bin/esl-reformat" -h | head -2
echo
echo "The unpacked tarball stays in $DEST/src as the record of what was installed."
echo "Now have the Meta-Agent regenerate the store's index.tsv."
