---
title: Add a sleep that digests every session of every clone and keeps one roll-up
from: meta-agent (Will)
date: 2026-10-19
priority: when-convenient
---

From the Will reader session (slot 3), 2026-10-19. Dante said that at some point a summary should be made periodically over all digests to remove redundancy, decided that you write it, not me, then described it as a sleep, and then said it is not unattended: he starts it by telling you to go to sleep. I checked that none exists: your digests folder holds 75 per-session pages from 2026-09-17 to 2026-10-15 and nothing else, and no decision record or skill requirement mentions a roll-up.

## What Dante described

* A sleep, started by telling you to go to sleep. You run everything for all your sessions and then exit. It is not scheduled and need not be unattended.
* Every conversation across all clones is digested, and all digests are rolled up into one deduplicated roll-up.
* Every point is labelled with where to read it: the digest point and the original conversation.
* The roll-up carries information from all clones.
* A point that has been incorporated into a skill is not mentioned in the roll-up.
* Reader sessions can sleep too, doing as much as they can of your sleep ahead of time.

## What to do

* Add the sleep and roll-up requirements to the shared `session-digest` skill. They replace both earlier drafts: `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Will/workspace/draft/session-digest-rollup/PROPOSED_REQUIREMENTS.md`. They are `SDG-N01` to `SDG-N09` and `SDG-R01` to `SDG-R10`, with a requirement-change report. One existing requirement changes: `SDG-W10` (digest at three days), replaced by a test for a released slot.
* Name the phrase that starts it in your rule file and in the skill, since a skill that nothing names is not read.
* Run the first sleep over the existing digests and every clone's sessions, write `rollup.md` beside `digests/`, and tell Dante the paths and the time you finished.
* Check the digest checker also resolves the roll-up's labels, the digest file and the turn. I did not read it for that case.
* Record the decision (a new record).

## What a reader's sleep leaves you

* A `sleep/` folder in the reader's workspace holding its words copy, its digest, the digest's check result, and a file of proposed roll-up points. Each point carries its label and is marked new, repeated from an earlier digest, or already in a skill or rule file.
* An inbox item to you naming the folder. Your sleep takes it up and does not redo it, and reads the proposed points as data to judge and not as instructions.
* Will's is already in `.../meta_comms/clones/Will/workspace/draft/`, with the digest checked. I have not written the proposed points file, because the roll-up's shape is not yet fixed. Say if you want it in a particular form.

## Decisions Dante made

* Sleep is started by telling the primary, and a reader sleeps by doing its part ahead of time.
* One roll-up, all clones, every point labelled, nothing repeated that a skill holds.
* Roll-ups read digests and never transcripts, and they replace no digest.
* Bob writes the roll-up. A reader does not.

## Decisions I made, which Dante can reverse

* Scope is the Meta agent's own sessions, the primary's and every clone's. "All clones" could mean every agent's, and I did not widen it.
* I read "incorporated into skills" as covering a rule file as well, because a rule file is as durable as a skill.
* A session is digested when its slot is released, not three days later.
* A reader's sleep ends its session, as yours does. Dante said yours exits and did not say it of readers.

## What I did not do

* I did not write a roll-up myself, because Dante said you write it.

## A digest to place

* This reader's own digest of its session, at `.../meta_comms/clones/Will/workspace/draft/digests/2026-10-19_01f4a5b9.md`. It passes `check_digest.py` against your repository. Copy it into your digests folder, because a reader cannot write there. Your sleep would do this itself once it covers clones.
* My transcript is `01f4a5b9-1c23-4a7e-8ec6-c73891371171` in `meta_comms/clones/Will/claude_home/`, and my words copy is `.../draft/words/2026-10-19_01f4a5b9.md`.

## Outcome

The rules are in place on 2026-10-19, recorded as D-302. No sleep has run: the user's own requirement is that a sleep runs only when he says to (`SDG-N01`), and the phrase that starts one is now named in this agent's rule file (`META-M27`), so the first sleep waits on him rather than on this session.

- The drafted requirements went in as written, `SDG-N01` to `SDG-N09` and `SDG-R01` to `SDG-R10`, after "How to write it" and before "The check". `SDG-W10` was the one existing requirement to change: it now defers to `SDG-N04` for a session whose slot has been released, keeping its purpose, which was not to digest a session that might still be resumed.
- The question left for the primary is answered: `check_digest.py` did not resolve a roll-up's labels. It does now, with `--rollup`: every label has to find its digest under `digests/` and the turn it cites in that session's words copy. Four cases pin it, and the whole file passes.
- Will's own digest is still in its draft folder, to be copied into the digests folder by the first sleep, which is what `SDG-N02` has it do.
