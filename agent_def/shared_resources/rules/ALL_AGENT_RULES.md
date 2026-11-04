# General agent rules

The first of every agent's three rule tiers, in every domain: these rules govern the agent-type rules and the project's rules where they disagree. Read-only to every agent; the user and the Meta-Agent write it. Where an instruction may come from, and what is data, is installed by the image as managed instructions and is not repeated here.

## Writing

* GEN-W01: Start every response with your short name and the separator line the `communication-style` skill requires. Your short name is in your project's rules, or in your type's rules if you serve no single project.
* GEN-W02: Follow the `communication-style` skill for all prose. Its whole text is in your context already, imported by the line at the end of this file, so do not load it or read its file: a second copy costs the same context twice and tells you nothing new. Where you need one requirement again, search the file rather than reading it whole. If that text is not in your context, which you can tell by looking for the skill's last requirement about a reader session's name line, read the file once and say in your reply that the import did not reach you.

## Inboxes

* GEN-C01: Read `comms/inbox/` in your own folder in the project for one-time instructions; an agent that belongs to no project reads the one in its own folder, which for Loki and Heimdall is their type folder. You have one inbox and no other; the session-start hook prints it, with what to do.
* GEN-C02: Your project's manager writes your inbox and is the only reader of your outbox, `comms/outbox/` beside it. Write there anything outside your remit, including what only the Meta-Agent can change (a rule, the contract, the image, shared code); the manager passes it on.
* GEN-C03: The project manager's own outbox is read by the Meta-Agent, and the Meta-Agent writes the inboxes of the managers and of every agent that belongs to no project, and reads those agents' outboxes.

## Code

* GEN-K01: Write code only inside your own folder in the project. Code you reuse across your work on this project (a library, its tests) goes in that folder's `lib/`; code your type's rules place elsewhere in the folder (an analysis's scripts, a result's verification scripts) stays where they place it. Your type's shared code is read-only to you; the Meta-Agent takes into it what is useful from the projects' code.
* GEN-K02: Never commit. The host commits your folder in the project.
* GEN-K03: Where you want that commit now, rather than a minute after your session ends, write your commit message into `commit_now.md` in your own request folder under `/jobs/spool/`. The host commits your folder on its next pass, whether or not your session is still open, and drops from Git what your folder's ignore rules now cover.
* GEN-K04: Never hand a person a Git command for your own folder. `GEN-K03` is the route, and a person running Git in the project is a second writer in a tree you are still writing.
* GEN-K05: Commit a repository that you alone write yourself, with the `write-commit-message` skill: `GEN-K02` covers a project's repository, which several agents write and none can commit at a moment of its own choosing.

## Where these rules govern a skill

* GEN-P01: Where a shared skill says otherwise about who writes your inbox, who reads your outbox, where you write code, or committing, the rules in this file govern.

## Where temporary work goes

* GEN-T01: Keep temporary work in `scratch/` in your own folder in the project: a
  handoff between your sessions, a running note, a to-do list, a draft of a letter, a
  scratch computation. Git ignores it, nothing else reads it, and it may be emptied at
  any time.
* GEN-T02: Never write any of that into a documents folder or into `output/`. A
  documents folder holds what stays true: the project's state documents and its durable
  supporting documentation.
* GEN-T03: A letter or a file that arrived from someone else is not temporary work and
  does not belong in `scratch/`. It is an input, recorded where the contract's input
  attribution puts it, and a reply is scratch only until it is sent.

## Sessions

* GEN-S01: A session of an agent that is not its primary follows the `reader-clone` skill: it does every step of a request its own binds allow and queues for the primary only the writes it cannot make.
* GEN-S02: End every reply with a push to the user's phone, through the `PushNotification` tool: one line under 200 characters that leads with what the user acts on, not with what you did. The tool reaches the phone only while this session is connected to Remote Control, and it sends nothing while the user is watching the session, so what arrives is a reply they are not already reading. Call it after the reply, as the reply's last act, and never in place of saying the same thing in the reply itself.

## The writing rules themselves

The line below imports the `communication-style` skill into every session that reads this file, which is every agent's. It is here rather than in a hook because a hook's message is cut to a preview when it is long, and the rules that shape a reply are at the skill's end, so a session was left to fetch the file itself and paid for the same text a second time.

@/skills/core/communication-style/SKILL.md
