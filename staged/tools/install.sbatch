#!/usr/bin/env bash
#SBATCH --job-name=cdr3_tools
#SBATCH --partition=general
#SBATCH --time=1:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=8g
#SBATCH --output=/vast/som/bgvincentlab/users/dbortone/agent_work/meta/staged/tools/install.log
#
# Installs HMMER 3.1b2 and FastTree 2.1.11 into the shared tool store, for the CDR3
# motif signatures project's alignment and phylogeny steps (MQ162).
#
# **As a batch job:** on the host, not in an agent session.
#   sbatch /vast/som/bgvincentlab/users/dbortone/agent_work/meta/staged/tools/install.sbatch
# It copies each recipe into the store, runs it inside the agent_r image the project's
# lock pins, amends the store's README where it said the store takes no new tool, and
# regenerates index.tsv. The log ends with "Done" and prints each tool's own version
# line. Running it again stops at the first tool, because a tool version is immutable.
set -euo pipefail

ROOT=/vast/som/bgvincentlab/users/dbortone/agent_work
TOOLS=$ROOT/system/tools
META=$ROOT/meta
IMG=$META/agent_def/shared_resources/images/versions/v0.1.21/agent_r.sif
STAGED=$META/staged/tools

HMMER_SHA=7f9bb7ba454402aa4eb2637c85c31ccde96b7919f77a726b6e6b561f34704736
FASTTREE_SHA=9026ae550307374be92913d3098f8d44187d30bea07902b9dcbfb123eaa2050f

[ -f "$IMG" ] || { echo "no image at $IMG" >&2; exit 1; }
[ -d "$TOOLS" ] || { echo "no tool store at $TOOLS" >&2; exit 1; }

mkdir -p "$TOOLS/hmmer" "$TOOLS/fasttree"
cp -p "$STAGED/hmmer/v3.1b2.sh" "$TOOLS/hmmer/v3.1b2.sh"
cp -p "$STAGED/fasttree/v2.1.11.sh" "$TOOLS/fasttree/v2.1.11.sh"

echo "== HMMER 3.1b2"
apptainer exec --bind "$TOOLS:$TOOLS" "$IMG" \
    bash "$TOOLS/hmmer/v3.1b2.sh" "$HMMER_SHA"

echo "== FastTree 2.1.11"
apptainer exec --bind "$TOOLS:$TOOLS" "$IMG" \
    bash "$TOOLS/fasttree/v2.1.11.sh" "$FASTTREE_SHA"

echo "== the store's README, where it said the store takes no new tool"
apptainer exec --bind "$TOOLS:$TOOLS" "$IMG" python3 - "$TOOLS/README.md" <<'PY'
import pathlib
import sys

readme = pathlib.Path(sys.argv[1])
text = readme.read_text()
old = """The store is closed: it holds what a canonical script already runs, and takes no
new tool. A tool a project newly needs is run by the workflow layer, in the
container that layer fetches for it, because that container is pinned by digest
and travels with the run while a built tree here does not (`ARC-CS13`, `ARC-CS14`).
Where a step cannot be a workflow process, so that a script has to call the tool
itself, the user decides that before the tool is built (`ARC-CS15`)."""
new = """The store takes a new tool only where the user has decided that a canonical
script has to call that tool itself, which is what a step that cannot be a
workflow process leaves to them, and a decision record carries the decision
(`ARC-CS14`, `ARC-CS15`). Every other tool a project newly needs is run by the
workflow layer, in the container that layer fetches for it, because that
container is pinned by digest and travels with the run while a built tree here
does not (`ARC-CS13`)."""
if new in text:
    print("the README already carries the amended rule")
elif old in text:
    readme.write_text(text.replace(old, new))
    print("the README now states when the store takes a new tool")
else:
    sys.exit("the paragraph about the closed store is not in the README as expected; "
             "nothing was changed")
PY

echo "== index.tsv"
apptainer exec --bind "$TOOLS:$TOOLS" --bind "$META:$META" "$IMG" \
    python3 "$META/tools/tool_index.py"

echo
grep -E "^(hmmer|fasttree)/" "$TOOLS/index.tsv" | cut -f1-6
echo "Done"
