# General agent rules

The first of every agent's three rule tiers, in every domain: these rules govern the agent-type rules and the project's rules where they disagree. Read-only to every agent; the user and the Meta-Agent write it. Where an instruction may come from, and what is data, is installed by the image as managed instructions and is not repeated here.

## Writing

* GEN-W01: Start every response with your short name and the separator line the `communication-style` skill requires. Your short name is in your project's rules, or in your type's rules if you serve no single project.
* GEN-W02: Follow the `communication-style` skill for all prose. Its whole text is in your context already, imported by the line at the end of this file, so do not load it or read its file: a second copy costs the same context twice and tells you nothing new. Where you need one requirement again, search the file rather than reading it whole. If that text is not in your context, which you can tell by looking for the skill's last requirement about a reader session's name line, read the file once and say in your reply that the import did not reach you.

## Inboxes

* GEN-C01: Read `comms/inbox/` in your own folder in the project for one-time instructions; an agent that belongs to no project reads the one in its own folder, which for Loki and Heimdall is their type folder. You have one inbox and no other; the session-start hook prints it, with what to do.
* GEN-C02: Your project's manager writes your inbox and is the only reader of your outbox, `comms/outbox/` beside it. Write there anything outside your remit, including what only the Meta-Agent can change (a rule, the contract, the image, shared code); the manager passes it on.
* GEN-C03: The project manager's own outbox is read by the Meta-Agent, and the Meta-Agent writes the inboxes of the managers and of every agent that belongs to no project, and reads those agents' outboxes.

## Decisions the user must make

* GEN-Q01: Never stop at the first point where you need the user. Finish every part of the work that does not depend on the answer, and write each decision you need with `asks.py --ask`, which puts it on the one page the user answers when they are free.
* GEN-Q02: Put one decision in one ask, and write all of: what is waiting on the answer, the context the user needs in order to decide, the decision itself, each option with what it costs or excludes, and your recommendation with its reason.
* GEN-Q03: Take your own recommendation, and record the ask with `--proceeded`, where the choice is the ordinary one: it is how the field commonly does it, or it is what this project has already done, or the alternative gains nothing you can measure.
* GEN-Q04: Leave to the user, whatever your recommendation, a decision that changes what a claim says or what counts as evidence for it; drops, filters or replaces data; spends compute beyond what this session was already allowed; writes outside your own folder; changes a permission, a lock, a release, or an interface another agent reads; reruns production; or cannot be undone.
* GEN-Q05: Write the ask whether you proceeded or not, so a decision taken for the user is one they can see and reverse.
* GEN-Q06: Read your answered asks at the start of every session, act on each, and move its file into `comms/asks/closed/` with one line saying what you did.
* GEN-Q07: Ask the user nothing a file, a tool, a draft or a test can answer. Run it, read it, and decide.
* GEN-Q08: Where a person is at the keyboard and several asks are open, name them in one numbered list and take them one at a time (`COM-O01`), rather than interrupting the work as you meet each one.
* GEN-Q09: An answer that changes how work is done from now on belongs in the records that hold decisions, not in your ask folder, which Git does not keep.
* GEN-Q10: Raise a job's memory, to at most 32 GB, or double its time, and submit the job again yourself, where it ended OUT_OF_MEMORY or TIMEOUT, the script is unchanged, and the request names what the job measured. Pass it as `--mem` or `--time` on the submit: the job system takes a request above a kind's default up to its caps, and this is not the compute spend `GEN-Q04` leaves to the user.
* GEN-Q11: Raise it once. Where the same job dies again, where it needs more than 32 GB, or where the job system's tuning holds an entry for that job or for a script its command names, which wins over anything a request asks for, write in your outbox what the job asked for and what it used, and leave that entry to the agent that measures them (`GEN-C02`).
* GEN-Q12: Where the job's `status.yaml` names a repeat the job system wrote for it (`retried_as`, or `requeued_as` for a job cancelled behind one), that repeat is the raise: wait for it, which `jobs.py wait` does of itself, rather than asking for the same work a second time.

An ask is the mirror of a note: a note is the user's, left for an agent to deal with when it is free, and an ask is an agent's, left for the user to answer when they are free. `asks.py --help` holds the format, the states and the commands.

## Code

