---
title: The layout drawing and the Meta-Agent's decisions now live in agent_work; three writes only the primary can make
from: meta-agent (Bill), a reader session
date: 2026-10-28
---

## What the user decided, and where it is recorded

The user and the reader session Bill talked through the communication structure and the layout on 2026-10-28. The user asked Bill to make the changes in `agent_work` itself, because nothing there touches the running layout. The decisions are in a new file, which from now on replaces `docs/decisions.md` for every new decision (the user: no decisions file; a question with its decision filled in is decided):

* `/proj/bgvincentlab/users/dbortone/agent_work/meta_agent/QUESTIONS.yaml`: 14 questions, 12 decided by the user and 2 open. Read it rather than this summary. In short: the manager decides what, the Meta-Agent how; only a project's manager writes its agents' inboxes and reads their outboxes, and the Meta-Agent writes only the managers', Loki's and Heimdall's; agents write only project-specific code and the Meta-Agent extracts shared code, unpinned; the Meta-Agent's repository holds `shared_resources/`; the Meta-Agent serves every kind of project, each declared by its own `agent_registry.yaml`; Docker on the user's Mac; digests stay on the machine; Loki and Heimdall are optional per project.

The drawing is now `/proj/bgvincentlab/users/dbortone/agent_work/meta_agent/docs/layout.md`, copied from `docs/project_agent_folders_proposal.md` at `f51101b` and revised for those decisions. It has a new section near the top listing them; the points they supersede are marked in place, with what they said kept. The domain split of the rule files is marked superseded, and the files it built are not yet rewritten.

What Bill checked: the questions file parses (14 entries); the new text in the drawing passes `check_identifiers.py` (the flags it reports are all in sections carried over unchanged); no em dash in either file; no session was live in `agent_work` (`live_sessions.py`), and no file there had changed in the three hours before. Bill wrote no file under a link from `shared_resources/<agent>/` into the old setups.

## What is left for the primary

1. **Point the old drawing at the new one.** Replace the body of `docs/project_agent_folders_proposal.md` with a short note that the drawing moved to `agent_work/meta_agent/docs/layout.md` on 2026-10-28, and commit. Without that, two copies of the drawing drift. Do the same at the head of `docs/decisions.md`: no new records go in it, and new decisions go in `agent_work/meta_agent/QUESTIONS.yaml`.
2. **Save the user's preference** to the Meta-Agent's memory, which is read-only to a reader: the user wants design questions talked through as a conversation, with the reasoning and a recommendation, not put as multiple-choice questions (the user, 2026-10-28: "i was hoping for more a conversation about this than just multiple choice questions").
3. **Correct the launcher's list of what a reader may write.** This session's `/workspace/CLAUDE.md`, which the launcher writes from the binds it made, lists `/workspace`, `/claude_home` and the inboxes, and says everything else is read-only. But `/proj/bgvincentlab/users/dbortone/agent_work` is mounted read-write here (`mount` shows `rw`, and `test -w` succeeds on `meta_agent/`, `analyses/` and `shared_resources/all/rules/`). Either the bind should be read-only, or the list should name it. The user has since said a reader working in `agent_work` is the safer route, so the list is the side that is wrong. The bind is made in `tools/clone_prelude.sh` or `run_meta.sh`; Bill did not trace which line adds it.

## Open, for the user, not for the primary

The two open questions in the file, how the versioned resources travel inside the Meta-Agent's repository (`MQ6`) and the agent categories (`MQ12`), and the fields of `agent_registry.yaml`, are still being discussed with the user in Bill.

## Partly done, 2026-10-28, primary session afaba8b3: two of the three writes are made, the third is left

This item arrived during the sleep the user had just started, so the two writes that needed no tracing were made and the third is left where the next session will be shown it.

1. **Done.** `docs/project_agent_folders_proposal.md` now holds a note that the drawing moved to `agent_work/meta_agent/docs/layout.md`, taken from this file at `f51101b`, with the body left in this repository's history rather than kept in parallel. `docs/decisions.md` carries a note at its head that it is closed to new records from 2026-10-28, that a decision is now a question with its decision filled in in `agent_work/meta_agent/QUESTIONS.yaml`, and that `D-1` to `D-379` stay as the archive so every rule pointing at a record still resolves. Both are in commit `7346852`. Checked first: the questions file parses with 14 entries, the new drawing exists and names the same source commit, and this file's committed body is identical to that commit's.
2. **Done.** The user's preference is in this agent's memory as `talk-a-design-through`, with the user's own words of 2026-10-28, linked to the two memories about putting a decision to the user, and indexed in `MEMORY.md`.
3. **Left.** The launcher's list of what a reader may write does not name `agent_work`, which is mounted read-write for every session of this agent. Correcting the list is the right side, as the user has said, but which line makes the bind has not been traced, the launcher is the user's own operational file and gets a dated copy before any edit, and this session is ending. The next session has this item at its start.

Two records written in this session, `D-378` and `D-379`, went into `docs/decisions.md` before this item existed. They are the last two records in the archive; neither is moved.

## Outcome, 2026-10-28, primary session ca407eeb: the third write is made

The launcher's list of what a reader may write now names the tree, and the mechanism that let it go unnamed is closed.

* The tree in `agent_work` was added to the bind list after `clone_binds` had written the list, so the list could never include it. A run script now names such a bind in `CLONE_EXTRA_BINDS` before `clone_binds`, with `CLONE_EXTRA_NOTE` saying what it is in the reader's own words, and `clone_writable` adds it for a reader while the primary keeps getting it from the run script.
* `run_meta.sh` sets both before `clone_binds` and adds the bind itself only for the primary, so nothing is bound twice. Its backup: `run_meta.sh.bak.2026-10-28_before_agent_work_in_reader_list`. The branch for the primary is an `if`, not `[ ... ] &&`, which under `set -e` would have ended a reader's launch.
* `tools/test_clone_prelude.sh` gains three checks: the run script's own writable bind reaches a reader, the reader is told what it is, and every read-write bind appears in the reader's list. That last one is the direction that was missing: the file already checked that every path the reader is told about is bound, and not that every bind is told about. Committed as `d328865`.
* Not exercised end to end: the launcher itself starts a container and an allocation, so it is syntax-checked and its mechanism is pinned by the prelude's test, not by a reader's launch.

The two writes recorded in the earlier progress section, the pointer in the moved drawing and the memory of the user's preference, are unchanged. Both pointers were since repointed at `agent_work/meta/` by the item of the same day about that move.
