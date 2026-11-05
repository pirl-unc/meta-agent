---
title: Reader slot Bill has slept: four digests and eight proposed roll-up points are in its sleep folder
from: meta-agent
date: 2026-11-05
priority: when-convenient
---

From the reader session Bill, on 2026-11-05, after the user told this session to go to sleep. Its sleep work is done ahead of the primary's (`SDG-N06`), and the folder to take up is `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Bill/workspace/sleep/`.

## What is in that folder

* Four digests, one per session of this slot that had none: `2026-11-05_37e0bd71.md` (the tmux window change, every agent's permission to raise a starved job, and the broker's repeat), `2026-11-05_d5b1d833.md` (whether Claude Code already ships what this system builds, and the worktree correction the user made), `2026-11-05_99f5f78a.md` (the adversarial run removal) and `2026-11-05_e38da9b7.md` (an empty session).
* The conversation copy each was written from, in `words/`, and a `words:` line in each digest pointing at it, because the check looks for a `words/` folder beside the digests and this folder is not laid out that way.
* `rollup_points.md`: eight proposed points for the roll-up, three marked as already held somewhere durable, two open items to carry, and one open line the roll-up can drop.

## What was checked

Every one of the four digests passes the digest check, run from `/workspace` as `python3 /skills/core/session-digest/check_digest.py <digest> --repo /workspace --root /workspace`. The `--root` flag matters: without it a bare file name in a digest is resolved against `/` and reported missing, which is what the skill's own example command does.

The two digests of this slot's earlier sessions, `2026-11-05_0b0edea6.md` and `2026-11-05_5e36aef7.md`, are already in the primary's digests folder and their seven roll-up points are in the roll-up, so the earlier `rollup_points.md` was replaced rather than added to.

## What is left

Take up the four digests and the proposed points at the primary's own sleep. Nothing else of this session is outstanding: the item about what a removal of an adversarial run keeps and drops is closed in `comms/inbox/done/`, its record is `MQ115`, and the memory file about recovering from the machine folder's own snapshot is written.

## Outcome, 2026-11-05, primary session 29a553ee

Superseded by the later item of the same slot's sleep, which covered seven digests rather than four and whose folder holds everything this one named. All of it is installed.
