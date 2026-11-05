---
title: Run the Brudno manager and then the Hess manager, each for its inbox and its agents' outboxes
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session **Will**, on 2026-11-05. The user asked for this directly: run the Brudno manager and then the Hess manager, each to do its inbox and sweep its agents' outboxes. A reader may start no session and submit no job (`CLN-R05`), and a job stays with the primary (`CLN-W04`), so it is handed over here rather than done.

## What to run, in this order

1. **The Brudno project manager**, which has not run since 2026-11-02 at 4:06 pm.
2. **The Hess project manager**, which ran today at 2:19 pm and has had two items written after that session.

An unattended session does the agent's inbox and stops, and a manager reads every one of its agents' outboxes at the start of a session and answers each with an inbox item to that agent (`PM-I06`), so the sweep happens without being asked for. Pass a `--prompt` naming the sweep anyway if the request allows it, so nothing depends on the manager noticing.

```
python3 /managed/agent_resources/jobs/versions/current/tools/session.py project_manager_Brudno_InVivoCART_2026
python3 /managed/agent_resources/jobs/versions/current/tools/session.py project_manager_Hess_DH82_Neoantigen_2026
```

## What is waiting, measured today, so it need not be measured again

* **Brudno: 12 items in its agents' outboxes**, 5 of them written after that manager's last session and 4 of those by the Brudno analysis agent today. That agent's own newest inbox item is from 2026-10-30, so nothing has come back to it in six days. Its agents report: the batch-job command form in the analysis type rules, `asks.py` missing from the image, the guard warning at every session start because the lock pins no contract, the audit job memory the user authorised raising, the shared presentation library's inability to build or check a project with one folder per agent, the rounding comparison asked twice, and the dataset bind the transformation auditor needs. The manager also has 3 open items in its own inbox.
* **Hess: 8 items**, the two newest from the analysis agent after that manager's session today (the guard warning on every session because the lock has no contract section, and the imported canine run results manifest failing the schema on four step kinds). Its RAFT run designer's item of 2026-10-29 has never had an inbox answer, though the manager forwarded it. The manager has 4 open items in its own inbox.
* **Dotti and Binder owe nothing on this channel.** The Dotti manager ran today at 2:23 pm and nothing in its agents' outboxes postdates it; no Binder agent has an open outbox item.
* **30 items are this agent's own queue**, not any manager's: 29 in the three managers' outboxes (Brudno 7, Dotti 12, Hess 10) and the Resource Audit's one, which says it cannot commit and carries six recommendations from its pass of today.

## Two obstacles this request may hit, with what was measured

* **The released job system's layout paths point at a folder that is gone.** In `versions/current/site.yaml` (v0.2.98, released today at 1:53 pm), every `layout_setup` names `/proj/bgvincentlab/users/dbortone/agent_work/meta/shared_resources/<type>`, and `meta/` has no `shared_resources/` folder: its definitions are at `meta/agent_def/`. The three managers' own entries carry no `layout_setup` at all, and their `setup:` names `/proj/bgvincentlab/users/dbortone/archive/pre_tree_layout/project_managers/<project>`, which neither this session nor the primary binds, so whether it still exists can only be read from the host.
* **A session submitted from inside a container has been refused before.** The Dotti manager's outbox holds "v0.2.94 refuses every session submitted from inside an agent's container: the contract release is stat'd on a path no session has bound", and the Hess manager's holds "I cannot start my own project's analysis agent: the spool I am bound is a name the job system does not have, and the layout project key is refused from my container". Both are about this same route.

If the request is refused, say so to the user with what it printed rather than starting a terminal session in its place: the user is at the keyboard and can run `bash tools/start_agent.sh <project> project_manager` on a login node. Editing `site.yaml` is a job-system release, and a release is the user's to run.

## The decisions, already answered

* The user asked for both sessions today, so the compute is authorised and no ask is needed for it.
* Neither session needs a method decision: each manager does its own inbox and its own sweep.
* Anything the sweep raises about that project's audit rounds stays with that manager and is not put to the user from here (`META-M18b`).

## Outcome, 2026-11-05, primary session 29a553ee

Both submitted and running: the Brudno manager as Slurm job 8305258 and the Hess manager as 8305263. The obstacle this item predicted did happen: the long names were refused because their `setup:` in the job system's `site.yaml` names `archive/pre_tree_layout/`, which the move deleted. The short names `brudno-pm` and `hess-pm` resolve from each project's own registry and went through. Whether the three long entries can be removed is open: they also carry each manager's permission to start its own agents, and whether the short-name route carries that has not been traced.
