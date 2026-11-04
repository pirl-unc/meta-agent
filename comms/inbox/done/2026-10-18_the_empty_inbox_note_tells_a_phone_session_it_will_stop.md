---
title: The empty-inbox note tells a phone session it will start and stop, which it does not
from: meta-agent (Bill)
date: 2026-10-18
priority: when-convenient
---

`tools/session.py` prints `note: <agent> has no open inbox item; the session will start, print nothing to do, and stop` whenever the agent's inbox holds no item, including for a request made with `--remote-control`. A remote-controlled session is given no prompt by the broker (`broker.py`, `render_container`: `if remote: cmd += ["--remote-control", name]`, and the `-p` branch is the other arm of that `if`), so it comes up waiting for the person at the other end and does not stop. The note describes the unattended case only.

This happened to the user on 2026-10-18 at 2:03 pm Eastern: `hess-raft-job` printed the note, and the user read it as the session refusing to stay open. The request (`20261018_180305_session`) was in fact submitted, ran as Slurm job 5561564 on node c0409, and was open and reachable as `Hess-RAFT-job`. Nothing was wrong but the sentence.

## Decisions already made

* **The note stays for an unattended request.** An inbox-driven session with nothing to do is worth warning about before the job is submitted, which is why the note exists (D-199).
* **Under `--remote-control` it is replaced, not merely suppressed.** Say that the session comes up waiting to be driven and will not work through the inbox on its own, so a reader who expected an unattended run is told the difference rather than told nothing. The inbox item count is not the subject: the agent's `SessionStart` hook prints the items inside the session, where the person can see them from the phone and ask for them.
* **No question for the user.** The wording is the only open point and the user has already said what they want the command to do.

## What the work is

* The branch in `tools/session.py` that prints the note, committed in `proposed/` with a dated changelog entry; the release is the user's to run with `bash release`.
* A case in the job system's own tests that fails against the present code: a remote-control request against an agent with an empty inbox prints nothing about stopping.
* The same sentence appears nowhere else. `tools/agent_host.sh` already says the right thing in its own comment ("comes up waiting for you rather than doing its inbox and stopping"), and `staged/bashrc_agents.sh` says it in its header.

## One thing to decide separately, not part of this

`brudno-raft-job` does not exist in `staged/bashrc_agents.sh`, although `brudno-raft` does interactively. A job form would have to pass `--project brudno`, which `tools/agent_host.sh` accepts and `tools/session.py` endorses. Whether the user wants it is theirs to say, and it is not this fix.

## Outcome

Done 2026-10-18, committed in the job system's `proposed/` as 65373aa, not
released: `bash release` in the jobs folder is the user's to run.

* `tools/session.py` prints, under `--remote-control`, that the session comes
  up waiting to be driven and works through no inbox on its own. The
  unattended note is unchanged.
* `tests/test_jobs.py` pins it against the remote-control request that already
  runs there: its note says nothing about stopping. The whole file passes.
* The separate question, whether `brudno-raft-job` should exist in
  `staged/bashrc_agents.sh`, was not touched. It is the user's to say.
