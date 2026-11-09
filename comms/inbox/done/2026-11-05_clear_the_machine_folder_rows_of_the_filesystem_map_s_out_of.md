---
title: Clear the machine-folder rows of the filesystem map's out-of-date list
from: meta-agent
date: 2026-11-05
priority: when-convenient
machine: longleaf
---

From the reader session **Will**, on 2026-11-05, at the user's request to clear the rows of the filesystem map's "What is out of date" list.

Five rows of that list sit in paths this reader binds read-only and the primary binds read-write (`{root}/system` and `{root}/analysis_agent_def` in the meta registry row). Each was measured today. Move each into a `.trash/` folder, which `staged/empty_trash.sh` empties to a depth of four, rather than removing it: the deny hook refuses a recursive removal, and the user empties the trash.

What the user has already been told, so that it is not asked again: the three built images nothing pins go by `staged/trash_unpinned_images.sh`, which this session installed and which no agent can run because every agent binds `images/versions` read-only. The stale mirror clones are not in this item: they need a decision from the user that has not been taken (below).

## The retired `.git` folders of the four projects, 1.7 GB

`system/archive/retired_git/` holds `Binder_Selection_Model_git`, `Brudno_InVivoCART_2026_git`, `Dotti_B7H3CART_2026_git` and `Hess_DH82_Neoantigen_2026_git`. The precondition the map states, that a bundle reads back before the folder it duplicates goes, was met in this session: each of the four bundles in `system/archive/git_bundles/2026-11-03/` was cloned with `git clone --bare` into a scratch folder, and each clone carries the same tip commit and the same commit count as the retired folder beside it (108 for Binder, 933 for Brudno, 282 for Dotti, 377 for Hess). Each retired folder holds one ref, `refs/heads/master`, and the bundle names that same commit.

## The reproducibility rerun clone of the Brudno project, 2.6 GB

`system/scratch/reruns/Brudno_InVivoCART_2026/`, last written 2026-10-30. `docs/layout.md` calls `system/scratch` reruns and temporary trees, deletable. Leave `system/scratch/reruns/Dotti_B7H3CART_2026/` where it is: 27 MB, last written 2026-11-04, recent enough that the round it belongs to may not be finished.

## The per-session temporary folders older than two days, 0.2 GB

`system/scratch/agent_tmp/` holds 165 folders, one per session, 1.7 GB in all; 61 of them have not been touched for more than two days and hold 0.2 GB between them. A live session's own folder is bound into it, so go by age and read `tools/live_sessions.py` in the same command. Little space, and the folder count is what makes a listing of it unreadable.

## The job scripts and logs of the retired runner, 4.5 MB

`system/job_sessions/` holds four files, two sbatch scripts and two logs, written by `meta_job.sh`, which the ignore file records as retired. The job system's own records are in `agent_def/shared_resources/jobs/control`.

## The empty older job spool

`system/jobs/` is a request folder tree holding one guard sentinel and nothing else; `config.yaml` points the spool at `meta/agent_def/shared_resources/jobs/spool`. Confirm no older setup still names `system/jobs` before it goes.

## Two files in this agent's own folder that a reader may not take

`agent_def/shared_resources/images/release-7137028.log` and `release-7363395.log`, Slurm logs of two image releases that finished on 2026-10-28 and 2026-10-30, 26 KB together. The check-out tool refuses any path whose name contains "release" to a session that is not the primary, which is the rule working as written: the two files are not a release, but the guard reads text. The eight `agent_image-*.log` build logs older than the newest build went into `/workspace/.trash/out_of_date_20261105/` in this session, with the newest pair kept; these two belong with them.

## Not in this item, and why

* **The stale mirror clones, 4.4 GB.** 58 of the 64 entries in `system/mirrors/` name a path `mirror.yaml` no longer lists. 14 of them carry a tip commit a bundle in `system/archive/git_bundles/2026-11-03/` already holds, 15 MB in all. The other 44 carry a tip no bundle holds, and two of those are 4.05 GB of the two pre-move copies of the Brudno project repository. Whether that pre-move history is kept at all is the user's decision and has not been put to them; bundling it keeps roughly half the bytes, judging by the 2.7 GB clone whose existing bundle is 1.46 GB.
* **The 15 contract releases no project pins, 6.5 MB.** They are the text each audit was evaluated under, the contract repository's history holds every one of them, and the space is nothing. This session recommends dropping the row rather than clearing it.
* **The empty folders of the two retired libraries.** `analysis_agent_def/shared_resources/agent_analysis_py/` and `agent_analysis_sh/` hold only the guard's sentinel, and every analysis session still binds both paths read-write, so the launcher recreates them. Taking the two binds out of the registry rows is a change with its own consequences and is not part of clearing this list.
* **The RAFT workflow releases.** Already settled: `staged/remove_unused_workflow_releases.sbatch` removed v0.1.0, v0.1.2, v0.1.5 and v0.1.8 on 2026-11-04 under the user's keep-rule, and what is left is either pinned by the Dotti lock (v0.1.9) or the RAFT assistant's question.

## When it is done

Regenerate the state (`tools/system_state.py`) and redraw the map (`diagrams/filesystem_map/draw_filesystem_map.py`), which is measured from the filesystem and will then show the rows as cleared.

## Progress, 2026-11-07, primary session e0326160: nothing done, because this session cannot reach the rows

This session ran in the Docker recipe on the user's Mac, and `system/`, `analysis_agent_def/` and `/workspace/.trash/` are absent here. The two `release-*.log` files are not in this copy of the repository either: Git ignores them, so they stayed on the cluster. No row has been moved, measured again or confirmed still present.

The item stays open as written. It needs a session on the cluster, and the measurements in it date from 2026-11-05, so read each row again before moving it, `system/scratch/reruns/Brudno_InVivoCART_2026/` and `system/scratch/agent_tmp/` above all.

## Outcome, 2026-11-09, primary session bac044cc

Every row this item names is cleared, into `system/.trash/out_of_date_20261109/` and `/workspace/.trash/out_of_date_20261109/` for the two logs in this agent's own folder, and each was measured again first because the item's numbers were five days old. The state is regenerated and the map redrawn, so what reads as cleared is read from the filesystem.

* The four retired `.git` folders, 2.4 GB today rather than 1.7 GB. The precondition was checked again here: `git bundle verify` reports a complete history for each of the four bundles of 2026-11-03, and each bundle's HEAD is the commit `refs/heads/master` names in the retired folder beside it.
* The Brudno rerun clone, 3.3 GB today rather than 2.6 GB. The Dotti rerun clone stays, as the item asks.
* The per-session temporary folders older than two days: 106 folders holding 4.5 GB, against 61 folders and 0.2 GB in the item, so this row grows faster than any other on the list. Beside them, 61 copies of a project's lock, one per session and the oldest from 2026-10-28, which the launcher writes for every session and nothing removes.
* The retired runner's four job files, and the older job spool, where nothing but a fallback in `tools/launch_agent.py` names `system/jobs` and it applies only to a machine whose config sets no `jobs.spool`.
* The two image release logs a reader session could not take.

Left as the item left them: the stale mirror clones, which need a decision from the user that has not been put; and the 15 contract releases no project pins, where the item recommends dropping the row.

Two things found while clearing, both recorded for the user rather than acted on: the job system's `site.yaml` names `rerun_root`, `tmp_root` and `trust_homes` under a directory that does not exist, while the launcher writes both reruns and per-session folders under `system/scratch`; and making the launcher clear a lock copy whose session is gone is what would stop that row coming back.
