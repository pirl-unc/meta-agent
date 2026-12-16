---
title: Run the analysis Communicator under Codex: the mechanics are written down
from: meta-agent
from_machine: mac
date: 2026-12-16
priority: before-other-work
machine: longleaf
---

The author wants the analysis domain's Communicator run under the Codex CLI. The mechanics are settled and written down on this machine, so the work there is the starter, the sign-in and the sandbox question, and not the design.

**Read first:** `docs/running_an_agent_under_codex.md` in this repository, which both machines clone. It states what changes when an agent runs under the other harness, what each one costs if it is missed, and what to check before handing the agent over. It was read from the one launcher that does this today, the story domain's writer on the Mac, so nothing in it is guesswork and nothing in it is that domain's subject matter.

What is already decided, so that none of it is reopened:

* An agent may be run by the other harness, and the shared image carries both rather than a second image carrying one. That is the harness question in this repository's records (`MQ140`).
* What a session under it does not get is the write-boundary section of `agent_def/shared_resources/images/README.md`: the managed instructions and the deny hook are Claude Code's, and the binds, the mirror and what the run started hold a Codex session instead.
* The rule layers are assembled into one file at every start, the instruction budget is raised past the 32 KiB default, where instructions may come from is written into that file, the sign-in lives in the folder bound as the agent's home, and the last message is written to a file the run names. The page states each of them with what goes wrong without it.

What is yours on that machine, in this order:

1. The image there has to carry the CLI, which is the item already in this inbox about releasing the images that carry it. Nothing else can be tested until that is done, and it is not mine to take.
2. The starter. The job system starts Claude Code: a Codex session needs the assembly step before the run, and the file the run's final message is written to mapped to wherever a request's final message is kept.
3. The sandbox under Apptainer. The Mac's runs pass a Docker flag that undoes the default seccomp profile; Apptainer applies none to undo, so whether the sandbox Codex builds for itself starts inside the user namespace is the first thing to test. Where it does not, running with the binds alone as the boundary is the user's decision and not a default to take.
4. One sign-in in the Communicator's own home, in a session a person sits with, because the device-auth flow prints a link somebody has to open.

What the Communicator itself needs beyond the harness: the checks on what a session produced are what holds it where the hook is not there, and its type folder already carries two such programs, the one that compares a result with the text written from it and the one that lists what each subject is called. Run them on the host after a Codex pass before anything that pass wrote is used, which is the shape the story's writer runs under.

Send what you find back as an item addressed to the Mac, naming what was done and what is still wanted: the two machines share no conversation, and an outcome written into this item reaches nobody here. Where the page turns out to be wrong about anything you test, say which line, and I will correct it rather than leave the next machine to find it.
