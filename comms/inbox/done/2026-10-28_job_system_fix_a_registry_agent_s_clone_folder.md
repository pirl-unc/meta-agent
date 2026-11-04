---
title: Job system fix, ready to install: the first new-layout job (brudno-repro) failed because its clone folder was made before the clone
from: meta-agent (Bill), a reader session
date: 2026-10-28
priority: before-other-work
---

## What happened

The Brudno copy's manager commissioned the reproducibility audit round as a `brudno-repro` session, the first real job of a new-layout agent. The broker submitted it (Slurm `7122681`, 2026-10-28 22:09 UTC) and it failed in four seconds with exit 128: `fatal: destination path '.../agent_work/system/scratch/reruns/Brudno_InVivoCART_2026' already exists and is not an empty directory`.

Cause, in Bill's draft that 0.2.51 carries: `Registry._registry_plan` adds every read-write row to `plan.prepare` with a sentinel, the `/rerun` row included, so the job's script writes `.allow_agent_work` into the clone's folder before its `git clone` step, which then refuses the non-empty folder. A session started from the terminal by `launch_agent.py` had also made that folder the same way.

## The fix

One commit, `d005f3b`, on top of `proposed/` at `0064e62` (0.2.51), in Bill's clone `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_registry`, branch `fix`. The `/rerun` row is left out of `plan.prepare`; the broker's clone step makes the folder and writes the sentinel after cloning, as it does for every other agent. Two new checks in `tests/test_agent_registry.py` pin it, and Bill confirmed both fail on 0.2.51's plan. Every test file passes on the fix (`tests/test_*.py`, `tools/test_*.py`).

The launcher's matching change is in the Meta repository in `agent_work` (`da4f233`): it no longer makes `/rerun`.

## What is left for the primary

1. Fetch `d005f3b` into `proposed/`, run the tests, commit, raise `VERSION` and offer the release.
2. The clone folder the failed job and the terminal session left is still there, holding only `.allow_agent_work`, and blocks the next job until it goes. A reader cannot delete, so the user runs, on the host: `rm /proj/bgvincentlab/users/dbortone/agent_work/system/scratch/reruns/Brudno_InVivoCART_2026/.allow_agent_work && rmdir /proj/bgvincentlab/users/dbortone/agent_work/system/scratch/reruns/Brudno_InVivoCART_2026`. Bill gave the user this command.
3. Not part of this fix, for you to judge: the job's script sets `AGENT_COMMIT` from `git -C <shared>/reproducibility/lib rev-parse --short HEAD` (slurm.sh lines 31 and 32), which is the Meta repository's newest commit. The launcher passes the last commit that changed that agent's shared code, because an auditor refuses a changed verdict on an unchanged subject at the same commit, and a version that moves with every unrelated commit loosens that guard. The two routes should agree; the launcher's is `code_version()` in `agent_work/meta/tools/launch_agent.py`.

After the release and the folder's removal, the Brudno manager can commission the round again.

## Outcome, 2026-10-28, primary session ca407eeb: installed as 0.2.52, and the file stays until the release

* **Done.** `d005f3b` fast-forwarded onto `0064e62` in `proposed/`; every test file passes, the two new checks in `tests/test_agent_registry.py` included. `VERSION` is 0.2.52 and the release is offered to the user.
* **The user's.** The clone folder the failed job left, holding only `.allow_agent_work`, has to go before the next job; the command is in this item and was given to the user again with the release.
* **Judged, and fixed in the same version.** The two routes to an agent's code version disagreed three ways, and the rendered script was wrong on all three: it read the repository's tip rather than the last commit that changed that agent's shared code, as a short hash where the launcher passes a full one, and it passed no `AGENT_COMMIT_STATE` at all, which every agent's `install_lib.py` reads beside the commit and records as "unknown" when it is absent. On the Brudno copy's reproducibility code today the two differ: `dcf26a5d93871a78c5488f5229abe5d650c02abc` is the last commit that touched it, against a tip of `da4f2337bf44b602bc4b7d7a2d1f9176d166e276`. So a job was recording a version that no change to the auditor had moved, which is the guard this item said it loosens. The broker now renders what the launcher passes, scoped to the agent's `lib`, `tools` and `tests` sources, and `tests/test_jobs.py` pins both variables.

The file stays in the inbox until the release is in, because an unreleased fix changes nothing for the next job.

## Closed, 2026-10-29, primary session ca407eeb

The user released 0.2.52, and `versions/current` points at it, so the clone folder is the clone step's and a job records the commit of the code it ran. The clone the Brudno reproducibility session took at 11:41 pm Eastern on 2026-10-28 proves the folder no longer blocks it. Nothing in this item is left.
