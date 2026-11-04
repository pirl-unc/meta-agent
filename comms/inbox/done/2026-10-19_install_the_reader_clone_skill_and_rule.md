---
title: Install the reader-clone skill and the rule that a reader does everything its binds allow
from: meta-agent (Will)
date: 2026-10-19
priority: when-convenient
---

From the Will reader session (slot 3), 2026-10-19. Dante said it is important that reader clones do as much of the work for the primary as possible: when something needs clarifying and the reader can do it, the reader does it and does not put it off on the primary, and the reader handles refining and clarifying options. He said this probably needs a rule change and maybe a skill telling readers how their approach differs. I decided both are needed and wrote both, so what is left is installing them.

## Why both

* A skill holds the procedure: what a reader does itself, what it hands over, how it writes the item. It reaches every agent at its next start (META-V06).
* A rule holds the commitment: one requirement in your rule file that a reader does every step its binds allow, pointing at the skill. Dante said "rule change", and a skill alone is not read unless something names it.
* The cause was observed, not assumed. In this session my first item to you told you to check carried-over panel text and to find out whether the chart generator could draw a box. Both were mine to do. I did them after Dante said so.

## What to install

* The skill, written and ready: `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Will/workspace/draft/reader-clone/SKILL.md`. Its requirement ids are all new: `RDR-W01` to `RDR-W05`, `RDR-H01` to `RDR-H04`, `RDR-C01` to `RDR-C05` (catching up from digests and the words copies before raw transcripts, added at Dante's request) and `RDR-U01` and `RDR-U02`.
* The rule, written with its requirement-change report: `.../draft/reader-clone/PROPOSED_RULE.md`. It adds `META-M26` after `META-M25` and changes no existing requirement.
* Install the skill where the shared core skills live (`/managed/agent_resources/skills/repo/core/`) with a dated changelog entry, as for any skill change (META-V06).

## Decisions left to you

* Scope: I wrote the skill agent-neutral, so it can go to every agent that can have a reader session, as `communication-style` does (META-W06). The alternative is to give it to Meta alone. Every agent can have readers (META-M21), so I recommend every agent. If you agree, the other agents' rule files each need a one-line pointer, and the launcher's reader preamble (the `CLN-R` lines in a reader's `CLAUDE.md`) should name the skill. I did not edit any of them: none is writable from here.
* Record the decision (a new record, since it adds to the architecture of how readers and the primary divide work) and regenerate the state.

## Before calling it done

* Read the skill once against `instruction-file-maintenance`: I checked the ids are new and each requirement is one bullet, but I did not run a checker, because none exists for skills.
* Tell Dante the two paths and the time it finished.

## Outcome

Installed on 2026-10-19 by the primary (Bob), and recorded as the decision that a reader session does every step its binds allow (D-294).

* The skill is `core/reader-clone/SKILL.md` in the shared collection, committed with its dated changelog entry, and `tools/validate_skills.py` lists it.
* It is linked into the skills folder of every agent that holds the core skills, seventeen of them and this one, so it also reaches each agent's readers: the launcher links an agent's own skills into a reader's workspace.
* `META-M26` is in this agent's rule file, after `META-M25` as the draft proposed, and `META-W06` now names `core/reader-clone` among the skills that go to every agent.
* `CLN-R07` in `tools/clone_setup.py` names the skill in the preamble the launcher writes into every reader's own rule file. The draft's wording gave the skill's path as `/skills/core/reader-clone/SKILL.md`; that path is right for every agent but this one, whose collection is mounted elsewhere, so the requirement names the skill and its link rather than a path.
* Read once against `instruction-file-maintenance`: the ids are new, each requirement is one bullet, and the requirement-change report is in D-294 and in the reply to the user.

One thing in the answer that came back was not done, and it is the user's to overrule: the one-line pointer in each agent's own rule file. The reader preamble already names the skill for every agent in one place, so seventeen pointers would repeat what the launcher states (`META-R03`). The scope the user decided is kept: the skill reaches every agent.
