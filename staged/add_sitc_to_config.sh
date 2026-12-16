#!/bin/bash
# Names the SITC project's data in the launcher's machine configuration.
#
# Every bind an agent's registry row writes as {data} is filled from
# system/config.yaml, projects.<project>.data. That file is read-only to the
# Meta-Agent, so this is handed over rather than run there. Until it names SITC,
# a start of any SITC agent fails at container creation with Apptainer's own
# message about a missing bind source.
#
# **On a login node:** on the host, not in an agent session. It keeps a dated copy
# of the file beside it, adds the two lines, and prints the project block it wrote.
# Running it again finds SITC already there and changes nothing.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}
CONFIG=$ROOT/system/config.yaml
DATA=${DATA:-/vast/som/bgvincentlab/datasets/SITC}

[ -f "$CONFIG" ] || { echo "no such file: $CONFIG" >&2; exit 1; }

if grep -qE '^  SITC:' "$CONFIG"; then
    echo "SITC is already named in $CONFIG; nothing changed"
else
    [ -d "$DATA" ] || { echo "no such data folder: $DATA" >&2; exit 1; }
    cp -p "$CONFIG" "$CONFIG.bak_$(date +%Y%m%d_%H%M%S)_before_sitc"
    python3 - "$CONFIG" "$DATA" <<'PY'
import sys
path, data = sys.argv[1], sys.argv[2]
with open(path) as f:
    lines = f.readlines()
block = [f"  SITC:\n", f"    data: {data}\n"]
for i, line in enumerate(lines):
    if line.startswith("machine:"):
        lines[i:i] = block
        break
else:
    lines.extend(block)
with open(path, "w") as f:
    f.writelines(lines)
PY
    echo "added SITC to $CONFIG"
fi

sed -n '/^projects:/,/^machine:/p' "$CONFIG" | grep -A1 '^  SITC:'
