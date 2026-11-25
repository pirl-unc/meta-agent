#!/usr/bin/env bash
#SBATCH --job-name=cdr3_tools_index
#SBATCH --partition=general
#SBATCH --time=0:30:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=4g
#SBATCH --output=/proj/bgvincentlab/users/dbortone/agent_work/meta/staged/tools/fix_index.log
#
# Repairs the HMMER record the install wrote, regenerates the shared tool store's
# index.tsv, and, where the new R image is built, checks that the five programs the
# CDR3 chain calls start in it.
#
# **As a batch job:** on the host, not in an agent session.
#   sbatch /proj/bgvincentlab/users/dbortone/agent_work/meta/staged/tools/fix_index.sbatch
# The HMMER recipe wrote `built_in: not built: ...` as one unquoted line, which is not
# YAML, so the index refused to list a record it could not read and the install stopped
# there with both tools installed. The log ends with "Done" and prints the two rows.
set -euo pipefail

ROOT=/proj/bgvincentlab/users/dbortone/agent_work
TOOLS=$ROOT/system/tools
META=$ROOT/meta
IMAGES=$META/agent_def/shared_resources/images/versions
IMG=$IMAGES/v0.1.21/agent_r.sif
NEW=$IMAGES/v0.1.22/agent_r.sif
STAGED=$META/staged/tools

[ -f "$IMG" ] || { echo "no image at $IMG" >&2; exit 1; }

echo "== the HMMER record, written as a block so that it parses"
apptainer exec --bind "$TOOLS:$TOOLS" "$IMG" python3 - \
    "$TOOLS/hmmer/versions/v3.1b2/BUILD.yaml" <<'PY'
import pathlib
import sys

import yaml

record = pathlib.Path(sys.argv[1])
text = record.read_text()
bad = "built_in: not built: the publisher's prebuilt linux-intel-x86_64 binaries\n"
good = ("built_in: >-\n"
        "    not built: the publisher's prebuilt linux-intel-x86_64 binaries\n")
if bad in text:
    record.write_text(text.replace(bad, good, 1))
    print("the record now says what it said, as a block scalar")
elif good in text:
    print("the record already carries the block scalar")
else:
    sys.exit("the built_in line is not in the record as expected; nothing was changed")
yaml.safe_load(record.read_text())
print("it parses")
PY

echo "== the recipe beside it, so the store's copy reads its own record back"
cp -p "$STAGED/hmmer/v3.1b2.sh" "$TOOLS/hmmer/v3.1b2.sh"
cp -p "$STAGED/fasttree/v2.1.11.sh" "$TOOLS/fasttree/v2.1.11.sh"

echo "== index.tsv"
apptainer exec --bind "$TOOLS:$TOOLS" --bind "$META:$META" "$IMG" \
    python3 "$META/tools/tool_index.py"
grep -E "^(hmmer|fasttree)/" "$TOOLS/index.tsv" | cut -f1-6

echo
echo "== the five programs, in the R image the project will pin"
if [ -f "$NEW" ]; then
    V=$TOOLS/hmmer/versions/v3.1b2/bin
    F=$TOOLS/fasttree/versions/v2.1.11/bin
    apptainer exec --bind "$TOOLS:$TOOLS" "$NEW" bash -c \
        "$V/hmmbuild -h | head -2; $V/hmmalign -h | head -2; \
         $V/esl-reformat -h | head -2; $F/FastTree -expert 2>&1 | head -1; \
         $F/fasttreeMP -expert 2>&1 | head -1"
    apptainer exec "$NEW" Rscript -e 'library(ape); cat("ape", as.character(packageVersion("ape")), "reads a Newick tree\n")'
else
    echo "$NEW is not built yet, so this check is owed once it is."
fi
echo "Done"
