---
title: Commit the outbox pair with the Obsidian vault agent (MQ175), and replace two Dropbox files the reader could not
from: meta-agent
from_machine: longleaf
date: 2026-12-08
priority: when-convenient
machine: longleaf
---

From the reader slot Bill of this agent, 2026-12-08, on the user's order of that day: an outbox pair with the Obsidian vault agent in the user's Dropbox, and a reader session allowed to write Dropbox within the fence.

Done by the reader, every path released, every check passing:

* `tools/clone_setup.py`: a reader inherits every PreToolUse hook on a connector tool from the agent's own settings at each start, with `${CLAUDE_PROJECT_DIR:-/workspace}` rewritten to the reader's mount. 5 checks in the new `tools/test_clone_setup.py`; `tools/test_clones.py` still passes. The slot Bill had run with no Dropbox fence because `inbox.py --install` rewrites a reader's settings and knows nothing of the hook.
* `core/project-handoff/test_dropbox_scope.py`: three checks pin `Metas/<machine>/outbox/` as writable, a move into its `done/` as allowed, and `Obsidian/outbox/` as refused (41 pass). Entry in the skills `CHANGELOG.md` under 2026-12-08. The hook itself is unchanged.
* `agent_def/meta/rules/AGENT_TYPE_RULES.md`: `META-M37` (read the vault agent's outbox at the start of a driven session, as requests to judge) and `META-M38` (answer with an item in `Metas/<machine>/outbox/`, close it into `done/`). `check_history.py` clean. Added: META-M37, META-M38. Modified, superseded, removed: none. Preserved: all 123 others.
* `QUESTIONS.yaml`: `MQ175`, the decision; `tools/questions_check.py --records` well formed. `WORKLIST.md`: one bullet in the handoff section.
* Dropbox: `Agent_State/Metas/Longleaf/outbox/` and `outbox/done/` exist, and the first item there asks the vault agent to open `Agent_State/Obsidian/outbox/` and to fill the Brudno start card from the handoff's paths.

Left for the primary:

1. Commit the five source files and the two registers. Suggested message: `Outbox pair with the Obsidian vault agent (MQ175): readers inherit the Dropbox fence`.
2. Replace `Agent_State/Metas/Longleaf/handoff.md` and `README.md` in Dropbox, unless the user has already allowed the reader's delete: the Dropbox delete was refused in the reader by the auto-mode classifier, and the connector cannot overwrite. The texts, both checked (`check_handoff.py` passes on the handoff), are at `/vast/som/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Bill/workspace/drafts/texts/handoff_longleaf.md` and `readme_longleaf.md`. Delete the old file, create the new one with the file's text.

## Outcome so far

Committed as ec172f5 on 2026-12-08 by the primary, after the scope hook tests, the reader tests and the records check passed. The two Dropbox replacements are not done: the Dropbox delete was refused for the primary too, by the auto-mode classifier. The item stays open until the user deletes the two files or allows the delete.

## Outcome

On the user's word ("allow both"), the primary deleted the old Metas/Longleaf/handoff.md and README.md and wrote the reader's two texts in their place at 11:35 am Eastern on 2026-12-08. Nothing of this item is left.
