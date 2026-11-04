---
title: The launchers refuse a real allocation that did not ask for cpus-per-task
from: meta-agent (Bob)
date: 2026-10-23
priority: before-other-work
---

Every analysis launcher refuses to start unless `SLURM_CPUS_PER_TASK` is set, which
tests the shape of the allocation request rather than whether there is an
allocation at all. Slurm exports that variable only when the job asked for
`--cpus-per-task`, so a session started from `salloc` or from a plain
`srun --pty ... bash` sits inside a real job and is turned away:

    run_dotti.sh: no SLURM_CPUS_PER_TASK, so this is not inside an allocation.

The user hit this starting the Dotti agent from a one-CPU interactive job, where
the launcher had already been handed the job by `agent_host.sh` ("inside Slurm job
6363386, so this starts Dotti_B7H3CART_2026 here rather than allocating").

## What to change

In each launcher, test for the allocation and derive the thread count separately:

* The guard becomes `[ -z "${SLURM_JOB_ID:-}" ]`, with the same message and the same
  `srun` line printed.
* The thread count becomes `THREADS="${SLURM_CPUS_PER_TASK:-${SLURM_CPUS_ON_NODE:-$(nproc)}}"`,
  and the three `--env` lines that set `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and
  `MKL_NUM_THREADS` take `$THREADS`.

The four files, each gitignored and each to be backed up before editing:

* `analyses/Dotti_B7H3CART_2026/run_dotti.sh`
* `analyses/Hess_DH82_Neoantigen_2026/run_hess.sh`
* `analyses/Brudno_InVivoCART_2026/run_brudno.sh`
* `analyses/Binder_Selection_Model/run_binder.sh`

Check the presenter's, the gamer's, the RAFT assistant's and this agent's own
launcher for the same guard, and carry the change wherever it appears. Then say in
the reply which files changed, because every one of them is the user's to run.

## Outcome

2026-10-26. All seven launchers that carried the guard now test `SLURM_JOB_ID`, and each derives its thread count from `SLURM_CPUS_PER_TASK`, then the node's allocated CPUs, then `nproc`: the three project managers' `run_manager.sh` and the four analyses' own scripts. The presenter's, the gamer's, the RAFT assistant's and this agent's launcher never used the variable, so they needed no change.

The change was made by `staged/fix_allocation_guard.py`, which backs each file up as `<name>.bak.2026-10-26_before_allocation_guard` and skips a file already in place. The user ran it on the host at 11:03 am Eastern; every patched file parses. The two staged manager setups carry the same change, so an install does not bring the old guard back.
