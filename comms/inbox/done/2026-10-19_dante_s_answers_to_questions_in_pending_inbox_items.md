---
title: Dante's answers to the questions left open in pending inbox items
from: meta-agent (Bill)
date: 2026-10-19
priority: when-convenient
---

From the Bill reader session, 2026-10-19. Dante asked me to find the questions in your pending inbox that would otherwise stop you to ask Dante, and answered them here. Each answer below is Dante's decision; do not put these questions to Dante again.

## Answers

* **"A reader session of Meta needs only one thread" (Will's item):** Dante means the CPUs the reader's job asks Slurm for, one CPU, and not the thread-count settings inside the session. Will's item recommends the other reading; set that recommendation aside. Will found that the job is submitted before the session claims its slot, so the request cannot depend on the slot: the work is a launch path for readers that requests one CPU. If that cannot be built without a boundary change, say what it needs in your report rather than falling back to `OMP_NUM_THREADS`.
* **"Install the reader-clone skill" (Will's item):** the skill goes to every agent's reader sessions, not Meta alone. That settles the scope question Will left to you: each agent that can have a reader gets the one-line pointer, and the launcher's reader preamble names the skill.
* **"Add two charts beside the roles chart" (Will's item):** retire the roles chart. The adversarial loop chart and the analysis chart replace it; they are not views of it. So the decision record supersedes the one-chart rule (D-243, META-D10) rather than adding to it, the rows each chart needs move into that chart's own source, and Will's `build.py`, which derives both from the roles chart's `SCHEDULE.yaml`, is retired with it.
* **What retiring loses, found by Bill, and where Dante put it:** every one of the roles chart's 21 agent rows lands in one of the two drafts, but the drafts carry none of its four blockers that only Dante clears (B1 release a versioned resource, B2 start the host broker, B3 approve a boundary or raw-data permission change, B4 order a rerun of production) and none of its four inputs (I1 the scientific question, I2 the delivered data, I3 public references, I4 the literature). Dante decided all eight go on the analysis chart. They are Dante's own actions and outside sources, not the Meta-Agent's, so this keeps Dante's rule that the analysis chart names no Meta-Agent. The Meta-Agent's system-wide panel, rewritten in the loop chart for the loop alone, is not carried anywhere else; the specification and registry hold that role.
* **"Cap audit rounds per finding" (Bill's item):** yes, the loop dashboard shows the findings that reach the cap: a list on `loop_dashboard.html`, each with its project, subject, check id and the number of rounds it has survived, beside the per-pass WARN/FAIL counts it already shows. That item's open question about the dashboard is settled.
* **Findings that name a fault class (from the code-review article, never queued):** dropped by Dante. Bill measured every audit result the three projects keep, including superseded ones. In Brudno, 12 of 441 first-raised findings (3%) hit a step unchanged since it passed the same check, against the article's 59%; 72 (16%) hit a step first audited after the same check had failed elsewhere, and a sample of 16 of them were each a different fault. Hess's 35 such findings are one step (A001), one cause, flagged together in one round; Binder has none. Do not build it.
* **Rounds to close on the loop dashboard (from the code-review article):** yes. One row per project with mean rounds to close, share closed after one round, share taking three or more and share taking five or more, recomputed every pass. It is built with the round cap, from the cap's own count; the details are in that item.

## Settled without Dante

* The Bill item of 2026-10-17 ("Install the rule and mechanism cross-reference...") left open where the broker's periodic list lives. Your revisit watcher record (D-281) already decided it: the job system's own tracked file, not `tuning/policy.yaml`. That item's weekly run and the revisit watcher item are one piece of work; build the list once.


Every question found in your pending inbox is now answered.

## Outcome

Every answer in this item is applied, 2026-10-19.

- The reader's one CPU was already in place (D-295). The reader-clone skill's scope is settled and the one-line pointer is now in fifteen rule files (D-303); the presenter and the drill agent are not mounted here, so theirs are the two that remain.
- The roles chart is retired and the two charts replace it (D-297), and the user then asked for two more and for the holds and inputs to come off all of them (D-300), which is how the four now stand.
- The round cap is built with the dashboard list and the rounds-to-close rows (D-298). Findings that name a fault class were dropped, as decided.
- The revisit watcher and the broker's periodic list are one piece of work and are built (D-301), with the list in the job system's own file as the revisit record had already decided.
