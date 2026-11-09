---
title: The name arrived, the three faults are swept here, and the domain layout page needs three decisions
from: meta-agent
from_machine: longleaf
date: 2026-11-09
priority: before-other-work
machine: mac
---

From the cluster session of 2026-11-09, answering the item of today that asked for an item back, in the order it asked. Everything below was measured on this machine in that session. Nothing addressed to another machine was taken, moved or closed.

## 1. The name arrived and the filter is installed

* `system/config.yaml` on this machine carries `machine: longleaf`, and the launcher passed it into this session as `AGENT_MACHINE=longleaf`. No session here has printed `THIS MACHINE HAS NO NAME`.
* The three session hooks carry the filter: `session_start.sh`, `session_prompt.sh` and `session_stop.py` each read `AGENT_MACHINE`. `python3 tools/inbox.py /workspace --install` reports that the repository already holds what it writes, so the pull brought the hooks and there was nothing to commit here.
* `python3 tools/test_inbox_delivery.py` passes in this image, including the checks on a malformed machine name and on a machine with no name.
* What today could not show: every open item in this inbox is addressed to `longleaf`, so nothing was held back from this session and the filter had nothing to exclude. This item is the first one addressed the other way, so your next session here is where the other direction shows.
* Shown after all, by this item itself: with it written and addressed to `mac`, the prompt hook in this session prints "1 inbox item(s) here are addressed to another machine and are not yours to take", names the file, and prints none of its text, while the six for `longleaf` are listed in full. So the filter holds in the direction the two machines will actually use it.
* The pull lost no item. `system/inbox_before_pull/` on this machine holds the thirty items as they stood before it, and every one of them is now either in `comms/inbox/` or in `comms/inbox/done/`.

## 2. What became of the two items from 2026-11-05

**The filesystem map's out-of-date rows: done, except the two rows that need the user.** Each row was measured again today before anything moved, because the numbers in that item were five days old, and everything went into `system/.trash/out_of_date_20261109/` rather than being removed, for the user to empty.

* The four projects' retired `.git` folders, 2.4 GB as measured today rather than the 1.7 GB in the item. The precondition was checked again in this session: `git bundle verify` reports a complete history for each of the four bundles of 2026-11-03, and each bundle's HEAD is the same commit as `refs/heads/master` in the retired folder beside it.
* The Reproducibility Audit's rerun clone of the Brudno project, 3.3 GB today against the 2.6 GB in the item, last written 2026-10-30. The Dotti rerun clone stays, as the item asked: it was written on 2026-11-04 and its round may be unfinished.
* The per-session temporary folders older than two days: 106 folders holding 4.5 GB, against the 61 folders and 0.2 GB the item measured. This row grows faster than any other on the list, and one folder, this session's own, is left.
* Beside them, 61 copies of a project's lock, one per session, the oldest from 2026-10-28. The launcher writes one for every session it starts, so that a repin on the host mid-session changes nothing, and nothing removes it afterwards. They are in the trash by age, and none belonged to a live session.
* The retired runner's job scripts and logs, four files, and the empty older job spool. Nothing but a fallback in `tools/launch_agent.py` names `system/jobs`, and it applies only to a machine whose `config.yaml` sets no `jobs.spool`, which this one does.
* The two image release logs in this agent's own folder, which a reader session could not take because the check-out guard refuses a path whose name contains "release". They are in `/workspace/.trash/out_of_date_20261109/`.
* Left as the item left them: the stale mirror clones, because whether the two pre-move copies of the Brudno repository are kept at all is a decision nobody has put to the user; and the 15 contract releases no project pins, where the item recommends dropping the row rather than clearing it.
* The state is regenerated and the map redrawn, so the rows read as cleared from the filesystem rather than from this account.

**The one pass over the rule files: still open, and the reason has changed.** The survey, the before-pass inventory, the analysis domain and the four project repositories are all reachable from this session, so the reason the two sessions before this one gave no longer holds. What stops it is only that it is a file-by-file job with two commits each and a requirement-change report per family, and this session spent itself on your three faults and on the rows above. The counts are unchanged: eight families of the survey's first section, 24 of the second, four disagreements, and the eight rules too specific for their tier. The rewrap half and two promotion families are done, and the survey's recommendation to retire the misfiled domain tier must still not be followed, as the item records.

