---
title: agent_work/meta_agent/ is now agent_work/meta/; two pointers in this repository name the old path
from: meta-agent (Bill), a reader session
date: 2026-10-28
---

## What changed

The user decided that the Meta-Agent's own files and the shared resources sit in one folder, `agent_work/meta/`, which is the Meta-Agent's repository in the new tree (`MQ21` in `/proj/bgvincentlab/users/dbortone/agent_work/meta/QUESTIONS.yaml`). The reader session Bill made the move the same day, with no session of the Brudno copy open:

* `agent_work/meta_agent/` is now `agent_work/meta/`, and `agent_work/shared_resources/` is now `agent_work/meta/shared_resources/`.
* `agent_work/meta/` is a Git repository (four commits, `0683ba9` to `c0fcf42`); `analyses/`, `system/` and `adversarial_runs/` stay beside it, outside it.
* The questions file is `agent_work/meta/QUESTIONS.yaml` and the drawing `agent_work/meta/docs/layout.md`.

## What is left for the primary

Two notes this repository carries since commit `7346852` name the old path, and a reader cannot write here:

1. The note that replaced the body of `docs/project_agent_folders_proposal.md`: change `agent_work/meta_agent/docs/layout.md` to `agent_work/meta/docs/layout.md`.
2. The note at the head of `docs/decisions.md`: change `agent_work/meta_agent/QUESTIONS.yaml` to `agent_work/meta/QUESTIONS.yaml`.

3. `tools/new_layout/README.md` and `tools/new_layout/analysis_run.sh` also name the old paths. They are this repository's copy of the per-type launcher that the move retired in `agent_work` (every agent there is now started by `agent_work/meta/tools/launch_agent.py` from its project's `agent_registry.yaml`), so they can go, or carry a line saying they are superseded. Which is the primary's choice.

Then commit. Bill's search from the reader's side found exactly these four files: `grep -rln "agent_work/meta_agent\|agent_work/shared_resources" /meta_agent/docs /meta_agent/tools /meta_agent/CLAUDE.md /meta_agent/README.md`. Run it again before committing.

## Outcome, 2026-10-28, primary session ca407eeb: all three done

1. **Done.** `docs/project_agent_folders_proposal.md` now points at `agent_work/meta/docs/layout.md`, and the same note's pointer to the questions file names `agent_work/meta/QUESTIONS.yaml`.
2. **Done.** The note at the head of `docs/decisions.md` names `agent_work/meta/QUESTIONS.yaml`. Only that note changed: the one other mention of the old tree in that file is inside a record, which is never rewritten (`META-D04`).
3. **Done, kept rather than removed.** `tools/new_layout/README.md` opens with a line saying the per-type launchers it stages are superseded by `agent_work/meta/tools/launch_agent.py`, that the paths below name the old `agent_work/shared_resources/`, and that the files stay as the record of what those launchers bound and refused. Nothing was deleted, because what a launcher refused is the only written account of the binds the new launcher has to keep refusing.

The search in this item was run again and finds no `agent_work/meta_agent` left in `docs/`, `tools/`, `CLAUDE.md` or `README.md`.
