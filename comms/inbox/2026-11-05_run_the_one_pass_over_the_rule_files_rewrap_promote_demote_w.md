---
title: Run the one pass over the rule files: rewrap, promote, demote, with the survey as its specification
from: meta-agent
date: 2026-11-05
priority: before-other-work
machine: longleaf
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

## Progress, 2026-11-05, primary session 29a553ee: one promotion family done, and one recommendation withdrawn

The item stays open. The rewrap half was already done; this session did one family of the promotion half and found that one of the survey's removals must not be made.

**The self-test rule is now in the general tier, and nine type files keep only their own test names.** This was the largest family of the survey's second section, 32 lines across the six evaluators with 26 of them duplicate, and the same rule again in Loki's pre-flight rule, Heimdall's and the run designer's.

* Added: `GEN-K06` in `ALL_AGENT_RULES.md`. Run your own tools' self-tests in the image before you rely on them; where one does not end with `0 expectation(s) failed`, do none of the work that tool does and give the failing expectations in your report and in your outbox; your type's rules name your self-tests; where the library is a repository you alone write, fix it first and say so in the report instead.
* Modified, each narrowed to the names it adds: `CTX-B01`, `FIG-B02`, `RAT-B01`, `REP-B01`, `STA-B01`, `TRA-B01`, `RRD-M06`, `LOK-B01`, `HEI-S01`. Loki's and Heimdall's keep the sentence that their tools are read-only to them, so a failure there is reported and never fixed in place; `RRD-M06` keeps its second sentence naming where the type's shared tools and their tests are.
* Removed: none. Superseded: none.
* Verified as the skill asks (`IFM-V01` to `IFM-V03`): an inventory of all 428 requirements in the ten files before the edit, compared after, reports one id added, nine requirements' words changed and 419 untouched, with no id removed and none moved.
* `check_history.py` over the ten files reports one place carrying history, the run designer's header paragraph at line 5, which this item already names as a survey finding and which no edit of this family touches.
* Commits: `4eeac55` here and `441d31d` in the analysis domain's repository, one per repository, after the rewrap commits the item specifies first.

**The misfiled domain tier must not be retired, against the survey's recommendation.** The survey's last section calls `analysis_agent_def/shared_resources/DOMAIN_RULES.md` the one not-in-force file with nothing holding it, on the grounds that no session reads it and no question turns on it, and calls moving it to `.trash/` ordinary maintenance needing nobody's word. A question does turn on it: the open question about whether the unfinished split of this agent's rule file and of the specification is carried through (`MQ41`) names four files that hold halves of that split, and the domain tier is one of the four. Its own header says the same. Removing it would take one tier out of a split while the question of whether to finish the split is still with the user. The file stays, and the survey's other observation about it holds and is worth correcting separately: the question record names it at a path from before the move, and it now sits in the analysis domain's repository rather than this one.

**What is left.** Eight families of the first section, 25 of the second, four of the five disagreements, and the eight rules too specific for their tier. Each is a judgment per family with its own requirement-change report.

## Progress, 2026-11-05, primary session 29a553ee: a second promotion family

**Where a new library check goes is one rule in the evaluator conventions now.** Six evaluators each carried it in their own type file, identical but for the agent's own folder name in the path, and every copy already cited the two library rules in the skill it should have been part of.

* Added: `EVA-V09` in `core/evaluator-conventions`. Where every agent has a folder, a check that needs a new library entry goes in `lib/` in the agent's own folder in the project, with its test, never in the shared library, and `install_lib.py` copies it into the results beside the shared code. The path is taken from the agent's own folder rather than written out six times.
* Removed, each superseded by that rule: `CTX-B05`, `FIG-B04`, `RAT-B04`, `REP-B08`, `STA-B04`, `TRA-B04`.
* Verified: an inventory of all 329 requirements in the seven files before the edit, compared after, reports one id added, six removed and 323 preserved with their words unchanged. `check_history.py` over the seven reports nothing.
* The skill carries its dated changelog entry (`META-V06`), so the change reaches every evaluator at its next start; the collection cuts no version.
* Commits: `630f8b4` here and `fe78130` in the analysis domain's repository.

**What is left.** Eight families of the survey's first section, 24 of the second, four disagreements and the eight rules too specific for their tier.

## Progress, 2026-11-07, primary session e0326160: nothing done, because this session cannot reach the specification

This session ran in the Docker recipe on the user's Mac (`tools/run_meta_docker.sh`), which binds this repository, a Claude home and the skills collection and nothing else. The survey, the before-pass inventory, `analysis_agent_def/` and the four project repositories are absent, and the survey was never committed, so no copy of it exists in this repository.

No family was attempted. Only 10 rule files and the skills are reachable; the survey is what names each family's requirement ids, and the user reviewed it. Rebuilding families from a partial view would leave the copies in the analysis domain standing and would put a guess in place of the approved specification.

The item stays open with the count unchanged: eight families of the first section, 24 of the second, four disagreements and the eight rules too specific for their tier. It needs a session on the cluster, which binds all of these.

## Progress, 2026-11-09, primary session bac044cc: the rewrap half is finished everywhere this agent can write

The item stays open for the promotions and the demotions. What was left of the rewrap is done, in the two places the earlier sessions had not reached, and the counts below are what makes the next session's diffs readable.

* **The skills collection.** 488 requirements joined across 13 of the 17 skill files; the other four were already on one line. 18 stay wrapped for a person, each because its continuation holds a nested list whose nesting carries meaning. Verified twice: the rewrapper restored nothing and refused nothing, and an inventory of all 847 requirements in the 17 files, taken before and compared after, reports no id added or gone and no words changed. The collection carries its dated changelog entry (`META-V06`) and its 11 tests, its validator and two skills' own checks pass. Committed as `14bec94`.
* **The four project rule files.** 109 requirements joined, none left wrapped. Verified the same way, per file: 46, 30, 28 and 45 ids, none gone, none added, no words changed.
* **The project files are written and not committed, and that is the next session's first condition.** Nothing in the host commits a project's `PROJECT_RULES.md`: the launcher commits `meta_data/` at a start and the broker commits each auditor's own subtree, so this file waits for the user. The pass's rule of two commits per file means the promotions must not be written until the rewrap of these four is committed, or the two land in one commit and the promotion diff is unreadable, which is the thing that rule exists to prevent.
* **How a project rule file may be written at all, measured here.** Each of the four is a single-file read-write bind, so an editing tool's write reaches nothing. A write that truncates the file in place does reach the host: the rewrapper's `write_text` left every one of the four inodes unchanged and Git in each project sees the change. So a scripted rewrite of these files is sound and only the editing tools are not.

**What is left**, unchanged in count: eight families of the survey's first section, 24 of the second, four of the five disagreements, and the eight rules too specific for their tier. The survey's recommendation to retire the misfiled domain tier must still not be followed, for the reason the entry of 2026-11-05 gives.
