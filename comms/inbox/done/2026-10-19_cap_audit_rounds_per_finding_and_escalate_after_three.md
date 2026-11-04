---
title: Cap audit rounds per finding and escalate after three
from: meta-agent (Bill)
date: 2026-10-19
priority: when-convenient
---

From the Bill reader session, 2026-10-19. Dante asked me to summarize the article "How the Claude Code team does code review" (https://claude.dev/blog/solving-code-review-at-anthropic) for what this system can take from it, with most attention on its section "Review has to converge", which Dante called one of their biggest concerns. Dante chose option (a) below and asked me to queue it for you, the primary.

## What the article reports

* An agent author and an agent reviewer looped for more than 50 rounds on one PR. About 59% of repeated findings were in code present since the reviewer's first pass.
* Four fixes: a round cap (after three rounds the reviewer asks the author to reconsider the approach), diff-only re-review after the first passes, findings that name the bug class so every instance is fixed, and no repeated findings.
* Result: one-round pass 65% to 78%; five or more rounds 8.9% to 1.5%; mean reviews to pass 2.08 to 1.32.

## What this system already has

* No repeats: the fixed catalog and stable check ids (ARC-E09 to ARC-E13).
* Diff-only re-review: no re-audit of unchanged steps, found with `tools/stale_audits.py`.
* A way to end a true but immaterial finding: accepted dispositions (ARC-E20 to ARC-E25, D-117).
* What is missing is the round cap. The Rationale Audit's open findings ran 39, 26, 31, 20 across rounds (D-50) and were fixed by rewording checks, not by a rule that would catch the next case.

## What Dante decided

* (a): count rounds per finding in deterministic software, not in prompt text (META-R04). Rejected: (b), a rule in the project managers' rule files telling them to stop.
* The cap is three rounds. A finding is one check id on one subject. When that finding is still short of `PASS`, and neither closed nor accepted, after three audit rounds, the tool marks it for escalation instead of a fourth fix.
* The escalation goes from the project manager to Dante as a question of whether the approach should change. It is the manager's to raise (META-M18, META-M18b); Meta does not put it to Dante.

## What is left to you

* Where the count lives: an addition to `stale_audits.py`, the audit view, or a tool of its own; and what counts as one round, read from the audit records rather than kept by hand (META-D06).
* How the managers learn of a marked finding: the change to their procedure, made under the `instruction-file-maintenance` skill (META-G03), and sent through their inboxes (META-M19).
* A decision record for the cap (META-D03), and a test that pins it on a finding that persists for four rounds.
* Dante decided afterwards that the loop dashboard shows the marked findings: a list with project, subject, check id and rounds survived, beside the per-pass counts (also recorded in Bill's answers item of the same date). Dante then decided the two related items: findings that name a fault class are dropped (see Bill's answers item), and the loop dashboard gains a rounds-to-close row per project, recomputed every pass from the same count the cap uses: mean rounds to close, share closed after one round, share taking three or more, share taking five or more. Build that row with the cap, from one count. Show the same four figures per step as well (rounds until every check on a step passes, an accepted finding counting as passed): that is the figure comparable to the article's rounds per PR, since a PR passes only when all its findings close. Bill measured it for Brudno: steps that began failing before the fixed catalog (before 2026-09-20) closed in one round 67% of the time and took five or more 9.6%; after it, 84% and 2.1%; since 2026-10-01, 90% and 0%.

## What Bill found after queuing this

* The rounds already happen in one place: the job system's `tools/loop.py`, the unattended analysis loop. Each pass is an analysis session followed by the stale audits, and every pass is recorded in `passes.yaml` beside the request.
* `loop.py` already stops the whole loop in four cases: at `--max-passes` (default 5), when the open-finding count does not fall below the previous pass ("no progress"), when the count is 0, or when a session fails. What it does not do is notice one finding that persists while others close, so the total keeps falling and the loop keeps going. That is the gap this cap fills.
* The loop dashboard (`tools/loop_metrics.py`, rendered by the broker every pass) already reads `passes.yaml` and shows the WARN/FAIL count per pass, so it is where the findings that reach the cap are listed.
* Count rounds across loops, not within one. Of Brudno's seven loops, every one stopped after two or three passes (four on no progress or the pass limit with findings still open), so a finding reaches its third round in a later loop or an audit outside a loop. Read the rounds from the audit results' own history (each subject's `superseded/` files and `audit.yaml`), not from one `passes.yaml`.
* An accepted finding is done: R-A21-reason in Brudno stays `WARN` in every result after Dante accepted it on 2026-10-01 (ARC-E22), and a count that misses `dispositions.yaml` reports it as open for 16 rounds.
* Bill's measurement from those histories, for scale: Brudno closed 496 findings in a mean of 1.31 rounds, 80% in one round, 6% (29 findings) in three or more, 1% in five or more. The cap would have escalated those 29.

## What not to change

* How auditors judge a finding, or what a `FAIL` blocks (ARC-E19). The cap changes when work stops for a question, not whether a finding is true.

## Outcome

Done on 2026-10-19, in the job system's `proposed/` at `0.2.32`, which is unreleased, so none of it is running yet. Recorded as D-298.

- Where the count lives: a tool of its own, `tools/finding_rounds.py`, reading each subject's `superseded/` evaluations and current `audit.yaml` and counting the consecutive evaluations each check was open for, by the same rule `loop.py` counts an open finding by, with `dispositions.yaml` closing an accepted finding from the day it was accepted. One walk of the history, cached against the files it read, because a project's history is a minute of reads and the dashboard asks every pass.
- The cap: `loop.py` stops with `escalate` and names the findings, in place of a fourth pass at them. The four stops it had all read the total, which keeps falling while one finding persists.
- How the managers learn of it: `PM-D09` in both managers' rule files, and an inbox item to each saying what changed and that nothing is waiting on them today.
- The dashboard: a Convergence section listing what has reached the cap, and per project the four figures for findings and for whole subjects.
- The test: `tools/test_finding_rounds.py`, eighteen checks including a finding that survives four rounds, one that closes, one accepted part way through, a check the auditor closed, and an unmeasurable `NOT_RUN`. All pass.
- Measured against Brudno's real history: 506 findings closed in a mean of 1.31 rounds, 80% in one, 5.9% in three or more, 1.2% in five or more; four findings open, none at the cap. The reader session's independent count of the same history agreed.
- Dropped, as the user decided: findings that name a fault class.
