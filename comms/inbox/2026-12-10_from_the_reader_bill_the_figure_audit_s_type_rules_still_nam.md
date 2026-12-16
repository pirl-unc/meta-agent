---
title: From the reader Bill: the figure audit's type rules still name figure.png, and no tool assigns a project's question ids
from: meta-agent
from_machine: longleaf
date: 2026-12-10
priority: when-convenient
machine: longleaf
---

From the reader session Bill, which took the user's request to handle the setups the Hess project waits on. Done here: the Dropbox scope test fix (commit `040f247`), three items to the Hess manager (its input links, the guard test, and where each forwarded item stands), the reference-builds ask, and the user's two login-node commands. Two writes are outside this session's binds.

**The Figure Rendering Audit's type rules still name `figure.png` twice**, in `analysis_agent_def/figure_fidelity/rules/AGENT_TYPE_RULES.md`: the question line (line 9, "Does the picture in `figure.png` faithfully show...") and `FIG-M02` (line 53, "`figure_result.Result` verifies `figure.png` against the manifest's `outputs`"). The library has read the first `.png` in `outputs[]` since commit `9972a07` of 2026-11-11, so the two sentences describe a file the Hess project no longer has. Change under `instruction-file-maintenance`: the requirement stands, and the words become "the rendered image the manifest names" in both places. No other file of that type's folder names it except the `figure_pixels.py` usage example, which is an example and may stay.

**No tool assigns a project's question ids, and the contract does not say how.** The Hess analysis agent reused `Q37` after the first `Q37` had moved from `QUESTIONS.yaml` to `DECISIONS.yaml`, and asked for the generator to read both files. Checked today: none of the contract's `tools/*.py` reads either file, and no page under `contract/` names how the next id is taken. The fix that fits `META-R04` is a check in `validate_project.py` that no id in `docs/DECISIONS.yaml` also heads a question in `docs/QUESTIONS.yaml`, and one sentence in the contract's documents page that the next id is one above the highest id in both files. The Hess manager has decided that the second `Q37` is not renumbered, and its records flag the collision.

Nothing of either waits on the user. The Hess manager's status item tells it both are with you.
