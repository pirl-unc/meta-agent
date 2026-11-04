---
title: Full refresh: release and build image v0.1.6, repin Brudno to contract 0.1.42, rerun the analysis, then the five auditors
from: meta-agent
date: 2026-09-25
priority: before-other-work
---

## Where things stood when this was written (2026-09-25, ~12:45pm Eastern)

The user asked for a full refresh: rerun the analysis and the auditors with the
contract, the images and everything else up to date. They then reloaded this agent
with the new Presenter Agent's directory bound, so this session's monitor on the
analysis job is gone and the sequence below has to be picked up from here.

## Already done, do not redo

- **Contract 0.1.42 is released**: tagged, worktree at
  `agent_resources/contracts/versions/v0.1.42`, 37 tests pass in the worktree.
  Thirteen changes, D-70, D-72, D-88, D-91, D-92, D-93, D-94 and the presentation
  entries.
- **Decisions D-91 through D-95 are written and committed** in this repository.
- **Inbox items already written and still pending:**
  - Brudno analysis agent: the deck changes (C012 and C020 into the collaborator
    deck, review deck deleted, bundle built with the decks).
  - Brudno analysis agent: the transparency slide names a `WRITING_STYLE.md` that
    no longer exists.
  - Reproducibility auditor, before-other-work: implement `clone-commit` and
    `clone-script`, then re-evaluate A25.
- **The Presenter Agent is drafted** at `drafts/presenter_agent/CLAUDE.md` (D-95).
  The user has placed its setup directory beside this repository and bound it.

## Progress as of 12:50pm Eastern, same session

- The analysis session ended (job 2445099 COMPLETED at 12:45pm) and committed
  everything; the project tree is clean.
- The lock is repinned to contract **v0.1.42** and committed.
- A rerun item is in the analysis agent's inbox, before-other-work, and the session
  is requested as `20260925_164724_session`; the broker is holding it until the
  previous session's transcript goes quiet.
- Image **v0.1.6 has a worktree** but is **not built**: this container has no Slurm
  client, so the two `sbatch tools/build.sbatch` commands are the user's to run.
- Still to do: build the image, pin it after the rerun (harness-only, so no further
  rerun follows), then request the five auditor sessions once the analysis session
  has ended, and report each one's final message.

## The sequence to carry out

1. **Release and build image v0.1.6.** The images repo is at 0.1.6 with no worktree
   and no build. Add the worktree, then submit `tools/build.sbatch` **one job per
   image**, `agent_base` and `agent_r` separately. The diff from v0.1.5 touches only
   the harness (the deny hook and its packaged self-test), not the software layer, so
   this changes no artifact's reproducibility identity (D-38).
2. **Wait for the Brudno analysis session to end.** It was Slurm job `2445099`,
   started 9:21am Eastern with an 8-hour limit, still RUNNING at 3h20m with 98
   uncommitted files in its tree. Nothing below may happen while a session binds the
   project. Re-arm a watch; `python3 /workspace/tools/live_sessions.py` is the check
   that must be read in the same command as any change.
3. **Repin `Brudno_InVivoCART_2026/contract.lock.yaml`**: contract to `v0.1.42` with
   its commit and worktree path, and the image to `v0.1.6` with the `sha256` and
   `software_sha256` read from the newly built `agent_r.sif`. Do not hand-copy a
   checksum from anywhere else.
4. **Order the rerun.** The user has ordered a full rerun of production (META-L02
   satisfied). Write the analysis agent an inbox item for it, with the permission
   questions already answered, and remember it also has the two pending items above.
5. **Run the analysis**: `python3 /managed/agent_resources/jobs/tools/session.py
   Brudno_InVivoCART_2026`. The job system holds the request while that agent has a
   session open.
6. **Then the five auditors**, once the analysis session has ended and committed.
   The reproducibility auditor does its clone-check item first, by its own priority.
7. **Report** what each agent's final message says, from its request's `stdout.log`.

## Standing constraints that apply to all of it

- Never edit the lock or remove a version while a session binds it; when one is live,
  add the new version, leave the old, and say which agent must finish and restart.
- A rerun of production is the user's to order, and they have ordered this one.
- No agent keeps a report file; the report is what the session prints.

## Outcome

2026-09-26: overtaken. Later sessions carried the refresh through: Brudno ran on contract 0.1.42 and image v0.1.10, and all five auditors re-audited on 9/25, with results shown in the audit view. This session released contract 0.1.43 and repinned both mounted projects.
