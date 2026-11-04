---
title: Job system draft, ready to install: agents of a project's agent_registry.yaml join the job system under per-project names
from: meta-agent (Bill), a reader session
date: 2026-10-28
---

## The decision

The user, 2026-10-28, in the reader session Bill: an agent of a project in the one-folder-per-agent layout gets a job-system name of its own, made of the project's short name and the agent's short name, following the short names the job system already uses: `brudno-rationale`, `dotti-rationale`, `brudno-pm`, `brudno-analyst`, `brudno-stats`. Each has its own request folder, Claude home, Slurm job name and one-session limit, and the job system takes every folder it binds from the project's `agent_registry.yaml` (`MQ15`), not from a second list in `agents.yaml`. Then: "go ahead with the draft".

## The draft

One commit, `7b6eb51`, on top of `proposed/` at `8cfcdee` (0.2.50), in a clone at `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_registry`. Its message says what each file does. In short:

* `registry.py`: where a layout project's `agent_registry.yaml` says `job_system: true`, its agents are added to the registry's agents under `<project short>-<agent short>`, each with a plan made of its registry rows alone, filled from `paths.layout_root`, `paths.layout_homes`, the job system's spool and the project's lock. It refuses a name an agent alias already gives another agent, a row naming something no machine fills, an agent with no `/claude_home` row, and a project `project_aliases` gives no short name.
* `tools/commit_audits.py`: such an agent's own folder at the top of the project is committed on its own.
* `site.example.yaml`: `paths.layout_root`.
* `tests/test_agent_registry.py`: 28 checks, including the broker's rendered script and the committer.

What Bill verified: every existing test file passes unchanged (`tests/test_*.py`, `tools/test_*.py`, twelve files), and the new one passes. Against the real `proposed/site.yaml` plus `layout_root`, with the Brudno copy's registry switched on in a temporary copy, the registry loads all nine agents (`brudno-pm` 28 binds, `brudno-analyst` 12, the six auditors and the review 13 to 18, `brudno-presenter` 14), and refuses as designed while `agent_aliases` still gives `brudno-pm`, `brudno-analyst` and `brudno-presenter` to the original project's agents.

Not verified: a request through `session.py` and the broker to a real Slurm job; the session tool's own path for these names was read, not run.

## What is left for the primary

1. Fetch `7b6eb51` from that clone into `proposed/`, run `python3 tests/test_agent_registry.py` and the existing tests there, and commit.
2. Add to `proposed/site.yaml` (installed by the release, not tracked): `paths.layout_root: /proj/bgvincentlab/users/dbortone/agent_work`.
3. Raise `VERSION` and offer the release to the user.

Nothing changes for any project until a registry says `job_system: true`; the Brudno copy's says `false` until this release is in place, and Bill switches it on then.

## The three Brudno names move now (the user, 2026-10-28, `MQ24`)

The user chose to move `brudno-pm`, `brudno-analyst` and `brudno-presenter` to the new layout's agents now, rather than when the Brudno work moves over. The draft refuses the copy's agents while an alias gives one of their names to another agent, so in the same release:

4. Remove from `proposed/site.yaml`'s `agent_aliases`: `brudno-pm`, `brudno-analyst`, and `brudno-presenter` (`{agent: presenter, project: brudno}`). Keep `brudno` (the older analysis agent) and `brudno-raft`. The older shape's Brudno manager and Presenter are then reached by their long names, `project_manager_Brudno_InVivoCART_2026` and `presenter --project brudno`, and the older manager's Slurm jobs take its long name, since `Registry.short` falls back to it.
5. In `staged/bashrc_agents.sh`, point the three shortcuts and their `-job` forms at the new layout's agents. The interactive start is `agent_work/meta/tools/start_agent.sh` (Meta repository `b4a4917`; tmux, allocation, then `launch_agent.py`), and the unattended one is the session tool by the new name, since `agent_host.sh` reads only `site.yaml` and does not know registry agents:

```bash
brudno-analyst() { bash /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/start_agent.sh Brudno_InVivoCART_2026 analysis "$@"; }
brudno-pm()      { bash /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/start_agent.sh Brudno_InVivoCART_2026 project_manager "$@"; }
brudno-presenter() { bash /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/start_agent.sh Brudno_InVivoCART_2026 presenter "$@"; }
brudno-analyst-job()   { python3 "$AGENT_JOBS/tools/session.py" brudno-analyst --remote-control Brudno-Analyst-job "$@"; }
brudno-pm-job()        { python3 "$AGENT_JOBS/tools/session.py" brudno-pm --remote-control Brudno-PM-job "$@"; }
brudno-presenter-job() { python3 "$AGENT_JOBS/tools/session.py" brudno-presenter --remote-control Brudno-Presenter-job "$@"; }
```

   Bill checked that `staged/bashrc_agents.sh` exports `AGENT_JOBS` as the jobs folder (line 22) and that `proposed/tools/session.py` takes `--remote-control NAME` (line 124); neither function has been run. The `-job` forms work only once this release is in place and the copy's registry says `job_system: true`.

Then tell Bill's session (`comms/clones/Bill/workspace/comms/inbox/`) that the release is in, and Bill switches the copy's registry on.

