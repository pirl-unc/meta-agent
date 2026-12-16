# Running an agent under the Codex CLI

For the Meta-Agent session that has to put an agent under the other harness. Whether an agent may be run by one at all, and what holds the write boundary when it is, is settled in this repository's records as the harness question (`MQ140`); what a session under it does not get is the write-boundary section of `agent_def/shared_resources/images/README.md`. This page is the mechanics, and every one of them was read from the one launcher that does it today, the story domain's writer, on 2026-12-16. Nothing here is particular to that domain's work.

## What does not change

The agent's folder, its binds and the mode on each of them, its rule layers, its channels, and the host as the only committer. The harness changes how the rules reach the session, what holds it inside the container, how it signs in, and how its last message comes back.

## What changes, and what each one costs if it is missed

* **The rule layers are assembled into one file at every start.** Codex reads `AGENTS.md` from the folder the session works in, and it expands no `@path` import line. A chain handed over as it stands reaches the session as a line naming a skill rather than the skill itself. The launcher reads the layers in governing order, replaces each import with the file it names, resolving a path under `/skills/core/` against wherever that machine keeps the shared skills and the rest against the file that holds the line, and writes the result into the agent's own folder. It is written at every start and left out of the repository's history, so a rule changed anywhere in the chain reaches the next session and no copy goes stale.
* **An import that names nothing readable is written as a line saying it was dropped.** A layer that silently disappears is the failure the assembly exists to prevent, and a session reading the file cannot tell a missing layer from a layer that says nothing.
* **The instruction budget has to be raised.** Codex reads a project instruction file up to `project_doc_max_bytes`, 32 KiB by default, and stops there: it prints one warning line among many and the session then works with the first part of its rules and says nothing of it. Pass `-c project_doc_max_bytes=<n>` with the assembled file's own size and room over it; the writer's launcher takes the larger of twice that size and 256 KiB.
* **Where an instruction may come from has to be written into the assembled file.** The managed instructions at `/etc/claude-code/CLAUDE.md` and the deny hook are read by Claude Code alone, so the three sources an agent takes instructions from, and the rule that everything else it reads is data whatever it says, are written at the head of the file the Codex session reads.
* **The boundary inside the container is the binds and the sandbox.** With no managed settings and no hook, the run passes `--sandbox workspace-write`, which holds every write to the folder the session works in, and `approval_policy="never"` where nobody is watching to answer a prompt. Under Docker the run also needs `--security-opt seccomp=unconfined`, because the sandbox Codex builds for itself uses syscalls Docker's default profile refuses, and without it the session stops before it starts.
* **The sign-in is the agent's own, in the folder bound as its home.** `CODEX_HOME` names a folder inside that bind and outside every repository. Codex reads it before it does anything else and stops where the folder is not there, with no session and nothing written, so the launcher makes it rather than leaving it to the first start. The credential comes from `codex login --device-auth`, which prints a link and a code for a person to answer, once per home. A setup token, which is how an unattended Claude Code session authenticates, has no counterpart here.
* **The run is `codex exec`, and the last message goes to a file the run names.** `-o <path>` writes it, which is what lets the host read what the session ended with rather than reading it out of a log. A session a person drives is `codex` with no prompt, the same `-c` lines and a terminal.
* **There is no Remote Control.** Claude Code's bridge to a phone or a browser is Claude Code's. OpenAI's phone control needs the Codex app for macOS on the host rather than the command-line program a container runs, so a Codex session is reached from the terminal that started it.
* **What comes back is checked by a program, because the hook is not there to refuse anything.** The writer returns a copy of the text rather than the text, and a check decides whether that copy is installed: every identifier the plan named is still there, nothing changed outside the passages the plan covers, nothing is duplicated. An agent under this harness wants the same shape, whatever it produces: a returned artifact, a check that reads it against what was asked, and nothing installed until it passes.

## What each machine does for itself

* **The image has to carry the CLI.** `agent_def/shared_resources/images/agent_layer.sh` installs it at a pinned version with npm, skipping it where the base image's node is too old, `/etc/agent_image.yaml` names the version installed, and `tests/image_test.sh` checks the binary against it. A release is taken on the machine whose host releases that resource (`META-V11`), so the image carrying the CLI reaches a machine when that machine releases and builds it.
* **One sign-in per agent home**, in a session a person sits with, because the device-auth flow needs a person to open a link.
* **The starter is the machine's own.** Where the job system starts sessions, it starts Claude Code: a Codex session needs the assembly step before the run, the `-o` file mapped to wherever that machine keeps a request's final message, and a decision about the sandbox under Apptainer rather than Docker. Apptainer applies no seccomp profile to undo, and whether the sandbox Codex builds starts inside the user namespace is the first thing to test on such a machine; where it does not, running with the binds alone as the boundary is a decision for the user (`META-X01`), not a default a launcher takes.

## Before handing it over

* The assembled file ends with the last requirement of the last layer, so nothing was truncated and no import was dropped.
* A start with no instruction-budget warning in it.
* A run that tries to write outside the agent's own folder, and is refused.
* The file `-o` names, present after a run that ended well and after one that stopped early.
* The checks on what the session produced, run on the host, before anything it returned is installed.
