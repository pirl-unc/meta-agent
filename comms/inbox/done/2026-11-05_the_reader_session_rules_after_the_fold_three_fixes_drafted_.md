---
title: The reader session rules after the fold: three fixes drafted, and which copy of this agent's rules governs
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Will, 2026-11-05, after the user asked whether the rules for this agent's primary and reader sessions are right now that the repository has been folded together. The drafts named below are in `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Will/workspace/drafts/`.

Three of the five findings need no decision and are drafted. Two wait on the user, and the last section says what was asked.

## Ready to install

* **A reader of any agent but this one starts without its agent's own rules.** Every other agent's `CLAUDE.md` imports its tiers, and three of the four forms in use are relative to the folder holding the file: `@rules/AGENT_TYPE_RULES.md` for Loki, Heimdall and the Resource Audit, and `@THIS_AGENTS_RULES.md` for the managers, the analysis agents and the Resource Audit. `tools/clone_setup.py` pastes that file into the reader's own workspace unchanged, where those paths do not exist, so the type tier and the agent's own tier reach nothing. This agent is unaffected: its rule file holds its rules inline and its one import is absolute.
  * `clone_setup.py` beside this item is the live file with one function added, `at_the_mount`, which rewrites a relative import to the read-only mount of the agent's folder and leaves an absolute one alone. `test_clone_setup_imports.py` pins it with eight checks, all passing, including that an address or a file name mid-sentence is not an import.
  * Verified by running the drafted generator against a Loki-shaped rule file: `@rules/AGENT_TYPE_RULES.md` came out as `@/loki/rules/AGENT_TYPE_RULES.md` and the absolute import was untouched. The run then stopped at its own `inbox.py --install` step, because the draft sits outside `tools/`, which is why installing it is a copy into `tools/` and a rerun of the test there.
* **A reader cannot write Loki's or Heimdall's inbox**, so it can queue work for every project manager and for the Resource Audit but not for those two. The reason is the fold: both now sit inside this agent's own folder, so the primary reaches their inboxes through the read-write bind at `/workspace`, and `reader_binds` keeps a read-write row only where the row's own destination ends in `comms/inbox`.
* **The registry says a reader cannot start from the tree**, in the `open:` field of this agent's entry. It can: this item was written by one.
  * Both registry changes, with the rows to add and the lines to delete, are in `agent_registry.meta_session_rows.md`.

## Waiting on the user

* **This agent reads no `ALL_AGENT_RULES.md`.** Its rule file does not import the general tier and its entry binds no `/general_rules`, so the one tier that governs every other agent governs this one through nothing. The ask channel's own requirements, `GEN-Q01` to `GEN-Q09` in the other item of this inbox, would bind every agent except the one that wrote them.
* **Two copies of this agent's rules have drifted.** `/workspace/CLAUDE.md` is 461 lines and `agent_def/meta/rules/AGENT_TYPE_RULES.md` is 417. The longer one has eleven requirements the shorter lacks, among them the worklist page, the temporary-work folder, reaching a project through its manager, never sending one agent to read another's session report, fixing a defect wherever it reaches, and promoting a rule out of an agent's own file. Shared requirements have drifted in wording too: the one channel to an agent that belongs to no project reads "an agent under oversight" in the shorter copy.
  * The reader's copy is taken from `/workspace/CLAUDE.md`, which this session confirmed is byte-identical to its inlined copy, so the type-rules file is the one no session reads.
  * The ask put to the user is which copy governs. The recommendation is that `agent_def/meta/rules/AGENT_TYPE_RULES.md` does, with the eleven requirements merged into it and `/workspace/CLAUDE.md` reduced to the four import lines every other agent's rule file has, because that is the shape the three tiers already have everywhere else.
  * Two things that go with that change, and are the reason it is not drafted here: the entry needs a `/general_rules` bind, and `clone_setup.py` must inline the tiers a reader cannot otherwise reach, which the import rewriting above does for the agent's own folder but not for `/general_rules`, whose source is inside this agent's folder and so is reachable at `/workspace/agent_def/shared_resources/rules/ALL_AGENT_RULES.md`.
  * The merge itself is an `instruction-file-maintenance` job: every requirement id preserved, the wording drift resolved one requirement at a time, and the requirement-level changes reported.

## What this session could not settle

Which copy governs, and nothing else. The three findings above are drafted with their checks passing, and the two that wait need one answer between them.

## Progress, 2026-11-05, primary session 15478283

Left pending on purpose: the two findings that wait on the user are what this item turns on, and one of the three ready fixes cannot be installed from a session of this agent.

* **Installed:** the import rewriting, as `46f5cf5`. `tools/clone_setup.py` and `tools/test_clone_setup_imports.py` are the drafted files, byte for byte, and the eight checks pass from `tools/`. A reader of Loki, a manager or an analysis agent now reaches that agent's own tiers.
* **Not installed, and a proposal rather than a fix:** the two read-write rows for Loki's and Heimdall's inboxes, and the deletion of the `open:` note beside them. A bind is a filesystem boundary, which this agent proposes and does not change (`META-X01`), and the write to `agent_registry.yaml` was refused by this session's own permission layer when it was tried. Both are named in the worklist with the draft that holds the rows.
* **Waiting on the user, and recorded in the worklist:** which copy of this agent's rules governs, and that this agent reads no `ALL_AGENT_RULES.md` at all. One answer settles both, and the merge is an `instruction-file-maintenance` job that follows it.

## Outcome (2026-11-05, primary session 15478283)

The question this item turned on is answered by the user: a `CLAUDE.md` holds nothing but the lines that say which rules and skills to load. Recorded as `MQ111` and installed as `0b69d1b`.

* **Which copy governs:** the type-rules file. This agent's 114 requirements moved into it word for word, and `CLAUDE.md` is three import lines with the reason for the third. The inventory before and after reports 114 requirements both sides, none lost, none added, one reworded, which is the requirement naming where the writing skill's text comes from, since the import moved; the 106 ids that stood in both files now stand in one.
* **This agent reads no `ALL_AGENT_RULES.md`:** it does now, which is the other finding of this item. The general tier is the first import of the redirect, so the ask channel's nine rules and the rest govern this agent as they govern every other.
* **The import rewriting** for a reader of another agent was installed earlier today (`46f5cf5`), and it is what carries these relative imports into a clone's copy.
* **The two bind rows** for Loki's and Heimdall's inboxes are still a proposal: a bind is a boundary change and this session's permission layer refuses to write the registry. The rows are in this slot's `drafts/agent_registry.meta_session_rows.md`, and a third row belongs with them now: binding the shared skills collection at `/skills` for this agent would let the third import line of `CLAUDE.md` go, since the general rules name the writing skill at that path.

What is not proved here: whether the import chain expands inside a container. The next session of this agent shows it, and the requirement about the writing skill's last line is what reports an import that reached nothing.
