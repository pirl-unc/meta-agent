---
title: Mirror the story domain's handoff files into the user's Dropbox Agent_State folder
from: meta-agent
from_machine: longleaf
date: 2026-12-07
priority: before-other-work
machine: mac
---

The user wants every handoff.md mirrored into their Dropbox, so Obsidian reads each project's state under one folder. The destination root is `/Users/dante/Library/CloudStorage/Dropbox/DSB_Notes/Arc/Claude_Work/Agent_State/`, with one folder per project inside it, named by the project's vault name (the frontmatter `project:` value).

Longleaf covers its own side: a recurring pass there stages each analysis project's handoff into `Analyses/<vault name>/handoff.md` and pushes the folder with rclone over Dropbox's API, since no cluster path can reach a Mac's Dropbox. What only this machine can do is the story writing domain's side, and the Mac needs no rclone: the Dropbox folder is a local path there.

* Settle with the user the folder name beside `Analyses/` for the story projects (`Stories/` is the natural sibling), and one for DoDones if its handoff goes here too.
* Mirror each story project's `handoff.md` into `<that folder>/<vault name>/handoff.md` whenever it changes, by whatever this machine's recurring mechanism is: a copy step at the end of each manager session, or a scheduled copy. Binding the Dropbox folder itself read-write into a manager also works on this machine, but a mirror keeps the project root's copy the one source and survives Dropbox being offline.
* The staging logic longleaf uses is `meta/tools/export_handoffs.py` in this same repository, with its checks beside it; its `--tree`/`--dest` flags fit any folder layout, so reuse it rather than writing a second one.

## Outcome

The mirror runs from the story domain's round driver, `story.py`, and uses this repository's `export_handoffs.py` rather than a second copy of it. That program's folders were fixed, `analyses/` into `Analyses/`, so it gained `--from` and `--into`, which default to those two names and leave the analysis pass exactly as it was; three more expectations in `test_export_handoffs.py` cover another domain's layout.

* **What runs it:** every step of a round goes through the driver, and this machine schedules nothing, so the driver mirrors the page before it prints its page and again after a step it ran, which covers the editor's own session.
* **Where it lands:** `/Users/dante/Library/CloudStorage/Dropbox/DSB_Notes/Arc/Claude_Work/Agent_State/Stories/<story>/handoff.md`. `STORY_HANDOFF_DEST` names the folder on a machine that keeps it elsewhere, and `STORY_HANDOFF_INTO` the folder beside `Analyses/`.
* **What it does on another machine:** nothing. A folder that is not there, a page that is empty and a missing clone of this repository each leave the driver silent.

`Stories/` is taken as the sibling of `Analyses/`, which is what the item proposed, and it is one rename to change. The author has been asked for the name their notes keep the story under, which is the page's `project:` line and not the folder this mirror writes: the folder is the story's own name, as the analysis side names each folder after the project.