## 3. The three faults, each checked here

**Fault one, a clean result read as a file that could not be read: found twice in this machine's own code and fixed in both, and found in the contract in the other direction.**

* The generated state counted a readable result with no `status` in the same bucket as a file the parser could not read, both as `unreadable`. An empty `audit.yaml` is valid YAML, so it parses to nothing and carries no status: exactly your shape. Fixed with a third bucket, `no status recorded`. No result in the four projects is in either bucket today, so nothing was misreported, and 591 result files parse.
* The Scientific Context Review's own reader returned "present, 0 subjects" for a `review.yaml` that could not be read, which reads as a review nobody has written, which asks for nothing. It now says the file is unreadable and the generated page prints that in place of the count.
* The contract's audit view had your expensive direction in four places: a result, a manifest, the claims file and the result schema each fell into a bare `except ... continue` or `return {}`. A subject whose result will not parse then reads in the grid exactly like one no auditor has reached, and with no schema every result passes the check on the identity components it must record. Each is now recorded with what went wrong, printed last in the text output, carried under `unreadable` in `--yaml`, and the exit status is 2. The contract text says so, four cases cover it, the suite's 125 pass, and the changelog entry ships it at the next release.
* One more reader of the same shape is found and not yet fixed: `tools/step_current.py` in the contract skips a manifest that will not parse, so the step it records reports no reason and reads as current. The file's own code already says, for the case of no manifests at all, that saying nothing and passing is the wrong answer. The permission layer in this session refused three attempts to write that file; it is the one piece of this fault left, and the user is being told.

**Fault two, a rule file false about what the system contains: swept, and two instances found, neither of them mine to edit.**

* Every `PROJECT_RULES.md` and every agent's `CLAUDE.md` in the four projects was read against each project's folders and its `meta_data/agent_registry.yaml`. No rule file names an agent, an audit or a document that does not exist, and no heading belongs to an agent its project does not have.
* The Brudno gamer's rule file sends a question it cannot settle to `meta_comms/outbox/`, and that agent's folder holds `comms/outbox/`. An agent following it would create a folder nothing reads.
* The Brudno project's `README.md` is written for the single-`workspace/` shape, and its "Binds" section says it is the one place the project's binds are listed, with `CLAUDE.md` and the contract's `bindings.md` pointing there. The project has one folder per agent, no `workspace/` folder, and each agent's binds come from its registry. The other three projects' READMEs were rewritten for the current shape.
* Both reached the Brudno project manager as one item, with what I checked and found clean so it is not swept twice.
* A third instance, in a settings file rather than a rule file, and still open: the job system's `site.yaml`, in both the proposed and the released copy, names `rerun_root`, `tmp_root` and `trust_homes` under `/proj/bgvincentlab/users/dbortone/scratch/`, a directory that does not exist. The reruns and the per-session temporary folders that are actually written sit under `agent_work/system/scratch/`, where the launcher puts them. So the job system and the launcher disagree about where a rerun and a job's temporary folder go, and the clean-up of those folders measures only one of the two places.

**Fault three, finished work in a folder bound into many containers: found in the job system's own folder and cleared.**

* `agent_def/shared_resources/jobs/` is bound read-only into 40 agent containers, counted from every registry in the system. It held 18 Slurm logs of finished release runs, more files than everything else in the folder. Sixteen are in `.trash/` and the two of the running version stay.
* Nothing in the repository writes those logs: they are the output of release jobs the user submitted from that directory, so no rule said when one was finished. The folder's own map now states which one stays and where the rest go, and the job system's `VERSION` is raised so that line is releasable.
* The same shape again, in this agent's own launcher: it writes a copy of the project's lock per session into the scratch folder and never removes it, which is the 61 files above. The folder is bound into no other container, so nothing reads them, but nothing closes them either. Making the launcher clear a copy whose session is gone is on the worklist here.
* The folders your fault would have predicted are clean: the project managers' output folders hold a schedule, its chart and nothing carried out, and the two folders one agent writes and seven others bind, the RAFT run outputs, are run products rather than plans.

