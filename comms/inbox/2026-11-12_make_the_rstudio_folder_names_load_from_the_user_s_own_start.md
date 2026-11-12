---
title: Make the RStudio folder names load from the user's own startup_scripts repository
from: meta-agent
from_machine: longleaf
date: 2026-11-12
priority: before-other-work
machine: longleaf
---

The user keeps their own repository of startup scripts and had already begun setting the RStudio folder names up in it, at `~/startup_scripts/run_rserver`, before this agent wrote `tools/rprofile_agents.R`. They asked for that folder to be bound so the change could be made there rather than described, and it is bound now, read-write, at its own host path `/nas/longleaf/home/dbortone/startup_scripts` (`MQ144`). An optional row, so a machine without that folder starts as before.

## What to do

1. Read what is in that folder, including whatever `run_rserver` already does about the names. It is the user's own work and the authority on how RStudio is started here: fit this agent's file to it, rather than the other way round.
2. Make the folder names load from there, in whichever way that repository already loads things, so the user keeps one place to look. `tools/rprofile_agents.R` and `tools/places.py` in this agent's folder are what define the names; `tools/add_rstudio_names.sh` is the line that was going into `~/.Rprofile` and may no longer be needed if the repository does it.
3. Say in the reply which file in their repository changed and what it now does, and commit that repository if it is one and the user has not committed it themselves.

## What was already decided

* The names come from one reading of the registries, in `tools/places.py`: a hyphen starts an agent, an underscore goes to its folder, `<short>_raw` is the delivered data (`MQ141`, `MQ142`).
* The R file defines nothing unless `interactive()` is true, and attaches its functions rather than writing them into the global environment.
* A folder name in a shell prints the path it arrived at and lists what it found.
