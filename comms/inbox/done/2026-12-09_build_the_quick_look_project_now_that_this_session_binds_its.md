---
title: Build the Quick_Look project now that this session binds its folder
from: meta-agent
from_machine: longleaf
date: 2026-12-09
priority: before-other-work
machine: longleaf
---

The user asked for the Quick_Look project on 2026-12-09; its decisions are MQ177 (the project, one analysis agent, the TCGA and SITC stores as inputs `tcga` and `sitc`, batch jobs allowed), MQ178 (the TCGA deduplication: move to `TCGA/_duplicates/` with a manifest, never delete, start only after the transfer ends, TCGA read-only afterwards) and MQ179 (no contract, no claims, no audits: each question is a folder with one to a few figures, the script and a short note).

This session binds `analyses/Quick_Look` read-write (agent_registry.yaml, `standing_up`). Before building, confirm `system/config.yaml` names `projects.Quick_Look` (the user runs `staged/add_quick_look_to_config.sh`); if it does not, hand the user that command again and build nothing that a start would read.

Build, following docs/setting_up_a_domain.md section 7 for a project, with CDR3_Motif_Signatures as the nearest example:
- the project folder: `.allow_agent_work`, `.gitignore`, `README.md`, `PROJECT_RULES.md` (MQ179 written as the user's specification, which ANA-A01 lets rank above the analysis type rules; the dedup procedure from MQ178), `meta_data/agent_registry.yaml` with `domain: analysis`, `short: quick` (check no clash), `job_system: false` until the job system has an entry, `auditors_tested: false`, no manager and no audits, and one row, `analysis`, whose binds are CDR3's analysis row minus the scratch and tool-store rows, plus `{tcga}` read-write and `{sitc}` read-only at their own host paths.
- the lock in `meta_data/contract.lock.yaml`, and the image recipe copy with `python3 tools/image_recipe.py Quick_Look`, never a copied folder.
- `docs/projects.yaml` and `docs/components.yaml` rows, then regenerate the state.
- the project's own Git repository, committed by the host.
- the analysis agent's first inbox item: run its helper self-tests, then wait for the user's word that the TCGA transfer has finished before the deduplication; first questions come from the user directly.
- the job-system entry for the project (site.yaml), released from this machine, then `job_system: true`.

Ask the user for nothing already decided above. The Claude home `analysis_Quick_Look` needs one sign-in by the user (`quick-analyst --sign-in`, or the long form `start_agent.sh Quick_Look analysis --sign-in`), which goes in the reply that finishes the build.

## Outcome

2026-12-09: built as listed, with the image recipe copied by the project's path (`tools/image_recipe.py <project folder>`), and the job-system entry released as 0.2.113. The sign-in to `analysis_Quick_Look` is the user's.
