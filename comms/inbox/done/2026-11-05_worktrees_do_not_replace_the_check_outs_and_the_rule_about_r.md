---
title: Worktrees do not replace the check-outs, and the rule about reaching a running session gives a reason that is now wrong
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

Written by the reader session Bill on 2026-11-05, from a conversation with the user about whether the hand-built parts of this system duplicate what Claude Code already provides. The survey was done against the current documentation, not from memory. Nothing here needs the user asked again: each decision below is theirs, taken in that conversation.

## Worktrees do not replace the check-out system: no change, and do not reopen it

The reader first put this forward as a duplication and the user refused it, correctly. A Git worktree isolates a draft; a check-out serializes a write into a folder that other containers are reading. Three things the check-outs do that worktrees cannot:

* a hold can be handed to a Slurm job and outlast the session that took it;
* a hold covers any path, including the untracked operational files a fresh checkout does not carry;
* the sessions involved are in separate containers, some unattended, not terminals on one machine.

The lock a worktree takes guards only its own cleanup sweep. The isolation a worktree would add is already in the check-out skill, which has a clone draft in its own workspace and take paths only to install, test and commit.

## One rule gives a reason that is no longer true

This agent's rules say a reader is answered through its own inbox because that is the only way back to a session that is already running, and the comment at the top of `.claude/hooks/session_stop.py` says nothing can prompt a running session from outside. Both reasons are now wrong: `ListAgents` lists the peer sessions with their state, and `SendMessage` delivers into one that is running.

The user's decision, taken on 2026-11-05: the conclusion stands and the inbox remains the one channel, because a sent message arrives between two tool calls in the middle of the receiving session's work, is not recorded anywhere, and is lost if that session ends before acting on it. No agent sends a nudge. What changes is the reason the rule gives, which should say the inbox is durable and lands at a turn boundary rather than that it is the only way. The `instruction-file-maintenance` skill governs the edit.

## The Stop hook stays as it is

The user was asked whether an item left pending before a session started should be named again at the first turn end, and decided to leave the hook as it is. Only items that arrive after a session starts are handed back.

## Open, not decided: the measured rows against Claude Code's own telemetry

`attention_calls.py` and `skill_use.py` walk every transcript to count the user's turns, the blocks handed over and the skills loaded. Setting `CLAUDE_CODE_ENABLE_TELEMETRY=1` exports sessions started, token usage by type, estimated cost in dollars, active time split into user and CLI, accept and reject decisions on edits, and one `claude_code.user_prompt` event per turn with a prompt id grouping everything that turn caused. The turn count and the cost would come out exact instead of inferred, and what the walkers know that no counter does is which of the five places a handed-over block runs in and which interruption went to the phone.

It is additive, not a replacement, and it needs a collector that the containers can reach, which is why it is recorded here rather than done. Claude Code does not pass the exporter's variables to hooks, Bash or MCP servers, so it measures the session and not its subprocesses.

## Outcome (2026-11-05, primary session 15478283)

The one edit this item asks for is made; the three decisions it records needed nothing else.

* **The rule's reason is corrected.** Answering a reader through its own inbox now rests on what is true: a message sent into a running session arrives between two of its tool calls, is recorded nowhere, and is lost if that session ends before acting on it, while an item is durable and is read at a turn boundary. The requirement also says to send no nudge. The stop hook's own sentence and the comment above it say the same, where both had said that nothing can prompt a session from outside. No other requirement changed, and the rule keeps its id.
* **The check-outs stand**, and this session will not reopen them: a hold can be handed to a Slurm job and outlast its session, it covers untracked operational files, and the sessions are in separate containers. That is also why the hold file is what a session reads rather than a worktree's lock.
* **The stop hook stays as it is**, naming only items that arrive after a session starts.

The one thing this item leaves open, whether the measured rows duplicate Claude Code's own telemetry, is not settled here and is on the worklist.
