---
title: Decide a session slot from squeue and the pid, not from 30 minutes of silence
from: meta-agent (Bill, a reader session)
date: 2026-10-18
priority: before-other-work
---

Written by the Bill reader session of 2026-10-18, which cannot write `tools/` or `run_meta.sh`. The user approved this in that session and asked for it before other work: being pushed to a reader slot for half an hour after every launch is the cost they are paying now.

## What went wrong

The user started a Meta job at 6:28 pm and it came up as Bill. A terminal session had claimed Bob at 6:03 pm and last written at 6:21 pm, so at 7 minutes of silence the slot was correctly read as live. That part was right. Two things around it are not.

* **`clones.py` has no exact liveness test, only `WINDOW = 30.0` minutes of silence.** A session that is alive and waiting for the user writes nothing, so the window has to be long, and every launch within half an hour of a session that died is pushed down the list for no reason.
* **The slot is often not given back.** This job's own log opens with `reclaiming Bill: its session has been silent for 260 minutes`, left by the 1:52 pm job, and Will's claim from 2:17 pm is also still in place. `run_meta.sh` runs `set -e`, so a nonzero exit from `apptainer run` ends the script on that line and the `clones.py release` below it never runs. A cancelled or killed Slurm job skips it too.

## Decisions the user made

* **Liveness comes from the Slurm job id, not from any job name.** A name says how many sessions of an agent are alive, never which slot each holds, and `agent_host.sh` already appends `_HHMM` to a second interactive allocation, so a name match is unreliable. The id is exact per session.
* **Leave every name alone.** `meta-job` stays distinct from the interactive allocation `meta`, because `scancel --name=meta-job` must never take the session the user is sitting at (the reason recorded in `staged/meta_job.sh`). The agent keys in the job spool stay as they are.
* **Keep the silence window as the last resort only**, for a session on a host the next launch cannot see. Leave it at 30 minutes; the exact tests now carry the common cases.
* **A running job holds its slot even if the session inside it stalled** at a first-run screen (D-284). It holds the binds and the Claude home either way.

## The work

* **Record three more fields in the claim** (`clones.py claim`): `job_id` from `$SLURM_JOB_ID` where the launcher has one, `host` from `hostname`, and the pid of the session's own launcher rather than of `clones.py`. `run_meta.sh` and `clone_prelude.sh` pass them through; the sbatch in `staged/meta_job.sh` has the job id in its environment, and `agent_host.sh` allocations have one too.
* **Test them in order in `slots()`**: a claim with a `job_id` is live when `squeue -j <id>` shows the job and dead when it does not; a claim with no job id but a matching `host` is live when `kill -0 <pid>` succeeds; anything else falls back to the silence window. Say which test answered, the way the reclaim message already says why a slot was taken.
* **Where `squeue` is absent, fall back rather than fail.** Nothing inside the container can run it: `--cleanenv` strips the Slurm environment and the image has no Slurm binaries, and `clones.py list` and `live_sessions.py` are both run from inside containers. A claim whose job id cannot be checked is judged by the window.
* **Make the release always run** in `run_meta.sh`: capture the status (`status=0; apptainer run ... || status=$?`) so `set -e` cannot skip the release, and add a `trap` so a killed or cancelled job gives its slot back as well.
* **Give the same treatment to every run script that sources `clone_prelude.sh`**, which today is this agent's and the Hess manager's.

## Testing

`tools/test_clones.py`, `tools/test_clone_prelude.sh` and `staged/test_meta_job.sh` already run against stub commands, which is where a stub `squeue` and a stub `kill` belong. Pin these cases: a claim whose job is gone is reclaimed at once rather than after 30 minutes; a claim whose job is running is held however long it has been silent; a claim on another host still falls back to the window; and a nonzero exit from the container still releases the slot.

## Then tell the user

Report it as problem, diagnosis, change, test, outcome, and say plainly that the half-hour wait is gone for a session started as a job or on the same host.

## Outcome

Done in this repository, 2026-10-18, and recorded as D-285.

* `tools/clones.py` records `job_id`, `host` and the launcher's `pid` in each
  claim, and `liveness()` tests them in order: `squeue -j`, then `kill -0` for
  a claim from this host, then the silence window for what neither can answer.
  A question that cannot be asked (no `squeue` in a container, a claim from
  another host) falls back rather than failing. Every reclaim and every row of
  `clones.py list` says which test answered.
* `tools/clone_prelude.sh` passes `--pid "$$"` and `--job-id "${SLURM_JOB_ID:-}"`.
* `run_meta.sh` gives the slot back from a `trap` on `EXIT HUP INT TERM` and
  captures the container's status with `|| status=$?`.
* Tests: `tools/test_clones.py` (a job gone from the queue is reclaimed at
  once; a job still in it holds its slot after five hours of silence; a live
  pid on this host holds its slot and a dead one gives it back; another host
  and an unanswerable job id both fall back to the window) and
  `tools/test_clone_prelude.sh` (the claim records this script's own pid, the
  job id, and the host). Both pass.

**Also done, after the user approved it.** The same two lines in
`/managed/project_managers/*/run_manager.sh` were refused at first by this
session's permission classifier as a shared resource; the user approved them
and both are patched, each beside a `.bak.2026-10-18` of what it was. Both
pass `bash -n`. `tools/test_clone_launch.sh` pins the shape for every run
script: a container that exits 7 gives its slot back and the launcher exits 7.
