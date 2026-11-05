---
name: session-checkouts
description: "How the sessions of one agent write the same folder at once: check out a path before changing it, hold as little as possible for as short a time as possible, and release it when the change is finished. Use before changing any file in the agent's own folder, in an agent whose folder has `comms/checkouts/`, whether this session is the primary or a clone."
---

# Session check-outs

Several sessions of one agent can write the agent's folder at once. A check-out says which session is changing which paths, so that one session does not overwrite another's work.

`checkouts.py` is in `.claude/hooks/` of the session's working folder.

```bash
python3 .claude/hooks/checkouts.py list
python3 .claude/hooks/checkouts.py take tools/clones.py docs/layout.md --why "what the change is"
python3 .claude/hooks/checkouts.py release tools/clones.py
python3 .claude/hooks/checkouts.py release --all
python3 .claude/hooks/checkouts.py commit -m "The message" --state
```

## Before changing anything

* CKO-T01: Check out every path in the agent's folder before changing it, whether this session is the primary or a clone.
* CKO-T02: Run `list` first, and plan the work around what is held.
* CKO-T03: Name the files a change touches, and take a folder only when the change really covers all of it.
* CKO-T04: Take all the paths of one change in one `take`, because a request gets every path or none.
* CKO-T05: Write in `--why` what the change is, in words another session can judge the wait by.
* CKO-T06: When a path is refused, work on something else or write to the holder's inbox. Never write around a refusal, and never wait in a loop.

## Saying what is held

* CKO-S01: Say in the reply which paths this session took and which it released, and why it took them. A session that writes without saying so leaves the user reading a reply whose work is invisible, and another session reading a list of holds with no account of what they are for.
* CKO-S02: Where a hold is still open when the reply is sent, say that too, and what it waits on (`CKO-H04`).
* CKO-S03: Name the paths, not the count. "I took `tools/clones.py` and released it" is the line; "took two paths" is not.

## Holding as little as possible

* CKO-H01: A clone drafts and tests a change in its own workspace, and takes the paths only to install, test and commit it.
* CKO-H02: Take a file that nearly every change touches (`WORKLIST.md`, `QUESTIONS.yaml`) last, and release it within the same command or the next one.
* CKO-H03: Hold nothing across a question to the user or the end of a turn. Release, and take again when the answer comes.
* CKO-H04: Where a hold has to outlast a turn, say why in the reply.
* CKO-H05: Release what is finished as soon as it is finished, and never keep a path in case it is wanted again.

## Releasing

* CKO-R01: In an agent that commits for itself, finish a change with `commit`, which commits only the paths this session holds and releases them. A plain `git commit` is refused for any file this session does not hold.
* CKO-R02: Where a commit changes what the generated state reads, pass `--state`. No session takes the generated state files by hand.
* CKO-R03: In an agent of a project, the host commits the folder, so finish a change with `release`. The host's commit leaves out what is held and takes it on a later pass.
* CKO-R04: When a hook says a shell command changed a file no session holds, stop and look. Take the file if the change was meant, and put it back if it overwrote another session's work.
* CKO-R05: Release before the end of a turn and before any question to the user, as `CKO-H03` requires, rather than leaving a command running that releases later. A hold is ended for you only when your job leaves the queue, or, where no job is recorded, on its age; neither is a substitute for releasing what you have finished.

## What stays with the primary

* CKO-P01: A job, a release and an edit of a project's lock stay with the primary. A clone asks for one through the primary's inbox.
* CKO-P02: A clone of an analysis agent runs no production step. A result comes from a job, which the primary submits.
* CKO-P03: Before submitting a job, the primary takes the scripts the job runs and the folders it writes.
* CKO-P04: Once the job is in the queue, the primary moves that hold to it with `take PATH --job JOB --why "..."`. The hold then lasts until the job leaves the queue, whatever happens to the session.
