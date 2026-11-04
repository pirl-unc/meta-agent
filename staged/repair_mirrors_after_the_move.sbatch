#!/bin/bash
#SBATCH --job-name=repair-mirrors
#SBATCH --partition=general
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=1:00:00
#SBATCH --output=/proj/bgvincentlab/users/dbortone/agent_work/system/scratch/repair_mirrors-%j.log
#
# Every repository the approved move restarted has a history unrelated to the one its
# mirror holds, so the broker's mirror pass rejects it from now on (MQ81). This runs
# tools/repair_mirror.sh for each one: it keeps the mirror's current master as a dated
# branch, then force-fetches the new history inside the agent image.
#
# As a batch job, because repair_mirror.sh runs a container and a login node has no
# container runtime:
#
#     sbatch /proj/bgvincentlab/users/dbortone/agent_work/meta/staged/repair_mirrors_after_the_move.sbatch
#
# The log ends with "all five mirrors follow the restarted histories" when it worked.
# analysis_agent_def is not in the list: it is new, has no mirror yet, and the broker's
# next pass creates one.
set -uo pipefail
TREE=/proj/bgvincentlab/users/dbortone/agent_work
REPAIR=$TREE/meta/tools/repair_mirror.sh
failed=0
for which in meta Brudno_InVivoCART_2026 Dotti_B7H3CART_2026 \
             Hess_DH82_Neoantigen_2026 Binder_Selection_Model; do
    echo "######## $which"
    bash "$REPAIR" "$which" || { echo "!!!! $which failed"; failed=$((failed + 1)); }
done
if [ "$failed" -eq 0 ]; then
    echo "all five mirrors follow the restarted histories"
else
    echo "$failed mirror(s) were not repaired; the lines above say why"
    exit 1
fi
