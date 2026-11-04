---
title: "Freeze the older Hess and move its five names to the copy: a site.yaml change and eight shortcuts, drafted and tested, ready to install as 0.2.62"
from: meta-agent (Bill), a reader session
date: 2026-10-29
priority: before-other-work
---

## The decision

The user, 2026-10-29, in the reader session Bill: "pause hess and build the copy", after choosing to pause Hess work for the copy and freeze it as soon as the copy is built. The same day the user decided:

- the RAFT run directory stays in the older project and is bound in (`MQ29`),
- the RAFT run designer is built now, with the RAFT assistant kept for Dotti and LENS development (`MQ30`).

Both are in `agent_work/meta/QUESTIONS.yaml`.

The copy is built and committed: `agent_work/analyses/Hess_DH82_Neoantigen_2026`, its own commit `3ac89d7`. It has nine agents:

- the manager and the analysis agent,
- the RAFT run designer (`hess-raft`),
- the five audits,
- the presenter.

Its registry says `job_system: false`. The audit view of the copy and of the older project, both run with contract 0.1.64's tool, differ in no line.

## The change: location content and shortcuts only, no code

Both drafts are in `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_hess_freeze/`:

- **`site.yaml`**, made from `proposed/site.yaml` as 0.2.61 left it. It makes three changes:
  - adds `layout_projects.Hess_DH82_Neoantigen_2026`, with the copy's path and the data path,
  - adds the older Hess to `frozen_projects`,
  - removes five `agent_aliases`: `hess`, `hess-pm`, `hess-analyst`, `hess-raft` and `hess-presenter`.

  `project_aliases: hess` stays. The older agents keep their long names: `Hess_DH82_Neoantigen_2026` and `project_manager_Hess_DH82_Neoantigen_2026`, and `raft` with `--project`.
- **`bashrc_agents.sh`**, made from `staged/bashrc_agents.sh`. `hess-analyst`, `hess-pm`, `hess-raft` and `hess-presenter`, and their `-job` forms, start the copy's agents through `start_agent.sh` and `session.py`. `hess-raft` now starts the RAFT run designer, not the RAFT assistant.

## What the reader verified, and how

- **The draft loads 43 agents.** That is with the draft `site.yaml`, the code in `proposed/`, and a copy of Hess's registry switched on: the 34 there are now plus Hess's nine (`hess-pm`, `-analyst`, `-raft`, `-rationale`, `-transform`, `-stats`, `-figure`, `-repro`, `-presenter`).
  - Frozen: Brudno, Binder and Hess.
  - `hess-analyst`, `hess-raft` and `hess-stats` each plan, and each binds the RAFT run directory at its old host path.
- **The shortcuts parse:** `bash -n` passes.
- **Not verified here:** planning the RAFT assistant against the Dotti project, because the older projects' locks are not visible from this container (the same limit as for Binder). Its entry still names Hess as its default project, but `needs_project` makes every start name one, so the freeze does not stop it serving Dotti.

## What is left for the primary

1. Back up `proposed/site.yaml` as `site.yaml.bak.2026-10-29_before_hess_freeze`, then install the draft. If `proposed/site.yaml` has changed since 0.2.61 was released, apply the three changes by hand.
2. Raise `proposed/VERSION` to 0.2.62 and commit it.
3. Back up `staged/bashrc_agents.sh` as `bashrc_agents.sh.bak.2026-10-29_before_hess_freeze`, then install the draft.
4. Add the copy to `docs/projects.yaml` under `layout_copies`, then regenerate the system state.
5. Once the user has released 0.2.62, set `job_system: true` in the copy's `agent_registry.yaml`. The reader session Bill does it if told first, as it did for Binder after 0.2.61 (`d2faadd` in the Binder copy).

## What the reader could not settle

- **Sign-in.** The RAFT run designer's Hess home (`system/homes/raft_run_designer_Hess_DH82_Neoantigen_2026`) holds the RAFT assistant's memory but has never been signed in. `hess-raft-job` will not start until the user has signed it in once interactively. The analysis agent's and the manager's homes are copies of their signed-in older homes.
- **The presenter's Hess feedback.** The decks moved with the project. Whether the presenter keeps Hess feedback outside the project, in its own setup, could not be checked, because that folder is not mounted here.
- **Paths with no launcher name.** Five binds in the registry are written as this machine's host paths: the RAFT run, the workflows release, the two LINE1 inputs and the tool store. Neither launcher has names for them yet. That needs a change to `launch_agent.py` and `registry.py` before a project can travel.

## Also done in this session, for the record

- **Binder joined the job system.** After 0.2.61 was released, the Binder copy's registry was switched on (`d2faadd`). The released code loads 34 agents with it.
- **Two shared-rule commits in `agent_work/meta`:**
  - The RAFT run designer's shared folder: its type rules, ten tools and their tests (`6f761c5`).
  - The analysis type rule `ANA-A01` now lets a project's rules rank the user's specification above the type rules (`da13d0e`). Without it, the Hess rules that rank its `ANALYSIS.md` there (`HESS-A01` to `HESS-A03`) would have been overridden when Hess moved.

## Outcome

2026-10-29, 12:08 pm Eastern. The four steps for the primary are done; the fifth waits on the user's release of 0.2.62.

- **`proposed/site.yaml` installed**, after `site.yaml.bak.2026-10-29_before_hess_freeze`. The diff against the file 0.2.61 left was the three changes this item names and nothing else: the copy's `layout_projects` entry, the older project added to `frozen_projects`, and the five `agent_aliases` removed. `project_aliases: hess` stands and the older agents keep their long names.
- **`proposed/VERSION` is 0.2.62**, committed as `323145c`. The version carries the record, since `site.yaml` is gitignored in this location.
- **`staged/bashrc_agents.sh` installed**, after `bashrc_agents.sh.bak.2026-10-29_before_hess_freeze`. `bash -n` passes. The diff was the eight shortcut lines, with `hess-raft` now starting the RAFT run designer.
- **`docs/projects.yaml` gains the copy under `layout_copies`**, and `pins.py` reads its lock: contract v0.1.64 and `agent_r` v0.1.17 are pinned by the Binder and Hess copies alone, and the RAFT workflow and reference versions it shares with the older project are counted twice rather than once. The state is regenerated and committed.
- **Checked here on the installed file:** three projects read as frozen, three layout projects are listed, no `hess` alias remains, and `tests/test_jobs.py`, `tests/test_agent_registry.py` and `tests/test_frozen_project.py` each report no failed expectation. The 43-agent load stands on the reader's measurement: this container mounts no `/jobs`, so `registry.py show` cannot run here.
- **Left for after the release:** `job_system: true` in the copy's `agent_registry.yaml`, which stops the broker for every agent if it is set before 0.2.62 is released. The three things the reader could not settle stand as it wrote them: the run designer's Hess home has never been signed in, the presenter's Hess feedback folder is not mounted here, and five registry binds are written as this machine's host paths, which is a launcher change before a project can travel.
