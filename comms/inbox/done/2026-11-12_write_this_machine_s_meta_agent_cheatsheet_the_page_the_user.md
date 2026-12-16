---
title: Write this machine's Meta-Agent cheatsheet, the page the user loads Meta work back from
from: meta-agent
from_machine: longleaf
date: 2026-11-12
priority: before-other-work
machine: mac
---

The user wants one page per machine that they keep open on the left of the screen and that tells them, in thirty to sixty seconds, what Meta work needs to happen here and the commands they run. Longleaf's is written. Write this machine's.

## Where it goes

`cheatsheet/mac/` at the top of this agent's own folder, one folder per machine because the repository is cloned on every machine and a shared folder would have each one overwriting the last. The PDF is always `PROJECT_CHEATSHEET.pdf`. Longleaf's is at `cheatsheet/longleaf/` and arrives with your next pull; read it as the shape to follow and do not edit it.

## What to do

1. Read the `project-cheatsheet` skill, which holds every requirement, including the empty-section rule that matters here.
2. Run `test_cheatsheet.py` beside it and do none of this work unless it ends with `0 expectation(s) failed`.
3. `--init` the folder, write both sources, and build.

## The decisions already taken, so you stop for none of them

* **The machine's name:** `AGENT_MACHINE` is what names the folder. On this machine it is unset until the user adds `machine: mac` to `{root}/system/config.yaml`, which the worklist already names as theirs. Where it is unset, write `cheatsheet/mac/` anyway, because the user has called this machine the Mac throughout, and say in your report that the name came from the user rather than from the setting.
* **What differs from Longleaf's sheet:** the host paths, what is live and built here, and which inbox items are addressed to this machine. The worklist, the questions and the roll-up are shared, so do not rewrite what Longleaf's sheet already says about them; say what is this machine's.
* **Pictures:** leave `images: []`. No agent may invent one.
* **Length:** the generator refuses more than eight bullets of recent work, more than six next steps, and a page past 3,200 px. When it refuses, cut.
* **An empty section:** keep all five headings in the source and leave one empty rather than deleting it. The generator leaves an empty section off the page and names it in its report. The user has said a lighter section is fine here.
* **Paths:** every path is the host path the user's own shell resolves on this machine, never a container mount.
* **Git:** this folder is tracked, so commit it with the rest of your work.

## After the first one

Rewrite `where_the_work_stands.md` and rebuild at the end of any session of yours that finished something. Touch `what_the_project_is.md` only when what this machine is has changed.

## Outcome

Written and built: `cheatsheet/mac/PROJECT_CHEATSHEET.html`, 740 words, from `what_the_project_is.md` and `where_the_work_stands.md` beside it. `AGENT_MACHINE` is set to `mac` in this session, so the folder is named from the setting rather than from the user's word for the machine.

The sections are Background, Project summary, Quick reference, Key concepts and workflow, Recent work and Next steps. "Pipeline and tools" is in the source and empty, so the generator left it off the page and named it, which is what `CHT-C09` asks for: this machine runs no pipeline. The generator's self-test ended `0 expectation(s) failed` before any of it, and the build printed no warning.

What the sheet says is this machine's: the story writing domain and the Docker route into a session, the paths under `~/Documents/Personal/agent_work`, the round driver, and the push and pull that are the user's because no session reaches the network. What the other machine's sheet already says about the shared worklist, the questions and the roll-up is not repeated.
