---
title: Install the analysis domain's README with the agent descriptions and the chart PNG, drafted by the reader Bill
from: meta-agent
from_machine: longleaf
date: 2026-12-10
priority: when-convenient
machine: longleaf
---

From the reader session Bill, 2026-12-10. The user asked for two things in the analysis domain's README (`analysis_agent_def/README.md`): a description of what each agent does, and the chart of the analysis flow displayed on GitHub. Both are drafted and checked here; what is left is the copy into `analysis_agent_def/`, which this session cannot write, and its commit.

**The drafts are in `/vast/som/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Bill/workspace/draft_analysis_readme/`.**

* `README.md`: the whole file, to replace `analysis_agent_def/README.md`. It keeps every section the old one had (the opening, "Layout", "A type folder", "The charts") and adds "How the work flows", which shows the chart, and "The agents", one entry per agent type with the question it answers, what it reads and writes, and what it is kept from. The "Layout" block gains `binfotron/`, which was on disk and not in the list, and names the PNG as the one tracked rendering. The one British spelling the old file had is now American. The entries were written from `meta/docs/agent_registry.md` and each type's rules file, and the style check passes on the file.
* `ANALYSIS.png`: the first page of the analysis chart at 150 dpi, 1860 by 1316 pixels, 190 KB, rendered from the schedule source as it is at `4c4cb13` of `analysis_agent_def`. It goes to `analysis_agent_def/shared_resources/diagrams/analysis/ANALYSIS.png`, which is where the README's image link points. No ignore rule covers `*.png`, so it is tracked as it is.

**What to do, in order.**

1. Copy `README.md` over `analysis_agent_def/README.md` and `ANALYSIS.png` into `analysis_agent_def/shared_resources/diagrams/analysis/`.
2. Rewrite the comment above the three `shared_resources/diagrams/**` lines of `analysis_agent_def/.gitignore` so it no longer says "never tracked": the PNG the README shows is tracked, the HTML, PDF and SVG are not, which is what the chart rule (`META-D09`) now says.
3. Commit `analysis_agent_def` with the `write-commit-message` skill. The user then pushes; GitHub renders the image from the relative path.

**Already done on the Meta side, by check-out, in commit `04a3779` on this machine.** The chart rule in the Meta type rules (`META-D09`) now names the PNG as the one tracked rendering, and the chart block in `meta/README.md` under "The charts" writes it (two lines added, `P=$D/analysis/ANALYSIS` and the `pdftoppm` line). Both files are shared across machines, so the user's next push carries them.

**Not settled here.** The chart's generator stamps "Generated <date>" in the top right corner of every page, and the chart rule (`META-D09`) says a chart carries no date. The stamp was there in the PDF before this item; on a tracked PNG it is now visible on GitHub and changes on every redraw. Whether the generator should leave it off is a change to the schedule-gantt-chart skill and is not asked for here.

## Outcome

2026-12-10: done by the primary. Bill's README.md and ANALYSIS.png are copied in, the ignore file's comment now names the PNG as the one tracked rendering, and analysis_agent_def is committed (98f9acb). The chart's generated-date stamp stays the open point the item names. The push is the user's.
