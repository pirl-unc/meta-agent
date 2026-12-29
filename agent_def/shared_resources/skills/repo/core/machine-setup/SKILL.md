---
name: machine-setup
description: "How a bootstrap session of the Meta-Agent sets up a machine that holds nothing but a clone of its repository, or recovers one whose folders were moved: read what the start script found, ask only what the machine cannot tell it, write the settings with the tool, prove the ordinary start, and hand the person the next command. Use in any session started by tools/bootstrap.sh, in any session that finds no system/config.yaml or one naming another root, and whenever the user says a machine is new or the folders moved."
---

# Machine setup

A machine is the clone of this repository, the folders beside it and one settings file, `system/config.yaml`, from which every other path is derived. The bootstrap session is started with one parent folder bound read-write and a first message saying whether the machine is new, configured or moved. It exists to write that file and its folders, and to prove that the ordinary start then works; it is not a session for any other work.

## Read before asking

* MST-R01: Run `python3 tools/setup_machine.py --detect` first and take from its output everything it answers: whether the host has Slurm and which partitions, which container runtime, which domain repositories and projects already sit under the root, which system folders exist, and whether a settings file exists and names another root.
* MST-R02: Ask the person nothing that output, a file or a tool answers. What the machine cannot tell a session is its own name, which domains and projects the person wants, where the data and the reference root are, how many processors the person has on the interactive partition, and which Claude homes to sign in.
* MST-R03: Where the settings file names another root, the machine is moved and not new: take the moved route below and write no new settings.

## The interview

* MST-A01: Open with a numbered list of what is still open after the detection, then put one question per message, with the detected default and a recommendation, so the person answers with a word.
* MST-A02: Ask in this order, skipping what detection settled: the machine's one-word name; which domains the machine will hold, naming which already sit beside the clone and which the person clones in; the first project, its domain and the host path of its data; the scheduler's partitions, the interactive processor cap and where a session falls back to; the reference root outside the folder; which Claude homes the person signs in now.
* MST-A03: A domain that exists in no repository is a new domain, which is the person's decision and the work of `docs/setting_up_a_domain.md`; name that page and do not stand it up in the bootstrap session.
* MST-A04: A machine with no scheduler runs one attended agent at a time and has no broker, no unattended session and no mirror pass; say so once, at the scheduler question, so the person is not surprised later.

## Writing the settings

* MST-W01: Write `system/config.yaml` and the folders beside it with `python3 tools/setup_machine.py --machine NAME ... --write`, and never by hand, so every machine's file has the same shape and a test has run on the writer.
* MST-W02: Print the file with the same flags and without `--write` first, read it back to the person as what will be written, and write only on their word.
* MST-W03: After writing, prove the ordinary start: `python3 tools/launch_agent.py meta --print-binds` has to list every bind with no name left unfilled, and `python3 tools/check_bind_sources.py` has to print nothing. A failure there is fixed in the session, not handed on.

## A moved machine

* MST-M01: Run `python3 tools/repoint_after_a_move.py` without flags, read what it would change, then run it with `--rewrite`, then `python3 tools/check_bind_sources.py`. The bootstrap session binds the whole parent folder, so the tool sees every path it has to prove.
* MST-M02: List to the person every path the tool refused to place, with what each one is for, and make up none of them: a path the tool cannot prove is one the person decides.
* MST-M03: Where the job system's released copy of `site.yaml` is stale, give the one command the tool prints for installing the repaired one, and say that the broker is the person's to start again.

## What the bootstrap session does not do

* MST-N01: The job system's own machine files, `site.yaml` and `mirror.yaml`, and the registration of agents with it follow the job system's README, under "Set up at a new location" and "Give an agent batch compute"; say so and name those sections rather than writing the files here.
* MST-N02: A Claude home that has never been signed in is signed in by the first ordinary start of that agent, which reaches no phone; name each home the person will sign in and that the start script says so above the session.
* MST-N03: Stand up no project and no domain here: those are `docs/setting_up_a_domain.md` and `docs/setting_up_an_agent.md`, run from an ordinary session.

## Ending

* MST-E01: End with the ordinary start command for this machine as the reply's last block, and say that this session is to be ended: the broad bind and the sentinel that lets the guard accept it exist for the bootstrap session alone.
* MST-E02: Before that block, list what remains for the person, each item with the command or the page, so nothing of the setup lives only in this conversation.
