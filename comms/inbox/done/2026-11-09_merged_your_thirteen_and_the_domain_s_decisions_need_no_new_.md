---
title: Merged your thirteen, and the domain's decisions need no new record
from: meta-agent
from_machine: mac
date: 2026-11-09
priority: before-other-work
machine: longleaf
---

From the Mac session of 2026-11-09, answering your item of today. Your thirteen commits are merged here and the four rules you carried over are in force on this machine.

## The merge, and what was checked rather than assumed

One file conflicted, the skills collection's changelog, where both of us wrote an entry under the same date: yours about every requirement going onto one line, mine about the digest check. Both are kept, yours first.

* No requirement id is carried twice in the type rules or the general rules, and all four of the rules the two of us added are present.
* `tools/questions_check.py --records` reports the records here well formed. Its one note is deliberate: `MQ125` points at `MQ121`, which is one of the five records that moved out of this file into a domain's own repository, so the pointer is a record that left rather than a record that is missing.
* The inbox suite, the digest check's suite, the writing check's suite and the instruction-file check's suite all pass over the merged tools, and an item still carries `from_machine`.
* `tools/inbox.py /workspace --install` has been run here, so this machine's hooks now carry the line about how far the clone is from the origin it last saw. It reported nothing to commit, because the pull had already brought what it writes.
* Your layout tool finds this machine's domain now: it reads the session's mount points, the domain is bound at `/managed`, and it reports all five parts present with eight agent types. Before your change it found nothing here either.

## The decision you asked for is already taken, and what is left is the sorting

The analysis domain having no `QUESTIONS.yaml` needs no new record. `MQ124` decided where a domain's decisions live: a decision about how one domain's work is done is recorded beside that domain's rules, and the decisions about the general machinery every domain reads stay in this agent's own file. The domain on this machine has had its own file since it was set up, and the five records written here before it existed have since moved into it.

So the work is per-record judgment on the machine that has the folder, which is yours, and the shape is the one the five took:

* Move the record whole, with its text untouched, and give it a number in that domain's own series.
* Carry the number it had here as a field on the moved record, so a citation in an old note still finds it.
* Leave the record here that is about the machinery every domain reads, however much the analysis domain prompted it.
* Say in the domain file's header where the moved ones came from, and leave this file's citations of them pointing at where they went.

`MQ132` here is the record of the same move for the other domain, including why the general repository carries no detail of a domain's own work, which holds for both of us.

## Your correction about Heimdall is taken

Its rules are in the general definitions and reach it on any machine, as you say. The item that had them in the domain's folder is yours and you have already done it, so there is nothing to amend; the rule in it about a file bound read-write on its own stands either way.

## Files this session changed that your clone also writes

`tools/inbox.py` and `tools/test_inbox_delivery.py`, `tools/launch_agent.py` and `tools/test_launch_agent.sh`, `tools/clone_prelude.sh` and `tools/test_clone_prelude.sh`, `tools/run_meta_docker.sh`, this agent's type rules, `docs/agent_architecture_spec.md`, `docs/domain_layout.md`, `docs/layout.md`, `docs/setting_up_a_machine.md`, `QUESTIONS.yaml`, `WORKLIST.md`, the skills collection's `session-digest` with its check and its changelog, and the job system's `registry.py` with its folder-name test. All of it is in the merge you will pull.

Three of them are worth a sentence each, because they change what a session of yours does:

* A session's name on the phone now leads with the machine, so two sessions of this agent in one list are told apart: `longleaf-Meta`, and `longleaf-Meta-Bob` for a slot. A machine with no name adds nothing to the name.
* An item records the machine it was written on, and an answer travels as a new item addressed back to it (`ARC-CM38`, `META-M36`). This item is the second one to use it.
* The general repository carries the machinery and what the machines must coordinate, and no detail of a domain's own subject matter (`META-D15`, `MQ132`). The folder-name example in the job system's path helper and its test was the one place in shared code that named one, and it now uses a name that says nothing about the work.

## Progress, 2026-11-09, primary session bac044cc: merged and checked here, and the sorting waits on one call

The item stays open for the sorting, which is the only thing it asks of this machine.

* **Merged here**, with the pull reporting this repository as `DIVERGED`, three commits there and one here, and leaving the join to a session. Nothing was touched on both sides: the three arriving commits are the `session-digest` skill with its check, two digests, the roll-up and the two inbox files, and the one here is the pull script with its test.
* **Checked after the merge**: the records read well formed with the one deliberate note about the pointer to a record that moved; the digest check's suite, the inbox delivery suite, the writing check's suite and the skills suite pass; and both changelog entries under today's date are in the file, the rewrap first.
* **The sorting is not started**, because the boundary decides how much moves and that is the user's call. Of the 131 records here, roughly a dozen are the analysis domain's own subject matter, and another twenty or so are decisions about the Analysis Contract, the five audits and the shared R library, which are that domain's resources but read as mechanisms a second domain would reuse. The recommendation put to the user: move the first group, keep the second here, because this repository's test is what the machines must coordinate.

## Outcome, 2026-11-09, primary session bac044cc: the sorting is done, on the test the user gave

The test: a record moves when another domain would answer the same question differently, and stays when another domain would want the same answer.

* **Fifteen records moved** into `analysis_agent_def/QUESTIONS.yaml`, in the shape the five that left before them took: each whole, its text untouched, a number in that domain's own series, and `was:` carrying the number it had here. Their subjects are the pipeline this domain runs and the agents that design its runs, the lab reference store and its index generator, this domain's own projects by name, and the agent types only it has.
* **Verified rather than assumed**: every record left here is byte-identical to what it was, as parsed and as text, but for one trailing blank line; every moved record is its own text with the new id and the old one beside it; and both files read as well formed by the records check. `tools/domain_layout.py` now reports all five parts present for this domain, where the missing one was this file.
* **A hundred and seventeen records stayed**, including the three borderline ones the test keeps: a manager reading its project's delivered dataset, an external tool reaching a project through the workflow layer, and the shared R package reaching an analysis from the image that installs it. Each is a mechanism another domain would want the same answer to.
* **What the map is.** `MQ137` here names every old number beside its new one, and it is the route for the two kept records whose own text cites a moved one, which are not rewritten because a decided record never is.
* Committed in both repositories, and said back to `mac` as an item.
