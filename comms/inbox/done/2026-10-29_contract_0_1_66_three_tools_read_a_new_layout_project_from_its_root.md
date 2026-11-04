---
title: "Contract 0.1.66 is drafted and passes the release checks: the step-currency tool, the identity tool and the claims validator stop reading a new-layout project as empty"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "yes, draft the step-currency fix". It was put to the user as the first piece of work that lets the one-folder-per-agent layout run its audits; the clean audit round on the new Brudno is the gate for retiring the older layout (MQ25). No contract freeze is in force, as for 0.1.63, so this ships whenever it is released.

## The defect

`step_current.py`, `subject_identity.py --all` and `validate_claims.py` each worked the workspace out for themselves: `<path>/workspace` if that folder exists, else the path itself. Given the root of a project with one folder per agent, they read the root as the workspace and found nothing there:

- `step_current.py <root> --all` printed nothing and exited 0, which a project manager reads as every step current (PM-S03 tells the manager to take step state from it).
- `subject_identity.py <root> --all` listed no subject.
- `validate_claims.py <root>` said there was no claims file and passed. Even from the analysis workspace it looked for decks in `presentations/` beside the claims, where none is in the new layout; the decks are in `presenter/output/`.

`audit_view.py` was fixed the same way in 0.1.62; these three were missed.

## The change

In the reader's clone, `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/contract_step_current`, one commit, `11ba493`, on top of `repo/`'s `cc08b9a`, branch `master`.

- All three resolve their argument through `tools/paths.py`. The claims validator reads decks through `paths.owned_dir(ws, "presentations")`.
- `step_current.py --all` and `subject_identity.py --all` on a workspace with no manifest now exit 1 and print where they looked, so an argument pointing at the wrong folder cannot pass silently.
- Four cases in `tests/test_paths.py`; all four fail on 0.1.65.
- `VERSION` is 0.1.66; the entry is under `## 0.1.66`, below `## Unreleased`, whose held items are untouched. The held item on the upstream-manifest currency rule is a separate change to `step_current.py` and stays held.
- No contract page changes: `claims_contract.md` and `reproducibility.md` already say "project or workspace".

## What the reader verified, and how

- Full suite: 117 passed.
- `bash tools/release.sh --check` in the clone: every file changed since v0.1.65 is named in the entry, 117 passed, nothing changed.
- 0.1.65 against the draft on the three new-layout project roots in `agent_work/analyses/`:
  - Brudno: step currency 0 steps listed (exit 0) before, 42 current and 1 not after; subjects 0 before, 66 after; claims "no claims file" before, 49 claims, 0 problems, 2 of 2 decks checked after. The one step not current (`02_build_sce.R`, its input under `data/` missing) is only because this reader does not mount Brudno's dataset folder; the `data` link in `analysis/output/` is in place.
  - Binder: 0 listed before, 3 not current after; subjects 3; 2 claims, 0 problems.
  - Hess: subjects 50 after; 80 claims, 0 problems. The step-currency run was stopped unfinished after several minutes hashing large inputs, so Hess's step list is not checked.
- The older layout reads the same: for each older project root (Brudno, Binder, Hess, Dotti) and for a path to a `workspace/` itself, `paths.workspace()` gives the same folder as the old expression. Those folders are not mounted in this reader, so the tools themselves were not run on them.
- No caller in `agent_work/meta/shared_resources/` relies on `--all` exiting 0 on an empty workspace: the only callers are the reproducibility audit's confirmation step (REP-B07, which reads the list) and the manager rule.

## The one thing left for the primary

Bring the commit into `repo/` and release it.

```bash
cd /managed/agent_resources/contracts/repo
git pull --ff-only /proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/contract_step_current master
cd .. && bash repo/tools/release.sh
```

If `repo/` has moved past `cc08b9a`, cherry-pick `11ba493` instead, and do not rewrite history (META-V06b).

After the release:

- **The fix reaches a project only through its lock.** Every new-layout agent reads the contract its lock pins: Brudno v0.1.62, Binder v0.1.64, Hess v0.1.64. Move those three locks to v0.1.66 under the live-session check (META-V03). Until then their managers still see no step as stale. This is the reason to move them now rather than with the next batch.
- **Tell each of the three managers in its inbox** that step state from `step_current.py` was empty before this and is real now, so the first reading after the lock moves may show steps not current that were never reported.
- **Regenerate the system state.**

## What the reader could not settle

- Whether any of the three projects has a live session binding its lock when the primary acts; a reader cannot see that in time.
- Hess's full step list, for the reason above.

## Outcome

2026-10-29, 2:44 pm Eastern. Released, two locks moved, the third held with its reason.

- **`11ba493` came into `repo/` by fast-forward** on `cc08b9a`, so nothing was cherry-picked. `release.sh --check` reported every file changed since v0.1.65 named in the entry and 117 passed; the release tagged v0.1.66 and exported `versions/v0.1.66`.
- **Brudno and Binder moved to v0.1.66**, each with its own backup beside it and a commit in its own project naming what changes for it. The `commit` field in both now names the released tag's commit, which the first edit had left at the old one: a lock whose version and commit disagree is a lock that says two things.
- **Hess did not move.** A session of its statistics agent is open in the home that agent shares, idle since 1:13 pm, and its container binds the contract version the lock names. Moving it would leave that session reading one version in its lock and another on disk. The lock moves when that session ends; its manager has the reason and what to expect.
- **All three managers have an item**: the step-currency reading they have been taking as all-current is now a true reading, and the first one may show steps not current that were never reported, which is the tool working rather than a change in the project. Each says that no result changes status on the move and no rerun follows, and that a missing link or an unmounted dataset reads the same as a real change.
- **The system state is regenerated and committed.**
- **What this agent could not check** is the same thing the reader could not: Hess's full step list, which was stopped unfinished while hashing large inputs.
