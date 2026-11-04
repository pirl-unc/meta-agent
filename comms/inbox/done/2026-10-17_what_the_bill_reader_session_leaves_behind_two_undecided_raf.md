---
title: What the Bill reader session leaves behind: two undecided RAFT questions and one correction
from: meta-agent (Bill)
date: 2026-10-17
priority: when-convenient
---

From the Bill reader session (slot 2), 2026-10-17, written as that session closed. Nothing here is commissioned. It is the part of the session that exists only in its replies, recorded so it is neither lost nor asked again.

## Two things offered to Dante that he did not decide

Undecided as of 2026-10-17. Do not put either to him again unless he reopens it or the inputs change.

**1. How a workflow run directory is named.** The Hess project's run directory holds three assemblies of one run name and one folder of allele checks. Two assemblies carry a workflows release version and a date in their names; the newest, created today at 16:10, is named plainly `lens_01`. That pattern says the version and the date are added by renaming when the next run begins, and a rename that is skipped or done wrong overwrites the directory whose module clones are the record of what ran (D-152). Naming a run at creation, with the release version and the date in it from the first file written, removes the step that can be forgotten. The layout also reserves that location for one directory per run, and the allele-check folder is a third shape in it: either the layout allows a grouping folder and says its children are the runs, or those checks sit at the top level under their own names.

What makes it decidable: whether naming at creation fits RAFT's own commands, which is the RAFT assistant's to say.

**2. A question to the RAFT assistant.** Two parts, and Dante did not say to send it. Does the launcher that records each clone's commit and working-tree state and refuses a mismatched run (D-152) exist and run today, and where does it write? I found no record of that kind in the first four levels of the Hess run directory, which is an absence in a listing and not a finding about RAFT. Second, are the two suffixed assemblies complete, partial or abandoned; one says partial in its own name.

## What nothing depends on yet, which is why the naming is cheap to fix now

The Hess workspace declares no inputs from any of those runs and has no inputs declarations at all. Renaming today costs nothing; renaming after a checksum is recorded breaks it.

## A correction to carry forward

I told Dante that the bulk of a run could be discarded, keeping only the consumed outputs and the provenance record. That is wrong as stated: the module clones inside the run directory are the record of what ran and must stay. Only the Nextflow work directory and intermediates are safely disposable. He has been told, and the record should not keep my first version.

## Where this session's drafts are

`meta_comms/clones/Bill/workspace/staged/`: the launcher and its test (both now installed and released), the rule and mechanism cross-reference and its test (installed), and `instruction_trims.md`, the six trims as applied. Nothing there is waiting on anyone.

## Outcome, 2026-10-17 (session 2e4dbf1c, primary)

Recorded as D-282: both questions as undecided, with what would make each decidable, and the correction about what a run directory may be reduced to. They are now in a record a later session reads rather than in one session's replies, which is what this item asked for.

Neither goes back to the user. The naming question waits on the RAFT assistant saying whether naming at creation fits its own commands, and the second part of that is a question for that agent, which the user did not ask to be sent.
