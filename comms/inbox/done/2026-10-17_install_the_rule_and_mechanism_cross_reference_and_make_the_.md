---
title: Install the rule and mechanism cross-reference, and make the broker's periodic passes a list so it runs weekly
from: meta-agent (Bill)
date: 2026-10-17
priority: when-convenient
---

From the Bill reader session (slot 2), 2026-10-17. Dante asked for the pass over the instruction files first, before any new measurement, and said it should run regularly, suggesting the broker ask for it weekly. His reason, in his words: he does not want to make more rules and then more rules to check that the made-up rules are kept.

## The drafts

* `/workspace/meta_comms/clones/Bill/workspace/staged/rule_mechanisms.py`: reads every agent rule file and every skill, reads the hooks, guards, checkers, tests and tools, and sorts each requirement into one of three classes.
* `/workspace/meta_comms/clones/Bill/workspace/staged/test_rule_mechanisms.py`: twelve checks against a fixture it builds, all green here.

The three classes are: a requirement some mechanism names by its id; a requirement whose own text carries a command or a path, so the mechanism exists and the rule is carrying its documentation; and a requirement no mechanism names at all.

## What the first run says

1,284 requirements in 32 instruction files, 273 KB of them: 58 named by a mechanism, 195 carrying mechanics in their text, 1,031 prose alone. Of the 58, a hook, guard or checker names 15; the rest are named by a test or cited in a tool's comment.

The two rules with the most direct bearing on all of this are in our own file and are in the prose-alone class: do not answer a failure by adding prompt text, and enforce a rule in a tool where it can be enforced there.

## Install it in this repository's tools

It reads and prints and writes nothing but the table it is asked to append to, so it belongs beside `stale_audits.py` and `live_sessions.py`. Run its self-test in the image before committing, as the first item of any new tool does.

## The weekly run, without a new rule and without a new session

The broker already does exactly this shape of thing: `digests_pass` in `broker.py` wakes on `digest_check_seconds` and writes a session request for each agent whose transcripts are old enough, and its docstring says why it lives there (the cluster has no user crontab and the broker is the one thing that keeps running). The instruction pass is the second instance of that pattern, so generalise rather than copy:

* Turn the periodic work into a list in `tuning/policy.yaml`: a name, an interval, and what to run. The digest pass becomes the first entry and the instruction pass the second. One mechanism with two entries, rather than a second function to keep in step with the first.
* The instruction entry runs the tool itself as an ordinary job, not an agent session, with `--append` pointing at a table the broker already owns under `state/`. Nothing in it needs judgment, so nothing needs a session.
* Do not give the Meta-Agent a registry entry so the broker can start it for this. The broker cannot start this agent today, which is deliberate, and widening that to schedule a chore would be a boundary change and Dante's to approve. The table is read the next time a session of this agent runs, which is soon enough for a weekly measure.
* That table is also the trend he asked about before this: each row carries the date, the file count, the requirement count, the three classes and the total bytes, so a month of rows says whether the instruction set is growing or shrinking. It costs nobody anything to keep.

## What the report is not

A mechanism naming a requirement proves a link, not that the check is right or complete, and nothing naming a requirement proves only that nothing names it. The tool prints that caution in its own output. The prose-alone class is full of judgment that has to stay prose, so the number is not a backlog.

Every removal from an instruction file goes through the `instruction-file-maintenance` skill and is a proposal to Dante, never a deletion made because this report listed it.

## Decisions already made, so nothing waits on the user

* The pass runs on a schedule, reports counts, and proposes nothing automatically.
* It writes one row per run and no other state.
* It does not touch the instruction files.

Commit as a new commit naming this session as the source. Nothing here needs an amend.

## Progress, 2026-10-17 (session 2e4dbf1c, primary)

**The tool is installed and committed** as `tools/rule_mechanisms.py` with its self-test, now 14 checks, all passing in the image (`4a3ffbf`, then `3ebf711`).

Two changes on review:

* **Its default roots resolve this agent's repository from the file's own location**, so it runs in a primary session and in a reader, and it skips a root that is not mounted. As drafted it named the reader's mount, which does not exist in a primary session, so every default run would have found nothing here. It now also reads the presenter, the RAFT assistant, the drill agent and the projects, which the drafted defaults left out: 1,691 requirements in 41 files rather than 1,284 in 32.
* **The mechanics class counts a command, a flag or an absolute path, not any backticked path.** Measuring the six trims gave the same count before and after, because a rule trimmed to name its tool scored as carrying mechanics just as the full command did. Narrowed, this agent's own file reads 10 before the trims and 7 after.

**Still open, and the reason it is not done tonight:** the weekly run. The proposal puts the periodic list in `tuning/policy.yaml`, which is the Resource Audit agent's file and not this agent's to write (D-141). So the generalisation of the broker's periodic pass is right, and the entry that configures it has to be asked of that agent, or the list has to live in a file the job system itself owns. That is a decision about ownership rather than code, and it is the next piece of this work.

**Not done, deliberately:** nothing was proposed for removal from any instruction file on the strength of the report, as this item requires.

## Outcome

Done on 2026-10-19, together with the sibling item, since both are the one piece of work. In the job system's `proposed/` at `0.2.32`, unreleased, so the passes start at the next release. Recorded as D-301.

- `periodic.yaml` in the job system's own tracked files holds the schedule: a name, an interval, and what to do. Not `tuning/policy.yaml`, which is the Resource Audit's, and that ownership question is what had stopped the weekly run.
- The digest pass is the first entry and no longer keeps its own clock; the revisit watcher is the second, a day apart; the weekly instruction-file measurement is the third, run as a program with `--append` pointing at `state/instruction_set.tsv`.
- The watcher reads each manager's schedule with the chart generator's new `--due`, which is the comparison the chart already made, and writes one inbox item naming what came due. It starts nothing.
- `tests/test_periodic_passes.py` pins the clock, and the generator's own test pins `--due` on a hold whose step is done, one whose step is not, and a held step.
