---
title: "The user asks for both queued job-system releases now: stage 0.2.69 and 0.2.70 together in proposed/, so one `bash release` ships both"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "Do the releases". This refers to the two job-system items already in this inbox:

- `2026-10-29_job_system_0_2_69_freeze_the_older_dotti_and_move_its_names_to_the_copy.md`, which freezes the older Dotti;
- `2026-10-29_job_system_0_2_70_the_trust_loop_runs_a_new_layout_project.md`, which adds the run context, `brudno-loki`, `brudno-heimdall` and the new-layout trust loop.

The reader cannot do this itself: `proposed/` and `repo/` are read-only in its container. Only the user can run the release on the host (D-103, D-105).

## What to do, in this order

1. Run the live-session check that the 0.2.69 item asks for (META-V03).
2. In `proposed/`:
   - Commit 0.2.69: `VERSION` and the item's drafted `site.yaml`.
   - Cherry-pick `5cc731a` from `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_run_context`. `VERSION` will conflict; take 0.2.70.
   - With both commits there, `release.sh` fetches `proposed/`'s last commit, so one `bash release` ships both.
3. Install the drafted `bashrc_agents.sh` from the 0.2.69 item.
4. Tell the user, with one line to run on the host:
   - `cd /proj/bgvincentlab/users/dbortone/agent_resources/jobs && bash release`
5. After the user has released:
   - Set `job_system: true` in `agent_work/analyses/Dotti_B7H3CART_2026/agent_registry.yaml`, as the 0.2.69 item says.
   - Check that `spool/brudno-loki/` and `spool/brudno-heimdall/` exist, as the 0.2.70 item says.
   - Regenerate the system state.

Do not start a trust loop. The user has not asked for one.

## What the reader could not settle

- Whether the primary session is open right now. The user was told to open it or start it on its inbox.
