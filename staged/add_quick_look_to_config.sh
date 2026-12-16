#!/bin/bash
# Names the Quick_Look project's data in the launcher's machine configuration.
#
# Quick_Look reads two folders it does not own: the TCGA data store, read-write
# until its analysis agent has deduplicated it and read-only after, and the SITC
# data store, read-only. Each is a `projects.Quick_Look.inputs` entry, which the
# launcher fills into the binds written as {tcga} and {sitc}. The project's own
# data folder is where it keeps a downloaded reference table, and this makes it.
# system/config.yaml is read-only to the Meta-Agent, so this is handed over.
#
# **On a login node:** on the host, not in an agent session. It keeps a dated copy
# of the file beside it, adds the block, and prints the block it wrote. Running it
# again finds Quick_Look already there and changes nothing.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}
CONFIG=$ROOT/system/config.yaml
STORE=${STORE:-/vast/som/bgvincentlab/datasets}

[ -f "$CONFIG" ] || { echo "no such file: $CONFIG" >&2; exit 1; }

if grep -qE '^  Quick_Look:' "$CONFIG"; then
    echo "Quick_Look is already named in $CONFIG; nothing changed"
else
    for d in "$STORE/TCGA" "$STORE/SITC"; do
        [ -d "$d" ] || { echo "no such data folder: $d" >&2; exit 1; }
    done
    mkdir -p "$STORE/Quick_Look"
    cp -p "$CONFIG" "$CONFIG.bak_$(date +%Y%m%d_%H%M%S)_before_quick_look"
    python3 - "$CONFIG" "$STORE" <<'PY'
import sys
path, store = sys.argv[1], sys.argv[2]
with open(path) as f:
    lines = f.readlines()
block = ["  Quick_Look:\n",
         f"    data: {store}/Quick_Look\n",
         "    inputs:\n",
         f"      tcga: {store}/TCGA\n",
         f"      sitc: {store}/SITC\n"]
for i, line in enumerate(lines):
    if line.startswith("machine:"):
        lines[i:i] = block
        break
else:
    lines.extend(block)
with open(path, "w") as f:
    f.writelines(lines)
PY
    echo "added Quick_Look to $CONFIG"
fi

sed -n '/^projects:/,/^machine:/p' "$CONFIG" | grep -A4 '^  Quick_Look:'
