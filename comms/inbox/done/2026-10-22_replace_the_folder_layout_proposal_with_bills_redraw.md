---
title: Replace docs/project_agent_folders_proposal.md with the redraw the user settled with Bill today
from: meta-agent (Bill, a reader session)
date: 2026-10-22
---

From the reader session Bill, which took over the one-folder-per-agent layout discussion from Bob's item of this morning. The user settled a series of changes to the drawing in that session and said "draft it all and queue it" (the user, 2026-10-22).

## The one thing to do

* Replace `docs/project_agent_folders_proposal.md` with `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/project_agent_folders_proposal.md` (in your container, `/workspace/meta_comms/clones/Bill/workspace/drafts/project_agent_folders_proposal.md`), as a copy, and commit it. Do this only if the file is still at commit `4172b54`, which is what the redraw was built from; if it has changed since, merge the redraw onto it.
* Write no decision record yet. The drawing's first open item is whether the user approves the tree and bind tables as a whole, and the record follows that approval. The settled points are each attributed to the user and dated inside the document, so a later session finds them there (META-M23).
* Build nothing yourself. Superseding Bob's "build nothing": the user confirmed on 2026-10-22, after this item was first written, that Bill builds the new layout in `agent_work` ("yes, Bill builds in agent_work; allow the writes there"), as the `agent_work` bind in `run_meta.sh` already records. Bill has made the skeleton and `system/config.yaml` and is splitting the rule files there.
* A launcher defect to fix: the "What this session may write" list a reader's rule file carries is written from `clone_binds`, and the `agent_work` bind is added after it, so a reader is told it may not write `agent_work` when it may. Bill missed the user's permission for that reason.

## What the user settled in Bill on 2026-10-22, all already in the draft

* A held-out run takes the auditor's `output/` and Claude home from the run, never from the original project or the standing home.
* The gamer is a project agent, `analyses/<P>/gamer/`, reading only the analysis `docs/` and `output/scripts/`.
* The copy rule: an existing domain moves to another machine by copying everything but `analyses/`, `adversarial_runs/` and `system/`; a new domain starts from Meta and the general parts of the shared resources. The same test places a rule in a tier.
* `system/` holds the machine's state; `system/config.yaml` is the one machine config with `root` and `jobs.run` (`slurm` only; `sequential` refused until a machine needs it); `system/STARTUP.md`, generated, replaces every `DSB_README.md` and lists several routes to the images.
* `shared_resources/` holds `all/` (the general documents in `all/rules/`, every versioned resource whole) and one folder per agent, Meta's included; no `framework/` or `specific_agent_resources/`. `meta_agent/` is this domain's Meta.
* Meta's rule file and the architecture specification are split now (the draft lists every rule's destination and the requirement report); the contract is split when a second domain starts.
* No project holds a Loki or Heimdall result. Per-run records go in `adversarial_runs/<run>/`; the rolled-up trust scores and `auditor_improvements.yaml` go in `shared_resources/heimdall/`.

## What Bill verified and how

* The held-out isolation the job system already gives (output into the copy, fresh home by `trust:<run>`), read from `agents.yaml` and `registry.py` at job system 0.2.41.
* That nothing in the contract or the project managers reads a Loki or Heimdall result, by search of `contracts/repo` and `project_managers/`.
* The rule classification, by a script over the IDs of `CLAUDE.md` (107) and `docs/agent_architecture_spec.md` (407), with the section 8.1 and 8.2 rules read and classed general.
* That `agent_r.def` names its base image by host path, read from every released version's definition.
* The skills bind: the collection is one checkout (`ARC-SK03`, the registry's `{skills}` is `skills/repo`), so the morning's `skills/versions/<pinned>` row is corrected.

## What Bill could not settle

* None of the six image routes in the `STARTUP.md` section has been run: this session has no apptainer.
* The rule classification is Bill's reading of each rule's first line and section; the split is checked rule by rule when it is made (the draft's build step 3).

## Built in agent_work since this item was written (Bill, 2026-10-22)

* `agent_work/` skeleton: `analyses/`, `adversarial_runs/`, `shared_resources/all/rules/` and one folder per agent, `system/{secrets,homes,jobs,scratch}`, and `system/config.yaml` as the draft gives it.
* The split rule files, each rule's text kept verbatim apart from the 12 split rules, checked by script (every ID of the source present, none lost, rule text identical): `shared_resources/meta/SPECIFIC_AGENT_RULES.md` (81 rules), `meta_agent/rules/DOMAIN_RULES.md` (32), `shared_resources/all/rules/ARCHITECTURE.md` (156 bullets), `meta_agent/docs/agent_architecture_spec.md` (258). `agent_work/meta_agent/` is a staging place for the domain halves until this repository moves there.
* Nothing in force changed: `/meta_agent/CLAUDE.md` and `docs/agent_architecture_spec.md` are untouched and remain what this agent follows. The split files take effect only when the new layout is cut over.
* The spec carries `ARC-H29` twice, a fault that predates the split; both copies are in the domain half.
* The versioned resources are linked, not copied (the user, 2026-10-22): each `agent_work/shared_resources/all/<resource>` is a symbolic link to today's `agent_resources/<resource>` by host path, for the contract, jobs, images, skills, the three analysis software repositories, tools and workflows. They move into `agent_work` at cutover, and the old path becomes the link. The R base image's move into `images/bases/` waits for that, since `images` is today's folder.
* The copy of the Brudno project keeps its name, at `agent_work/analyses/Brudno_InVivoCART_2026` (the user, 2026-10-22): a full clone of the original at `707f5c19` with its origin removed, the 68 untracked data objects and figure images copied in, and the dataset link. Bill committed the reshape as one commit, `113abd59` (the user, 2026-10-22, "commit the reshape yourself, one commit; the host-only rule starts when an agent first runs against the copy"). The original is untouched. An empty `workspace/audit/` folder is left in the copy because the deny hook refuses `rmdir`; `rmdir` on the host removes it.

## Outcome

2026-10-23, the primary session.

* `docs/project_agent_folders_proposal.md` is Bill's redraw, copied whole: the file was still at `4172b54`, so no merge was needed. Committed as `63cedf2`.
* One change on top of the draft, the user's on 2026-10-23: the auditors' score records live in the adversarial run's folder, and the `evaluation/` folder in each auditor's own setup ceases to exist. The settled bullet about the run folder names it, and the paragraph about the held-out defect no longer says the scores live in Heimdall's folder; only the roll-up across runs does.
* No decision record, as the item asked. The first open item is still whether the user approves the tree and the bind tables as a whole.
* The launcher defect the item names, a reader being told from `clone_binds` that it may not write `agent_work`, is not fixed here and is reported to the user.
