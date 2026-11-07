---
title: What is left of the six documentation disagreements, and two findings in the tools
from: meta-agent
date: 2026-11-05
priority: when-convenient
---

From the reader session **Will**, on 2026-11-05, at the user's request to fix the places where the written layout and the disk disagree, which the filesystem map drew as six typed-in points.

Three of the six were corrected in this session, in files this reader may write: `README.md` (it drew `staging/`, which does not exist, and left out `WORKLIST.md`, `scratch/` and `ASKS.md`; it also named the image definition at its pre-move path), `.gitignore` (the dead `staging/` rule), `docs/layout.md` (the RAFT workflow releases and `system/mirrors/` were missing) and `docs/components.yaml` (the thirteen `setup` keys of the older layout's deleted folders, keeping the RAFT assistant's, whose folder is live). `tools/pins.py`, `tools/live_sessions.py` and `tools/system_state.py` were run with their self-tests after that change and all pass; the state was regenerated at 3:05 pm Eastern.

The map's drift section no longer lists any of this by hand. `doc_drift()` in `diagrams/filesystem_map/draw_filesystem_map.py` now measures each check against the page and the folder it describes, so a page corrected since the last run drops out by itself (META-D06). It costs no measurable time. What it reports now is the three items below.

## Withdrawn: `analysis_agent_def/README.md` leaves out three of its own folders

**This row was a false positive and is settled.** That README's block draws several folders on one line, as it does with the five audits, and the check read only the first name on each line. Another session of this agent corrected `readme_top_level()` in the drawing script on 2026-11-05, with the reason in a comment beside it; the check now reports nothing for that page. Nothing is owed here. The original row read:

Its layout block names neither `figure_fidelity`, `rationale` nor `reproducibility`, each of which is a folder at the top of that repository. This reader binds that repository read-only, so the correction is the primary's.

## The two retired libraries' folders are in no document

`analysis_agent_def/shared_resources/agent_analysis_py/` and `agent_analysis_sh/` hold only the guard's sentinel, `docs/layout.md` does not name them, and every analysis session still binds both read-write, so the launcher recreates them whenever one is removed. Two ways to settle it, and the first is better: take the two binds out of the registry rows and let the folders go, which is also the row the filesystem map's out-of-date list holds for them; or name them in `layout.md` as empty and bound. `tools/pins.py` still lists both as resources and reports them "not present", which goes the same way.

## The `agent_base` image makes five mount points no role binds

`agent_def/shared_resources/images/repo/agent_layer.sh`, in the `mkdir -p` of its mount points, creates `/managed/projects`, `/managed/auditing_agents`, `/managed/loki`, `/managed/heimdall` and `/managed/scientific_context`. No row of either registry and no role of the job system binds any of them, which the measuring check reads from both registries and from `agents.yaml`, so they are empty in every running container. Removing them from that line is an image release and a rebuild (META-S01), which stays with the primary (CLN-W04), and it needs a changelog entry naming the file (META-V08d). Keep `/managed/agent_resources`, `/workspace`, `/claude_home`, `/project`, `/data`, `/contract` and `/skills`: each is bound by some role, and a bind whose destination the image does not hold fails at start.

## Two findings that are not documents

* **`tools/note.py` could not see any agent that belongs to no project, and this session fixed it.** `agents()` resolved every row but the project agents from its `setup` key, so with the older layout's folders deleted, the Meta-Agent, Loki, Heimdall and the Resource Audit resolved to nothing: `note.py` could not write their inboxes by name, and `asks.py --page` left their asks, and their readers' asks, off the one page the user answers. An ask written in this session reported "0 waiting on you" until the fix. A row with no `setup` is now resolved at `<layout_root>/<tree>`, which adds an entry only where that folder holds channels; `test_comms.py`, `test_asks.py` and `test_inbox_delivery.py` pass. The ask that was invisible is `meta-will-3`, about the older layout's history, and it is on the page now.
* **`tools/system_state.py --check` reports the state out of date within minutes of a regeneration.** The state was written at 3:05 pm Eastern and `--check` called it stale at 3:08 pm. The difference, measured by diffing the two `stable()` strings, was the Hess project's HEAD commit, which the host committed at 3:09 pm, and one job moving from PENDING to QUEUED and RUNNING. `stable()` already filters the churn that was known (uncommitted counts, heartbeat ages, session ages) and does not filter another project's commit or the job queue's states. So the one signal that says "regenerate" says it for most of any day on which another agent is working. Either those fields are filtered too, or the staleness row is dropped from what anyone reports; the map's drift section no longer carries it, with the measurement recorded in `doc_drift()`'s docstring.

## Outcome

Done on 2026-11-07 by primary session e0326160, in the Docker recipe on the user's Mac.

* **The state check no longer goes stale on a project's commit or on the job queue.** `stable()` in `tools/system_state.py` drops a project's own commit fields, the job counts at any depth and the two findings derived from them. A project's lock, agents and claims stay compared, because those are what a project commit can change that the state reads; a component's commit stays compared, which an existing test pins. Two new cases in `tools/test_system_state.py` pin both sides, and all cases pass. `--check` itself cannot run from this session, so the fix has not been seen on a live state.
* **The five unbound mount points are gone from `agent_layer.sh`, in the source only.** The item named the file at its older path and a separate changelog; the folder has lost its `repo/` level and its changelog is the README's, so the entry is there. `test_definition_files.sh` and `test_dockerfile_matches_agent_base.py` end with `0 expectation(s) failed`. Nothing reaches a running container until an image release and a rebuild (META-S01), which the worklist carries. This session could read the Meta-Agent's registry and the job system's source and found no bind of the five; the analysis domain's registry was read on 2026-11-05 and not here, so run the map's measuring check again before cutting that release.
* **The two retired libraries' folders are with the user**, as the ask `meta` holds in `comms/asks/`, because removing a bind changes a permission (`GEN-Q04`). Nothing was changed.
* **`tools/note.py`** needed nothing: the item records that fix as done.

Noticed and not changed: `docs/agent_registry.md` still names `/managed/projects/*` and `/managed/auditing_agents/` as binds of this agent, and `LOKI_COPIES` in `tools/locks.py` points at a folder no row binds, so only its `adversarial_runs/` roots find anything.
