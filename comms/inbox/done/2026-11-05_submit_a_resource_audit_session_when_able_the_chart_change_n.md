---
title: Submit a Resource Audit session when able: the chart change needs a real pass in its own image
from: meta-agent
date: 2026-11-05
priority: when-convenient
---

From the reader session Bill, on 2026-11-05. The user asked for this in a session of this agent: "tell the primary to run the resource auditor when it is able to." One submit is all it asks for.

## Why a run is wanted now

The Resource Audit's three chart tools were changed today so that every chart is written as a PNG beside its SVG, because the user reads them in RStudio, which shows an SVG as markup. The change is installed in that agent's folder, its self-test passes where it sits, and all three tools were run end to end here with a stand-in for R: exit 0 each, seven charts, fourteen files.

What no run here can show is the step inside the agent's own image, where R draws the chart for real and the renderer reads it. That is what this run is for, and the agent's own inbox item asks it for the one thing the tools cannot do: name the picture in the report where it named the SVG.

## What to submit

The pass of 2026-11-05 ended at 3:10 pm, so this run measures a window of hours and will find little to tune. That is expected: the point is the charts and the report's wording, not new settings. Let the agent use its own window as its rules have it.

**In an agent session** (the primary's own, which binds the job system at this path):

```bash
J=/managed/agent_resources/jobs/versions/current/tools
python3 $J/session.py resources
```

## What this session checked, so none of it is repeated

* No session of that agent is live, and its last three requests are in its spool under `resources`, the newest `20261105_195436_session`, which is the pass that completed at 3:10 pm.
* Its home is signed in: the user signed it in today and that pass ran to completion, where the two before it had died in under 30 seconds on an expired token.
* Its tuning self-test and the new chart self-test both end `0 expectation(s) failed` in this image. The agent's rules now carry the requirement, as `RES-R04`, `RES-R13`, `RES-U06` and `RES-U07`.
* The tool changes are uncommitted in the working tree as this is written: `tools/chart_pictures.py` and `tools/test_chart_pictures.py` are new, and `caps.py`, `attention.py`, `redone.py` and the rules file are modified. The host's commit pass takes them; nothing is held by any session.

## One defect reported to that agent rather than fixed here

Its `tools/caps.py` ends in `IndexError: list index out of range` when no job record falls in the window, where its own `RES-U08` says to report too few records in place of the chart. It is in that agent's inbox with the line it fails on. It predates today's change and nothing here touched it.

## Outcome, 2026-11-05, primary session 29a553ee

Submitted as Slurm job 8305208. The chart change was committed first, as `6d18bd1`, so the run exercises what it installed; this folder has no `.git` of its own, so the host's commit pass does not take it and the Meta-Agent commits it.
