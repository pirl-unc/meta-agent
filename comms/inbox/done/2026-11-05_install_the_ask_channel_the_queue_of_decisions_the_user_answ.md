---
title: Install the ask channel: the queue of decisions the user answers when they are free
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Will, 2026-11-05. The user asked for it in that session's first message, and the conversation is under `comms/clones/Will/` if the reasoning is needed.

Both asks are answered, and the last section of this item says what the answers were. Install it.

## What the user asked for

No agent interrupts its own work at the first point where it needs the user. It finishes everything that does not depend on the answer, saves the decision, and the saved decisions are put to the user together. The user also asked for a place to answer them at their own convenience, and for criteria that let an agent take its own recommendation and keep moving.

## What is drafted, tested, and ready to copy

Everything is in this reader session's workspace, `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Will/workspace/drafts/`:

* `asks.py`: the tool. An agent writes one ask into `comms/asks/` in its own folder with `--ask`; `asks.py` with no flags gathers every agent's open asks into one page, `ASKS.md` at the top of the Meta-Agent's folder, reading the user's typed answers back out of the page first and carrying each into the asking agent's own file; `--mine` is what an agent reads at its next start; `--answer`, `--ok` and `--list` are the user's other commands. It needs no other tool of this agent's for `--ask` and `--mine`, so the copy inside another agent's container stands alone.
* `test_asks.py`: nineteen checks over a tree of three agents in a temporary folder, including an answer typed into the page reaching the asking agent's file and surviving the next rewrite. Every check passes under `PYTHONPATH=/workspace/tools`.
* `ALL_AGENT_RULES.asks_section.md`: the section to insert after `## Inboxes`, with `GEN-Q01` to `GEN-Q09`. Nothing else in that file changes. `check_history.py` passes on it.
* `ARCHITECTURE.asks_requirements.md`: `ARC-CM23` to `ARC-CM28` after `ARC-CM15`, and `ARC-US09` after `ARC-US03`, which keeps its own requirement unchanged. `check_history.py` passes on it.
* `QUESTIONS.entries.yaml`: `MQ107`, decided by the user, and `MQ108` and `MQ109`, which hold the answers to the two asks.
* `ASKS.example.md`: the page as the user will see it, rendered from the two real asks in `comms/asks/` of this session's workspace.

## The two asks the user has to answer first

Both are on the example page and in `comms/asks/` of this session's workspace:

* The criteria for taking a recommendation without asking (`meta-will-1`): it decides the wording of `GEN-Q03` and `GEN-Q04`. The drafted text is the recommended option.
* Whether a project agent's ask reaches the user directly or its manager first (`meta-will-2`): it decides `ARC-CM27` and whether the project managers' type rules gain anything.

## The install, once they are answered

1. Copy `asks.py` and `test_asks.py` into `/workspace/tools/` and run the test.
2. Insert the rules section, with `GEN-Q03` and `GEN-Q04` worded as the user answered, and report the requirement changes the `instruction-file-maintenance` skill asks for.
3. Insert the architecture requirements.
4. Append the three question records with the decisions filled in.
5. Put a copy of `asks.py` in each agent's own folder beside its hooks, since no agent binds this agent's directories (`ARC-CM08`), and have `inbox.py --install` place it so a new agent gets one.
6. Have the session-start hook print that agent's answered and open asks, which is `asks.py --mine`, next to where it prints the inbox and the notes.
7. Add `ASKS.md` to this repository's ignore rules: the page is generated traffic, and an answer that changes how work is done is a decision record instead (`GEN-Q09`).
8. Ask the job system to run `asks.py --sync` on the broker's pass, so an answer the user types reaches the agents with no command from them. That is a change in the jobs source folder and a release the user runs; until it is released, any session of this agent syncs by running the tool.

## Both asks are answered: install it

The user answered in the same session, 2026-11-05, and the drafts now carry the answers. Nothing is waiting.

* The criteria: the drafted pair, which is the wording `GEN-Q03` and `GEN-Q04` already have. `MQ108` in the draft records is filled in and decided.
* The routing: a project's agents and analysts come to the user directly, so every ask reaches the one page as soon as it is written and a manager may answer the ones that are its own. `MQ109` is filled in and decided, and `ARC-CM27` stands as drafted.
* The user asked in the same breath for one place that gathers every ask, so the page gained an index at its top, one line per ask with who asked and what it is holding up, and the asks beneath it grouped under their project, oldest first, with the agents that belong to no project last. Six more checks in `test_asks.py` pin it; all twenty-five pass.
* `ASKS.example_with_several_projects.md` beside the drafts shows the page with four projects and one agent that belongs to none on it. The asks in it are invented and the file says so.

## One gap in these drafts, found while writing them

A reader session's own asks are gathered by nothing. `asks.py` finds the agents through `/workspace/docs/components.yaml`, and a session slot's workspace is not a component, so an ask a reader writes sits in its slot folder and never reaches the user's page. The reader sessions of this agent are where a good deal of its drafting happens, so cover them when installing: gather `comms/clones/*/workspace/comms/asks/*.md` beside each agent's own folder, and label such an ask with its slot so the user can see which session is waiting. The answer to one belongs to the primary when the slot's session has ended, which is a line for the rules beside `GEN-Q06`.

## What this session could not settle

Nothing but the two asks. The tool, the rules, the architecture requirements and the question records are drafts only because a reader session cannot write `/workspace`.

## Outcome (2026-11-05, primary session 15478283)

Installed as `8fefe97`, the condition this item set being met: the user answered both asks in the session that drafted them, and both answers are in the records.

* **The tool** is `tools/asks.py` with `tools/test_asks.py` beside it, 27 checks passing, two of them new for the gap this item's own note named: a clone's asks are gathered from each slot's workspace and labelled with the agent and the slot, since a slot is no component and such an ask reached no page at all.
* **The rules** are `GEN-Q01` to `GEN-Q09` in the general rules, inserted after the inbox section, with the two that were open worded from the user's answers: the three criteria for proceeding with the list of what no agent takes alone, and project agents asking the user directly.
* **The architecture** gained `ARC-CM28` to `ARC-CM33` and `ARC-US09` in both copies, under those ids rather than the drafted `ARC-CM23` to `ARC-CM28`, because the check-out install of this afternoon took `ARC-CM23` to `ARC-CM27` (`IFM-I06`). The records are `MQ108` to `MQ110` for the same reason: `MQ107` is the check-out decision.
* **The installer** places `asks.py` beside every agent's hooks, as it does the check-out tool, and the session-start hook prints that agent's answered and open asks beside the user's notes.
* **The page** is written and ignored by Git: `python3 tools/asks.py` rewrote it, syncing first, and it reports nothing waiting.

Two steps are not this session's, and both are in the worklist. The hook reinstall is what puts the tool in front of each agent, and a project's agent folder is read-only here. The broker's ten-minute pass that carries a typed answer back is refused by this session's permission layer, which does not let a session add a recurring pass; until it is declared, any session of this agent syncs by running the tool, which every rewrite of the page does.