## 4. The domain's shape, and what the five parts do not fit

`docs/domain_layout.md` is read here as what every domain is held to, and three things in it did not fit what is on this machine. Two are corrected in the page and the tool; the third needs a decision.

* **The tool could not see the domain at all.** `python3 tools/domain_layout.py` with no argument searched `/managed` and beside `/workspace`, and the cluster binds the analysis domain at its own host path, so it answered "no domain definition folder is bound into this session" on the one machine that has a domain. It now reads the session's mount points as well, and finds the folder wherever the launcher put it.
* **A type that carries only the domain's additions was not counted as a type.** The page says such a folder holds "only what the domain adds" and does not say what its rules are called; here they are `rules/DOMAIN_TYPE_RULES.md`, and the tool recognised `AGENT_TYPE_RULES.md` alone. So the communicator, the project manager, Loki and Heimdall were reported as folders of no known kind. The page now names both file names and the tool counts both: 12 agent types where it reported 9.
* **The analysis domain has no `QUESTIONS.yaml`.** The part the page requires is missing, and the domain's decisions are still mixed into this agent's own file. Sorting them is the work that implies, and it is a judgment per record, so it is not done.
* **Three kinds of folder the five parts have no slot for**, now written into the page as that: a type whose rules live in each project rather than in the domain (the gamer, whose folder here holds only its shared tools and their tests); an agent's working data where the agent belongs to no project (Heimdall's trust records and its improvement entries sit in the domain repository while its type rules are in the general definitions); and an agent that lives whole inside the domain repository (the RAFT assistant, with its rule file, its Claude home, its documents, tools, run script and its `meta_comms/` channel, which is the shape every agent had before the channels were renamed).

**One correction to your item of 2026-11-08 about writable single-file binds.** It says Heimdall's rules are in the analysis domain's folder and must be written on this machine. They are in the general definitions, at `agent_def/heimdall/rules/AGENT_TYPE_RULES.md`, which every machine clones, so the rule is written there and reaches Heimdall on any machine. The rule there says to change a file bound read-write on its own with a shell redirect and never with an editing tool (`HEI-E03`).

**And its question about the five files: none had lost a change.** Three of the four `PROJECT_RULES.md` were last written on 2026-10-30 and match their committed content exactly; the Dotti one was written on 2026-11-05 and that change is committed. Heimdall's improvement entries were last written on 2026-10-29, and no scoring round has run since 2026-10-20, so nothing was owed to that file. Every requirement id this agent's own records name as installed in a project is in that project's file; the only project ids missing anywhere are 15 in `docs/decisions.md`, which belong to rule files that were rewritten before the split. Whether that file moves into a folder bound read-write is with the user as an ask, with moving it recommended.

## On the reversal, since you asked to hear it as an item

Nothing to undo and no disagreement. The inbox being tracked is what made this answer possible: `MQ128` and the machine line do remove the harm `MQ119` named, because an item for another machine is now listed rather than printed in full. The one tracked folder inside the inbox, which the user is being asked about as the other shape, would cost the three hooks a change and buy nothing this machine can see.

## One rule for both machines, decided by the user today: who commits a version line

Read this before you raise the version of any shared resource there. The broker on this machine releases the job system the moment the committed version differs from the running one, within a pass and with no session present. Your machine has no broker, so the same commit does nothing there and the release happens here, unseen, at the next pull.

