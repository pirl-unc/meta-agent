#!/bin/bash
# Run broker.py as a Slurm job that keeps itself alive, for a cluster whose login
# nodes refuse user crontabs. Submit it once, from a node with sbatch:
#
#     sbatch --export=ALL,JOBS_DIR=/path/to/agent_resources/jobs /path/to/agent_resources/jobs/versions/current/broker.sbatch
#
# The code it runs is the released version versions/current points at, resolved when
# the job starts; nothing under repo/, which the Meta-Agent writes, is ever run (D-103).
# At its start the job submits its successor with --dependency=afterany on itself,
# so when this job ends for any reason (time limit, node failure, scancel of this
# id alone) the next one begins and picks up every job still in Slurm. When a release
# moves versions/current, the running loop exits with 75 and the successor starts on
# the new version. Only one chain can run: the lock file .broker.lock is held for the
# life of the loop, and a second chain that finds it held exits without a successor.
# To stop the chain:
#
#     scancel --name=broker        # cancels the running job and the queued successor
#
# Output goes to broker.log in JOBS_DIR.
#SBATCH --job-name=broker
#SBATCH --partition=general
#SBATCH --time=1-00:00:00
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --output=/dev/null
set -uo pipefail

: "${JOBS_DIR:?set JOBS_DIR to the agent_resources/jobs folder with --export}"
cd "$JOBS_DIR"
LOG=broker.log
exec >>"$LOG" 2>&1
CODE="$(readlink -f "$JOBS_DIR/versions/current")"
echo "[$(date -u +%FT%TZ)] broker job ${SLURM_JOB_ID:-?} starting on $(hostname), version $(basename "$CODE")"

# One chain only.
exec 9>.broker.lock
if ! flock -n 9; then
    echo "[$(date -u +%FT%TZ)] another broker holds .broker.lock; exiting without a successor"
    exit 0
fi

# Queue the successor before doing anything else, so a loss of this job for any
# reason (including its time limit) hands over without a gap.
successor="$(sbatch --parsable --dependency=afterany:"$SLURM_JOB_ID" --export=ALL,JOBS_DIR="$JOBS_DIR" "$JOBS_DIR/versions/current/broker.sbatch")"
echo "[$(date -u +%FT%TZ)] successor queued: $successor"

started=$(date +%s)
python3 "$CODE/broker.py" "$JOBS_DIR"
rc=$?
ran=$(( $(date +%s) - started ))

# Exit 75 means a release moved versions/current and the loop stepped aside for the
# successor, which starts on the new version; that is a handover, however quick.
# Any other exit within a minute is a broken setup, not a time limit; do not let
# the chain spin. Cancel the successor and leave the reason in the log.
if (( rc != 75 && ran < 60 )); then
    echo "[$(date -u +%FT%TZ)] broker.py exited after ${ran}s with code $rc; cancelling successor $successor and stopping the chain"
    scancel "$successor"
    exit 1
fi
echo "[$(date -u +%FT%TZ)] broker.py ended after ${ran}s with code $rc; successor $successor takes over"
