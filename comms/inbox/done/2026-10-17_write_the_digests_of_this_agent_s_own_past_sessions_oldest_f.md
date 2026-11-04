---
title: Write the digests of this agent's own past sessions, oldest first
from: meta-agent
date: 2026-10-17
priority: before-other-work
---

Write the digests of this agent's own past sessions. This is the backlog pass the user asked for on 2026-10-17; from then on the broker asks for it every three days, so this item exists once.

## What to do

* **Follow the `session-digest` skill**, now linked in this workspace.
* **The conversations are already copied out**, in `/claude_home/.claude/projects/-workspace/words/`, one file per session named `<date>_<session>.md`. Do not rewrite them.
* **Write `digests/<the same name>.md`** beside them, one page per session, citing the turn marks each statement came from.
* **Two digests already exist**, for 2026-10-13 and 2026-10-09. Read them first: they are the shape the user approved, including the section on what the session got wrong, which he asked to keep.
* **Run the check on everything you write**: `python3 .claude/skills/session-digest/check_digest.py --dir /claude_home/.claude/projects/-workspace/digests --repo /workspace --root /claude_home/.claude/projects/-workspace`.
* **Do as many as your context allows and stop.** Say in your report how many you wrote and how many are left. The next session takes the rest, and nothing is lost by stopping early.

## Decisions already made

* **Oldest first**, so the sessions nobody remembers get a page before the recent ones. The 29 shortest are already written, on 2026-10-17: 33 of 79 are done and the 46 left are the long ones, 4.5 MB of conversation in all.
* **No transcript is pruned or archived in this session.** That is a separate act and it is not commissioned yet.
* **Nothing else changes**: no repository file, no document, no inbox item to another agent. If a digest turns up something that needs action, say so in your report rather than acting on it.
* **A digest that cannot establish something from the conversation alone says so**, rather than filling it in from the repository as it stands today.

## Progress, 2026-10-17 (session 2e4dbf1c)

30 digests written, oldest first: every session from 2026-09-17 through 2026-10-03. 63 of 79 sessions now have a digest.

**Left for the next session**, 12 eligible, oldest first: 2026-10-06 (50d4cb3c, 98efe42c), 2026-10-07 (136daf86, bc16d851), 2026-10-08 (1ef46397, 3e530c92), 2026-10-10 (45e2d681), 2026-10-11 (7e30ce13), 2026-10-12 (33d67112, db2cdc98), 2026-10-14 (600e0138, 647f6624).

**Not yet eligible** under SDG-W10, which digests a session once it is three days old: 2026-10-15 (681bad06, bce5c3ac, ea4282b0) and 2026-10-16 (4197250d). They become eligible on 2026-10-18 and 2026-10-19.

**What the writing turned up**, reported rather than acted on, as this item asks:

* Several conversations carry long pasted skill texts as "user" turns, which is the harness pasting a skill rather than anything the user wrote. Each digest says so where it happens, so a reader does not mistake a skill for an instruction.
* The check passes on all 63 digests. Two conventions held throughout: no commit SHA is cited unless it resolves in this repository, and a decision id is cited only where `docs/decisions.md` has it.
* Nothing in the 30 sessions turned up a defect that is still open and unrecorded. The one thing worth a later look is how often an audit was staled by an edit to prose it never reads: it is named in the digests of 2026-09-25 (000b075b, per-audit staleness) and 2026-10-01 (53411982), and the per-audit fix was drafted and held for a release.

## Outcome, 2026-10-17 (session 2e4dbf1c)

The backlog is written. 75 of the 79 sessions have a digest, and the four without one are younger than three days (SDG-W10): 2026-10-15 (681bad06, bce5c3ac, ea4282b0) become eligible on 2026-10-18, and 2026-10-16 (4197250d) on 2026-10-19. They belong to the recurring request, not to this item.

**This session wrote 42 in two passes**, oldest first: every session from 2026-09-17 through 2026-10-14. `check_digest.py` passes on all 75: every turn mark resolves in its words file, every decision id is a heading in `docs/decisions.md`, every backticked path exists, and no commit is cited that does not resolve in this repository.

**What the second pass turned up**, reported rather than acted on:

* **A digest's front matter must take the session id from the words file's first line.** One digest in this pass was written with an id that did not exist, and it was caught by comparing every digest's `session:` field with its words file. The 33 digests written before this session carry the short id instead of the full one, which is a difference in style rather than an error, and they were left as they are.
* **Nothing in the 42 sessions is an open defect that no record holds.** The costs that recur are already recorded: resolutions that reach an agent only through its inbox (D-162), an item closed while its work was unstarted (D-144), and a script written for the host but exercised only in the image (D-158, D-163).
* **The same correction appears in several sessions**: a reply that reports machinery instead of what finished work means, and bullets whose top line is a label rather than the finding. Both are now rules in the shared `communication-style` skill (COM-K12 to COM-K16), so the digests are evidence that the rules were earned rather than invented.
