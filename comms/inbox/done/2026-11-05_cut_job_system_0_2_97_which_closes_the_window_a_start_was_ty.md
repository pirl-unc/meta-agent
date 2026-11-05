---
title: Cut job system 0.2.97, which closes the window a start was typed in
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Bill, which may not cut a release (`CLN-W04`, `CKO-P01`).

## What is already done

The user asked for it today: a shortcut that starts an agent interactively closes the tmux window the start was typed in, so the window of an agent they have finished with is not left open on a dead shell.

* `tools/start_agent.sh` carries it, committed, and it takes effect at the next start of any agent in the one-folder-per-agent layout. Nothing has to be released for that one.
* `agent_def/shared_resources/jobs/repo/tools/agent_host.sh` carries the same change, committed, with ten checks in that repository's own suite and `VERSION` raised to 0.2.97. It reaches nothing until the job system is released, because `agent` points at `versions/current/tools/agent_host.sh`.
* The decision is recorded as the question of what happens to the window a start was typed in (`MQ112`).

## What is left

Cut the release, which is the one step left, and which reaches the gamer, the RAFT assistant, and Loki and Heimdall in their own setups.

Before cutting it, read the live sessions in the same command as the change (`META-V03`): moving `versions/current` is what a running container sees, because the jobs folder is bound into every agent's session. Where a session is live and that matters, `META-V04` says add the version, leave the old one, and tell the user which agent must finish and restart.

**In an interactive session** on the host, not in an agent's container and not on a login node, which is what the release script itself refuses:

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/jobs
bash release
```

## What this session did not do

Nothing else of the change is outstanding: both launchers are written and tested, and the suites pass.

## Outcome

Done, and not by this agent: the user cut the release themselves at 12:58 pm Eastern on 2026-11-05. `versions/v0.2.97` is in place, `versions/current` points at it, the `agent` link resolves into it, the released copy carries the change, and the commit is tagged `jobs-v0.2.97`. A second run a minute later refused, as it should, saying the version already exists. The source folder's `VERSION` still reads 0.2.97, so the next change to the job system raises it to 0.2.98.

Closed by the reader session Bill, which wrote the item.
