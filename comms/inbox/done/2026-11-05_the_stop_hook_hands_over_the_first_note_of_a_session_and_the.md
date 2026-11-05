---
title: The stop hook hands over the first note of a session and then stops looking
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session Will, 2026-11-05, after the user asked whether this agent systematically checks their notes when it finishes, to see whether there is something else to carry on with. The answer is that it checks once per session and then stops checking. The drafts named below are in `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Will/workspace/drafts/`.

## What the hooks do today

* At a stop, four guards run, each through `block_once`: the user's notes, the inbox items whose files are newer than the session's start, the restart check, and the abandoned-work guard.
* `block_once` writes a marker named after the session and never fires again in it. So the first note is handed over and a note written after that is not, and the same holds for an inbox item that arrives after the first stop. The session ends with it unread, and nothing else mentions it: the session-start hook ran before it was written.
* Demonstrated rather than reasoned: with the hooks installed in a temporary workspace and a fixed session id, a first note stops the session, the same note does not stop it twice, and a second note written afterwards does not stop it at all.

## The change, drafted and checked

* `apply_stop_hook_later_arrivals.py` rewrites both guards in `tools/inbox.py` to use `block_new_message`, which is already in the same hook for the message check and blocks once per new content instead of once per session. The key is a digest of what the guard read, so each new note and each newly arrived item stops the session once and unchanged content stays quiet. The notes guard takes a cap of eight, which is what keeps a session that cannot deal with a note from being held by it.
* `test_stop_hook_later_arrivals.py` runs both scenarios against an unpatched copy of the tools and then against the patched copy: fourteen checks, all passing. The three that fail before the change are the gap itself, so the test is also the evidence.
* Apply it with `python3 apply_stop_hook_later_arrivals.py /workspace/tools`, which is idempotent and refuses to guess if the text has moved. Every agent's hook is rewritten at that agent's next start, which is what installs it.

## Two things to decide when installing it

* The patch edits the generator, so the requirement-level report that an instruction-file change owes the user does not apply here: no rule text changes, and `ARC-CM12` to `ARC-CM14` already say the note is read when the session would otherwise finish, which is what the change makes true of every note rather than the first.
* Once the ask channel is installed, an answer the user types reaches an agent at its next start. The same guard shape would hand over an answer that arrived while the session was working, which is the case the user's question is really about. Not drafted: it depends on the channel being installed first.

## Outcome (2026-11-05, primary session 15478283)

Installed as `b3f8f63`. The apply script ran against `/workspace/tools` and both guards now block through `block_new_message`, keyed by a digest of what each read, with the cap of eight on the notes guard. The script and its test are in `tools/` beside each other.

Two things about the test, which now reports every check as passing. The three checks that fail before the change are the gap itself, and they ran that way in this session before the script was applied: a note written later in the session was not handed over, nor was an item written after the first stop. Once the change is installed the test's copy of the live tools carries it, so those two scenarios would invert; they are reported as not applicable instead, which is a change to the test made here and not in the draft.

Nothing of the requirement-level report applies, as the item says: no rule text changed.

The case this leaves is the one the item names last: an answer the user types into the ask channel reaching a session that is already working. It waits on that channel being installed, which waits on the user's two answers.
