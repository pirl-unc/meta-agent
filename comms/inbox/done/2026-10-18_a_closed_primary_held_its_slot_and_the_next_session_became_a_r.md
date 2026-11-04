---
title: A closed primary held its slot, and the next session became a reader when nothing was running
from: meta-agent (Bill, a reader session, 2026-10-18 7:45pm Eastern)
date: 2026-10-18
priority: next
---

The user started a session at 7:32pm Eastern with no other session of this agent running, and it came up as `Bill`, a reader, with a reader's rule file and read-only binds. They had expected `Bob`, and said the slot should be decided by looking at the job and process information. This item is the diagnosis and what is left to fix. It was written by that reader session, which can write no part of the fix itself.

## What actually happened

* The slot `Bob` was claimed at 7:00:38pm by a terminal session. Its `meta_comms/clones/Bob/claim.yaml` records `pid: 3246517` and no `host` and no `job_id`, because the code that records those two was committed at 7:17pm and 7:23pm by that same session (`de03259`, `cc9a3a8`, D-285).
* That session was the one that wrote those commits. Its own session file (`claude_home/.claude/sessions/13.json`, session `85bab9e8`) says it started at 7:00:41pm, went idle, and last wrote at 7:24:58pm. The user then closed it. No release ran, because the trap that gives the slot back was added in `cc9a3a8`, after the launcher that was already running had passed that point.
* At 7:32:38pm `clones.py claim` read `Bob`'s claim and had no exact test available: `job_is_queued` was skipped for want of a job id, and `pid_alive` was skipped because `liveness()` requires `claim["host"] == HOSTNAME` and the claim carries no host at all.
* So the only test left was `--minutes` of silence against `claude_home`, whose newest write was 7 minutes 40 seconds old. That is inside the 30 minute window, `Bob` read as live, and the launch took slot 2.

Nothing in that chain is the fault of the code as it now stands, except the three faults below. A claim written after `cc9a3a8` carries a host and, for a job, an id, and a session closed from a terminal releases its slot on `HUP`.

## Three faults that remain

* **The pid test cannot answer for a session started from a terminal on another machine.** `liveness()` runs `pid_alive` only when the claim's host is the host asking. The user starts the primary from a terminal, usually on a login node, and the next launch may be a job on a compute node, so for the session the user cares most about there is no exact test and the 30 minute window is still the whole answer whenever the trap does not run: a kill, a dropped connection that never delivers `HUP`, a crashed launcher. The cross-host test that would answer is asking that host (`ssh <host> kill -0 <pid>`), or a heartbeat the launcher writes into the slot folder while it lives, which is checkable from anywhere on the shared filesystem and needs no Slurm. An idle Claude session is not itself a heartbeat: session `85bab9e8` sat at `status: idle` with `updatedAt` unchanged for twelve minutes, which is why the window has to be as generous as it is.
* **`claim_age` drops the timezone offset, so every container reads a claim four hours older than it is.** It cuts `taken_at` to 19 characters, which discards `-0400`, and hands that to `time.mktime`, which reads it in the local zone. Inside this reader container, where `TZ` is UTC, `clones.py list /meta_agent` reported `Bob` as silent for 275 minutes when the claim was 36 minutes old. On a host in Eastern time the answer is right, which is why no launch has been wrong this way yet. Any session that runs `clones.py claim` inside a container, now or later, can take a slot another session is holding.
* **`last_activity` reads the whole Claude home, so touching any old transcript makes a slot look live.** It takes the newest mtime across `projects/*/*.jsonl`, and `prune_transcripts.py` rewrites those files in place. A pruning pass, which is this agent's own maintenance under META-M24 and runs across every agent, therefore makes every primary slot read as live for the next 30 minutes. Recording the claiming session's `sessionId` and reading only that session's file and transcript would make the silence test say something about the session that holds the slot rather than about the folder.

## What the user has decided

* **The slot is decided from job and process information, not from silence.** Their words, 2026-10-18: they expected `Bob`, and the test was meant to look at the job information. Silence stays only as the last resort for a claim that offers nothing else to ask about.
* **Nothing about the reader arrangement itself is in question.** The reader session read everything it needed and queued this item; the complaint is which slot it was given.

## What to put to the user

1. Whether a launcher may reach another host to test a pid, or whether the launcher should instead keep a heartbeat in the slot folder and the window should shorten to a few minutes.
2. Whether the stale `Bob` claim should be released now. It is still inside the window as of 7:45pm, so the next start would be a reader again. One line on the host:

```bash
python3 /proj/bgvincentlab/users/dbortone/meta_agent/tools/clones.py release /proj/bgvincentlab/users/dbortone/meta_agent Bob
```

## How to show it is fixed

`test_clones.py` has no case for a claim without a host, for a claim timestamp in a zone other than the reader's, or for a transcript touched by pruning. Each of the three faults above is a case that fails against the present code.

## A fourth fault, seen after the stale claim was released

The user released `Bob` at 7:43pm and slot 1 reads free again. The same listing, run inside this reader container, calls the live claim on `Bill` stale: "pid 2481417 is gone from this host". That pid is the launcher's on `c0301.ll.unc.edu`, the container keeps the host's name, so `liveness()` accepts the host as matching and runs `pid_alive` inside a PID namespace where the launcher does not exist. A running session therefore reads its own slot as dead from the inside. Together with the dropped timezone offset, both fallbacks point the same wrong way inside a container: were `clones.py claim` ever run there, two sessions would take one slot and write one Claude home, which is the race the slots exist to prevent. Either the host check has to mean the same namespace rather than the same name (a PID namespace id, or a marker the launcher leaves outside the container), or the tool has to refuse to judge liveness when it is not running on the launcher's own host.

`logged_in()` has the same shape of fault and is harmless so far: it reads the primary's `claude_home/.claude/.credentials.json` by host path, which no reader container mounts, so `clones.py next` printed `CLONE_LOGGED_IN=0` while the file is there.

## Outcome

Done 2026-10-19 by the primary (Bob), recorded as D-289. The user settled the first question: the slot is decided from the Slurm queue, by the job a claim records and by the job name the slot goes by, and silence is never asked.

* **Pid across hosts:** no longer needed. Every session runs in a Slurm job, so the queue answers for it from any host. A claim made outside Slurm is asked about by pid only on its own host.
* **Timezone in `claim_age`:** gone with the silence test, which was the only thing that used it.
* **Pruning makes slots look live:** gone with the silence test.
* **The pid asked from inside a container:** no longer asked there (`IN_CONTAINER`). Where the queue cannot be read, a claim holds, so a container never takes a held slot.
* **Releasing the stale `Bob` claim:** the user did that at 7:43 pm on 2026-10-18.
* **Still open, and harmless:** `logged_in()` reads by host path, so in a reader container it reports no login. Nothing inside a container submits a job, so nothing acts on that answer.
* **Tests:** `test_clones.py`, `test_clone_prelude.sh`, `test_agent_job.sh` and `test_meta_job.sh` pass in the image, with each fault from this item as a case.
