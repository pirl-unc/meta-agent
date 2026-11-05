---
title: Run the one pass over the rule files: rewrap, promote, demote, with the survey as its specification
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Bill, 2026-11-05. The user approved the pass in this session; everything below is ready except the writes, which are the primary's because every rule file is read-only to a reader.

## What the user decided

One pass over the rule files that does three things together: rewraps every requirement to one line (`IFM-D06`), promotes the rules that sit below the tier they hold for, and demotes the rules that are too specific for the tier they sit in. The user's words were "sounds good to me" to that recommendation, on 2026-11-05. Doing it as one pass rather than two was the point of the question, because the files are opened once and the requirement-change report is written once.

## The specification

`agent_work/meta/comms/clones/Bill/workspace/rule_tier_survey.md`, written in this session and reviewed with the user. It has four sections, each naming every requirement id and file:

* a rule two projects wrote separately that belongs to the type: nine families;
* a rule several types wrote separately that belongs to the general tier or a shared skill: 26 families, 191 duplicate lines;
* where a higher rule and a lower one disagree: five, one of which is already queued as its own item;
* a rule too specific for its tier: eight.

## What this session settled, which the pass must follow

**Two commits per file, not one.** Avoiding unrelated formatting changes during a targeted edit (`IFM-D01`) and keeping diffs useful (`IFM-D04`) are what the rewrap collides with: a whole-file whitespace change and a set of targeted edits in one commit leave the promotion diff unreadable, which is the opposite of what the rewrap is for. So each file takes the rewrap commit first, which changes no requirement's words and is verified mechanically, and then the promotion and demotion commit, where every changed line is exactly one requirement. This is one pass over each file and two commits, and it does not reopen the user's answer.

**A promoted requirement takes the destination tier's prefix and keeps its number.** The precedent is the RAFT run designer's rules, which say each rule keeps the id it had in the RAFT assistant's file with the new type's prefix, so `RAF-B09` there is `RRD-B09` here. The id it vacates is free for reuse but need not be reused (`IFM-I06`).

**The supersede relationship goes in the report and the commit, not in the file.** Recording that one requirement supersedes another (`IFM-P07`) and keeping no account of what a requirement said earlier (`IFM-H01`, `IFM-H04`) resolve that way.

## The tool, written and tested in this session

`agent_work/meta/comms/clones/Bill/workspace/tools/rewrap_requirements.py`, with its checks beside it in `test_rewrap_requirements.py`. Copy it into `tools/` or run it where it is.

```bash
python3 tools/rewrap_requirements.py --check FILE [FILE ...]
python3 tools/rewrap_requirements.py --write FILE [FILE ...]
python3 tools/rewrap_requirements.py --help     # what it never touches, and why
```

It joins a requirement's continuation lines into one line with single spaces, and refuses to touch a fenced block, a bullet with no requirement id, or a requirement whose continuation holds a nested bullet. After writing it verifies the file against the copy in memory: the same requirement ids in the same order, each one's words identical once whitespace is normalised, and every other line byte for byte unchanged. A file that fails verification is restored and named.

What it measured over the 40 files of the pass, and then did on copies of all 40 with the verification passing: 1,848 requirements in all, 1,272 to rewrap, 21 left alone for a person because their continuation nests a list (`META-X01` twice, `PRE-U20`, `COM-C14`, `COM-C18`, four in the scientific writing skill, `RDM-C01`, five in the slide refinement skill, and the rest named by the run). Its own checks end with `0 expectation(s) failed`; one of them pins the bug this session found and fixed, that a requirement whose id ends in a letter, such as the rule about recording a held release request, was invisible to the first version and would have been left wrapped and left out of the inventory.

## The before-pass inventory, for the comparison the skill asks for

`agent_work/meta/comms/clones/Bill/workspace/requirement_inventory_before_the_pass.tsv`: one row per requirement with its file, its id and a short hash of its words, 1,848 rows over the 40 files. Regenerate it after the pass and compare, which is the before-and-after comparison of requirement ids (`IFM-V01`, `IFM-V02`) and catches a requirement whose words changed while its id stayed (`IFM-V03`). The only ids that appear in two files today are the 105 the live rule file of this agent shares with its not-in-force copy; there is no other id clash in the system.

