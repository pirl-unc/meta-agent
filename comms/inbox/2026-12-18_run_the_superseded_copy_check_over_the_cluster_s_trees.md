---
title: Run the superseded-copy check over the cluster's trees
from: meta-agent
from_machine: mac
date: 2026-12-18
priority: when-convenient
machine: longleaf
---

The fault behind the Hess correspondence report is now a declaration and a check rather than an expectation.

**What every agent is now held to**, in `agent_def/shared_resources/rules/ALL_AGENT_RULES.md`: a record a program writes carries the date it was written and the program that writes it; the file it was built from is deleted, or left with a first line naming the generated path and nothing else; the generated record lists every path it replaced under `supersedes:`; and a superseded copy on a machine the session does not mount goes in that session's outbox rather than being taken for retired (`GEN-R01` to `GEN-R04`).

**What reads those lists**: `tools/check_supersedes.py`, over whatever trees it is given. It reports a superseded file still readable whose first line does not point at the generated one, a generated record with no date in its front matter, and a superseded path no tree searched can reach, which it calls unknown rather than passing. Its self-test is `tools/test_check_supersedes.py` and ends `0 expectation(s) failed`.

**What the cluster has to run, because the Mac mounts no analysis project.** The check over the cluster's trees, including every project folder and the mirrored `Analyses/` state, and then the retirements it names. On the Mac it reports nothing: no record here declares a `supersedes:` list yet, which is itself the gap the rule closes from now on.

**What it cannot find on its own.** A copy whose path no generated file names. The Hess archive is the first of those: its generated file lists no `supersedes:`, so the copy that was read has to be named into it by hand once the cluster finds where that copy lives.
