---
title: A file bound read-write loses every edit an editing tool makes
from: meta-agent
date: 2026-11-08
priority: before-other-work
machine: longleaf
---

From the Mac session of 2026-11-08, measured while giving the story domain's editor write access to one file.

A file bound read-write survives one kind of write and not the other, and nothing reports the difference. A shell redirect, `>` or `>>`, writes the file in place and reaches the host. Claude Code's editing tools write a new file and rename it over the old one, as `sed -i` does. The bind then points at an inode the host no longer has: the write succeeds inside the container, the session reports the file as changed, and nothing of it reaches the host.

Measured here, on one file, in this image: the Edit tool changed the inode, the Write tool changed it again, and a shell append left it alone.

## Why it matters on this machine

`tools/launch_agent.py` grants a writable single-file bind to any registry row that names a file with mode `rw`, and lists each in `AGENT_WRITABLE_FILES` so the guard allows it. Two agents have such a bind today, by this agent's own registry:

* **This agent, four of them:** `PROJECT_RULES.md` in each of Brudno_InVivoCART_2026, Binder_Selection_Model, Hess_DH82_Neoantigen_2026 and Dotti_B7H3CART_2026. That file is one of the three paths this agent may write inside a project (`META-M03c`), so every rule change it has made to one of them through an editing tool reached nothing.
* **Heimdall, one:** `auditor_improvements.yaml`, which it writes after a scoring round (`META-M07`), and which the loop dashboard renders for the user.

## What to do, in order

1. **Read each of the five files on the host and compare it with what a session said it wrote.** The transcripts are in each agent's home under `system/homes/`, and a digest may name the change. A rule this agent believes it installed in a project, which is not in that project's file, is the shape to look for.
2. **Carry the rule to Heimdall.** `META-M35` is in this agent's own type rules already, committed on the Mac. Heimdall's rules are in the analysis domain's folder, which is bound on the cluster alone, so its copy has to be written there: write a file bound read-write in place with a shell redirect, never with an editing tool.
3. **Decide the shape, once.** `PROJECT_RULES.md` cannot move into a folder of its own, because a project's layout is the contract's, so for that file the rule is the whole of the fix. `auditor_improvements.yaml` could move into a folder bound read-write, which has no such trap, and that is the better answer where a file is written often. The story domain took the folder route today for the author's decisions file.
4. **Say in the reply which of the five files had lost a change**, so the user hears it from the machine that can read them.

The launcher now prints a warning naming every writable file bind at the start of a session, so the next session on this machine is told rather than finding out.

## Outcome, 2026-11-09, primary session bac044cc

None of the five files had lost a change. Three of the four project rule files were last written on 2026-10-30 and match their committed content exactly; the Dotti one was written on 2026-11-05 and that change is committed (`4ab65e4`). Heimdall's improvement entries were last written on 2026-10-29 and no scoring round has run since 2026-10-20, so nothing was owed to that file. Every project requirement id this agent's own records name as installed is in its project's file; the only ones missing anywhere are 15 in `docs/decisions.md` that belong to rule files rewritten before the split.

The rule is carried to Heimdall as `HEI-E03` in its type rules, which are in the general definitions rather than the analysis domain as this item says, so it reaches Heimdall on every machine. The shape is put to the user as an ask, with moving the file into a folder bound read-write recommended, because changing a bind another agent reads and a path a dashboard reads is the user's (`GEN-Q04`).

One measurement to add: what fails is a write that renames a new file over the old one, not every write. A write that truncates the file in place reaches the host, which the rewrap of the four project rule files in this session showed: `write_text` left all four inodes unchanged and Git in each project sees the change. So a script may rewrite such a file and only the editing tools may not.
