#!/bin/bash
# Names the CDR3 motif signatures project's data in the launcher's machine configuration:
# the MiXCR results whose sample_results/ holds one result per sample.
#
# Every bind an agent's registry row writes as {data} is filled from
# system/config.yaml, projects.<project>.data. That file is read-only to the
# Meta-Agent, so this is handed over rather than run there. Until it names this
# project, a start of any of its agents fails at container creation with
# Apptainer's own message about a missing bind source.
#
# **On a login node:** on the host, not in an agent session. It keeps a dated copy
# of the file beside it, adds the two lines, and prints the project block it wrote.
# Running it again finds the project already there and changes nothing.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}
CONFIG=$ROOT/system/config.yaml
DATA=${DATA:-/vast/som/bgvincentlab/datasets/TCGA/herv_mixcr}

[ -f "$CONFIG" ] || { echo "no such file: $CONFIG" >&2; exit 1; }

if grep -qE '^  CDR3_Motif_Signatures:' "$CONFIG"; then
    echo "CDR3_Motif_Signatures is already named in $CONFIG; nothing changed"
else
    [ -d "$DATA" ] || { echo "no such data folder: $DATA" >&2; exit 1; }
    cp -p "$CONFIG" "$CONFIG.bak_$(date +%Y%m%d_%H%M%S)_before_cdr3"
    python3 - "$CONFIG" "$DATA" <<'PY'
import sys
path, data = sys.argv[1], sys.argv[2]
with open(path) as f:
    lines = f.readlines()
block = [f"  CDR3_Motif_Signatures:\n", f"    data: {data}\n"]
for i, line in enumerate(lines):
    if line.startswith("machine:"):
        lines[i:i] = block
        break
else:
    lines.extend(block)
with open(path, "w") as f:
    f.writelines(lines)
PY
    echo "added CDR3_Motif_Signatures to $CONFIG"
fi

sed -n '/^projects:/,/^machine:/p' "$CONFIG" | grep -A1 '^  CDR3_Motif_Signatures:'
