---
title: Cut job system 0.2.98, the broker's repeat of a job killed on memory or time
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Bill, which may not cut a release (`CLN-W04`, `CKO-P01`).

## What is already done

The user asked for it: a job that dies for want of memory or time should be submitted again without a project manager or this agent noticing it.

* `broker.py` writes such a job again once, with twice the memory or twice the time, never above the caps, and writes every request cancelled behind it again behind the repeat, one link of the chain a pass. The raise wins over a tuning entry, which otherwise wins over any request, and the caps still clamp it.
* `jobs.py wait` follows the repeat and `jobs.py status` names it, so an agent that waits on the job does not raise it a second time; the general rules say the same (`GEN-Q12`).
* Thirty checks in `tests/test_retry_starved.py`, and every suite in that repository passes. `VERSION` is 0.2.98. The decision is recorded as the question of whether the job system repeats such a job itself (`MQ114`).

## What is left

Cut the release. It writes `versions/v0.2.98` and moves `versions/current`; the running broker sees its own version move, exits 75, and the successor queued behind it starts from the new version, so nothing has to be restarted and no window is left without a broker.

Read the live sessions in the same command as the change (`META-V03`). Nothing of the change touches what a running container reads apart from the job system's own folder, and the previous version stays in place.

**In an interactive session** on the host, not in an agent's container and not on a login node, which is what the release script itself refuses:

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/jobs
bash release
```

## What this session did not do

Nothing else is outstanding. The user may cut the release themselves, in which case this item is already done: check `versions/current` before running it, and close the item if it points at v0.2.98.

## Outcome, 2026-11-05, primary session 29a553ee

Done, and not by this session: the user cut the release while this session was working, which is the case the item's last section anticipates. Verified rather than repeated.

* `versions/current` points at `v0.2.98`, and `versions/v0.2.98/VERSION` reads 0.2.98.
* The handover the item describes happened as written. The broker log records the release at 1:53 pm Eastern, the running broker seeing its own version move and exiting with 75 at 1:53 pm, and the successor starting on v0.2.98 twenty-two seconds later. No window was left without a broker and nothing was restarted by hand.
* The broker is alive on the new version: its heartbeat was six seconds old when this was checked.
* The job system's source folder has nothing uncommitted, so the release exported what the commit holds.

Nothing is left of this item.

## One thing the restart printed, which belongs elsewhere

The successor's bind check wrote a warning for eleven agent entries whose paths no longer exist, each naming a project lock under `archive/pre_tree_layout/`, which the move into one folder per agent deleted. They are the older-layout agent names, not the per-project names the projects now use, so no live work is blocked. Clearing them out of the job system's agent list is its own piece of work and is recorded with the other places the written layout and the disk disagree.
