---
title: Install the drafted answers to the Dotti manager's twelve outbox items
from: meta, reader session Will
date: 2026-11-04
priority: normal
---

From the reader session Will, at the user's request ("look at dotti-pm outbox and address those issues"). Nothing below is installed. No digest yet; the conversation is this slot's transcript of 2026-11-04.

Everything is under `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Will/workspace/dotti_outbox_drafts/`. Each patch in `patches/` has paths relative to `agent_work`, and all eight applied with `git apply` to copies of today's files at 3:50 pm Eastern. This image has no `patch` command.

## What to do

* Apply `patches/1` to `/managed/agent_resources/jobs/proposed/tools/`, then commit and release the job system as usual: `finding_rounds.py` and `loop_metrics.py`. It affects no project until a release.
* Apply `patches/2` to `5` in `analysis_agent_def`, `patches/6` in this repository and `patches/7` to Dotti's `PROJECT_RULES.md`, and commit each repository. No release is needed for these.
* Record `patches/8` as one held item under `## Unreleased` in the contract's `CHANGELOG.md` (`META-V08b`, `META-V08c`) or ship it with the next contract release, whichever Bill's item on folding leaves in place. It is the Meta-Agent decision the reproducibility auditor asked for: the clone holds what the repository tracks, and `clean` covers tracked files only, because the rerun comparison answers for manifests, READMEs and outputs.
* Tell the Dotti manager when `patches/2` to `5` are in. Its inbox already holds the project's part, marked as waiting for that.
* Regenerate the state and add one worklist line: `MQ89` says each project's restarted repository tracks agents' code where it sits, which is false for all but the communicator's `lib/` in Dotti. The user is being asked about tracking in the reply that queued this item, and the answer needs its own record.

## What each patch does

* **Round counter.** `finding_rounds.py` resolves audit folders through the contract's `paths.py`, exits 1 instead of printing zeros, and the dashboard passes the project root. 26 of 26 cases pass. Run on the real projects: Dotti 100 closed, 24 open, 7 at the cap; Brudno 564, 6, 1; Hess 37, 191, 33; Binder 0, 123, 0. All four read 0 before.
* **Results due.** `results_due.py` passes over `scratch/`. I kept the comparison as "differs" rather than "newer", because a restored older result must still be written up again, and corrected the header. The communicator's suite passes, and the communicator's rule on copies (`CMN-P07`) follows.
* **Stale marks.** The reproducibility `list_subjects.py` and the transformation `check_lineage.py` now ask the pinned audit view, and refuse if it is missing. Each new case fails on today's tool and passes on the draft. The rationale and statistics listers were read and do not have the fault. The figure auditor has no lister.
* **Lock.** `repro_result.lock_file` reads `meta_data/` when the root holds no lock or an empty one, which fixes the empty `image` in `rerun_block()`.
* **Second output.** `audit_stage1` and `check_lineage.py` read both `output` and `outputs`. The R change and its test are unrun: this image has no R, so the transformation auditor runs that suite at its next session.
* **Full deck.** The presenter's option (d), plus three faults found by building: `deck_check.py` read audits only from `workspace/audit`, so it refused every entry a full deck shows in a project with one folder per agent; the cross-reference to the collaborators deck was skipped for a deck written in the story format (`_d.get("figures")`, and `deck_numbers`); and the two fixtures named in the item already pass.
* **Review bundle.** New `lib/project_records.py` reads `DECISIONS.yaml` and `QUESTIONS.yaml`, skips a Decided question (Hess has 15), and falls back to the Markdown for Binder, which has no `QUESTIONS.yaml`. A scratch bundle reports 22 decisions and 5 questions.
* **Audit slide.** `audit_statement_slide: false` in a deck's `decks.json` entry leaves the slide out, is recorded in `deck.yaml`, and `deck_check.py` agrees. It is per deck, because the user spoke only of the Dotti collaborators deck. A failed audit still stops the build and the companion document is still written, so the rules need nothing further.

## How the presenter parts were tested

* In a scratch copy of the project (`fitp/`), with `process.json` and two text cuts altered there only, both decks built and `deck_check.py` reports 0 problems on each. The suite gave 162 passed, 4 skipped.
* The PDF link check was stubbed, because this image has no `qpdf`. It runs for real at the presenter's rebuild, and it is the one part of the new link not exercised.

## Instruction files (`IFM-C01`)

* **Added:** the deck setting that leaves the audit slide out (`PRE-U31`).
* **Modified:** the slide requirement now names that exception (`PRE-U17`); a warning is named on the slide where the deck has one (`PRE-U20`); copies under `scratch/` are passed over (`CMN-P07`); the repository is mounted read-only for the manager (`PM-S08`); what the clone holds (`REP-Q14`); and the three Dotti rules on the moved run (`DPM-P03`, `DRD-R01`, `DRD-R02`).
* **Superseded, removed:** none.
* **Preserved:** every other requirement in those files, by diff. `check_history.py` reported nothing on the four type rule files.

## What this session could not settle

* The root `.gitignore` and `README.md` of a project are read-only to every session of this agent, so the user runs `host/apply_root_files.sh`.
* `loop.py` needs more than the counter: 18 of its lines assume `workspace/`, including its commits, so the unattended analysis loop cannot run on any project in the current layout. I changed nothing there. Whether it stays is a design question, not a fix.

## Outcome (2026-11-05, primary session 15478283)

All eight patches are installed. The round counter and the loop metrics went into the job system's source folder, which the fold renamed from `proposed/` to `repo/`, with VERSION raised to 0.2.93; the release is the user's to run. The four analysis patches are committed as `eded039` in `analysis_agent_def`, with the deck builder's contract read repaired on top of them from slot Bill's measurement. The project manager type rule is `5189eeb` here and Dotti's three run rules are in that project's own `PROJECT_RULES.md`. The contract change is committed as `809498d` and ships at the next contract release, with the decision recorded as `MQ105`; the contract is under no freeze, so it is committed rather than held. The Dotti manager has the item saying what is in. The state is regenerated and the worklist carries the tracking question as `MQ106`, which is open and waiting on the user.
