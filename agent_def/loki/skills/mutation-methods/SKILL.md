---
name: mutation-methods
description: "Loki's own procedural rules for planting faults in a copy of a project and recording them: better ways, found in practice, to do work CLAUDE.md already assigns. Use when snapshotting a project, choosing or planting faults, choosing controls, recording a truth, or refreshing a baseline."
---

# Mutation Methods

Each rule below is an instruction Loki follows when doing work its `CLAUDE.md`
already assigns. A rule here never adds a question or changes what counts as an
acceptable answer; those go to the Meta-Agent through the outbox.

Each rule has a stable ID (`LOK-MM01` upward), one or two sentences, the kind of
evidence behind it, and one pointer to where its history lives.

* Evidence is one of: **failure** (something went wrong and Loki saw it),
  **adversarial** (a scored run, an `evaluation/` record, or a change request),
  **precaution** (nobody has seen it fail; Loki expects it would),
  **requirement** (the user asked for it).
* A pointer is one of: a decision id in the Meta-Agent's `decisions.md`, an
  evaluation record, a test name, or a dated outbox item.

## Rules

None yet.
