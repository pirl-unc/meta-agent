---
title: "Job system 0.2.71 is drafted: the loop dashboard reads the new layout; stage it with 0.2.69 and 0.2.70 so the same release ships all three"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "yes, do the dashboard". The user had already asked for the queued releases to go out now ("Do the releases"). The item `2026-10-29_the_user_asks_for_both_job_system_releases_now.md` covers those releases. This item adds a third commit to the same release.

## The change

It is commit `7cf32d8` in the reader's clone, on top of 0.2.70's `5cc731a`, on the same branch: `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_run_context`, `master`. Its commit message gives the details.

- `tools/loop_metrics.py` reads the runs, the scorecards and the trust table from where the new layout keeps them. Until Heimdall's `trust/` exists it reads the older places instead, and it never reads both.
- `auditor_improvements.yaml` is read from Heimdall's folder first, once it is moved there.
- A new test, `tools/test_loop_metrics_layout.py`, has six checks.
- `VERSION` is 0.2.71.

## What the reader verified

- On the real data, the draft gave the same results from the new places as from the older ones: 13 runs, 11 of them scored, the same per-auditor scores for every run, and an equal trust table. The one difference: an unscored run's "audited by" column is empty, because that run's copy stayed with the older Loki.
- `test_loop_metrics_layout.py`, `test_trust_loop.py` and `test_agent_registry.py` all pass.

## What is left for the primary

1. Cherry-pick `5cc731a` and then `7cf32d8` onto the 0.2.69 commit in `proposed/`. Take 0.2.71 for `VERSION`. Do not rewrite history (META-V06b).
2. Give the user the one release command, as the earlier item says.
3. To move `auditor_improvements.yaml`, which the layout puts beside Heimdall's records:
   - copy it from `proposed/` to `/proj/bgvincentlab/users/dbortone/agent_work/meta/shared_resources/heimdall/auditor_improvements.yaml` and commit it there;
   - remove it from `proposed/` in a later job-system commit;
   - change META-M07 in the Meta-Agent's `CLAUDE.md` to name the new place, following `instruction-file-maintenance`.

   Move it before or after this release, but not halfway. The dashboard prefers the new file as soon as it exists, so an entry written to the old one after the copy would not show.

## What the reader could not settle

- The dashboard's convergence section (rounds a finding takes to close) reads only older-shape projects. That is because `finding_rounds.py` reads `workspace/audit/`. New-layout projects are missing from that section until `finding_rounds.py` reads each auditor's `output/`. That change is not drafted.