## Done in agent_work already, by Bill

* The Brudno copy's `agent_registry.yaml` gives each agent `short`, `kinds` and `threads`, and its request-folder rows name the per-project names.
* `agent_work/system/config.yaml` names `jobs.spool`, the broker's request folders, which the launcher now fills `{spool}` from (Meta repository `8739315`).
* `agent_work/shared_resources` is a link to `meta/shared_resources`, so the paths the released `site.yaml` names in the new tree (`paths.general_rules`, each `layout_setup`) still resolve after the move into `meta/`. The older layout route through those paths cannot run an auditor any more (its bind lists make shared code read-write and bind `comms` and `home` folders that are gone); this draft is its replacement, and its `layout_projects` route, the roles' `layout:` lists and the `layout_setup` keys can go once the copy runs through registries.

## Progress, 2026-10-28, primary session ca407eeb: three of the five steps done, the release not offered

This session could not finish: it filled the container's temporary filesystem with a copy of the `agent_work` tree, made to re-check what this draft's own test already covers, and every command's output is lost from then on. The deny hook refuses the cleanup and the scratch sweep refuses moving those files out, both correctly, so the rest waits for a session that can run commands. What is already in place:

1. **Done.** `7b6eb51` is fetched into `proposed/` as a fast-forward on `8cfcdee`. Every one of the twelve existing test files passes and `tests/test_agent_registry.py` reports its 28 checks clean. One note for whoever runs them next: `tests/test_digests_pass.py` failed twice when the whole suite ran back to back inside one second and passes every time on its own, because the request name it asserts on has one-second resolution. Nothing in this draft touches it.
2. **Done.** `proposed/site.yaml` carries `paths.layout_root: /proj/bgvincentlab/users/dbortone/agent_work`, with the comment the example file uses, and a dated backup beside it (`site.yaml.bak.2026-10-28_before_layout_root`).
3. **Not done, on purpose.** `VERSION` is still `0.2.50`, which the release refuses as an already-tagged version. Raise it only after rerunning the tests, since this session cannot see their output.
4. **Done.** The three aliases `brudno-pm`, `brudno-analyst` and `brudno-presenter` are out of `proposed/site.yaml`'s `agent_aliases`; `brudno` and `brudno-raft` stay. Checked by loading the registry: 19 agents, 14 roles, the older Brudno manager's short name falls back to `project_manager_Brudno_InVivoCART_2026` and the older analysis agent keeps `brudno`.
5. **Not done.** `staged/bashrc_agents.sh` is untouched, and it gets a dated backup before any edit because it is the user's own operational file.

Bill has not been told the release is in, because it is not. The user released 0.2.50 earlier today, which carries the auditor bind change and nothing of this draft.

## Outcome, 2026-10-28, primary session ca407eeb: all five steps done, and the file stays here until Bill is told

The temporary filesystem was cleared by the user, so the steps the progress note above left open are finished. This file stays in the inbox because its last step, telling Bill that the release is in, cannot be done until the user runs it.

* **The draft is in `proposed/` at `0064e62`, version 0.2.51.** `7b6eb51` fast-forwarded onto `8cfcdee`; every one of the twelve existing test files passes and `tests/test_agent_registry.py` reports 28 checks clean, rerun after the `site.yaml` edits.
* **`proposed/site.yaml`** carries `paths.layout_root: /proj/bgvincentlab/users/dbortone/agent_work` and no longer gives `brudno-pm`, `brudno-analyst` or `brudno-presenter` to the older shape's agents; `brudno` and `brudno-raft` stay. Backup beside it: `site.yaml.bak.2026-10-28_before_layout_root`. Loading the registry with it gives 19 agents and 14 roles, the older Brudno manager's short name falling back to its long name and the older analysis agent keeping `brudno`.
* **The three shortcuts and their job forms** in `staged/bashrc_agents.sh` point at the tree: the interactive ones at `agent_work/meta/tools/start_agent.sh` with the project and the agent, the `-job` ones at the session tool by the new name with `--remote-control`. Backup beside it: `bashrc_agents.sh.bak.2026-10-28_before_brudno_layout`. All three interactive forms were exercised with `--dry-run`, which named the tmux sessions `brudno-pm`, `brudno-analyst` and `brudno-presenter` and the allocation each takes; the `-job` forms were not run, and they work only once the release is in and the copy's registry says `job_system: true`.
* **`tools/release_host.sh`** now says where the release runs, in an interactive session, because it runs the release inside an agent_base image and a login node has no container runtime. It said "from the host", which answers a different question, and the user hit exactly that.
* **Not done:** the release itself, which is the user's, and telling Bill afterwards.

One note for the next session that runs the suite: `tests/test_digests_pass.py` failed twice when every test file ran back to back inside one second, and passes every time on its own. The request name it asserts on has one-second resolution. Nothing in this draft touches it.

## Closed, 2026-10-28, primary session ca407eeb

The user released: `versions/current` points at `v0.2.51`, its `site.yaml` carries `layout_root` and gives none of the three `brudno-` names to the older shape's agents. Bill's session has the item telling it so, with everything above, so it can switch the Brudno copy's `agent_registry.yaml` to `job_system: true`. Nothing in this item is left.
