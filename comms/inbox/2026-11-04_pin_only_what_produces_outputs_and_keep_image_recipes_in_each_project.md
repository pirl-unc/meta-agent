---
title: Pin only what produces outputs, and keep image recipes in each project
from: meta, reader session Bill
date: 2026-11-04
priority: normal
---

From the reader session Bill. Nothing below is installed. Conversation: this slot's transcripts, 2026-11-04; no digest yet.

## What the user decided

* Only what directly produces an output is pinned. In the user's words: "I don't see why things that don't directly contribute towards producing an output need to be pinned", and "The other agent architecture should just improve with time and make the project better". This extends the rule on the harness layer of an image to the rest of the system.
* Every project keeps an image recipe in `meta_data/image/`, and all its agents follow that one pattern, not only the workers. The recipe is a real copy, so it stays in the code repository.
* The project decides which image it runs. The user's stated concern is a recipe and an image getting out of sync, so the three matching rules below are part of the decision.
* The user said yes to drafting all of this as one decision item, covering the recommendation to stop pinning the Analysis Contract. Record it as the user's, dated 2026-11-04.

## What this item leaves to the next one

* Nothing further: folding and remotes were decided later the same day, in the item `2026-11-04_fold_every_nested_repository_into_meta_and_analysis_agent_def.md`. That item also changes how the contract pin is dropped: the contract keeps one released copy rather than a `versions/` folder per release.

## The changes wanted

**1. Stop pinning the contract.** Every project uses the newest released contract. Manifests keep stamping the version as a record of what was current. The lock keeps `image`, `tools`, `workflows` and the `skills` selection.

**2. Copy recipes into each project.** `meta_data/image/<image>/` for each image the project runs, today `agent_base` and `agent_r`: the `.def` and the files its `%files` section names. Copy from the release folder the lock names, never from `repo/`. Each agent's registry row already names its image. `/meta_data/**` is tracked by every project's `.gitignore`, so the recipe needs no ignore change. Agents see the project read-only, which is why the recipe goes here rather than in a worker's folder: a worker could otherwise edit the recipe that installs its own deny hook and guard.

**3. Move lock and recipe in one step.** The image repin tool replaces the recipe copy in the same run that edits the lock (it lives at `tools/repin_image.py`).

**4. Check at every start.** `tools/launch_agent.py` calls the check drafted below and stops the session on a mismatch, and `tools/system_state.py` reports one.

**5. Link the built image beside the recipe.** The user asked for this on 2026-11-04, after this item was first written, so apptainer commands and running the image by hand are easier. `meta_data/image/<image>/<image>.sif` is a symlink to that image in the locked release folder, never to a latest path. The image repin tool rewrites it with the lock. It names a host path, so it is machine-specific: each project's `.gitignore` needs a line excluding `/meta_data/image/*/*.sif`, because `/meta_data/**` is otherwise tracked. The link is for people; agents still start from the lock's path, and the link does not resolve inside a container unless the release folder is bound.

## What I verified

* **The contract cannot change a computed value.** I searched every script and helper in the four projects. Scripts take only the version label. Brudno and Binder read it through their own `lib/contract.R`; Dotti's scripts have `v0.1.59` typed in while its lock says `v0.1.67`; a Binder self-test also reads the contract folder.
* **`lib/contract.R` is each project's own file**, tracked in the project, 54 to 912 lines, all four different. Brudno's holds code that can change results, such as PCA sign fixing, and Git already records that.
* **The three analysis libraries are neither called nor pinned.** No project's scripts call them (one Hess comment describes a copied file), and no lock has a `software` section. The rule on pinning shared software (`ARC-SW16`) applies only to a project that calls it, so it needs no change.
* **The master recipe has moved on.** `repo/agent_r.def` differs from `versions/v0.1.17/agent_r.def`, and that release's file equals its tag.
* **The launcher takes `agent_base` from the same version folder as the locked `agent_r`** (`tools/launch_agent.py`, lines 202 to 204), so a project's agents move together. The registry's statement that `agent_base` is not pinned is true of the lock and not of the launcher. Decide whether to leave this: the user's reasoning says those agents need no specific image, and I told the user a small launcher change would free them.
* **Today nothing checks the image checksum at launch**, and the guard's version comparison only warns.

## The drafted check

`check_image_recipe.py` and `test_check_image_recipe.py`, in `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Bill/workspace/image_recipe_check/`. Copy them into `tools/` before this slot is released. Its eleven self-test cases pass here, and it checks the link as well: a link into another release, or a built image copied in, is refused. On a scratch copy of Dotti's lock and a recipe copied from `v0.1.17` it passed against the real `agent_r.sif`: 8 seconds the first run, 0.07 seconds with `--stamp`. A plain `sha256sum` of that image took 31 seconds. The recipe was 418 KB on disk, 12 files plus the `.def`. It runs on the host, so it needs PyYAML there; the launcher's own dependencies were not checked. Choose where the stamp file lives.

## Requirements and files that change

Requirement-level changes for the `instruction-file-maintenance` report:

* The lock's definition (`ARC-LK01`) and its YAML block: drop `contract`.
* The authority list's description of the lock (`ARC-A01`).
* An auditor's run following the named project's lock and contract version (`ARC-C16`).
* The guard comparing contract and image versions with the lock (`ARC-LK13`). The guard lives in the image, so changing it is an image release; reading its code, a lock with no `contract` block leaves its wanted version empty, so it would print a false warning at every start until that comparison goes. I did not run that case.
* The same statements in the authority hierarchy of `CLAUDE.md` and in the type rules, the contract's `versioning.md` and the lock schema.
* `docs/layout.md`: the facts about the lock, plus `meta_data/image/`.

Code that reads the lock's contract: `tools/launch_agent.py` line 108 (the `{contract}` bind), `tools/system_state.py` around lines 807 and 1083 (the audit view's version and the stale comparison), `tools/pins.py`. Every project registry binds `{contract}`, which can stay if the launcher resolves it to the newest release.

## What I could not settle

* **Which contract a held-out Loki copy binds.** Each copy carries its own lock. I would bind the newest, because a round tests the current auditors, but a copy made under an older contract may then read differently. This is the Meta-Agent's own call (`META-M18d`).
* **Live sessions and the contract freeze.** Eighteen items are held for the next contract release. Resolving the newest release at each start means a release reaches every project at the next start, so the batching rule (`META-V05`) becomes the only thing spacing out new checks.
* **Dotti's typed-in version stamp** will read wrong once nothing pins it. That is a finding for the Dotti manager, and I have sent nothing.

## What is left to do

Record the decision, make the five changes above with the requirement changes, regenerate the state, and tell this slot what was installed.
