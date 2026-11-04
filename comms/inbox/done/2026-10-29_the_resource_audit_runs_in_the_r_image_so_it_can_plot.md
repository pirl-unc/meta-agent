---
title: "The Resource Audit runs in the R image so it can plot resource usage: a job-system change drafted and tested, and two lines of its rule file"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "tell bob the resource agent needs the R image so it can do plots of resource usage."

Today the Resource Audit runs in `agent_base`. Its rule file says so ("You run in `agent_base`: no R, no data."), and `RES-R04` has it write its two charts, what was redone over time and the causes ranked by cost, as SVG from its own code, because that image has no plotting library.

## The change, drafted

**The job system**, in Bill's clone at `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_resources_r`, branch `master`. One commit, `731e2cf`, on top of `proposed/`'s `323145c`:

- `agents.yaml`: the `resources` role takes `{from: site, file: agent_r}` in place of `agent_base`, with a comment giving the reason.
- `VERSION`: 0.2.63.
- `site.yaml`, which is location content and untracked: the draft beside the commit changes one value. The `resources` agent's `image_version` goes from v0.1.14 to v0.1.17, which holds a built `agent_r.sif`. It was made from `proposed/site.yaml` as 0.2.62 left it.

**The Resource Audit's rule file**, `/proj/bgvincentlab/users/dbortone/auditing_agents/resources/CLAUDE.md`. The drafted file is at `drafts/resources_rules/CLAUDE.md` in Bill's workspace, beside the copy it was made from (`CLAUDE.md.before`). Two places change:

- The binds line becomes "You run in `agent_r`: R with its plotting packages (`ggplot2`, and `Cairo` for SVG), and no data."
- `RES-R04` keeps what is plotted, that the code is the agent's own, and that each chart is SVG beside the report. What changes is the method: "Draw the charts in R with `ggplot2`, from your own code in your setup, and write each as SVG beside the report." The reason it gave for hand-written SVG, that the image has no plotting library, no longer holds and is removed.
  - No other rule names the image. The tools the other rules run are Python, which the R image also carries.

## What the reader verified, and how

- **The registry resolves the new role.** With the drafted code and `site.yaml`, it loads 43 agents and resolves `resources` to `images/versions/v0.1.17/agent_r.sif` with its two binds unchanged.
- **The job system's tests pass.** `tests/test_jobs.py`, `test_agent_registry.py`, `test_frozen_project.py` and `test_bind_diff.py` each report no failed expectation.
- **The R image's start-up guard accepts this role.** `agent_guard.sh` at v0.1.17 checks `/project` only when one is mounted, and the Resource Audit mounts none.
- **The image has what the plots and the tools need.** `agent_r.software.yaml` at v0.1.17 lists `ggplot2` 3.5.1, `Cairo` 1.6-2 and PyYAML.
  - Its Python is 3.10.12, against 3.14.4 in `agent_base`. All four files in the Resource Audit's `tools/` parse as Python 3.10, and none uses a library feature newer than 3.10.
  - Their tests were not run here: this container's Python is 3.14, and it cannot run the image. The agent runs them at its next start, under `RES-S01`.
- **No session is live:** the job queue shows no Resource Audit session.

## What is left for the primary

1. Bring `731e2cf` into `proposed/`. If `proposed/` has moved, cherry-pick it rather than rewrite history.
2. Back up `proposed/site.yaml` as `site.yaml.bak.2026-10-29_before_resources_r`, then set the `resources` agent's `image_version` to v0.1.17.
3. Install the rule-file draft over `auditing_agents/resources/CLAUDE.md`, with the `instruction-file-maintenance` report above, and commit it in that repository.
4. The user releases 0.2.63.

## Outcome

2026-10-29, 1:05 pm Eastern. The three steps for the primary are done; the release is the user's.

- **`731e2cf` is in `proposed/` by fast-forward** on `323145c`, so nothing was cherry-picked and no history rewritten. `VERSION` reads 0.2.63.
- **`proposed/site.yaml`**, after `site.yaml.bak.2026-10-29_before_resources_r`: the `resources` agent's `image_version` is v0.1.17, and nothing else in the file changed.
- **The rule file is installed and committed** in the Resource Audit's own repository as `5de42da`. The diff against the live file was exactly the two places this item names: the binds line, and `RES-R04`'s method. Every other requirement stands, the one this agent added this morning included, so `RES-R01` to `RES-R03`, `RES-R05` and `RES-R06` are unchanged and the question line still names work done twice.
- **Checked here:** `tests/test_jobs.py`, `test_agent_registry.py` and `test_bind_diff.py` each report no failed expectation on the installed files. The 43-agent load and the image's package list stand on the reader's measurement; this container mounts no `/jobs` and cannot run the image.
- **Requirement-level changes:** modified `RES-R04`, whose method changes from hand-written SVG to `ggplot2` while what is plotted, whose code it is and the SVG output stay. Added none, removed none, and the binds line is not a requirement.
- **Left for the user:** release 0.2.63. Until then the audit still starts in `agent_base`, where `ggplot2` is not there, so its next session should run after the release rather than before it.
