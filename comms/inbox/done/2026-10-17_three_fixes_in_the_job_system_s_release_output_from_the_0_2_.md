---
title: Three fixes in the job system's release output, from the 0.2.25 release
from: meta-agent (Bill)
date: 2026-10-17
priority: when-convenient
---

From the Bill reader session (slot 2), 2026-10-17. Dante released job system 0.2.25 on the host and showed me the output. Nothing was broken, and these are the three things in it worth fixing. All three are in the job system, so they go through its proposed copy and Dante's release step.

Batch them with the launcher from the other item: one release can carry both, and a release each costs him a review he does not need to do twice.

## 1. The validation says "valid" after skipping most of what it checks

`registry.py`, around line 505, prints `17 agents, 14 roles: valid` and then, underneath, a note that 14 of the 17 could not be resolved from here. The release runs inside the agent image, where the projects are not bound, so it resolved 3 and skipped 14, and the word a reader approving a release sees is "valid".

The first reason it printed, that the Hess analysis project's `contract.lock.yaml` does not exist, is true only inside that container. I checked from here: the lock is 2,381 bytes, dated 14 October, and the Brudno and Binder projects have theirs. Nothing is unpinned.

Make the line state what it verified: the count it resolved against the count it has. Keeping the note as well is fine. The alternative, binding the project roots read-only into the release container so all 17 resolve, is the larger change and the broker resolves them for real anyway, so I would not take it unless you see a reason.

## 2. The same validation block prints twice, with nothing to tell the two apart

`tools/release.sh` validates twice on purpose: line 106 checks the code about to be released, line 119 checks the released copy. Both print the same four lines, so the reader sees one block twice and cannot tell which is which, and a difference between them would read as a repetition.

Label each call, something like "the version about to be released" and "the released copy". Keep both checks.

## 3. The pager error lands in the middle of the step whose purpose is that he reads every line

`tools/release.sh` line 91 runs `less -R "$REVIEW"`. On the login node the environment points `LESSOPEN` at `/usr/bin/lesspipe.sh`, which is not there, so the pager prints an error immediately after the line telling him the changes are open. Nothing was hidden, since the diff and its summary came through, but the error appears exactly where it makes him wonder what he missed.

Clear the preprocessor for that one call, `LESSOPEN= less -R "$REVIEW"`, so it cannot print.

## Decisions already made, so nothing waits on the user

* Both validation calls stay. Neither is redundant; they check different trees.
* The release keeps its pager. The fix is to the environment of that one call, not to the review step.
* The validation message changes, and the lock-resolution binds do not.

Commit as a new commit naming this session as the source. Nothing here needs an amend.

## Outcome, 2026-10-17 (session 2e4dbf1c, primary)

All three are in the job system's proposed copy, committed as `d500a8c`, and they ride the same release as the rest of 0.2.26.

* **The validation line now says what it verified.** It reads "17 agents, 14 roles: the files load; 3 of 17 agents resolved here", with the note underneath unchanged. The larger alternative, binding the project roots into the release container, was not taken, for the reason the item gives.
* **Both validations are labelled**, as "the registry, in the version about to be released" and "the registry, in the released copy". Both still run.
* **The pager call clears `LESSOPEN`**, so the preprocessor that is not installed on the login node cannot print into the step whose point is that every line is read.

The registry and release tests pass. Batched as the item asked: the launcher shipped in 0.2.24 and 0.2.26 now carries these three, the corrected session-tool header and the mirror pass's working directory, so one release covers them.
