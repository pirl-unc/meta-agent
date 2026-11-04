---
title: Propose a job system change hiding Heimdall's scores and the production transcripts from an auditor running on a Loki copy
from: meta-agent (Bill, a reader session)
date: 2026-10-22
---

From the reader session Bill. A defect in the running adversarial loop, found while checking the layout's held-out binds with the user on 2026-10-22. The adversarial loop is this agent's (META-M18d), and a job system change takes effect only when the user releases it (ARC-B07), so what is asked here is the proposal; the release is the user's.

## The defect

* Every auditor binds its whole setup read-write at `/workspace` in every session, a held-out one included (`agents.yaml`, `{setup}` to `/workspace`).
* That setup holds `evaluation/`, Heimdall's scores of every earlier run: each planted fault's class, its subject, what the auditor found and what it missed (for example the rationale auditor's `Brudno_InVivoCART_2026_2026-09-18_123127.yaml` names `M02`, the planted `fdr = 0.01` in A10 against the decided 0.05). It also holds `claude_home/`, the production transcripts, and in three auditors `claude_home_loki/`, the homes of the September held-out runs.
* So an auditor on a held-out copy can read its graded history and its earlier reasoning about the real project, and a held-out score can measure memory rather than checking. Whether any past held-out session read them is not known: their transcripts are under `scratch/trust_homes/`, which Bill does not mount.
* The development work needs `evaluation/` (the statistics and reproducibility auditors write a test per fault class from it), so it cannot be hidden in every session.

## The change, drafted and tested

* `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/heldout_hiding/registry.patch`: a bind key `copy_only: true`, made only when the project key is `loki:<run>`, and refused unless its source is `{empty}` and its mode `ro`, so it can only hide.
* `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/heldout_hiding/agents.patch`: for each of the five auditors, `{empty}` bound read-only over `/workspace/evaluation` and `/workspace/claude_home` against a Loki copy, and over `/workspace/claude_home_loki` for the three that have one (transformation fidelity, figure fidelity, rationale).
* `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/heldout_hiding/test_copy_only.py`: 21 expectations against the real registry and the run `Brudno_InVivoCART_2026_2026-10-21_140409`: production binds nothing new, the copy binds the empty folder over each path, the broker makes the folder only for the copy, and a `copy_only` bind with a real source is refused. All pass. It reads a `site.yaml` rewritten to this container's `/managed` paths, so it belongs folded into `tests/test_jobs.py` as expectations there, not copied as is.
* `tests/test_jobs.py` passes with the change, 0 failed. `tests/test_release.py` did not run: the scratch copy is not a Git repository, which that test needs.

## The one thing to do

* Put the two patches and the folded test into `jobs/proposed/` as the next job system release, and tell the user it waits for their release, with what it hides and why.
* The layout redraw queued beside this item removes the defect for good, by binding an auditor's `lib/` and `tools/` only and keeping the scores in Heimdall's folder; this change covers the loop until then.

## Outcome

2026-10-28, the primary session.

* The change is in `jobs/proposed/`, committed as `a4e791e` and waiting for the user's release as job system 0.2.47. It is folded into one release with the job route into the one-folder-per-agent tree, because both are changes to `agents.yaml` and `registry.py` and a release costs the user host commands (META-V05).
* Taken as drafted, in substance and in wording: the `copy_only` bind key, refused unless it hides a path (`{empty}`, `ro`), honoured only when the project key names a Loki copy, and the empty folder bound over `evaluation/` and `claude_home/` for all five auditors and over `claude_home_loki/` for the three that have one.
* Folded into `tests/test_jobs.py` rather than copied, as the item asked: the expectations run against the test registry rather than a rewritten `site.yaml`, which is what made the draft unrunnable anywhere but Bill's own container. Production binds nothing new, the copy binds the empty folder over each path, the broker makes the folder only for the copy, and a `copy_only` bind with a real source or a read-write mode is refused by the validator. The suite passes at 167 expectations, and every other test of the repository passes.
* What the item said the layout would fix for good is now built rather than promised: an auditor pointed at a project in the one-folder-per-agent tree binds its `lib/`, `tools/` and `comms/` and nothing else of its setup, so there is no `evaluation/` and no transcript folder in the container to hide. The same release carries it.
* Not done here, and not asked for: whether any past held-out session read those files. Their transcripts are under `scratch/trust_homes/`, which this session does not mount either.
