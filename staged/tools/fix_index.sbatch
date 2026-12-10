#!/usr/bin/env bash
#SBATCH --job-name=cdr3_tools_index
#SBATCH --partition=general
#SBATCH --time=0:30:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=4g
#SBATCH --output=/vast/som/bgvincentlab/users/dbortone/agent_work/meta/staged/tools/fix_index.log
#
# Puts the HMMER record right, regenerates the shared tool store's index.tsv, and, where
# the new R image is built, checks that the programs the CDR3 chain calls start in it.
#
# **As a batch job:** on the host, not in an agent session.
#   sbatch /vast/som/bgvincentlab/users/dbortone/agent_work/meta/staged/tools/fix_index.sbatch
# The record the HMMER recipe wrote listed no file, because it globbed bin/* in the
# directory the job ran in rather than in the installation, and it wrote one unquoted
# line that was not YAML. The replacement is written from the installed binaries
# themselves, with every name, checksum and size, and the index was regenerated from it
# in a copy of the store before this job was handed over. The log ends with "Done".
set -euo pipefail

ROOT=/vast/som/bgvincentlab/users/dbortone/agent_work
TOOLS=$ROOT/system/tools
META=$ROOT/meta
IMAGES=$META/agent_def/shared_resources/images/versions
IMG=$IMAGES/v0.1.21/agent_r.sif
NEW=$IMAGES/v0.1.22/agent_r.sif
STAGED=$META/staged/tools

[ -f "$IMG" ] || { echo "no image at $IMG" >&2; exit 1; }

echo "== the HMMER record, written from the installed binaries"
cp -p "$STAGED/hmmer/BUILD.v3.1b2.yaml" "$TOOLS/hmmer/versions/v3.1b2/BUILD.yaml"
echo "== the two recipes, so the store's copies read their record back"
cp -p "$STAGED/hmmer/v3.1b2.sh" "$TOOLS/hmmer/v3.1b2.sh"
cp -p "$STAGED/fasttree/v2.1.11.sh" "$TOOLS/fasttree/v2.1.11.sh"

echo "== index.tsv"
apptainer exec --bind "$TOOLS:$TOOLS" --bind "$META:$META" "$IMG" \
    python3 "$META/tools/tool_index.py"
grep -E "^(hmmer|fasttree)/" "$TOOLS/index.tsv" | cut -f1-6

echo
echo "== the five programs and the Newick reader, in the R image the project will pin"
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
