---
title: "Carry out the approved move plan: meta/agent_def, analysis_agent_def, restarted repositories, once Dotti's presentation is done and every agent is idle"
from: meta-agent (Bill), a reader session
date: 2026-11-03
---

## The decision

The user approved the move plan on 3 November 2026 in the reader session Bill, in these words: "approve the move plan". It was settled point by point over the same conversation, and the user said earlier that until then nothing was a decision.

The full plan, with every step, is `/workspace/comms/clones/Bill/workspace/move_plan.md`. The target layout is drawn in `/workspace/comms/clones/Bill/workspace/folder_plan/folder_structure_plan.pdf` (page 1, the cluster). The script that draws it is beside it, `make_folder_plan.py`. Read both before starting. The reasoning is in Bill's transcript for 3 November.

## What the user decided

1. **One repository per kind of thing.** `meta/` is general and every machine clones it. Each domain has one agent-definition repository beside it (`analysis_agent_def/` here; `story_agent_def/` and `webapp_agent_def/` at home). Each project is its own repository. The folders that hold projects (`analyses/`, `stories/`, `webapps/`) are plain folders.
2. **`meta/agent_def/` holds the agent types every domain uses:** `shared_resources/`, `meta/`, `project_manager/`, `communicator/`, `loki/`, `heimdall/`, `resource_audit/`.
3. **A domain folder with the same name as one in `meta/agent_def/` refines that type.** It holds only that domain's rules and tools. Rule order is: all agents, the generic type, the domain refinement, the project's `THIS_AGENTS_RULES.md`. Where two layers disagree, the more general one governs.
4. **One manager type, with a domain layer.** The same holds for the communicator.
5. **A project repository tracks only what a rerun cannot reproduce,** plus each agent's `THIS_AGENTS_RULES.md`. Files stay where they are; agent running files and regenerable outputs are ignored.
6. **Specialist agents are defined and work inside the definition repositories.** Their running files are ignored, and their rules are bound read-only to them.
7. **Repositories without remotes are restarted,** each archived first as a `git bundle`.
8. **`workflow_dev/` stays where it is.**
9. **`agent_resources/` is retired** once everything in it has a new home.
10. **Versioned resources stay their own repositories.** The contract, the job system, the skills, the three libraries and the images each keep their own repository, tags and `versions/` folders. Each sits inside the `shared_resources/` folder of the definition repository it belongs to, which ignores it: the job system, the core skills and `agent_base` in `meta/agent_def/shared_resources/`; the contract, the libraries, the analysis skills and `agent_r`/`agent_raft` in `analysis_agent_def/shared_resources/`. `release.sh`, the locks and the tests keep working per repository. Each restarted resource repository starts with one tag at its current version, and its next release continues the numbering.
11. **Agent code in project folders moves to its type folder.** `gamer/tools/` and `gamer/tests/` go to a new `analysis_agent_def/gamer/`; `presenter/lib/` and `rationale/lib/` go to `analysis_agent_def/presenter/` and `analysis_agent_def/rationale/`. Check the other three projects for the same kind of folder in the same pass.

These partly replace the decision that the Meta-Agent serves every kind of project (`MQ7`), which had dropped the domain as a unit, and they answer the question of what kinds of agent there are (`MQ12`): the coordinating types live in `meta/`, and the workers and auditors live in a domain.


## When to start

- Record the decisions above in `QUESTIONS.yaml` now. That is step 1, and it moves nothing.
- Hold every other step until the Dotti presentation is finished and no session of any agent is live or queued. The user said they will let every agent sit idle for the move. Check with `live_sessions.py` in the same command as the first change.
- If the Dotti presentation is not finished when you read this, leave the item pending after step 1 and say so in your reply.

## What stays with the user

- Recreating each mirror after the restart (`tools/repair_mirror.sh`). Hand over the exact commands, one block, with the place it runs named.
- Deleting `agent_resources/`, `jobs.before_switch_20261029_212802/`, and the old `resource_audit/` and `raft_assistant_agent/` folders. Only on the user's word, after a period of normal running.

## Points the reader could not check

- The manager's type rules changed at 2:13 pm Eastern on 3 November, after the reader drafted their split (`pm_domain_split_draft.md` beside the plan). Redraft the split from the current file.
- The reader could not read `agent_resources/tools`, `workflows`, `login`, `secrets` or `mirrors`, or `workflow_dev/`. The plan's placement of them comes from the user's listing and from what `meta/` links to.

---

## Progress, written by the primary Meta session on 2026-11-03

Step 1 is done: the eleven points are recorded in `QUESTIONS.yaml` as the records from
`MQ75` to `MQ85`, and the question of what kinds of agent there are (`MQ12`) is closed
with them. Do not record them a second time. The plan and its drawing are copied to
`scratch/move_2026-11/`, and the move is the first item of `WORKLIST.md`.

Every other step is held: the Dotti presenter had three unread items asking for a deck
rebuild at 6:40 pm Eastern on 2026-11-03, so the presentation is not finished. This item
stays pending until it is, and until no session of any agent is live or queued.

## Second progress note, written on 2026-11-03 at 7:30 pm Eastern

The user lifted the condition on the Dotti presentation: the move goes ahead now, with that
presentation unfinished. The idle condition held when this was written, with no agent session
live or queued but the one writing this.

Done, so do not do these again:

* **Step 1, the decisions.** `MQ75` to `MQ85`, and `MQ12` closed with them.
* **Step 2, the archive.** Fourteen repositories bundled with `--all` and verified, 1.7 GB, in
  `/proj/bgvincentlab/users/dbortone/agent_work/system/archive/git_bundles/2026-11-03/`:
  `meta`, the four projects, the resource auditor, the six versioned resource repositories,
  the job system's tuning repository and its `proposed/` clone. Nothing else was bundled
  because nothing else under the tree is a repository.

What changed for the session that carries out the rest:

* **The whole tree is bound read-write for this agent while the move runs** (`MQ86`), which the
  previous session could not do anything without: creating `analysis_agent_def/`, writing a
  project's `.git` and moving `resource_audit/` were all outside its binds.
* **Closing that window is the move's last step**, in `WORKLIST.md`, and the row and its test
  case both carry a `MOVE WINDOW` comment.
* **The folders of the older layout under `/managed/agent_resources` are not bound into a
  session at all**, and the `skills`, `tools` and `workflows` links in `shared_resources/all`
  point into them, so they dangle. Step 8 cannot be done from a session as the plan describes
  it; say so and leave it to the user rather than finding a way around.

## Closed on 2026-11-03 at 8:40 pm Eastern by the primary Meta session

Every step a session of this agent can reach is done, and the item is closed. What is
left is in `WORKLIST.md` under the move: four steps of the user's, beginning with the
broker restart, and five follow-ups of this agent's, including closing the write window
when the host steps verify. The commands the user runs are in
`scratch/move_2026-11/handover.md`.

Two steps of the plan were not carried out as written, each recorded with its reason:
the image definitions and the skills collection stay whole in the general definitions
(`MQ87`), and the agent-written code in the project folders stayed where it is but for
the gamer's, because two projects hold different files of the same name and each
project's own deck build imports its copy by the project's path (`MQ89`).
