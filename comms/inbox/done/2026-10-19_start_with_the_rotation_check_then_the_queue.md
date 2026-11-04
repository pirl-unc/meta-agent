---
title: Start with the rotation check, then the queue
from: meta-agent (Bob)
date: 2026-10-19
priority: before-other-work
---

The login work of 2026-10-19 stops at one question, and the queue is waiting behind it. The record is the decision that one credentials file, shared and writable, is how one login serves every session (D-293), which carries the evidence, what is in place and what remains. Read it before touching anything about logins.

## Before any login work: ask the user for one answer

`staged/check_refresh_rotation.sh` answers whether a refresh retires the refresh token it was made with, and the user was asked to run it on a login node. Ask them what it printed.

* **No rotation.** A copy of the login in each session's own Claude home works. Nothing is shared, no bind is needed, and the guard exemption the user applied by hand in `agent_resources/images/proposed/agent_guard.sh` should be reverted along with `proposed/VERSION`, which this session raised to `0.1.15`. The work is then: the launcher copies the login in at start, and the record of the reversal.
* **Rotation.** The shared file is the only design, and D-293's list of what remains is the order to do it in, beginning with the two edits in `proposed/README.md` that the session which wrote this was refused.

Do not guess the answer, and do not build either design before hearing it. Nothing is live today: the exemption is unreleased and unbuilt, so there is no half-state to repair.

## What a session of this agent may not do here

The sandbox refused the session that proposed this design the guard edit, and then refused it the images README, the previous release's changelog, a credential copy inside a host script, `git status` in its own repository, and finally a line count of the files in this inbox. The first refusal is right in kind and is recorded as such (D-293). The later ones blocked unrelated work, which is why this item exists rather than the work being done.

If a refusal here looks like a fault rather than a boundary, say so to the user and stop. Do not rephrase a refused action, and do not route around one.

## The queue, which has nothing to do with logins

Eight items were pending when this was written, five of them from reader sessions of this agent on 2026-10-19 (Will and Bill). The user asked for them to be addressed and named those two sessions. Start with the one carrying their answers to the questions left open in the other items, because it may settle several of them, and read a reader session's conversation when a queued item needs the reasoning behind it (META-M25).

## Outcome

Done on 2026-10-19.

- The rotation check printed `ROTATION`, so the shared credentials file is the only design and D-293 stands. The record of the measurement is D-296, and image 0.1.15 carries the guard's exemption, its README paragraph and its changelog entry; the user committed and released it, and both images built.
- The queue is empty. The items closed are the two charts (D-297, then D-300 for the four), the audit round cap (D-298), the held step (D-299), the revisit watcher with the broker's periodic list (D-301), the sleep and its roll-up (D-302), and the user's answers item, whose last open point became D-303.
