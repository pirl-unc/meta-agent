#!/bin/bash
#SBATCH --job-name=remove-unused-releases
#SBATCH --partition=general
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=2:00:00
#SBATCH --output=%x-%j.log
#
# Remove the workflow releases that nothing uses, by the user's rule of 2026-11-04
# (MQ94): a release is kept only where a project's lock pins it, a run's own .raft.cfg
# names it, or a test reads it. The four below are named by none of those; v0.1.8 is
# named by nothing at all and the other three only in the RAFT assistant's documents.
#
# **As a batch job:** `sbatch` this from a login node. It is a batch job rather than a
# pasted command because it changes the write bit on 15,561 directories and unlinks
# 78,231 files over NFS, which runs longer than anyone will sit with it.
#
# A release is frozen with every file and directory read-only, which is why `rm -r`
# alone reports permission denied on each one. Only the directories need the write bit
# back for their entries to be unlinked.
#
# It refuses while any agent session but the Meta-Agent's own is live, because a session
# of either project's RAFT run designer binds the whole releases folder (META-V03). The
# Meta-Agent's own session and its readers are not blockers: they bind the folder that
# holds the releases and read no release, and this maintenance is theirs to do.
set -euo pipefail

TREE=/vast/som/bgvincentlab/users/dbortone/agent_work
W="$TREE/analysis_agent_def/shared_resources/workflows/versions"
GOING=(v0.1.0 v0.1.2 v0.1.5 v0.1.8)

echo "== live sessions, read before anything is touched"
python3 "$TREE/meta/tools/live_sessions.py" || true

# Which agents bind the releases is read from the four registries rather than listed
# here, so this cannot drift from them. A live session of one of those is the blocker.
BINDERS=$(python3 - "$TREE" <<'PY'
import pathlib, sys, yaml
tree = pathlib.Path(sys.argv[1])
names = set()
for reg in sorted((tree / "analyses").glob("*/meta_data/agent_registry.yaml")):
    doc = yaml.safe_load(reg.read_text()) or {}
    for a in doc.get("agents") or []:
        if any("workflows" in str(b.get("from", "")) for b in a.get("binds") or []):
            names.add(a["name"])
print(" ".join(sorted(names)))
PY
)
echo "== agents whose sessions bind the releases: ${BINDERS:-none}"
for a in $BINDERS; do
    if python3 "$TREE/meta/tools/live_sessions.py" | grep '^LIVE' | grep -q "$a"; then
        echo "a session of $a is live and binds the releases; nothing removed." >&2
        exit 1
    fi
done

for v in "${GOING[@]}"; do
    [ -d "$W/$v" ] || { echo "$v is already gone"; continue; }
    echo "== $v: $(du -sh "$W/$v" | cut -f1)"
    find "$W/$v" -type d -exec chmod u+w {} +
    rm -rf "$W/$v"
    echo "   removed"
done

echo "== what is left"
ls "$W"
du -sh "$W"
