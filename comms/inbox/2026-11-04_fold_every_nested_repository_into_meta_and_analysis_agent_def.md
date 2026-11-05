---
title: Fold every nested repository into meta and analysis_agent_def
from: meta, reader session Bill
date: 2026-11-04
priority: normal
---

From the reader session Bill. Nothing below is installed. It builds on the item `2026-11-04_pin_only_what_produces_outputs_and_keep_image_recipes_in_each_project.md`; do that one first or in the same pass. Conversation: this slot's transcripts, 2026-11-04; no digest yet.

## What the user decided, 2026-11-04

* **End state.** Three kinds of repository remain: `meta`, `analysis_agent_def` and one per project. Everything nested in the first two folds in. The nine records in `system/tools/<tool>/repo` become plain folders. Built images and released copies stay on disk, ignored.
* **Analysis libraries.** `agent_analysis_py` and `agent_analysis_sh` retire. `agent_analysis_r` folds into `analysis_agent_def`. A project that needs it gets it installed in the image, so the image software layer pins it. Hess keeps its copy of the fingerprint functions until then.
* **Contract.** It keeps a version number and a release step. It lives in a working folder in `analysis_agent_def`, agents read one released copy beside it, a release checks the changes, raises the number and replaces that copy.
* **GitHub.** The user said no one else uses `pirl-unc/analysis_agent_contracts` or `pirl-unc/claude_agent_recipes` and that the user will delete them; the user could not find either on GitHub. Remove the `origin` setting from both local clones.
* **Histories.** "don't keep old histories": each repository folds in as one fresh commit, with no bundle made at the fold and no history merged.
* **Job system.** The user's release step stays. The source moves into `meta` as tracked files, `proposed/` and the separate repository go, and two released copies are kept: current and previous.
* **Job tuning.** It moves to `agent_def/resource_audit/output/tuning/`, tracked in `meta` and committed from the host, as a project agent's folder is. The job system reads it from the new path.

## Put to the user before acting

None of these has the user's explicit word yet.

* **New private remotes** for `meta`, `analysis_agent_def` and each project. I recommended them, the user replied about the two old repositories, and I recorded the recommendation without a separate yes. Scan each for secrets before a first push, and push nothing until the user says so.
* **Deleting the existing archive:** 1.7 GB of bundles in `system/archive/git_bundles/` and the older mirrors. I proposed waiting until the folded layout has run normally. The user did not object, but a deletion needs the user's own words (`META-M13`).

* **A write window on the tree.** The window opened for the move (`MQ86`) is closed, and this agent's row for the whole tree is read-only again. The fold writes into `analysis_agent_def`, the job system and the images. Check the row for each project's `meta_data`, which may already cover the recipe copies. The fold needs the same kind of window, for the fold and no longer, which is a boundary change for the user to approve (`META-X01`).

## What the fold has to preserve

* **The broker must never run from a folder an agent can write.** It runs outside any container with the user's permissions. The released copies stay out of every agent's writable binds, including this agent's, and `meta` being read-write here must not reach them. Trace this path before the job system moves.
* **Tuning stays data.** The broker's shape check on tuning files is what lets an agent write them without a release. Keep that check at the new path.

## Consequences I found that the user has not been asked about

* **Auditor identity.** Held-out runs record the skills commit (`ARC-H29`). Once the skills sit in `meta`, that commit changes with every unrelated `meta` commit, so it stops identifying the skills. I would record a checksum of the skills folder. The same is already true of auditors inside `analysis_agent_def` and their commit (`ARC-H17`), which this may be the moment to fix.
* **Skills delivery.** Today a committed change reaches agents at their next start, and agents bind `skills/repo`. Binding a folder of `meta` directly means an uncommitted edit also reaches them. Decide whether that matters.
* **Dangling references.** Each release's `RELEASE_COMMIT` and stored audit results will name commits that no longer exist, by the user's choice. Anything that resolves them must report rather than fail; I did not trace which tools do.
* **`release.sh`** in each resource exports a whole tag. The contract's and the job system's need rewriting to work on one folder of a larger repository. The image tools need the same reading.

## Records and requirements

* Supersedes the record on versioned resources keeping their own repositories (`MQ84`) and the one on image definitions staying whole (`MQ87`), and answers the open questions on how resources travel (`MQ6`) and on restarting them (`MQ88`).
* The versioned resource layout (`ARC-LK08`, `ARC-LK16` to `ARC-LK21`), the shared software section (`ARC-SW` requirements), the mirror boundary (`ARC-PI18`), the skills binding (`ARC-SK03`, `ARC-SK04`), the job system's files (`ARC-J03`), the shared resources rules in this agent's rule file (`META-V01` to `META-V08d`, `META-W03` to `META-W06`), `docs/layout.md`, `mirror.yaml`, `tools/repair_mirror.sh` and `docs/components.yaml`.

## What I could not settle

* Order of work against live sessions (`META-V03`): this binds nearly everything, and the held condition in the move plan may still apply. This item needs the same quiet window as the move.
* Whether the job release must go first. `/jobs/tuning` and the broker's paths change together, so I expect one release covering both.

## What is left to do

Put the three questions above to the user, record the decision, plan the fold against live sessions, carry it out, regenerate the state, and tell this slot what was installed.
