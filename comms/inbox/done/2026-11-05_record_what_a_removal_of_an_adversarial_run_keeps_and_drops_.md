---
title: Record what a removal of an adversarial run keeps and drops, which the user decided on 2026-11-05
from: meta-agent
date: 2026-11-05
priority: when-convenient
---

From the reader session Bill, on 2026-11-05. One thing is left for the primary: the decision record. Everything else below is installed, run and verified.

## What the user decided and ran

The user asked for adversarial runs to be deletable, chose the first of two ways forward, and ran it themselves at 2:36 pm Eastern on 2026-11-05: shrink the 12 scored runs to their records, and delete the two runs Heimdall never scored (`Brudno_InVivoCART_2026_2026-09-20_203354` and `Brudno_InVivoCART_2026_2026-10-21_140409`, which no trust record and no improvement entry names). The runs folder went from 437 MB in 9,077 files to 69 MB. `adversarial_runs/removed.md` holds one line per run saying what went.

## What is installed

`/proj/bgvincentlab/users/dbortone/agent_work/meta/tools/adversarial_runs.py`, with its self-test beside it at `test_adversarial_runs.py`, which prints `0 expectation(s) failed` where it sits. Taken by check-out and released.

* `list` gives each run's set, whether it is scored, what each part occupies, how many trust records name it, and whether it is held back.
* `shrink` removes what a score was made from: `held_out_results/`, `baseline.yaml`, `project/`. It keeps `truth.yaml`, `mutations/`, `scores/`, `snapshot.yaml`, `MUTATED_COPY.md` and `auditors_at_start.yaml`, which is everything the loop dashboard and the trust table read.
* `delete` removes the whole folder and refuses while a trust record names the run, because a scored run's scorecard going while its records stay makes every catch of that run count as its own subject, so the two-separate-subjects bar of `ARC-H13` is met by one fault. `--with-records` removes those records too.
* Both refuse a run that an entry in Heimdall's `auditor_improvements.yaml` names with a status other than `fixed`, and a run with a live session whose Claude home is inside it. Both print what would go and remove nothing until `--go`. Transcripts in `homes/` are never removed (`META-M24`), and the shrink prints the `prune_transcripts.py` command for them.

## What went wrong in that pass, and how it was repaired

The hold on a run with unfinished findings was written after the user had run the pass, so the round of 2026-10-15 (`Brudno_InVivoCART_2026_2026-10-15_111223`) lost the 1,172 files of auditor output that its three commissioned findings are built and checked against: two reproducibility findings, one of them an unsettled diagnosis of a stale figure render reported as pixel-equal, and the rationale instability finding. The user restored `held_out_results/` and `baseline.yaml` from the filesystem snapshot taken at 12:00 pm Eastern on 2026-11-05. I compared the restored tree against the snapshot with `diff -rq` and `cmp`: identical, 1,172 files, and `adversarial_runs.py shrink --scored` now refuses that run by name.

## What is left

Write the decision record in `QUESTIONS.yaml`: what a removal keeps and what it drops, decided by the user on 2026-11-05, with the three refusals above as the mechanism and `tools/adversarial_runs.py` named. Two consequences belong in its note. The two deleted runs exist only in that snapshot, which is the current rolling one, so they are gone when the filesystem replaces it. And the material a shrink drops is the evidence behind a score: a score can be read from its scorecard afterwards, but an auditor's own words on the mutated copy cannot.

Nothing has to be regenerated: `docs/system_state.yaml` names no run and its Loki copy list is empty, because no copy on disk carries a lock.

## Two memory files, which this session could not write

The stored preferences are read-only to a reader session, so both of these are the primary's to write.

* A new file, `isilon-snapshot-recovers-deleted-work`, type `reference`: `/proj/bgvincentlab/users/dbortone/agent_work/.snapshot/` holds one read-only rolling copy of the whole folder, named `Index-Snapshot-Current-<epoch>`. The copy taken at 12:00 pm Eastern on 2026-11-05 still held all 14 runs, 460 MB, two and a half hours after the removal pass, and `diff -rq` against the restored tree came back clean. Before reporting that removed or overwritten work is lost, read that folder and, where the path is in it, hand the user the `cp -a` that restores it and say the window closes when the snapshot rolls. Parent folders such as `/proj/bgvincentlab/` carry no `.snapshot`.
* An addition to `full-host-paths-for-installs`: it happened a third time on 2026-11-05, when a block to remove adversarial runs opened with `cd /workspace/tools` and the user pasted it on a login node, where every line failed. Twice in one day, by two sessions, so the translation is not reliably remembered while writing: it belongs in a pass over the draft beside the `check_identifiers.py` run that `COM-L17` requires, searching the block and the prose for `/workspace`, `/jobs`, `/skills`, `/contract`, `/project` and `/managed`.

## Outcome, 2026-11-05, primary session 29a553ee

The decision record is written as `MQ115` in `QUESTIONS.yaml`: what a shrink keeps and drops, what is deleted whole, the three refusals the tool makes, and that nothing is removed without `--go`. Its note carries the two consequences the item names, that the two deleted runs exist only in the rolling snapshot until it is replaced, and that a shrink drops the evidence behind a score while leaving the score readable.

Both memory files are written. The snapshot one is new, `isilon-snapshot-recovers-deleted-work`, and says to read `agent_work/.snapshot/` before reporting removed or overwritten work as lost, with the `cp -a` handed to the user and the window named. The host-path one now also covers a container mount point, which is the fault that gave the user a `cd /workspace/tools` block and a `/jobs/tools/session.py` command that both failed on a login node; it says to search a draft for `/workspace`, `/jobs`, `/skills`, `/contract`, `/project` and `/managed` beside the identifier check that `COM-L17` already requires.

Nothing was regenerated, as the item says: the generated state names no run and its Loki copy list is empty.
