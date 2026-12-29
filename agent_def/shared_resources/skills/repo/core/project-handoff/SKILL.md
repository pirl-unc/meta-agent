---
name: project-handoff
description: "The handoff.md snapshot a project manager keeps at the project root: its exact shape, what counts as done, what never goes in, and the checker that refuses a draft that breaks the rules. Use when writing or changing handoff.md, at the end of every working session, and when anything done, decided or blocked changes."
---

# Project handoff

One file, `handoff.md`, at the project root. It syncs into the user's own notes, where it is the only view they have of the project between sessions, so it is written for a reader who was not there and it is current or it is harmful: the user acts on what it says.

## The file

* HND-F01: Keep `handoff.md` at the project root. It is a snapshot, not a log: overwrite it in place and keep it under 15 lines.
* HND-F02: Only the project manager writes it. Workers, auditors and clones report to the manager and never write this file.
* HND-F03: Write it at the end of every working session, and at once when anything under `done`, `decided` or `blocked` changes. A stale handoff is worse than none, because the user acts on it.
* HND-F04: Where the file is bound read-write into the session on its own, rewrite it only with a write that truncates it in place: a shell redirect, or a script that opens the path for writing. An editing tool and `sed -i` write a new file and rename it over the old one, which breaks the bind: the session sees the change and nothing of it reaches the project root. The launcher names every such file at the start of a session.

## The shape, exactly this and nothing added

```markdown
---
project: <name>        # must match the user's vault initiative folder for this project
as_of: YYYYMMDD
---
done:      # since the last handoff, in task terms
decided:   # choices made, one line each, with the reason
blocked:   # what is needed, from whom
next:      # the next substantive step, and whether it is mine or yours
paths:     # the 2-4 paths or commands a human needs to resume
```

* HND-S01: Fill `project:` with the vault initiative folder name the project's rules record, which the user sets; it is not always the repository's own name.
* HND-S02: Write `as_of:` as YYYYMMDD, the day the snapshot is written.
* HND-S03: Keep the five sections, in this order, and add none.
* HND-S04: Write `next:` so each entry says whose the step is: the manager's own ("mine") or the user's ("yours").
* HND-S05: Give under `paths:` the 2 to 4 paths or commands a person needs to resume, as host paths a person's own shell resolves.

## What counts as done

* HND-D01: A `done` entry is one of exactly three things: a named task finished, a decision recorded, or a blocker removed. What cannot be stated in one of those three forms is not done and does not go in the file.
* HND-D02: Where `TASKS.md` exists at the project root, phrase done entries against its task names.
* HND-D03: Where nothing substantive finished, write `done: nothing substantive` and say under `next` what is still being worked on.

## What never goes in

* HND-N01: Write no activity: line counts, commit counts, number of files touched, pins, images, plots produced, "generated", "refactored", "cleaned up", tool or model names, time spent. These are activity, not progress, and the reader cannot act on any of them.

## The check

* HND-C01: Before writing the file, read the draft as the user will: could a reader of only this file know what is finished, what to decide, what is stuck, and what to do first tomorrow? If not, it is not ready.
* HND-C02: Run the checker on the draft and write nothing it reports.
* HND-C03: Where the domain has an editor agent, the editor reads the draft before it is written and rejects anything that breaks these rules: not task terms, counts, more than one entry for the same thing, a vague `next`. The checker runs first either way, so the editor reads only drafts the machine could not fault. Where the domain has no editor, the checker alone is the gate. It refuses the shape broken, a sixth section, more than 15 lines, an activity word, a count of lines, files, commits or hours, a `next` entry that does not say whose it is, and a `paths` section outside 2 to 4 entries.

```bash
python3 /skills/core/project-handoff/check_handoff.py DRAFT.md
python3 /skills/core/project-handoff/test_check_handoff.py   # its own checks
```

## Getting it to Dropbox

The user reads the handoff in their Dropbox, at `/DSB_Notes/Arc/Claude_Work/Agent_State/Analyses/<project folder>/handoff.md`, where `<project folder>` is the name of the folder that holds `handoff.md` on the host. Only a session the user drives has the Dropbox tools; an unattended session does not.

* HND-U01: Where the session has the Dropbox tools, upload the handoff as soon as it is written: create the project's folder there if it is missing, delete the `handoff.md` already there, and create `handoff.md` with the file's text.
* HND-U02: Use the Dropbox tools only where the session's settings run the scope hook with this project's folder name, which refuses every write but that folder and its `handoff.md`. Where they do not, upload nothing and write in the outbox that the hook is missing.
* HND-U03: After an upload succeeds, record what was uploaded, so the Meta-Agent does not upload it again: write the output of `sha256sum` on the handoff to `comms/handoff_uploaded.sha256` in the manager's own folder.
* HND-U04: Where the session has no Dropbox tools, upload nothing and write no record. The Meta-Agent lists every handoff that changed since its last upload and has no matching record, and uploads it from a session the user drives.

```bash
python3 /skills/core/project-handoff/dropbox_scope.py --project <project folder>   # the PreToolUse hook, matcher mcp__claude_ai_Dropbox__.*
sha256sum /project/handoff.md > /project/project_manager/comms/handoff_uploaded.sha256
python3 /skills/core/project-handoff/test_dropbox_scope.py   # its own checks
```
