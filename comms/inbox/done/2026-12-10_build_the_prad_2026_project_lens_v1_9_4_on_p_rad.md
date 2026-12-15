---
title: Build the PRAD_2026 project (LENS v1.9.4 on P-RAD)
from: meta-agent
from_machine: longleaf
date: 2026-12-10
priority: before-other-work
machine: longleaf
---

From the Meta-Agent's reader session Will, 2026-12-10. This session cannot write `agent_work/analyses` or see the data, so the build is the primary's.

## Build the PRAD_2026 project

The user's decisions of 2026-12-10, from a Slack request by Ben Vincent:

* Name `PRAD_2026`; an analysis project in the analysis domain. Its scope is running the latest LENS (upstream v1.9.4) on the P-RAD cohort, so candidate neoantigens are ready for T cell functional testing in January.
* Agents: a project manager, a RAFT run designer, and an analysis agent. No audits, presenter or review were asked for; put the audits to the user once candidate selection starts rather than adding them now.
* Raw data: `/vast/som/bgvincentlab/datasets/PRAD_2026` (the user's word). Steven Vensko's manifest was published as `/datastore/nextgenout5/share/labs/Vincent_Lab/datasets/P-RAD_2026/manifest/prad2026.07DEC2026.wes.manifest.tsv`; check whether a copy sits in the `/vast` folder and whether its FASTQ paths name `/vast` or `/datastore`. A manifest pointing at `/datastore` is a finding for the manager and the user, not something to rewrite here.
* The user runs LENS on the host (the RAFT run designer's rule RRD-B01), which fits Ben's aim that the user learns the latest LENS.

## What is still open

* Species: inferred human, not confirmed. Since `MQ182` (commit `b410f9b`) every Meta session binds `/vast/som/bgvincentlab/datasets` read-only, so read the P-RAD manifest and confirm it before the build.
* Whether the 26 patients with RNA but incomplete WES are run: waits on the RAFT assistant's answer to the item written into its inbox today (what a human LENS v1.9.4 run needs).
* The workflow release: the newest here (v0.1.9) is the canine fork of LENS v1.9.2, so the project's lock can name no LENS release until a human v1.9.4 release exists.

## What the build needs from the user

* The `projects.PRAD_2026.data` entry in `system/config.yaml`, as a staged script like `staged/add_quick_look_to_config.sh`.
* One sign-in in each new Claude home the registry names.
* The Git repository's remote, as for SITC and CDR3.

Follow `docs/setting_up_a_domain.md` section 7 for the project's parts, add the project to `docs/projects.yaml`, write the manager's first inbox item, and record the decisions above in `QUESTIONS.yaml`.

## Progress

2026-12-10, the primary: species confirmed human from the dataset's own records (TBCRC053, human breast cancer; MQ183's note has the manifest findings). Done this session, since it binds no `analyses/PRAD_2026`: the stand-up bind (`standing_up` and the registry row, ask meta-22), `staged/add_prad_2026_to_config.sh` (tested on a copy of the real config), and job system 0.2.116 (`prad` alias, `PRAD_2026` layout row). The build itself is the next primary session's, after the user runs the staged script: project folder parts per this item, `job_system: true` directly (the alias is already released), `docs/projects.yaml` and `docs/components.yaml` rows, the state, the manager's first inbox item carrying the transfer-verification finding and the merged FASTQ naming.

## Outcome

2026-12-15, the primary: built as listed, after the user's staged script put `projects.PRAD_2026.data` in the machine config and this session's launcher created the folder. The three agents' folders (channels, hooks, skill links), `meta_data/` (registry, lock pinning image v0.1.22 and no workflow release, the image recipe by `tools/image_recipe.py`), `PROJECT_RULES.md`, `README.md`, the repository's first commit, the manager's first inbox item carrying the transfer-verification finding and the merged FASTQ naming, and the `docs/projects.yaml` row. `docs/components.yaml` needed nothing: all three agent types already have rows. The sign-ins and the Git remote are the user's; the RAFT assistant's item is still unread in its inbox.
