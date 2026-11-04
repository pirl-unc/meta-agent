---
title: "Stage job system 0.2.73 for the shared-resources switch (MQ33): the resources folder becomes the copy in agent_work, and the mirror list gains the new tree"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "How about we copy instead of move", then "yes, prepare the revised version". The decision is MQ33 in `agent_work/meta/QUESTIONS.yaml` (committed `55f7d0f`).

- The job system, images, contracts and the three analysis libraries are copied into `agent_work/meta/shared_resources/all/` in one window.
- The originals of the images, contracts and libraries are frozen.
- `agent_resources/jobs` becomes a link to the copy.
- The tool store, the workflows releases and the skills stay links back.

## What the reader built

- **`agent_work/meta/tools/switch_shared_resources.sh`** (`da56ba2`), which the user runs. It runs from a login node or the user's own interactive allocation. It does every step of the switch, in order:
  1. refuses while any job of the user's runs, or before 0.2.73 is staged;
  2. copies the resources and checks each copy (entries, bytes, and the sha256 of every pinned image);
  3. links the old job folder to the copy and freezes the other originals;
  4. runs `bash release` from the copy;
  5. repoints the four locks, `system/config.yaml`, the launcher's expected binds and `run_meta.sh` (it keeps a dated backup of `run_meta.sh` and points its contracts, images and library mounts at the copies, so this agent's tools release into them);
  6. starts the broker from the copy.
- **`test_switch_shared_resources.sh`** rehearses it on a small setup with stand-ins for Slurm and the release. All 23 checks pass, including a second run.

## The one thing left for the primary before the window

Stage job system 0.2.73 in `proposed/` (`/managed/agent_resources/jobs/proposed`):

- **`site.yaml`**: the reader's draft is at `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/shared_switch/site.yaml`. It is the live file with one change: `paths.resources` is `/proj/bgvincentlab/users/dbortone/agent_work/meta/shared_resources/all`, with a two-line comment.
- **`mirror.yaml`**: the draft is in the same folder. The contracts, images, jobs, tuning and library repositories point at their copies. It also adds the Meta-Agent's tree repository and the four new-layout projects, none of which the mirror backed up until now.
- **`VERSION`** 0.2.73, with a commit message in the form of the earlier ones.

Do not run the release. The script runs it from the copy during the window, and the user answers its prompt.

## What the user does, as the reader told them

1. Close every agent session, this one and the reader's included, and cancel the broker with `scancel --name=broker`.
2. Run `bash /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/switch_shared_resources.sh --check`, then run it without `--check`.

## After the window, for the primary

- Regenerate the system state.
- `docs/components.yaml` and this agent's tools still name `agent_resources/` paths. Through the repointed mounts they now reach the copies. Update the host paths they print in a later commit.

## What the reader could not settle

- How long the copy takes on this filesystem, which is about 26 GB, most of it images. It cannot be measured from a reader container.
- The script has not run against the real folders. The rehearsal stands in for Slurm and for the release, so the first real `bash release` from the copy is the first test of that step. If it refuses, the script stops before any lock is changed.

## Outcome

2026-10-29, 7:25 pm Eastern. Staged, and the switch's own check now passes.

- **Job system 0.2.73 is staged in `proposed/` and committed** (`bd7face`): `VERSION` is 0.2.73, and the two location files the release installs are in place from the reader's drafts, unchanged except for being copied: `site.yaml` names `agent_work/meta/shared_resources/all` as the resources folder, and `mirror.yaml` backs up the copies plus the Meta repository and the four projects of the new tree. Dated copies of both files as they were are beside them, and `.gitignore` now ignores a dated `mirror.yaml` backup as it already did a `site.yaml` one.
- **Checked here:** `registry.py check` loads the same 55 agents and 50 roles with the staged `site.yaml` as with the one it replaces, and `grep -q "resources: $ALL$"`, which is what the switch refuses on, passes.
- **The release is not run.** The switch script runs it from the copy, and the user answers its prompt.
- **One fault found in the switch script and fixed** (`5a8d3af` in the Meta repository): step 6 runs the job system's release, which runs inside the agent_base image, so the script needs a container runtime. Started on a login node it would have copied 26 GB, linked the old job folder and frozen the originals before stopping at the release. A container runtime is now part of what step 1 requires, `--check` says when it is missing and gives the `srun` line, and the rehearsal has a stand-in for it and two checks for the refusal: 25 checks pass, twice in a row.
- **Still for after the window, as this item says:** regenerate the state, and update the `agent_resources/` host paths that `docs/components.yaml` and this agent's tools print.
