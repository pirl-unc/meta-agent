# Setting up a new agent

For the Meta-Agent session that has to stand one up inside a domain that already exists. Standing up a whole domain is `setting_up_a_domain.md` beside this page, whose sections on registering a component and on creating each new agent folder's channels and hooks are the same work this page states in full. Every mechanism named here is read from the files it describes, and the page that owns each fact is named, so this one can be checked rather than believed.

## Before anything: is it an agent at all

An agent is an independent role, judgment, permission or audit boundary. A reusable procedure is a skill, a deterministic operation is a tool or a library, and anything else is ordinary instructions in an agent that exists (`META-J07`). More agents are not better (`META-J06`), and every one costs a registry row, a rule file, a Claude home, a sign-in that expires, a folder in every project it serves, and a place in the backlog of channels somebody reads.

The test the user applies is whether the responsibility is persistent: a thing somebody has to own next month, not a thing to do once. Where it is not, write the instructions into the agent whose question already covers it.

Creating a major new agent class is proposed, never made (`META-X01`).

## What an agent is, mechanically

* **One folder, in one place.** An agent that serves a project has a folder of its own in that project, named after the agent, and that name is what its registry row and the contract's path helper both use. An agent that belongs to no project has a folder outside one: Loki's and Heimdall's are their type folders under `meta/agent_def/`, the Resource Audit's is its own folder there, and the Meta-Agent's is `meta/` itself (`docs/layout.md`).
* **One place that states every bind, which is the whole write boundary.** On a machine the job system runs, that place is a registry row: `meta/agent_registry.yaml` for an agent with no project, and that project's `meta_data/agent_registry.yaml` for an agent that has one, printed as the launcher resolves them by `launch_agent.py <project> <agent> --print-binds` (`META-R05`). On a machine with no Slurm and no job system, it is the domain's own run script under `<domain>_agent_def/shared_resources/`, which builds the binds from the folders it finds and prints them with `--print`. Either way one file states them, no page copies them, and the mode on each bind is the boundary.
* **Four rule layers, and a `CLAUDE.md` that holds nothing of its own.** `ALL_AGENT_RULES.md`, then the type's `AGENT_TYPE_RULES.md`, then the domain's refinement of that type where there is one, then the project's `PROJECT_RULES.md` and the agent's own `THIS_AGENTS_RULES.md`. The more general governs where two disagree, and the agent's `CLAUDE.md` imports them in that order (`docs/layout.md`, "The rule layers").
* **A type folder is looked for in the domain first and in `meta/agent_def/` second.** A type both define has code in both: the general type's and the domain's refinement beside it.
* **The host is the only committer.** No container holds a project's `.git`. An agent's own folder in a project is committed for it by the host's commit pass; an agent whose folder is inside the Meta-Agent's repository has no `.git` of its own either, and the Meta-Agent commits it from the message that agent leaves.

## What the user decides before any of it

Each of these is a decision no agent takes alone (`GEN-Q04`) or a change to propose rather than make (`META-X01`). Write one ask per decision with `tools/asks.py --ask`, and carry on with everything that does not depend on the answer (`GEN-Q01`).

* **That it is an agent**, against the test above.
* **Its question.** Every type file opens with the one question that agent answers, and the question is what later tells whether a session did its job. Write it before the rules, not after.
* **Which harness runs it.** Claude Code unless there is a reason, and the Codex CLI where the work wants the other account's models: what that changes, from the rules a session reads to what holds it inside the container, is `running_an_agent_under_codex.md` beside this page, and it is the user's decision (`MQ186`).
* **Which image it runs.** An existing one costs nothing: `agent_base` has no R and no data, `agent_r` has R with the shared library. A new image is a definition, a release and a rebuild, and the build is the user's to run (`META-S01`).
* **What it may read and what it may write**, which becomes the registry row. Widening a filesystem boundary or raw-data permission is the user's (`META-X01`).
* **Whether it audits anything another agent produces.** An audit boundary is why independence is protected, and weakening it is the user's.
* **Whether it needs batch compute.** That is its own six steps, below, and the last of them is a job-system release the user runs.
* **Every point at which its first unattended session would stop to ask.** List them before writing the first inbox item and put them to the user, because an unattended session cannot stop to ask anything (`META-M05`).

## The order of the work

### 1. The type folder and its rules

`<domain>_agent_def/<type>/` for a type the domain defines, or `meta/agent_def/<type>/` for one every domain uses, with `rules/AGENT_TYPE_RULES.md` in it. That file states the agent's question, its boundaries, its interfaces and the decisions the user has made, and nothing else: it does not restate the contract, describe the code's API, record state, or repeat a check a hook or a validator already makes (`META-R01` to `META-R04`). Every requirement is one line with a stable id (`IFM-D06`, `IFM-I01`), and the `instruction-file-maintenance` skill governs the file from its first version.

Write no claim into it that the agent's code has not demonstrated in the image it will run in (`META-M12`).

Where the agent's work is mostly writing code, which is the analysis agent and a web application agent of either half, two requirements the user has already decided go into that file: the code is the shortest that does the work and stays readable, so that ten lines are not written as a hundred, and the independent pieces of a step run in parallel across the cores its job holds rather than one at a time, with the worker count read from the job's allocation and never from the node's core count (`MQ150`, `MQ151`). An agent that writes code only as part of another question is not held to them.

### 2. The folder the agent works in

