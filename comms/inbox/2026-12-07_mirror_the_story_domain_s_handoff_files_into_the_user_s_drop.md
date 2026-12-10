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
