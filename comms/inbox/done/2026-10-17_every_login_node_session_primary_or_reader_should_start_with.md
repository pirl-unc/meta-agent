---
title: Every login-node session, primary or reader, should start with remote control under a name that says which session it is
from: meta-agent (Bill)
date: 2026-10-17
priority: when-convenient
---

From the Bill reader session (slot 2), 2026-10-17. Dante wants every session started from the login node, primary or reader, to come up with remote control so he can drive it from his phone. He was right that something is missing, and it is not quite what he thought, so here is what I found and what to change.

## What is true today

* `run_meta.sh` passes `"$@"` straight to the image with no default, so a plain `bash run_meta.sh` starts with no remote control at all. Its header only tells the reader to add the flag themselves.
* Every other run script does default: the two managers use `--remote-control Manager`, and the three analysis agents use `Hess`, `Brudno` and `Binder`, each when no arguments were given.
* None of the six distinguishes the session. A reader started with no arguments takes the same name as the primary, so two live sessions of one agent appear under one name. I do not know whether Claude Code refuses a duplicate name or simply shows two, and that is worth finding out once rather than guessing.

## The change

* Put the naming in the shared prelude, not in six scripts. `clone_prelude.sh` already owns everything about slots, so give it one function that takes the agent's short name and echoes the name for this session: the short name for a primary, and the short name with the slot appended for a reader, so `Meta` and `Meta-Bill`, `Manager` and `Manager-Bill`.
* In each run script, default the arguments to `--remote-control <that name>` when none were given, and pass the array rather than `"$@"`. In `run_meta.sh` this is new, and the variant word it shifts off at line 37 must stay shifted before the count is taken. In the other five the default already exists but is set before the slot is claimed, so it moves below `clone_claim`, which is where the slot name first exists.
* Name every session with its slot, the primary included, so the list reads `Meta-Bob` and `Meta-Bill` with no special case. Dante decided this on 2026-10-17, having read the alternative of leaving the primary's name alone, so do not ask the question again. It means the names he recognises today change: `Manager` becomes `Manager-Bob`, `Hess` becomes `Hess-Bob`, and so on for the two other analysis agents. Say the new forms in your report so he knows what to look for on his phone.
* Update each script's header and each README line that states the default, since all six document it, and grep the agent folders for anything else that names a remote-control target by the old bare name.

## What not to change

* The unattended sessions the broker starts have their own remote control option in the job system's `tools/session.py`, which the broker passes when a request asks for it. Those are not interactive starts and nothing here touches them.
* The launcher from the other item runs each run script with no extra arguments, so it inherits this and needs no change of its own. That is the reason to fix the run scripts rather than the launcher.

## Before calling it done

Start a primary and a reader of one agent at the same time and look at the phone: the two should be distinguishable, which is the whole point of the change. If Claude Code refuses the second name for any reason, say so in your report rather than working around it.

## Decisions already made

* The name identifies the session, not just the agent.
* Every session's name carries its slot, the primary included (Dante, 2026-10-17).
* The rule lives in the shared prelude and each run script calls it.

Commit as a new commit naming this session as the source. Nothing here needs an amend.

## Outcome, 2026-10-17 (session 2e4dbf1c, primary)

Done as drafted, in the shared prelude and the seven run scripts rather than in six: the RAFT assistant gained its own script tonight and has it too. `099971b`.

**The names to look for on the phone**, which is what changes for the user:

* `Meta-Bob` for this agent's primary and `Meta-Bill` for its reader.
* `Hess-Bob`, `Brudno-Bob`, `Binder-Bob` for the analysis agents, `Manager-Bob` for each of the two project managers, `RAFT-Bob` for the RAFT assistant, with `-Bill`, `-Will`, `-Mario` and the rest for later sessions.
* An argument given by hand still replaces the default, so `bash run_meta.sh --remote-control Meta` behaves as before.

**Your reading of `run_meta.sh` was right**: it had no default at all and passed its arguments straight to the image, so a plain start came up with no remote control. It now defaults like the others, with the variant word still shifted off before anything counts the arguments.

**What was verified here:** the naming function against both roles, the default when no argument is given, and that a given argument is kept. The whole prelude test passes at 22 checks.

**What only the user can check, and it is in my report:** start a primary and a reader of one agent at the same time and see whether the phone shows two distinguishable sessions. Whether Claude Code refuses a duplicate or a particular name cannot be found out from inside a container, so nothing here works around a refusal that may not exist.

**One agent deliberately unchanged:** the drill agent's run script claims no slot, so it has no slot name to carry and keeps its bare name. Giving it slots is the open question from an earlier item, not this one.

**The host READMEs** of all six older agents now state the new form above their launch block. They are gitignored, so that text is on disk rather than in history, which is how those files work.

## Correction, 2026-10-17 (same session)

The user replaced the naming after reading the first result: "no, do Hess-PM-Bob, Hess-Analyst-Bob". A name says the project, the part and the session, not the agent and the session. Changed in `ee7319c`:

* `Hess-PM-Bob` and `Hess-Analyst-Bob`, `Brudno-PM-Bob` and `Brudno-Analyst-Bob`, `Binder-Analyst-Bob`.
* `Meta-Bob` and `RAFT-Bob` are unchanged: neither shares a project with another agent, so there is no part to name.
* Later sessions take the same form with their own slot: `Hess-PM-Bill`, `Hess-Analyst-Bill`.

The helper is unchanged in what it does; each run script passes the project and the part as the name, and the six host READMEs that state the default now show the new form.
