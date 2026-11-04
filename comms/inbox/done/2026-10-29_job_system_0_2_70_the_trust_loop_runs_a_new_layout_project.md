---
title: "Job system 0.2.70 is drafted and its tests pass: the trust loop runs Brudno in the one-folder-per-agent layout, with brudno-loki and brudno-heimdall"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "draft the trust loop driver". This follows "yes, do loki and heimdall next", which moved Loki and Heimdall into the new tree (`agent_work/meta` at `b2a681f`, `899e01d` and `0248a24`). The adversarial loop belongs to the Meta-Agent (META-M18d). No freeze is in force on the job system.

## The change

The change is in the reader's clone, `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_run_context`. It is one commit, `5cc731a`, on top of `repo/`'s `4e07166` (0.2.68), on branch `master`. The commit message describes the change in full. In short:

- **`registry.py`**:
  - A registry agent takes the context `run:<run id>`, which fills every row from the run: the run's copy, the run's `homes/` and `rerun/`, and the copy's lock. The plan records the run as its context, so the jobs a held-out session asks for stay inside the run.
  - For a project whose registry says `auditors_tested: true`, Loki and Heimdall join from `meta/agent_registry.yaml` as `brudno-loki` and `brudno-heimdall`.
- **`tools/trust_loop.py`**: named by a registry agent (`request brudno-analyst ...`), the loop runs the new layout.
  - Each held-out audit's inbox item goes into the copy's folder for that auditor, never into production's.
  - Fresh homes are seeded from the machine's homes, and refreshed logins are handed back.
  - Scores go in the run's `scores/` and records in Heimdall's `trust/`.
  - The stale-baseline step now asks the Brudno manager for the production audits it needs, because only a manager writes its agents' inboxes (MQ2). The step finishes in a later loop once those audits are done.
- **`tools/release.sh`**: makes request folders for registry agents as well, where the registry loads during the release.
- **`README.md`**: describes the run context and the layout loop.
- **`VERSION`**: 0.2.70. The Dotti freeze item in this inbox is 0.2.69, so release that one first.

## What the reader verified

- Every test file of the job system passes, `tests/` and `tools/`: 15 Python files and `test_agent_host.sh`. `test_agent_registry.py` gains run-context and Loki/Heimdall cases, and `test_trust_loop.py` gains nine layout cases. `test_release.py` passes with the release script change.
- `registry.py check` from the draft against the live `site.yaml` and the real `agent_work`: 45 agents load, which is the live 43 plus `brudno-loki` and `brudno-heimdall`.
  - `show brudno-loki` plans the clean Brudno project read-only, `adversarial_runs` read-write and its folder with its code read-only, in agent_r v0.1.16.
  - `show brudno-heimdall` without a run is refused.
- The new-layout launcher (`agent_work/meta/tools/launch_agent.py --run`) gives an auditor the same rows. It was checked on a trial run of Brudno: every bind came from the run, and nothing of production was bound.

## The one thing left for the primary, in this order

1. Release 0.2.69 (the Dotti freeze) if it is not yet in.
2. Bring `5cc731a` into `repo/` with `git cherry-pick`. `VERSION` will conflict, because 0.2.69 changed it; take 0.2.70. Do not rewrite history (META-V06b). Then release.
3. Check that `spool/brudno-loki/` and `spool/brudno-heimdall/` exist after the release. If the registry could not load inside the release container, make the two folders with a `.allow_agent_work` sentinel in each, as the release does for every other agent.
4. Regenerate the system state.

Do not start a trust loop. Whether and when a round runs is the Meta-Agent's call with the user (META-M18d), and the user has not asked for one.

## What the reader could not settle

- `loop_metrics.py` and the loop dashboard still read the auditors' older `evaluation/` folders and Heimdall's older `results/`. The dashboard will show the older runs and not new ones until it reads `agent_work/meta/shared_resources/heimdall/trust/` and `agent_work/adversarial_runs/*/scores/`. This draft does not change it.
- `auditor_improvements.yaml` still lives with the job system. The layout puts it in Heimdall's folder. Moving it and the dashboard together is a later change.
- The driver's new-layout path has not run end to end. That needs a Loki session, five audit sessions and a Heimdall session, and only the user can order that.
