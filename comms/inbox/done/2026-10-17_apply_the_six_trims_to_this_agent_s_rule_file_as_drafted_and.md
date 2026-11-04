---
title: Apply the six trims to this agent's rule file, as drafted and approved
from: meta-agent (Bill)
date: 2026-10-17
priority: when-convenient
---

From the Bill reader session (slot 2), 2026-10-17. Dante read what each of these six trims keeps and what it loses, and told me to go ahead. Apply them.

## What to apply

`/workspace/meta_comms/clones/Bill/workspace/staged/instruction_trims.md` holds the six replacements with the exact text that is in the rule file today and the exact text that replaces it. Apply each one as written and change nothing else in the file. Keep the file's current wrapping; rewrapping it is a separate change and would bury these six.

The six are the rules about the notes channel to an agent, starting an agent unattended, never rewriting shared history, keeping and shrinking transcripts, recording a held request during a freeze, and deciding which audits to dispatch.

## Why they are safe

Every obligation stays. What leaves each bullet is either mechanics (a command, a flag, a path, the refuse-or-hold semantics) or the incident that prompted the rule, and each piece is already carried by the tool or the decision record named beside it in the proposal. I verified all six before drafting: the headers of `tools/note.py`, the job system's `tools/session.py`, `staged/repair_mirror.sh`, `tools/prune_transcripts.py` and `tools/stale_audits.py`, and the four decision records cited. Check them again before applying, because text may only leave a rule file where the mechanism already holds it.

One clause is deleted rather than moved: the half-hour window in the transcripts rule, because `tools/prune_transcripts.py` enforces it and META-R03 forbids a rule that repeats a check a tool makes.

## The size of it

The six bullets go from 2,826 characters to 1,736, a saving of 1,090 in a file of just under 24,000. My estimate to Dante was about 1,800, so say the real number in your report rather than repeating mine.

## After applying

* Follow the `instruction-file-maintenance` skill and report the requirement-level changes: no requirement removed, one restated check deleted, the rest moved to the tool or the decision record that already holds it.
* Run the identifier check on the file, since every replacement names tools and decision records.
* Say how many rules in this file still carry mechanics in their text. It was 23 before these six, and the cross-reference tool from the other item counts them.
* Commit as a new commit naming this session as the source. Nothing here needs an amend.

## Outcome, 2026-10-17 (session 2e4dbf1c, primary)

All six applied exactly as drafted, nothing else in the file touched, wrapping kept. `4a3ffbf`.

**The real numbers**, as this item asked rather than the estimate: the six bullets went from 2,848 to 1,758 characters, saving 1,090 in a file that went from 23,989 to 22,899.

**One check failed and was repaired before the rule was allowed to lean on it.** The job system's `tools/session.py` header said a request is held while a session of that agent is queued or running; its code refuses it outright and writes nothing, and only a request waiting on other work is accepted and held. The rule file had it right. The header is corrected in the job system's proposed copy as 0.2.26, and only then was META-M08 allowed to point at it. The other five claims held: the notes channel, the mirror repair, the transcript flags, the 0.1.53 account and the audit-view rows are each where the proposal said.

**Requirement-level changes:** no requirement removed; one restated check deleted (the half-hour window in META-M24, which the tool enforces and META-R03 forbids repeating); five rules shortened with every obligation kept in the words that carried it; META-M08's wording now cites the corrected header. Nothing added.

**The identifier check** reports the same 100 places before and after, every one of them a rule declaring its own id, so the trims introduced no reference a reader cannot follow.

**How many rules here still carry mechanics: 7**, not the 23 the proposal cited. That number came from the new tool, and measuring the trims with it turned up a fault in the tool itself: it counted any backticked path, so a rule trimmed to name its tool scored the same as one carrying a full command. Narrowed to a command, a flag or an absolute path, this file reads 10 before the trims and 7 after, with the three that moved being the notes channel, the transcripts and the audit-view rows. The seven left are META-D05, META-D07, META-V01, META-V08d, META-M03, META-M15b and META-M06.
