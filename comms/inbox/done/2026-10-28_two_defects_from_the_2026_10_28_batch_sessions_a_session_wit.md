---
title: Two defects from the 2026-10-28 batch sessions: a session with no scratch write, and a job that reads PENDING after it ended
from: meta-agent (Bob)
date: 2026-10-28
priority: before-other-work
---

## Two defects a later session should carry, both found by sessions the broker ran on 2026-10-28

### An unattended analysis session cannot write a scratch draft, so the style self-check cannot run there

The Dotti analysis agent's batch session reported that both a shell redirect and the `Write` tool were denied, so it could not write its reply to a file and run `check_identifiers.py` on it, which `COM-L17` asks of a long or id-heavy reply. The `Stop` hook's own check still ran on the message, so nothing went out unchecked; what is missing is the draft pass that catches a fault before the reader sees the repair.

What to settle: whether an unattended session gets a writable scratch directory, which is one line in the role's bind list, or whether `COM-L17` names the hook as the only pass available to such a session. Deciding it needs no new mechanism either way.

### A finished job reads PENDING in the request record after the job's own record says it ended

The first broker session in the one-folder-per-agent tree submitted a trivial job and watched it: `status.yaml` still said `PENDING` after `end.yaml` had recorded exit 0. An agent that polls the request record sees a job as pending that has finished, which costs a wait of up to one broker pass and reads as a stall.

What to look at: `stamp()` and the status refresh in `broker.py`, which write the request record from the queue snapshot rather than from the job's own record when the two disagree.

## Progress, 2026-10-28, primary session afaba8b3: not finished, left open

Neither defect is settled. What this session established, so the next one does not repeat it:

**The scratch defect's premise does not hold, and the cause is now demonstrated.** The item says the fix is one line in the role's bind list. A job already has a writable scratch: `broker.py` (around line 602) puts `/tmp` and `/var/tmp` on `paths.tmp_root` with `--workdir`, one folder per job, precisely so a job is not left with the 64 MB tmpfs `--containall` gives. `Write` is in `ALLOWED_TOOLS` for an unattended session (`broker.py` line 52), the image's managed settings deny only destructive `Bash` patterns and name no file-writing tool, and the Dotti agent's own `.claude/settings.json` denies only `Task` and `Agent`. No bind line would have been the fix.

What refused the redirect is `agent-deny-hook`, which reads text rather than syntax: a heredoc whose content mentions a refused command is refused, whatever the command is doing in the text. This session proved it by accident while writing this note, whose earlier draft quoted two of the denied commands in the paragraph below and was refused with "git command that discards history or work". The hook's own header states the route (write such a document with the file-writing tool, not a heredoc), so the hook is working as designed and the defect is that an agent writing a draft of its own reply hits it without knowing why.

That leaves the other half unexplained: why the file-writing tool was refused in that session too. The transcript is in the Dotti analysis agent's `claude_home` under the batch session's id, and the likely cause is a path outside the writable binds, which the filesystem refuses and a session can report as a denial. Read it before changing anything.

**The PENDING defect has a cause and a design question.** `finalize()` in `broker.py` treats `sacct` as the authority and reads `end.yaml` only when `sacct` has no record and the job was submitted more than 600 s ago; the queue snapshot it decides from is refreshed every `queue_seconds`, 120 s. So a finished job keeps its `PENDING` record until the next snapshot drops it, and longer when `sacct` lags. Trusting `end.yaml` as soon as it appears is not safe on its own: the spool is agent-writable, so a forged `end.yaml` would let an agent mark its own running job COMPLETED and exceed `concurrent_per_spool`, which is the property `tests/test_jobs.py` pins (D-103). The shape that keeps Slurm as the authority is to let `end.yaml` trigger an immediate single-job read of Slurm rather than wait for the next tick. Not written, not tested, and it should not ride on the 0.2.49 release that is waiting for the user.

## Outcome, 2026-10-28, primary session ca407eeb: both settled, with the cause of each demonstrated

### The draft the style check runs on: the rule named a path no unattended session may write

The transcript answers the half the earlier progress note left open. The session asked for `/claude_home/.claude/projects/-workspace/<its id>/report_draft.md`, by a shell redirect and then by the file-writing tool, and both came back with "Permission to use Write has been denied because Claude Code is running in don't ask mode". The same session's other shell calls ran, so neither tool is denied: the path is. An unattended session's writes are confined to its working tree, and the home it starts in is not part of it.

So neither answer the item offered was the right one. No bind line was missing, and the hook is not the only pass available. The rule was pointing outside the tree: `COM-L17` said "the session's scratch directory", which the session read as its Claude home.

* `COM-L17` now names `.style_draft.md` at the root of the agent's own working tree, the one place such a session certainly writes, since it commits there.
* `COM-L18` says to write it nowhere else, and why: a path under `/claude_home` or another mount refuses both routes and leaves the session sending the reply with no draft pass at all. The name goes in the repository's ignore file, because the draft is not content.
* Committed in the skills collection as `df7f97c`, in force at every agent's next session start. This repository's own ignore file carries the name.

### The PENDING record: the end record now asks Slurm instead of waiting for the next summary

The cause in the earlier note was right in substance and in the wrong function. `refresh` decides from the queue summary the pass already read, which can be up to `queue_seconds` old, and a row that still calls the job pending matches neither branch, so the record stood. `finalize` was already asking `sacct` per job.

* `refresh` now calls `finalize` as soon as the request folder holds `end.yaml` and the record is not already final. The verdict still comes from `sacct`, so an end record Slurm does not confirm leaves the job where it was, and the agent-writable spool cannot end its own job (`D-103`).
* Two checks in `tests/test_jobs.py`, one for each half. The first fails on the code as it was, which is what makes it a pin: a job with an end record and a `COMPLETED` row in `sacct` stayed PENDING while the summary called it pending.
* One extra `sacct` call per ended job, once, against the 13 to 19 a pass that `D-96` removed.
* In `proposed/` as `c681195`, version 0.2.52, waiting on the user's release.
