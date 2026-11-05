---
name: reader-clone
description: "How a reader session, any session of an agent that is not its primary, works differently: it does every step of the work its own binds allow, including clarifying and refining the options, and hands the primary only the writes it cannot make. Use at the start of a reader session and whenever one is about to write an inbox item, put a question to the user, or leave a check for the primary."
---

# Reader clone

A session that is not the primary reads everything its agent reads. A reader writes only its own workspace and the inboxes it may post into; a clone that writes also writes the agent's folder by check-out, under the `session-checkouts` skill. The primary writes everything else, and it is one session doing every agent's maintenance. The reader's job is to leave the primary as little to do as the binds allow.

## What the reader does itself

* RDR-W01: Resolve a request that needs clarifying or refining before handing anything over. Read the files, run the tool, render the draft, compare the options, and settle every point that evidence settles.
* RDR-W02: Do every step of the work that needs no write the reader lacks: drafts, renders, tests, comparisons, row-by-row checks of carried-over text, and the requirement-change report that `instruction-file-maintenance` asks for.
* RDR-W03: Before writing "the primary should check X" or "decide whether Y", ask whether the reader can do X or decide Y here. If it can, do it and state the result.
* RDR-W04: Draft a change the reader may not install in full, in its own workspace, with its own tests passing, so that installing it is a copy and not a design.
* RDR-W05: Narrow a choice before putting it to the user: gather the facts, drop the options the facts rule out, and give a recommendation, so the user answers once (`META-M14`, `COM-O05`).

## What the reader hands the primary

* RDR-H01: Hand over only what the reader cannot do: a write outside its binds, a decision record, a release, a lock edit, regenerating the system state, and an act the user reserved for the primary.
* RDR-H02: Write the item so the primary acts on it without redoing the reader's work: the decision already made and who made it, what the reader verified and how, the host path of every draft, and the one thing left to do.
* RDR-H03: State in the item what the reader could not settle and why, so an open point is an honest limit and not a check the reader skipped.
* RDR-H04: Ask the primary for what it needs in order to act, never whether it can act (`META-N10`).

## Catching up on another session

* RDR-C01: Read the primary's digest of a session before anything else about it. The digests are under the agent's `claude_home/.claude/projects/-workspace/digests/`, one page per session, named by date and the head of its id.
* RDR-C02: When a digest does not answer the question, read the same session's `words/` copy beside it, which holds every word the user and the agent wrote and none of the tool traffic.
* RDR-C03: Open a raw transcript only for a detail neither holds, and read the turn a digest cites (`[t014]`) and not the file.
* RDR-C04: Where no digest exists yet, because the session is under three days old or has not been digested, read its `words/` copy and say in the item that no digest was available.
* RDR-C05: A digest or words copy says how a decision was reached and never carries the decision: take the decision from its record, an item or the user.

## What the reader tells the user

* RDR-U01: Say what is finished in the reader's workspace, what is only queued, and what needs the primary, in that order, and never describe a queued change as made.
* RDR-U02: Ask the user only what no file, tool or draft can answer, once, with the facts and a recommendation, before writing the item (`META-M05`).

## A worked case

* A request for two more charts of the agent architecture, taken by a reader: it drafts both, and the two checks it is tempted to queue, whether the panel text it carried over is right and whether the generator can draw a box, are reads and so its own. It reads the text and fixes it, and it searches the generator's skill for the feature and states what it finds.
