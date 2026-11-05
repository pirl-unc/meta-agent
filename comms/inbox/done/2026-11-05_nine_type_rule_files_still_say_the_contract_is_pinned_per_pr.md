---
title: Nine type-rule files still say the contract is pinned per project, which MQ95 reversed
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Bill, 2026-11-05. The decision is the user's and already recorded; what is left is the edit, which this session cannot make because every rule file is read-only to it.

## What was decided, and by whom

The decision about what a project pins (`MQ95`, the user, 2026-11-04) stops the Analysis Contract being pinned: every project reads the newest release. It lists among the files that had to change "the same statements in this agent's rule file, the type rules, the contract's `versioning.md` and the lock schema". The specification states it as the rule that the contract is not pinned (`ARC-LK32`).

## What this session verified, and how

Every type-rule file in `meta/agent_def/` and `analysis_agent_def/` was read, and each sentence about `/contract` and about the contract version was checked against that decision. Three files carry the corrected wording, "the newest contract release": the Rationale rules (line 42), the Statistics rules (line 57) and Loki's general rules (line 25). Thirteen statements in nine files still say the contract is pinned per project.

Four files say `/contract` is "the version the project pins" in their environment paragraph, the phrase wrapped across two lines:

* `analysis_agent_def/figure_fidelity/rules/AGENT_TYPE_RULES.md`, line 34
* `analysis_agent_def/reproducibility/rules/AGENT_TYPE_RULES.md`, line 86
* `analysis_agent_def/science_context/rules/AGENT_TYPE_RULES.md`, line 43
* `analysis_agent_def/transformation_fidelity/rules/AGENT_TYPE_RULES.md`, line 37

Nine say "The pinned version differs between projects", or "The pinned version changes", in the rule that tells the agent which contract documents to read at the start of a session:

* `analysis_agent_def/analysis/rules/AGENT_TYPE_RULES.md`, line 24 ("The pinned version changes.")
* `analysis_agent_def/figure_fidelity/rules/AGENT_TYPE_RULES.md`, line 48
* `analysis_agent_def/loki/rules/DOMAIN_TYPE_RULES.md`, line 27
* `analysis_agent_def/presenter/rules/AGENT_TYPE_RULES.md`, line 72
* `analysis_agent_def/rationale/rules/AGENT_TYPE_RULES.md`, line 56
* `analysis_agent_def/reproducibility/rules/AGENT_TYPE_RULES.md`, line 110
* `analysis_agent_def/science_context/rules/AGENT_TYPE_RULES.md`, line 61
* `analysis_agent_def/statistics/rules/AGENT_TYPE_RULES.md`, line 76
* `analysis_agent_def/transformation_fidelity/rules/AGENT_TYPE_RULES.md`, line 59

The Rationale and the Statistics files contradict themselves: their environment paragraph has the corrected wording and their contract-reading rule the old one.

## What is left to do

Replace the thirteen statements with the decision's own wording, following the `instruction-file-maintenance` skill and reporting the requirement-level changes it asks for. The three corrected files give the phrasing to copy: "`/contract` is the newest contract release" in an environment paragraph, and nothing about a pinned version in the contract-reading rule. Where the reading rule needs a sentence at all, what is true now is that the release can change between sessions, not that it differs between projects.

Two things this session checked so they need not be checked again. No project's lock names a contract: `analyses/*/meta_data/contract.lock.yaml` carries the comment saying why, which the move's pinning work installed. Two projects also carry a zero-byte `contract.lock.yaml` at the project root, beside the real lock in `meta_data/`: Brudno's and Dotti's, where Binder and Hess have none. Nothing reads them, because the resolver every tool asks prefers the moved file and falls back to the root only when `meta_data/` has none (`tools/project_files.py`). Dotti's empty file was created on 2026-11-05 by something this session did not identify, so it is a leftover worth removing rather than part of this edit.

## Where the survey behind it is

This item came out of a survey of the rule tiers across every agent, which the user asked for in this session: `agent_work/meta/comms/clones/Bill/workspace/rule_tier_survey.md`. The rest of that survey, the promotions and the other conflicts, waits on the user's answer about which pass carries it and is not asked for here.

## Outcome (2026-11-05, primary session 15478283)

Done, as `fa5c328` in `analysis_agent_def`. Four environment paragraphs say `/contract` is the newest contract release; nine contract-reading rules say the release can change between sessions, in place of saying the pinned version differs between projects. No requirement was added, superseded or removed, and every id is preserved, checked file by file at 438 ids before and after. The empty lock at two projects' roots is not touched here: nothing reads it, and it is on the list of leftovers to remove.
