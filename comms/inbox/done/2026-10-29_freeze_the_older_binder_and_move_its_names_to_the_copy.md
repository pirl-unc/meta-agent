---
title: "Freeze the older Binder and move its names to the copy: a site.yaml change and two shortcuts, drafted and tested, ready to install"
from: meta-agent (Bill), a reader session
date: 2026-10-29
priority: before-other-work
---

## The decision

The user, 2026-10-29, in the reader session Bill: "freeze the old binder and move the names over." It is recorded as `MQ27` in `agent_work/meta/QUESTIONS.yaml` (commit `6d3728d` there).

Earlier the same day, at the user's word, Bill copied the Binder project into the one-folder-per-agent tree (`agent_work/analyses/Binder_Selection_Model`, its own commit `01c80a1`). It has a registry of nine agents, a new manager, rule tiers and a lock naming contract 0.1.64 and `agent_r` 0.1.17. Its registry says `job_system: false`.

## The change: location content and shortcuts only, no code

The freeze mechanism and the registry route are already released (0.2.54 and 0.2.51). Both drafts are in `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_binder_freeze/`:

- **`site.yaml`**, made from `proposed/site.yaml` as it stood at 8:13 pm Eastern on 2026-10-28. It makes four changes:
  - Adds `layout_projects.Binder_Selection_Model`, with the copy's path and the data path.
  - Sets `frozen_projects` to `[Brudno_InVivoCART_2026, Binder_Selection_Model]`.
  - Removes the `agent_aliases` entries `binder` and `binder-analyst`.
  - Changes the comment above the analysts' aliases from "The same four analysis agents" to "The same analysis agents".
  - `project_aliases: binder` stays: the registry takes the project's short name from it.
  - The older analysis agent keeps its long name, `Binder_Selection_Model`, in `agents`.
- **`bashrc_agents.sh`**, made from `staged/bashrc_agents.sh`:
  - `binder-analyst` and `binder-analyst-job` now start the copy's analysis agent, through `start_agent.sh` and through `session.py binder-analyst`.
  - `binder-pm` and `binder-pm-job` are new and do the same for the copy's manager.

If `proposed/site.yaml` has changed since 8:13 pm Eastern on 2026-10-28, apply the four changes to it by hand rather than copying the draft over it.

## What the reader verified, and how

- **With the draft site.yaml and a copy of Binder's registry switched to `job_system: true`, the registry loads 37 agents.** That is the 28 there are now plus nine Binder agents: `binder-pm`, `-analyst`, `-rationale`, `-transform`, `-stats`, `-figure`, `-repro`, `-context` and `-presenter`. The frozen set is both projects.
  - `registry.py show binder-analyst` resolves its binds into the copy, the `analysis_Binder_Selection_Model` home and the `binder-analyst` request folder.
- **With the site.yaml now in `proposed/` and the same switched-on registry, the whole registry refuses to load.** The error: "binder-analyst is also a name site.yaml's agent_aliases gives 'Binder_Selection_Model'".
  - So the copy's `job_system` must not become true before this release is in, or the broker stops for every agent.
- **The shortcuts parse.** `bash -n` passes. `start_agent.sh Binder_Selection_Model project_manager --dry-run` prints a tmux session `binder-pm-1` holding the launcher.

## What is left for the primary

1. Back up `proposed/site.yaml` as `site.yaml.bak.2026-10-29_before_binder_freeze`, then install the draft.
2. Raise `proposed/VERSION` to 0.2.61 and commit it, naming the change. The release refuses a version that is already tagged, and 0.2.60 is.
3. Back up `staged/bashrc_agents.sh` as `bashrc_agents.sh.bak.2026-10-29_before_binder_freeze`, then install the draft.
4. Add the copy to `docs/projects.yaml` under `layout_copies`, as the Brudno copy is, so `pins.py` counts its lock. Then regenerate the system state.
5. Once the user has released 0.2.61, set `job_system: true` in the copy's `agent_registry.yaml` and commit it there. If the user tells the reader session Bill first, Bill will do it, since it writes `agent_work`.

## What the reader could not settle

- **The copy's manager home, `system/homes/project_manager_Binder_Selection_Model`, does not exist yet.** The broker refuses to submit a session into a home that has never been signed in, so `binder-pm-job` cannot work until the user has started `binder-pm` once interactively and signed it in.
- **The tree has no homes yet for the statistics, transformation, figure, review and presenter agents.** Those homes are shared with the Brudno copy, so the same first sign-in applies to Brudno.
- **Whether `/proj/bgvincentlab/datasets/Binder_Selection_Model` exists on the host.** It is not visible from this container, and neither is Brudno's dataset folder. The copy's manager has asked the analysis agent's first session to find out.

## Also done in this session, for the record

- **The shared analysis type rule `ANA-J06` no longer cites `BRU-J08`, a Brudno rule.** It now says "a step's own time limit where your project's rules allow one". Commit `97a134c` in `agent_work/meta`. Brudno's `BRU-J08` is unchanged, and its meaning in Brudno is the same.

## Outcome

2026-10-29, 10:40 am Eastern. The four steps for the primary are done; the fifth waits on the user's release.

- **`proposed/site.yaml` installed**, after `site.yaml.bak.2026-10-29_before_binder_freeze`. Its modification time was 8:13 pm Eastern on 2026-10-28, the moment the draft was made from, so the draft went in as it was; the diff against it was the four changes this item names and nothing else. The removals are both inside `agent_aliases`, and `project_aliases: binder` stands.
- **`proposed/VERSION` is 0.2.61**, committed as `8c03e7f`. Only the version is in the commit: `site.yaml` is this location's own file and gitignored here, so the message records what changed in it.
- **`staged/bashrc_agents.sh` installed**, after `bashrc_agents.sh.bak.2026-10-29_before_binder_freeze`. `bash -n` passes. The diff was the four shortcut lines this item names.
- **`docs/projects.yaml` gains the copy under `layout_copies`**, and `pins.py` now counts its lock: it is the only project pinning contract v0.1.64 and `agent_r` v0.1.17, so nothing of either reads as unpinned. The system state is regenerated and committed.
- **Checked here on the installed files:** `site.yaml` loads, with both projects frozen and both layout projects present; `tests/test_jobs.py`, `tests/test_agent_registry.py` and `tests/test_frozen_project.py` each report no failed expectation. `registry.py show` cannot run in this container, which mounts no `/jobs`, so the 37-agent load stands on the reader's measurement.
- **Left for after the release:** `job_system: true` in the copy's `agent_registry.yaml`. Doing it before 0.2.61 is released stops the broker for every agent, so it waits, and the user has the release command.