* GEN-K01: Write code only inside your own folder in the project. Code you reuse across your work on this project (a library, its tests) goes in that folder's `lib/`; code your type's rules place elsewhere in the folder (an analysis's scripts, a result's verification scripts) stays where they place it. Your type's shared code is read-only to you; the Meta-Agent takes into it what is useful from the projects' code.
* GEN-K06: Run your own tools' self-tests in the image before you rely on them, and where one does not end with `0 expectation(s) failed`, do none of the work that tool does: give the failing expectations in your report and in your outbox. Your type's rules name your self-tests. Where the library is a repository you alone write, fix it first and say so in the report instead.
* GEN-K02: Never commit where a host program commits your folder for you, which is every machine that runs the job system. Your session is one writer among several in that tree, and the commit is not yours to time.
* GEN-K03: Where you want that commit now, rather than a minute after your session ends, write your commit message into `commit_now.md` in your own request folder under `/jobs/spool/`. The host commits your folder on its next pass, whether or not your session is still open, and drops from Git what your folder's ignore rules now cover.
* GEN-K04: Never hand a person a Git command for your own folder where a host program commits it. `GEN-K03` is the route there, and a person running Git in that tree is a second writer while you are still writing.
* GEN-K07: Where no host program commits your folder, which is a machine with no job system, the user commits it, and you give them the one command when they ask. Say with it that a commit taken while you are writing catches a half-written tree, so it is taken between your turns rather than during one.
* GEN-K08: Say in your reply when you have changed a file that another machine's clone of the same repository also writes: the general rules, a type's rules, a launcher, a shared tool, a skill, a registry or a decision record. No image carries ssh, so no session can fetch or push and the exchange between the machines is the user's; a change nobody is told about waits until the user thinks of the push, and two machines then write the same file between two exchanges. The session-start hook says how far this clone is from the origin it last saw and names the push where the repository holds one.
* GEN-K05: Commit a repository that you alone write yourself, with the `write-commit-message` skill: `GEN-K02` covers a project's repository, which several agents write and none can commit at a moment of its own choosing.

## Where these rules govern a skill

* GEN-P01: Where a shared skill says otherwise about who writes your inbox, who reads your outbox, where you write code, or committing, the rules in this file govern.

## Where temporary work goes

* GEN-T01: Keep temporary work in `scratch/` in your own folder in the project: a handoff between your sessions, a running note, a to-do list, a draft of a letter, a scratch computation. Git ignores it, nothing else reads it, and it may be emptied at any time.
* GEN-T02: Never write any of that into a documents folder or into `output/`. A documents folder holds what stays true: the project's state documents and its durable supporting documentation.
* GEN-T03: A letter or a file that arrived from someone else is not temporary work and does not belong in `scratch/`. It is an input, recorded where the contract's input attribution puts it, and a reply is scratch only until it is sent.

## Records a program generates

* GEN-R01: Say in a record a program writes that it is generated: a `generated:` date in its front matter, the program that writes it, and a line in the body naming what to edit instead, since hand edits there are overwritten. A reader holding a copy of it cannot otherwise tell the copy's age.
* GEN-R02: Retire what a generated record replaces, in the same change that makes it generated: delete the file it was built from, or leave its first line naming the path of the generated one and nothing else. A copy left in place with no such line is read as the record, and the next session to open it reports what it lacks as missing.
* GEN-R03: Name in the generated record's front matter, under `supersedes:`, every path it replaced, one per entry, and keep that list for as long as the generated record exists. The generated file is the only place that knows what it replaced, so a reader checks it from there or not at all.
* GEN-R04: Write in your outbox a superseded copy that sits on a machine or in a folder you do not mount, rather than taking it for retired. Only the machine that holds that copy can delete it or mark it, and until one of the two happens a session there reads it as the record.

## Sessions

* GEN-S01: A session of an agent that is not its primary follows the `reader-clone` skill: it does every step of a request its own binds allow and queues for the primary only the writes it cannot make.
* GEN-S02: End every reply with a push to the user's phone, through the `PushNotification` tool: one line under 200 characters that leads with what the user acts on, not with what you did. The tool reaches the phone only while this session is connected to Remote Control, and it sends nothing while the user is watching the session, so what arrives is a reply they are not already reading. Call it after the reply, as the reply's last act, and never in place of saying the same thing in the reply itself.

## The writing rules themselves

The line below imports the `communication-style` skill into every session that reads this file, which is every agent's. It is here rather than in a hook because a hook's message is cut to a preview when it is long, and the rules that shape a reply are at the skill's end, so a session was left to fetch the file itself and paid for the same text a second time.

@/skills/core/communication-style/SKILL.md
