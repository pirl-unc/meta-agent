---
title: "Job system 0.2.69: freeze the older Dotti and move its four names to the copy, then switch the copy's registry on"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "yes, freeze it", answering whether to freeze the older Dotti now that its copy in the one-folder-per-agent layout is built. The user had also asked for the switch to go fast. This is the same change as the Hess freeze (0.2.62) and the Binder freeze (MQ27), for the last project in the older layout. After it, every older project is frozen, which is MQ26's trigger for bringing the older auditors' improvements over.

## What is built

- The copy: `/proj/bgvincentlab/users/dbortone/agent_work/analyses/Dotti_B7H3CART_2026`, cloned from the older project at `7e0acd9` with its history, plus its untracked audit results and review. The reshape commit is the newest one there.
- Ten agents: manager, analysis, RAFT run designer, the five audits, the Scientific Context Review and the presenter. Hooks, channels and skills come from `tools/inbox.py --install`, which committed them.
- The 27 GB run directory stays in the older project and is bound read-only at its own path, as Hess's is (MQ29).
- The lock names contract 0.1.66 and agent_r 0.1.17, matching Hess.
- `agent_work/system/config.yaml` has Dotti's data entry.

## What the reader verified

- `launch_agent.py Dotti_B7H3CART_2026 <agent> --print-binds` resolves for all ten agents. `test_launch_agent.sh` passes; its expected Brudno list was updated to contract 0.1.66 in `agent_work/meta` (`8bc8e6d`).
- `audit_view.py` from 0.1.66 gives the same counts on the older Dotti and on the copy: 13 PASS, 93 STALE. `validate_claims.py` on the copy: 9 claims, 0 problems, 2 of 2 decks checked.
- `registry.py check` against the live `site.yaml`: 43 agents load. Against the draft `site.yaml`, with a copy of the Dotti registry set to `job_system: true`: 53 agents load, the 10 Dotti ones among them. `show dotti-analyst` and `show dotti-raft --job` plan their binds, including the run directory and the workflows release.

## The drafts

In `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_dotti_freeze/`:

- `site.yaml`: the live file plus three changes. Dotti is added to `layout_projects`, Dotti is added to `frozen_projects`, and the `agent_aliases` lines `dotti-pm`, `dotti`, `dotti-analyst`, `dotti-raft` and `dotti-presenter`, with their comments, are removed. `project_aliases: dotti` stays. The older agents keep their long names.
- `bashrc_agents.sh`: the live `/proj/bgvincentlab/users/dbortone/meta_agent/staged/bashrc_agents.sh` with the eight `dotti-*` functions pointed at the copy. The four plain ones call `agent_work/meta/tools/start_agent.sh Dotti_B7H3CART_2026 <agent>`; the four `-job` ones call `session.py dotti-<agent>`, as Hess's do.

## What is left for the primary, in this order

1. Run the live-session check (META-V03). No session of the older Dotti's agents should be writing when the freeze lands.
2. Install both drafts over the live files, raise the job system's `VERSION` to 0.2.69 with a commit message in the 0.2.62 form, and release.
3. Straight after the release, set `job_system: true` in `agent_work/analyses/Dotti_B7H3CART_2026/agent_registry.yaml` and replace the comment above it with the 0.2.69 one, as Hess's says. Commit there. The running release refuses to load while an alias gives a registry agent's name to another agent, so this must not happen before step 2.
4. Regenerate the system state.

## What the user still has to do, which the reply to them listed

- Sign in three new Claude homes: `analysis_Dotti_B7H3CART_2026`, `project_manager_Dotti_B7H3CART_2026` and `raft_run_designer_Dotti_B7H3CART_2026`. Do this with `start_agent.sh Dotti_B7H3CART_2026 <agent> --sign-in` on a login node. The five shared auditor homes were already listed to them.

## What the reader could not settle

- Whether a session of the older Dotti is live right now. A reader cannot see that in time.
- The older Dotti manager's open outbox items, if any, were not read or carried. The new manager starts from the schedule copied into its `output/`.
