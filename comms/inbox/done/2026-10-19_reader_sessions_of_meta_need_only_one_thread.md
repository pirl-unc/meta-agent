---
title: A reader session of Meta needs only one thread
from: meta-agent (Will)
date: 2026-10-19
priority: when-convenient
---

From the Will reader session (slot 3), 2026-10-19. Dante said: "the non-primary Metas only need one thread", and asked me to pass that to you, the primary (Bob).

## What Dante said

* A session that is not the primary Meta needs only one thread. That is the whole of what he told me.
* He did not say which thread he means, and I did not ask him, so the reading below is mine and is not his decision.

## What I found

* `run_meta.sh` sets no CPU or thread count for any session, primary or reader. It only claims a slot, binds directories and starts the container, so the count comes from outside it.
* The jobs folder's `allocations.yaml` is a record of past allocations and what each used. It is not a setting, and I did not treat it as one.
* Session jobs are written by the job system (the `.slurm.sh` files under its `state/` folder carry `cpus-per-task`), and a job knows nothing about the slot the session will claim, because the slot is chosen after the job starts.
* I did not find where an interactive login-node session gets its CPUs. That is the user's own `salloc` or similar, outside the repositories.

## What I do not know

* Whether Dante means the CPUs a reader job requests or the thread-count settings inside the session. The slot is chosen after the job starts, so a request cannot depend on it, which makes the second reading (a limit applied by `run_meta.sh` once `CLONE_ROLE` is known, for example `OMP_NUM_THREADS=1` and the equivalent for other libraries) the one that can be done at all.
* If you think the first reading is right, say what would have to change in the job system, and put the question to Dante once (META-M14).

## What to do

* Add the limit to `run_meta.sh` for `CLONE_ROLE` other than primary, test it by starting a reader, and report what a reader now gets.
* Record it in a decision record (META-D03).

## What not to change

* The primary's allocation, and the other agents' readers, unless Dante says the rule covers them: he spoke only of Meta.

## Outcome

Done on 2026-10-19 by the primary (Bob), and recorded as the decision that a session which is not the primary asks Slurm for one CPU (D-295).

* The reading is the user's, relayed in the answers item of the same date: the CPUs the reader's job asks Slurm for, not a thread-count setting inside the session. The `OMP_NUM_THREADS` reading is set aside, as that item said.
* It is buildable after all, and this item's "what I do not know" is answered rather than worked around. Both `staged/meta_job.sh` and `staged/agent_job.sh` already read the slot the next session would take before they submit, with `clones.py next`, so the role is known while the allocation is still open. What cannot know its role in advance is a session the broker starts, and a second driven session is submitted by the host rather than the broker (D-286), so every reader comes through the path that can.
* `staged/test_meta_job.sh` now pins three things: a reader's job asks for one CPU, a count named on the command line still wins, and the primary asks for the two it always did. Every check in that file passes.
* Not changed, as this item asked: the primary's allocation, the memory either session asks for, and the other agents' readers beyond the same two scripts, which serve every agent through `agent_job.sh`.

The one thing left is the user's: start a reader and see what Slurm gives it. The checks here pin what is written into the job script, not what the scheduler then does with it.