For an agent of a project, the folder in that project, with `output/` shaped as the contract names it for that kind of agent, `lib/` for code it reuses, and `scratch/`. For an agent with no project, the folder outside one. The agent writes its own `THIS_AGENTS_RULES.md`; this agent does not write it for it (`META-R06`).

### Where the domain has no registry and no job system

A domain whose machine runs neither Slurm nor the job system has no registry file and no unattended session. Its own run script under `<domain>_agent_def/shared_resources/` builds each agent's binds from the folders it finds, and every session is one the user sits with.

* The type folder and its rules, the folder the agent works in, the channels and the skills are the same work, in the same order.
* The registry row and the batch-compute steps do not apply, and neither does the first inbox item written for an unattended session: the user starts the agent and talks to it.
* A new agent's `output/` needs one tracked file in it, naming what the folder holds: the guard's marker is ignored, Git carries no empty folder, and a script that finds an agent by that folder finds nothing in a fresh clone.
* What that script decides from a folder's name is what to read before adding a folder to a project: which type's rules the agent is given, which other folders it may write, and where its sign-in is kept.
* Several agents of one type run at once by having one folder each in the project, the type's name and then that name with a number after it, and each one signs in once in its own Claude home.
* The check before handing it over is that script's own `--print`, read against what the agent may see, and that domain's test of the script, which says in which mode each folder is bound.

### 3. The registry row

In the project's `meta_data/agent_registry.yaml`, or in `meta/agent_registry.yaml` for an agent with no project: its type, its image, its short name, its kinds, its category, what it outputs, its working directory, and every bind written out. The pattern every agent follows is the project read-only, its own folder in the project read-write, its rules read-only above it, its type's shared code read-only beside it, and nothing bound twice (`docs/layout.md`, "The binds").

### 4. The channels

`python3 tools/inbox.py <workspace> --install` creates `comms/inbox/done/`, `comms/outbox/resolved/` and `comms/clones/`, and writes the `SessionStart` hook that prints the inbox. Pass `--no-outbox` only for the Meta-Agent's own workspace, which has no reader above it.

It adds the four skills every agent gets only to a folder whose `.claude/skills/` already holds one link into the collection, because that link is how it finds the collection's root. A folder made from nothing has none, so it reports that it linked no skill and the links are made from the agent of the same type in another project, each one a symlink to `/skills/core/<name>` or `/skills/<collection>/<name>`: a container path, resolved inside that agent's own container. An agent whose skills are not linked loads none of them, and a `CLAUDE.md` line importing one reaches nothing.

### 5. The hooks and the skill links

`staged/reinstall_session_hooks.sh`, on the host. It installs the check-out hook that keeps two sessions of one agent from overwriting each other, the session-start collision check, and the skill links, for every agent folder. It runs on the host because an agent's own folder inside a project is read-only to this agent.

### 6. The skills

`core/communication-style`, `core/reader-clone`, `core/session-checkouts` and `core/session-digest` go to every agent, and `core/evaluator-conventions` to every evaluator (`META-W06`). A skill written for one domain stays in that domain until a second needs it (`META-W07`).

### 7. Batch compute, where it needs it

The six steps are the job system's README, "Give an agent batch compute": the agent in `repo/site.yaml` with its role, a role in `repo/agents.yaml` where none fits, `spool/<agent>/`, the two binds in its own run block, the rule in its file naming each job stably so the tuning folder can key on it, and the release, which is the user's to run. `python3 registry.py show <agent>` prints what the agent would get before any of it is committed.

### 8. The first inbox item

It runs every helper library's self-test in the image the agent will run in, before the first real work (`META-M12`, `GEN-K06`), and it carries the answer to every question listed under "What the user decides" above, because an unattended session cannot stop to ask. Write the item, then submit the session; an item with no session is never read, and a session with an empty inbox does nothing and says so.

## Check it before handing it over

The launcher resolves the binds and the code version without starting anything, which is where a wrong row shows. Read the bind list in that output against the registry row rather than against what you meant to write.

**In an agent session:** from `/workspace`. The first prints the binds as the launcher resolves them; the second prints the whole start command and starts nothing.

```bash
cd /workspace
python3 tools/launch_agent.py <project> <agent> --print-binds
python3 tools/launch_agent.py <project> <agent> --dry-run
```

Two things a dry run does not catch, and both have cost a session:

* **A bind source that does not exist stops the container with no output at all.** Apptainer fails before anything writes, so `stdout.log` and `stderr.log` are both empty. Test every source path exists before the first unattended run.
* **Code that spans both definition repositories.** A type the general repository defines and a domain refines has its library in one and its tools in the other, and anything that asks one repository about a path in the other gets `is outside repository` and exit 128. That killed every project manager's session for days with empty logs until it was found; the job system now asks each repository for its own paths, and a new agent of that shape should have one unattended session run end to end before it is relied on.

## What a new agent's rule file never holds

A copy of the contract, a description of the code's API, the project's state, a check a hook or a validator already enforces, a date or a decision id, or an account of how anything was done before (`META-R03`, `IFM-H01`, `IFM-H02`). Where a rule can be enforced by a tool, enforce it there instead (`META-R04`).

## When the answer turns out not to be an agent

Three things this page's work usually turns into instead, each cheaper and each reversible: a skill, where the thing is a procedure more than one agent follows; a tool with its tests, where it is deterministic; and a few requirements in the rule file of an agent whose question already covers it. Preferring one of those to a new agent is not a lesser outcome. It is the outcome that leaves nothing new to sign in, to commission, to read a channel for, or to retire.
