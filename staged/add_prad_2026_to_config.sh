#!/bin/bash
# Names the PRAD_2026 project's data in the launcher's machine configuration.
#
# PRAD_2026 runs the latest LENS (upstream v1.9.4) on the P-RAD cohort (the user,
# 2026-12-10, MQ183). Its data is the temporary Longleaf copy of the P-RAD transfer,
# /vast/som/bgvincentlab/datasets/PRAD_2026, which already exists: this script makes
# no folder, it only writes the `projects.PRAD_2026.data` entry the binds written as
# {data} are filled from. system/config.yaml is read-only to the Meta-Agent, so this
# is handed over.
#
# **On a login node:** on the host, not in an agent session. It keeps a dated copy
# of the file beside it, adds the block, and prints the block it wrote. Running it
# again finds PRAD_2026 already there and changes nothing.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}
CONFIG=$ROOT/system/config.yaml
DATA=${DATA:-/vast/som/bgvincentlab/datasets/PRAD_2026}

[ -f "$CONFIG" ] || { echo "no such file: $CONFIG" >&2; exit 1; }

if grep -qE '^  PRAD_2026:' "$CONFIG"; then
    echo "PRAD_2026 is already named in $CONFIG; nothing changed"
else
    [ -d "$DATA" ] || { echo "no such data folder: $DATA" >&2; exit 1; }
    cp -p "$CONFIG" "$CONFIG.bak_$(date +%Y%m%d_%H%M%S)_before_prad_2026"
    python3 - "$CONFIG" "$DATA" <<'PY'
import sys
path, data = sys.argv[1], sys.argv[2]
with open(path) as f:
    lines = f.readlines()
block = ["  PRAD_2026:\n",
         f"    data: {data}\n"]
for i, line in enumerate(lines):
    if line.startswith("machine:"):
        lines[i:i] = block
        break
else:
    lines.extend(block)
with open(path, "w") as f:
    f.writelines(lines)
PY
    echo "added PRAD_2026 to $CONFIG"
fi

sed -n '/^projects:/,/^machine:/p' "$CONFIG" | grep -A1 '^  PRAD_2026:'
