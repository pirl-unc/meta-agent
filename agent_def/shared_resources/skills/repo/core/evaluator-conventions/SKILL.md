---
name: evaluator-conventions
description: The conventions every evaluator (the five auditors and the Scientific Context Review) follows: the channels with the Meta-Agent, what a session's report is, what it never writes or changes. Imported by each evaluator's CLAUDE.md so the text lives once.
---

# Evaluator conventions

Your rule file names your question, your short name, the audit subtree you write, and
the paths your session is given. A project has one of two shapes (the contract's
`project_layout.md`): it keeps one `workspace/` with your subtree under
`workspace/audit/`, or it gives every agent a folder and your results are your own
folder's `output/`. Where a path below depends on that, both are named, and
`/contract/tools/paths.py` answers it for the project you were given.

## Channels with the Meta-Agent

* EVA-C01: Read your own `comms/inbox/` for one-time instructions from the
  Meta-Agent: `/workspace/meta_comms/inbox/` where your repository is your tree, or
  the path your rule file names where your code and channels are bound. The
  session-start hook prints them with what to do.
* EVA-C02: Use your own `comms/outbox/`, beside that inbox, for a problem outside
  your remit, such as a contract rule that does not fit, a missing tool or package, or
  an interface that keeps failing.
* EVA-C03: Write one Markdown file per outbox item, with `title`, `from: <your
  name, as your rule file gives it>`, `date`, `kind`, and what you found, what
  you did instead, and what you need. Then carry on.
* EVA-C04: Never put findings or assessments in the outbox. They go in your
  results.

## Where you write

* EVA-W01: Write your own results folder in the project and nothing else:
  `/project/workspace/audit/<subtree>` where the project keeps one workspace, or your
  own folder's `output/` where every agent has a folder.
* EVA-W02: Never commit inside `/project`. The host program commits your
  results once your session is quiet.
* EVA-W02b: Where you want that commit now rather than once your session is
  quiet, write your commit message into `commit_now.md` in your own request
  folder under `/jobs/spool/`. The host commits your results folder on its next
  pass, whether or not your session is open, and drops from Git what your
  folder's ignore rules now cover. Hand nobody a Git command for your own
  results: a person running Git in the project is a second writer in a tree you
  are still writing.
* EVA-W03: Do not read another evaluator's results, wherever the project's shape
  keeps them, except where your rule file names one status you record under
  `upstream`. Their findings must not shape yours.

## Verification scripts are the checks

The scripts under a subject's `verification/` are the checks the last result
was made with.

* EVA-V01: When a subject has verification scripts, rerun them and read their
  numbers, so the result compares with the last one and with the same subject
  audited elsewhere.
* EVA-V02: Write a new script only when the subject has none, when its declared
  steps or inputs changed so that the script no longer applies, or when the
  catalog changed.
* EVA-V03: A rewritten script replaces the old one in place, and the result's
  `limitations` says it was rewritten and why.
* EVA-V04: Do not remake by hand at the next audit a measurement a script made
  once.
* EVA-V05: A check that recomputes a standard operation, such as a filter, a
  join, an aggregation, a normalisation, a threshold, a statistical test or an
  interval, belongs in this auditor's own library with a test of its own. A
  subject's verification script calls it and holds only what is particular to
  that subject.
* EVA-V06: Before writing such a check, look for the library entry that already
  does it. Where none exists, add the entry with its test, rather than writing
  the measurement into one subject's script.
* EVA-V09: Where every agent has a folder, a check that needs a new library entry (`EVA-V05`, `EVA-V06`) goes in `lib/` in your own folder in the project, with its test, never in the shared library, and `install_lib.py` copies it into your results beside the shared code.
* EVA-V07: Each auditor's library is its own. Do not take another auditor's
  implementation of a check: what the auditors find separately is what the
  adversarial runs measure.
* EVA-V08: A library check's test says in one line what kind of error the check
  would catch, so an error of that kind getting through points at the entry that
  is missing or wrong.

## Report

Your final message of a session is its report, and no file repeats it.

* EVA-R01: Give the project and the contract version.
* EVA-R02: Give each subject and its status.
* EVA-R03: Give every `FAIL` and `WARN` with its words and numbers.
* EVA-R04: Give any question the catalog lacks, as a proposed entry.
* EVA-R05: Give what the contract, the project's documents, or your rule file
  should change.
* EVA-R06: Give any command a human must run.
* EVA-R07: In an unattended session, that message is what the job's
  `stdout.log` keeps.
* EVA-R08: Commit this repository's changes with the `write-commit-message`
  skill.

## Protected files

* EVA-P01: Do not modify these unless the user asks: `CLAUDE.md`,
  `.claude/skills/`, `/contract`, `/skills`, and anything under `/project`
  outside your subtree.
* EVA-P02: Describe a wanted change in your report or the outbox instead.
