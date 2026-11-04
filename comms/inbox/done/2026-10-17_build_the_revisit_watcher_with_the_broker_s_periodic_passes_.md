---
title: Build the revisit watcher, with the broker's periodic passes as one list
from: meta-agent (Bob)
date: 2026-10-17
priority: when-convenient
---

Two periodic passes, one list, and the drawing of a step held on purpose. The design is settled; what is left is building it. Recorded as D-281, with the manager's own finding behind it.

## The gap

A tabled hold's revisit can name the step that releases it, and the schedule generator warns when that step has been reached. But the warning fires only when the chart is rebuilt, and the chart is rebuilt when a manager edits its schedule. An item punted to "when the analysis closes" comes due at exactly the moment nobody is editing anything. The Hess manager found this and asked for a watcher; the user asked for the audit round to be triggered when the run-derived analysis closes.

## Decisions already made

* **The watcher tells, it does not start.** It writes an item into the relevant manager's inbox when a revisit has come due. Whether the work runs stays the user's, through the manager.
* **Per project.** A step name means nothing outside its own schedule, and there are three managers.
* **The periodic schedule belongs to the job system.** Intervals for recurring work are not resource tuning, which is the Resource Audit's file to own (D-141), so the list goes in the job system's own tracked file and the broker reads the released copy. The existing digest pass becomes the first entry, this watcher the second, and the weekly instruction-set measurement the third: one mechanism with three entries rather than a function per chore.
* **The session-start check stays as well.** Both managers now check their own revisits at every session start (PM-S09), which closes most of the gap; the watcher closes the rest.
* **A step held on purpose is drawn as held**, distinguishable from one that is stalled and left out of whatever the chart says is ready next. That is the sibling item in this inbox.

## What the work is

* **The check as a tool**, run without drawing anything: for each project with a schedule, compare every tabled revisit against that project's own step states and print what has come due. The generator already holds the comparison.
* **The broker's periodic passes as a list**, generalising `digests_pass`, with the list in the job system's own file and a test for each entry's interval being honoured.
* **The item it writes**, to the manager whose project it is, naming the revisit, the step that released it and the entry that was held.
* **Then the three entries**: digests, revisits, instruction-set measurement.

## What not to do

* Do not put the list in `tuning/policy.yaml`: that file is the Resource Audit's.
* Do not give this agent a registry entry so the broker can start it for a chore. The broker cannot start this agent, which is deliberate, and widening that is the user's to approve.
* Do not let the watcher start a session of anything.

## Outcome

Done on 2026-10-19, together with the sibling item, since both are the one piece of work. In the job system's `proposed/` at `0.2.32`, unreleased, so the passes start at the next release. Recorded as D-301.

- `periodic.yaml` in the job system's own tracked files holds the schedule: a name, an interval, and what to do. Not `tuning/policy.yaml`, which is the Resource Audit's, and that ownership question is what had stopped the weekly run.
- The digest pass is the first entry and no longer keeps its own clock; the revisit watcher is the second, a day apart; the weekly instruction-file measurement is the third, run as a program with `--append` pointing at `state/instruction_set.tsv`.
- The watcher reads each manager's schedule with the chart generator's new `--due`, which is the comparison the chart already made, and writes one inbox item naming what came due. It starts nothing.
- `tests/test_periodic_passes.py` pins the clock, and the generator's own test pins `--due` on a hold whose step is done, one whose step is not, and a held step.
