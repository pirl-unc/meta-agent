---
title: Install the count of what the system asks of the user: the tool is written and tested, four writes left
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Bill, 2026-11-05. The user asked for the Resource Audit to track how many times the system needs their attention. The tool is written and tested; what is left is four writes a reader cannot make.

## What the user asked, and how it was read

"Can we have the resource monitor track how many times it needs my attention", on 2026-11-05. Read as every agent's calls on the user rather than the Resource Audit's own alone, because the Resource Audit measures what the system costs and its own row is then one of them. Its own calls are in the rows under its own name, so the narrower reading is answered by the wider one.

## What is ready, and where

`comms/clones/Bill/workspace/attention_calls_install.md` holds the four pieces to install, each ready to copy:

1. the tool, `tools/attention_calls.py`, with its checks in `tools/test_attention_calls.py`, both drafted in `comms/clones/Bill/workspace/tools/`;
2. the section for `docs/measured/README.md`, in the table form the skill-loads section uses, naming every field;
3. the line the Resource Audit's question gains and the five requirements for its rules, written out with their ids (`RES-R10` to `RES-R14`);
4. what the first run found, so the installed tool can be checked against it.

## What this session verified, and how

The tool follows the pattern of `skill_use.py` beside it: it reads every agent's transcripts, writes one row per occasion to `docs/measured/`, keeps the rows already there, and leaves every judgment to the Resource Audit. Its twelve checks end with `0 expectation(s) failed`.

Three occasions are counted, each from a record that already exists: a block handed to the user, which the writing rules make exact because every such block opens with one of five bold labels (`COM-C13`, `COM-C14`); a push to the phone; and a turn the user took, typed or sent while the agent was working.

The case that needed the care is the rule text. A transcript holds the request blobs, which carry the rule files, and the writing rules quote all five labels, so a text search over a whole transcript counts the rules instead of the replies: 4,478 against the true 136 over the same fourteen days. The walk reads only the assistant entries' text and tool calls, and one check pins it with a request blob quoting all five labels and a hook's output quoting two.

Run over the fourteen days to 2026-11-05: 283 calls on the user in 97 sessions, 20.2 a day, beside 1,469 turns the user took. 146 pushes and 137 commands, 103 of those to run on a login node. The Meta-Agent made 91 and the Dotti manager 76.

## What is left to do

* Copy the two files into `meta/tools/`, where `live_sessions.py` sits beside them, and run the checks there. The drafted test carries a two-line path fallback for being outside its home, which can go when it lands.
* Add the section to `docs/measured/README.md`.
* Add the question line and the five requirements to `agent_def/resource_audit/rules/AGENT_TYPE_RULES.md`, following the `instruction-file-maintenance` skill. One change is a change of scope and has to be reported as such (`IFM-P06`): the agent's question gains the user's attention as a fourth thing it measures, where today it covers what the agents ask for, what could run in batch or in parallel, and what the system does twice.
* Run `python3 tools/attention_calls.py --write` before the Resource Audit is next commissioned. The agent binds `/measured` read-only, so it cannot write the rows itself, and a session that reads an empty file reports nothing. Its own rule about saying when the file was last written covers the case where this is forgotten (`RES-R10`).
* Nothing else changes: the agent already binds `/measured` read-only, so there is no registry row, no bind and no launcher change in this.

## A defect the rows inherit, which is not this tool's

Every reader session's rows are filed under the agent name `claude_home`, because `find_homes` in `tools/live_sessions.py` returns a slot's home directory as both the name and the home, and that directory is called `claude_home`. The skill loads carry the same fault, which is why `skill_loads.jsonl` holds rows for an agent of that name. The fix belongs in `find_homes`, where both tools read it: a slot home at `meta/comms/clones/Bill/claude_home` should be named for the agent and the slot, which its path gives. Until then a reader's calls and loads are counted but cannot be told from another agent's.

## What was not built, and why

A question put to the user in prose carries no marker, so it is not counted and the count is a lower bound. The rules say so in the report (`RES-R14`) rather than the tool guessing at a question mark in a reply. The records that do hold questions exactly are each agent's own `QUESTIONS.yaml` and the decisions with the user named as the decider, and counting those is a second measure of a different thing: a decision asked for, not an interruption made.

## Outcome (2026-11-05, primary session 15478283)

All four writes are in, and the defect the item names is fixed with them.

* `tools/attention_calls.py` and `tools/test_attention_calls.py` are installed from the drafts, byte for byte, and the twelve checks pass from `tools/`.
* `docs/measured/README.md` carries the section, after the skill loads one.
* The Resource Audit's rules carry the five requirements (`RES-R10` to `RES-R14`) and its question now asks whether the system is asking the user to do more than it needs to. Requirement-level changes (`IFM-C01`): five added; none superseded, none removed; 48 ids before and 53 after, none lost. The change of scope (`IFM-P06`) is the question itself, which gains the user's attention as a fourth thing that agent measures.
* The rows are written: 1,756 over every transcript, and over the fourteen days to today 284 calls in 97 sessions, 20.3 a day, beside 1,472 turns the user took, with 147 pushes and 136 commands, 103 of them to run on a login node. That reproduces this item's own measurement of 283 calls and 1,469 turns, the difference being the calls this session has made since.
* The `claude_home` naming is fixed where the item says it belongs, in `find_homes`: a reader is labelled for its agent and its slot, every other setup for its own folder, and the three tools that file rows by that name read it from one helper. The listing still prints a real path, which an earlier form of the fix did not. Four cases pin it, and the skill-load and attention suites pass with it.

What the rows still cannot hold is a question put to the user in prose, which is why the count is a lower bound and `RES-R14` says so in the report.