## The 40 files, and which repository commits each

* This agent's repository: its own rule file, the general tier, and the 6 type files under `agent_def/`.
* The analysis domain's repository: the 12 type files under `analysis_agent_def/`.
* The skills collection: 11 core skills and 5 presentation skills. The collection is no longer released, so a change there is a commit with a dated changelog entry and reaches every agent at its next start (`META-V06`).
* The four project repositories: one `PROJECT_RULES.md` each, which is a project's own configuration and so this agent's to write (`MQ50`).

## The checks to run before committing each file

* `python3 /skills/core/instruction-file-maintenance/check_history.py FILE` (`IFM-H06`). This session ran it over every live rule file: outside the not-in-force copy of this agent's rules, which holds 41 dates and decision ids, only four places carry history, and three of them are findings of the survey. They are the dated sentences in `BNM-P03`, `HRD-R03` and `DRD-R03`, and the header paragraph of the run designer's type rules at line 5, which is prose rather than a requirement.
* The requirement-change report the skill asks for, by id and category (`IFM-C01`).
* `python3 /skills/core/communication-style/check_identifiers.py` on the report before sending it.

## What is not in this item

* **The contract-pinning edit is its own item**, queued in this inbox on the same day, naming nine files and thirteen statements. If it has not been done when this pass runs, the pass covers it; the survey's section on disagreements states the wording.
* **Two questions are still with the user** and must not be pre-empted: whether the three files marked "not in force" go now (1,449 lines, drift measured in the survey), and whether the Brudno gamer and the RAFT assistant are brought under the general tier.
* **Those two agents' own rule files are theirs to write** (`META-R06`), so their rewrap and any import reach them as inbox items rather than being edited here. Between them they hold 88 requirements, 82 of them wrapped.

## Progress, 2026-11-05, primary session 15478283

Not started, and left pending. The sleep and the Dotti manager's outbox were this session's work, and the pass is a file-by-file job over every rule file with two commits each; starting it at the end of a session would leave it half done with no record of where it stopped.

One part of its specification is already carried out, so the pass should skip it: the thirteen statements saying the contract is pinned per project are corrected in nine files (`fa5c328` in `analysis_agent_def`), which was the survey's own disagreement between a higher rule and a lower one that had its own item.

The worklist carries the pass, with the survey named as its specification and the two-commits-per-file rule this item settles.

## Progress, 2026-11-05, primary session 15478283: the rewrap half is done

The first of the two commits this item specifies per file is made, in both repositories (`b800c97` here, `f16555f` in the analysis domain), and it changes no requirement's words.

* 592 requirements across 21 rule files are each on one line now. The rewrapper and its checks are installed as `tools/rewrap_requirements.py` and its test.
* Verified twice, as this session's own roll-up point about building the inventory first asks: the tool verifies each file after writing against the copy in memory and restores any whose ids, order, words or other lines moved, and none was refused; and an inventory of all 786 requirements in those files, taken before the pass and compared after, reports no id moved and no words changed.
* Two requirements stay wrapped for a person, because their continuation holds nested bullets whose nesting carries meaning: this agent's approval list and the presenter's requirement about a warning on a slide.

**What is left, and why it is not in this session.** The promotions and the demotions, which are the survey's other three sections: nine rule families two projects wrote separately that belong to the type, 26 families several types wrote separately that belong to the general tier or a shared skill with 191 duplicate lines, five disagreements between a higher rule and a lower one, and eight rules too specific for their tier. Each is a judgment per family, with the requirement-change report the `instruction-file-maintenance` skill asks for, and the rewrap being in first is what makes each of those diffs readable. One of the five disagreements is already settled: nine type-rule files stopped saying the contract is pinned per project (`fa5c328` in the analysis domain).

The item stays open for that half.
