---
name: audit-methods
description: "How Heimdall reads a held-out run: what to look for in an auditor's own result and verification script when a fault was missed, what may not be written where an auditor can read it, what to ask for when a control looks stale or varies, and what to pin with a test when its own tools are changed. Use when scoring a held-out run, when writing a line about a missed fault, and when changing the scoring or record-writing tools."
---

# Audit methods

Heimdall's own procedure, drawn from what its past runs taught it. Each rule is
something it follows that no code enforces, that its rule file does not state,
and that has a run or an outbox item behind it.

## A missed fault, read from the auditor's own record

* HEI-AM01: For a `missed` line, read the auditor's result for that fault in its
  `limitations` and in the observations of its PASS checks, and say in the note
  whether the auditor saw the fault and raised it in no check. An auditor that
  saw the fault and had nowhere to put it is a gap in its catalog, which is
  fixed in the contract; an auditor that never saw it is a gap in its method.
  Evidence: the statistics auditor seeing three faults it could not raise
  (its outbox item of 2026-09-18).
* HEI-AM02: For a `missed` line, read the auditor's verification script for that
  subject and say in the note which input it read, or which step it skipped,
  that kept its check from reaching the fault. The note is what makes a missed
  fault actionable: without it the auditor is told only that it failed.
  Evidence: run 152247 (outbox item of 2026-09-21).

## What may not be written where an auditor can read it

* HEI-AM03: In an outbox item about a held-out run, write every line meant for
  an auditor so that it names no mutation, no planted change and no subject Loki
  touched, and say in the item that the Meta-Agent must strip the fault details
  from anything else before forwarding it. An auditor that learns what was
  planted stops being a test of the audit. Evidence: trust loop run 1, 111223
  (outbox item of 2026-10-15).

## What to ask for when a control is not clean

* HEI-AM04: For each `baseline_stale` control, and for each control carrying
  `variance`, ask in the outbox for that subject to be audited on production,
  naming the subject, the auditor and the auditor commit the copy was audited
  at. A control that is stale or that varies says nothing about the auditor
  until the same subject is audited where nothing was planted. Evidence: run
  224439 (outbox item of 2026-09-21).

## Changing Heimdall's own tools

* HEI-AM05: When fixing a fault in `tools/`, add a test to
  `tools/test_heimdall.py` that fails on the code before the fix. Evidence: the
  self-review of 2026-09-26.
* HEI-AM06: Before committing a change to `tools/score.py` or
  `tools/write_records.py`, rescore every stored run to a temporary file and
  compare it with that run's stored `scorecard.yaml`: outcomes, variance flags
  and baseline matches. This was done by hand in the self-review of 2026-09-26.
  It is deterministic, so it belongs in `tools/test_heimdall.py` as a test over
  `results/`; keep it here only until that test exists.
