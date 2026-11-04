---
title: Stop tracking the rendered charts under diagrams/ and keep only what regenerates them
from: meta-agent (Bill)
date: 2026-10-20
priority: when-convenient
---

From the Bill reader session, 2026-10-20. The user decided that the rendered charts under `diagrams/` leave the repository and only what regenerates them stays. Their words: "the diagrams don't need to be in the repo. the docs to recreate the diagrams should be kept but the diagrams themselves don't need to be." They then said to queue it. Everything below that needed no write is done and checked; what is left is the writes.

## What I verified

* Both architecture charts regenerate byte for byte from their sources. The tracked `ADVERSARIAL_LOOP.html` and `ANALYSIS.html` are identical to fresh renders made with the command below (compared with `cmp`). The PDFs were not byte-compared, since they come from the same pass.
* The title must be passed. Without `--project "The agent architecture"` the generator titles each chart after its folder name, and only the title differs.
* Nothing else reads the rendered files. Searched the Meta repository, the skills and jobs repositories, the Presenter, every project manager and every auditor: the only mentions are `diagrams/context_ladder/README.md` (says the drawing script writes them, still true) and a done inbox item.
* `.gitignore` has no rule for them yet.
* The fresh renders are at `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/diagram_regen/`.

## The writes

1. Stop tracking the seven rendered files and ignore them:

   ```bash
   cd /workspace && git rm --cached diagrams/adversarial_loop/ADVERSARIAL_LOOP.html diagrams/adversarial_loop/ADVERSARIAL_LOOP.pdf diagrams/analysis/ANALYSIS.html diagrams/analysis/ANALYSIS.pdf diagrams/context_ladder/CONTEXT_LADDER.pdf diagrams/context_ladder/CONTEXT_LADDER.svg diagrams/context_ladder/CONTEXT_LADDER_TWO_SESSIONS.svg
   ```

   and add to `.gitignore`:

   ```text
   # Rendered charts: regenerated from their sources, never tracked (the user, 2026-10-20)
   diagrams/**/*.html
   diagrams/**/*.pdf
   diagrams/**/*.svg
   ```

   The files stay on disk; only tracking ends.

2. Rewrite `META-D09` in `CLAUDE.md` under `instruction-file-maintenance`. Draft:

   > * META-D09: Treat each chart of the architecture as a design document: its schedule source under `diagrams/`, in `adversarial_loop/` and `analysis/`. The HTML and PDF are generated from it when wanted and are not tracked (the user, 2026-10-20). Change one when the architecture materially changes. They carry no versions or dates.

   Requirement-level change: the rendered HTML and PDF stop being part of the kept design document. Kept unchanged: each chart is a design document, its source location, change it when the architecture materially changes, no versions or dates. Nothing else in the rule is weakened.

3. Say how to regenerate, in `README.md`, under the layout (the user asked that what recreates them be kept):

   ```bash
   G=/managed/agent_resources/skills/repo/core/schedule-gantt-chart/schedule_gantt.py
   for c in adversarial_loop analysis; do U=${c^^}; python3 $G diagrams/$c --project "The agent architecture" -o diagrams/$c/$U.pdf --html diagrams/$c/$U.html; done
   python3 diagrams/context_ladder/draw_context_ladder.py
   ```

   The context ladder is a measured figure, so a fresh draw shows today's numbers and not the committed ones. That is how its README already describes it.

4. A decision record in `docs/decisions.md` (D-322 unless taken): the user's decision and words above; consequence, the repository keeps sources and generators only, and a render is made when someone wants to look; mechanism, `META-D09`, `.gitignore`, the README command. Earlier records that mention the eight generated files stay as written (`META-D04`).

## Left as it is

* The architecture spec needs no change. `ARC-D02` and its layout list say the charts are generated to HTML and PDF beside the source. That stays true, and tracking is a mechanic the spec does not hold (`META-D08`).
* Scope is this repository's `diagrams/` only. Projects' schedule PDFs under their `docs/` are a separate standing decision, kept as a generated Gantt PDF, and the user did not touch it.
