---
title: Bind the user's scratch folder to the CDR3 analyst, in place of the one subfolder
from: meta-agent
from_machine: longleaf
date: 2026-11-25
priority: before-other-work
machine: longleaf
---

From the reader session Bill, 2026-11-25. The user asked for the CDR3 analyst to get every binding it needs in their scratch folder, `BCR_CRSV892` among them. The change is drafted in full and installing it is three copies; this session was refused the write to `/workspace/agent_registry.yaml` by the harness, and the project's registry and rules are read-only to it.

**The draft is at `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Bill/workspace/draft/cdr3_scratch_bind.md`.** It holds the exact replacement text for each of the three files, with the reasoning and what it gives up.

**The row binds the folder, not a subfolder.** `/proj/bgvincentlab/users/dbortone/scratch` read-only in place of `/proj/bgvincentlab/users/dbortone/scratch/hmmer_fasttree`, in the analysis agent's row of the CDR3 project's registry and in the `meta` row of `/workspace/agent_registry.yaml`. The user adds folders to that scratch folder as they find what the earlier chain needs: `BCR` and `PanImmune_Trees` on 2026-11-25 by the analyst's outbox item, `BCR_CRSV892` by the user's instruction today. A row per subfolder is one edit and one restart each time, and a read-only row whose folder is absent stops every start of the agent that gets it, so the exact names have to be right; the folder itself needs no name and no further edit.

**Why the Meta-Agent's own row widens too.** No session of this agent can read the user's scratch folder: its row binds the one subfolder, so the siblings are invisible. This agent writes the rows that reach them and cannot name a folder it cannot see, which is why the folder's contents are unverified here and why the draft's project rule states nothing about what `BCR_CRSV892` holds.

**What is still owed after the copies, each named in the draft's last section:** the user restarts the live CDR3 analysis session, the project manager and the analysis agent are told through their inboxes, the analyst's outbox item asking for the two folders is resolved, and the user's choice of the folder over a row per subfolder gets a decision record whose number is taken after a pull (`META-D16`). The two registry comments name it as the user's of 2026-11-25 and want the record's id once it has one.

**What this session could not settle.** Whether `BCR_CRSV892` is in that scratch folder now and what it holds: unreadable from here, and the folder bind makes the answer not matter for the row. The analysis agent reads it at its next start and closes its own ask on where the grouping script is (`cdr3-1`).

## Outcome

Done on 2026-11-25. All three edits are installed, with the decision recorded as `MQ164` and its id written into both registry comments and into the project rule, so nothing of the draft's last section is left owed here:

* The CDR3 project's registry binds `/proj/bgvincentlab/users/dbortone/scratch` read-only in the analysis agent's row, in place of the `hmmer_fasttree` row. `launch_agent.py --print-binds` for that agent resolves the new row.
* `/workspace/agent_registry.yaml` binds the same folder read-only and optional in the `meta` row. This session keeps the old bind, because a container's binds are fixed when it starts.
* `CDR-D05` describes the scratch folder, says what `hmmer_fasttree` holds and what it does not, and tells each step to read the folder as it stands and record which file it used and which folder it came from. It states nothing about what the user has placed there, which the draft's text would have: no session here can read it.
* The CDR3 project manager has the row and the correction that the earlier answer about `BCR` and `PanImmune_Trees` is overtaken; the reader session Bill has an item saying the draft is installed and where it was changed.

Left to the user: ending and restarting the CDR3 analysis session, which is the only way that agent picks up the row. No analysis session of that project was live when this was installed.
