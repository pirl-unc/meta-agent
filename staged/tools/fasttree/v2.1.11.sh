#!/usr/bin/env bash
# FastTree 2.1.11, built as both FastTree and fasttreeMP, the OpenMP build the earlier
# recipe calls. The CDR3 motif signatures project's chain infers the phylogeny of a
# cohort's aligned receptor sequences from it, with the flags the earlier work used
# (-fastest -pseudo -wag -gamma). Upstream publishes one C file and the two compile
# lines in its own documentation; the Debian package the earlier recipe installed
# pinned no version, so this pins the current release instead.
#
# This compiles, so it must run INSIDE the image the tool will later run in: the
# binary links against that image's libraries, and one built elsewhere may not start.
# On the host, in the image the CDR3 lock pins:
#   TOOLS=/vast/som/bgvincentlab/users/dbortone/agent_work/system/tools
#   IMG=/vast/som/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/images/versions/v0.1.21/agent_r.sif
#   apptainer exec --bind "$TOOLS:$TOOLS" "$IMG" bash "$TOOLS/fasttree/v2.1.11.sh" <sha256-of-the-source>
# The bind is required and read-write: apptainer does not bind /proj by default, and
# the recipe writes the built tool into versions/ in the store.
#
# The expected checksum is an argument, not a constant: nobody should write a
# checksum they have not read. The publisher gives no digest, so this one was taken
# from the source as fetched on 2026-11-25 and is quoted in the command that runs
# this recipe.
set -euo pipefail

WANT="${1:-}"
if [ -z "$WANT" ]; then
    echo "usage: $0 <sha256-of-FastTree-2.1.11.c>" >&2
    exit 2
fi

V=2.1.11
TOOL="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"        # .../tools/fasttree
DEST="$TOOL/versions/v$V"
URL="http://www.microbesonline.org/fasttree/FastTree-$V.c"

if [ -e "$DEST/BUILD.yaml" ]; then
    echo "$DEST is already built, and a tool version is immutable." >&2
    exit 1
fi
for need in gcc curl sha256sum; do
    command -v "$need" >/dev/null 2>&1 || {
        echo "no $need in this container: run this recipe inside the image the tool will" >&2
        echo "run in, which is the one the project's lock pins." >&2
        exit 1
    }
done

mkdir -p "$DEST/src" "$DEST/bin"
curl -fsSL -o "$DEST/src/FastTree-$V.c" "$URL"
GOT=$(sha256sum "$DEST/src/FastTree-$V.c" | cut -d' ' -f1)
if [ "$GOT" != "$WANT" ]; then
    echo "checksum mismatch at $DEST/src/FastTree-$V.c" >&2
    echo "  got      $GOT" >&2
    echo "  expected $WANT" >&2
    echo "Nothing was removed and no BUILD.yaml was written, so this is not a build." >&2
    echo "Delete $DEST yourself once you have checked which value is wrong." >&2
    exit 1
fi

# The two compile lines are upstream's own, the second adding OpenMP for fasttreeMP.
SINGLE="gcc -O3 -finline-functions -funroll-loops -Wall -o bin/FastTree src/FastTree-$V.c -lm"
MULTI="gcc -DOPENMP -fopenmp -O3 -finline-functions -funroll-loops -Wall -o bin/fasttreeMP src/FastTree-$V.c -lm"
cd "$DEST"
eval "$SINGLE"
eval "$MULTI"

IMAGE="${APPTAINER_CONTAINER:-${SINGULARITY_CONTAINER:-unknown}}"
{
    echo "tool: fasttree"
    echo "version: v$V"
    echo "date: $(date -u +%Y-%m-%d)"
    echo "requested_by: dantebortone@gmail.com"
    echo "requested_for:"
    echo "  project: CDR3_Motif_Signatures"
    echo "  step: >-"
    echo "    The phylogeny of a cohort's aligned receptor sequences, from which the"
    echo "    sequences are grouped by branch closeness (CDR-P01, MQ162). The earlier"
    echo "    work ran fasttreeMP with -fastest -pseudo -wag -gamma."
    echo "source: $URL"
    echo "source_sha256: $GOT"
    echo "built_in: $IMAGE"
    echo "runs_with: >-"
    echo "    the image it was built in, or one sharing its base: a compiled tool links"
    echo "    against that image's libraries."
    echo "commands:"
    echo "  - $SINGLE"
    echo "  - $MULTI"
    echo "files:"
    TOTAL=0
    for f in bin/*; do
        [ -f "$f" ] || continue
        S=$(stat -c %s "$f")
        TOTAL=$((TOTAL + S))
        echo "  - name: $f"
        echo "    sha256: $(sha256sum "$f" | cut -d' ' -f1)"
        echo "    size_bytes: $S"
    done
    echo "total_size_bytes: $TOTAL"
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
"$DEST/bin/FastTree" -expert 2>&1 | head -2
"$DEST/bin/fasttreeMP" -expert 2>&1 | head -2
echo
echo "The source stays in $DEST/src as the record of what was built."
echo "Now have the Meta-Agent regenerate the store's index.tsv."
