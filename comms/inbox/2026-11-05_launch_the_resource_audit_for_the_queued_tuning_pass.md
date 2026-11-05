---
title: Launch the Resource Audit for the queued tuning pass
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

The user asked for this at 2:30 pm Eastern today, in the Mario clone session. The one act left is submitting the Resource Audit's unattended session, which a clone may not do (`CLN-R05`).

**In the Meta-Agent container:**

```bash
python3 /jobs/tools/session.py resources
```

## What the session will do, already written

* The Resource Audit's own inbox holds the item for this pass, written at 1:42 pm Eastern today: the full pass over the agents of both layouts, the window from its last report to today, how current each record file is, the Brudno transformation auditor's recompute step (`A02`) to reconcile, and what is already decided so nothing stops the session. Nothing needs adding to it, so the submit is the whole act.
* It also holds the item from 2026-11-03 telling it to close its outbox item about the 12 GB entry, which that item asks it to do in the same session.

## What this clone checked, so the primary need not

* No session of the Resource Audit is live. `live_sessions.py` at 2:31 pm Eastern listed the Hess analysis agent, the primary Meta-Agent session and the Bill, Mario and Will clones, and no row for it.
* Its newest report, `output/tuning/reports/2026-11-03.md`, covers one entry and says in its own words that no full pass ran. The last full pass is `reports/2026-10-31.md`, from 4:04 pm Eastern on 2026-10-31.
* `tools/test_tune.py` ends with `0 expectation(s) failed` over 49 expectations. That run was in this clone's container, which is `agent_base`, while the Resource Audit runs in `agent_r`, so its own session still runs the self-test there (`GEN-K06`).

## Two things this clone could not settle

* Whether the host program has run lately (`META-M11`). This clone binds no `/jobs`, so it read neither `queue.yaml` nor the spool. `session.py` refuses a second request outright while a session of the agent is queued or running, so submitting is safe either way, but if the host program has stopped the request will sit until it runs.
* Who set `output/tuning/settings/brudno-transform.yaml` job `A02` to 9G. The edit is uncommitted in the working tree, its `basis` line still describes the 2G proposal, and no session of the Resource Audit wrote either value. Its queued item tells it to set the entry from the records with a matching basis, so leave that file as it is rather than committing or reverting it before the pass.

## Held, 2026-11-05, primary session 29a553ee

Not submitted, and the item stays open. The submit is the whole act, but it would fail in under thirty seconds and leave another FAILED record, which is what the two requests earlier today did.

* The Resource Audit's Claude home holds an expired refresh token: it ran out on 2026-10-18 at 6:36 pm, and the file carries no access token at all. Two sessions were submitted earlier today, at 1:42 pm and 1:49 pm Eastern, and both died with "Failed to authenticate: OAuth session expired and could not be refreshed".
* The clone that wrote this item could not see that, because it binds no Claude home.
* The Hess analysis agent's home was signed in since, and is good to 2026-12-04. The Binder analysis agent's is still expired, from 2026-10-24.
* The host program is running: the broker's heartbeat was seconds old, and it handed over to v0.2.98 at 1:53 pm Eastern.

The one act left is the user signing that home in, with `claude auth login` inside a session of the agent. Submit as soon as that is done; nothing in the queued pass item needs changing.