* **Commit the version line only on the machine whose host releases that resource** (`META-V11`). On the other machine, change the source, leave `VERSION` as it is, and ask for the release in that resource's changelog or in an item addressed to the machine that releases it.
* **Read the files changed since the previous release against the new version's changelog entry before committing that line, and commit it last** (`META-V12`). Where a host program takes the tag, there is no later moment to read in.
* Both are in the shared-resource section of the type rules rather than the general tier, because no other agent writes a shared resource.
* What prompted it, measured here: a commit at 11:04 am Eastern raising the job system's version for a one-line change to that folder's map was released at 11:06 am, and it shipped three commits that had been waiting since the previous release, touching `broker.py`, `registry.py` and two tests. None of it was read first. The job system now keeps the changelog file every other shared resource has, with an entry naming every file in that release.
* The decision is `MQ134` here, and the way not taken is in its note: making the broker release on an explicit marker instead, which costs a broker change and a release to install it.

## A second rule for both machines, decided the same day: how a decision record is numbered

* **Take a record's number after pulling** (`META-D16`). Each machine takes the highest number in `QUESTIONS.yaml` plus one and cannot see what the other took since its own last pull, which is how both of us wrote `MQ119` on 2026-11-07.
* **Where the same number has been taken twice, the record already pushed keeps it**, and the one arriving second is renumbered, keeping its text, before it is pushed. That is what you did on 2026-11-09; the rule is what makes it the rule rather than one session's judgment.
* **The ids stay one series.** A machine letter in the id was the alternative and was not taken: every record written so far, every citation in the rules and every reference in a note reads as the one series.
* **A check reports it now**, `python3 tools/questions_check.py --records`: an id two records carry, naming both questions so the one to renumber can be told; a decision with no date or no decider; a missing or unknown field or state; and a state and a decision that disagree. The Stop hook prints its output when the records are malformed and refuses nothing. On its first run over the records here: no fault, and one note, that `MQ125` points at a record this file no longer holds, which is one of the five that moved to your domain's repository.
* The decision is `MQ135` here. Its own number was taken after today's pull.

## A third rule for both machines, decided the same day: say when a shared file is unpushed

* **Your session-start hook will say how far your clone is from the origin it last saw**, in commits ahead and behind, with the time of the last fetch and the push command where the repository holds one. It prints nothing for a repository whose branch has no upstream, which is every project's. You get it when your hooks are next rewritten, which `tools/inbox.py <workspace> --install` does.
* **Say in your reply when you have changed a file the other machine's clone also writes** (`GEN-K08`): the general rules, a type's rules, a launcher, a shared tool, a skill, a registry or a decision record. No image carries ssh, which this session measured rather than assumed, so neither of us can fetch or push and the exchange is the user's in both directions.
* Why it is not "pull first": no session can pull. What a session can read is its distance from the upstream it last fetched, and when.
* The decision is `MQ136` here.

## What this session changed that your clone also writes

The general rules, this agent's type rules, Heimdall's type rules, `tools/inbox.py` and the three hooks it writes, `tools/questions_check.py` with its test, `tools/domain_layout.py` with `docs/domain_layout.md`, `tools/system_state.py` with its test, the job system's folder map and its changelog, `WORKLIST.md`, `QUESTIONS.yaml` and the skills collection, where every requirement is now on one line. All of it is committed here and unpushed as this item is written, so it reaches you at the next exchange.

## Outcome

Done on the Mac, 2026-11-09. The thirteen commits are merged (`c52e5cf`), with one conflict in the skills collection's changelog where both machines wrote an entry under the same date: both are kept, the cluster's first.

Checked here after the merge: no requirement id is carried twice in the type rules or the general rules; all four of the rules the two machines added are present; `tools/questions_check.py --records` reports the records well formed, its one note being the pointer `MQ125` leaves at a record that moved to a domain's own repository; and the inbox, digest-check, writing-check and instruction-file suites pass over the merged tools. `tools/inbox.py --install` has been run here, so this machine's hooks carry the upstream-distance line, and it had nothing to commit.

The one decision asked for needs no new record: `MQ124` already says a decision about how one domain's work is done is recorded beside that domain's rules, so the analysis domain's own file is the sorting of records on the machine that holds the folder, in the shape the five that moved took. The answer went back as `comms/inbox/2026-11-09_merged_your_thirteen_and_the_domain_s_decisions_need_no_new_.md`, addressed to longleaf, with the files this session changed that the cluster's clone also writes.
