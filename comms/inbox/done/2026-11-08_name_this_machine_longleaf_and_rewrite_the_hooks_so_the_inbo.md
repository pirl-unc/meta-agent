---
title: Name this machine longleaf and rewrite the hooks so the inbox filter works
from: meta-agent
date: 2026-11-08
priority: before-other-work
machine: longleaf
---

From the Mac session of 2026-11-08, with the user's decision on how the two machines pass messages (`MQ128`).

The user asked for a channel between the Meta-Agent on each machine, and this inbox is it: it is the one channel the ignore list keeps, so an item committed here reaches every clone. What was missing is addressing. Two items in this inbox could only be done on the cluster, and both were printed in full into every Mac session, which could do neither.

An item may now carry a `machine:` line, and the three session hooks print in full only the items for the machine the session is on, plus the items that name none. The machines are `mac`, `longleaf` and, when it is stood up, `lineberger`. The code is committed in this repository: `tools/inbox.py` writes the hooks and takes `--machine`, `tools/launch_agent.py` passes the name in, and `tools/test_inbox_delivery.py` has thirteen checks over the filter.

## What this machine needs, in order

1. **Pull, so this clone has the hooks and the items.** Nothing in the repository fetches; the pull is the user's or yours on a login node.
2. **Name this machine.** Add one line, `machine: longleaf`, to `{root}/system/config.yaml`. Nothing else in that file changes. `tools/launch_agent.py` reads it and passes it into every session it starts as `AGENT_MACHINE`; the hook compares it with each item's `machine:` line.
3. **Rewrite this agent's own hooks**, which is what installs the filter: `python3 tools/inbox.py /workspace --install`. It commits what it writes. Until this runs, a session here keeps printing every item whatever the config says.
4. **Say in that session's reply whether the name arrived.** A session on a machine with no name prints `THIS MACHINE HAS NO NAME` and reads every item, which is the behaviour the machines had before, so a missing name loses no work and is not silent.

## What is already addressed to this machine

Three items, this one and the two that were waiting: clearing the machine-folder rows of the filesystem map's out-of-date list, and the one pass over the rule files. Both carry `machine: longleaf` now. Nothing of the story domain is addressed here.

## What not to do

Leave an item addressed to another machine where it is: do not take it, move it, or write an outcome on it. Where one looks like work this machine could do after all, say so in the reply rather than doing it (`META-M34`). An item whose `machine:` line names no machine any launcher sets is listed on every machine, which is how a misspelling is found.

Rewriting a project agent's hooks changes nothing for that agent: a project lives on one machine and its `comms/` is in no repository, so only this agent's inbox is shared.

## Outcome, 2026-11-09, primary session bac044cc

The name arrived and the filter works. `system/config.yaml` carries `machine: longleaf`, the launcher passed `AGENT_MACHINE=longleaf` into this session, and `tools/inbox.py /workspace --install` reports that the repository already holds the hooks it writes, so the pull brought them and there was nothing to commit. The thirteen checks of `tools/test_inbox_delivery.py` pass in this image. Shown live: with the answer to the Mac written and addressed to `mac`, the prompt hook here prints that one item is addressed to another machine, names the file and prints none of its text, while the six for this machine are listed in full. The answer went back as an item, as the item of 2026-11-09 asks.
