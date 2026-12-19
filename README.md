# The Meta-Agent and the general agent definitions

The Meta-Agent is the agent-systems architect. It maintains the agent systems that do
the user's work, domain by domain: a domain is a field of work with its own repository
of agent types, its own projects and, where its results need one, its own contract. Two
exist today, bioinformatic analyses on the UNC cluster and story writing on the user's
Mac, and `docs/setting_up_a_domain.md` is how the next one is stood up beside them
without a code change. This repository is the general one, cloned on every machine: it
holds this agent, the tools that start every agent of every domain, and under
`agent_def/` the agent types every domain uses, with the shared skills, the image
definitions and the job system inside.

`CLAUDE.md` is this agent's specification; `docs/agent_architecture_spec.md` and
`docs/agent_registry.md` describe the system it maintains; `QUESTIONS.yaml` holds every
decision as the question it answered, and `docs/decisions.md` is the archive of the
records written before it; `docs/system_state.md` is the generated record of what
exists (`python3 tools/system_state.py`); `diagrams/` draws measured figures.

## What the architecture gives you

The features worth knowing before reading anything else, each with the mechanism that provides it. The design behind each is in `docs/agent_architecture_spec.md`, and the per-component detail in `docs/agent_registry.md`.

- **The data cannot be damaged, whatever an agent is told.** Every session runs in a container whose binds are decided before it starts: datasets and finished results are mounted read-only, an agent never controls its own binds, and the repositories are mirrored where no agent can reach, so even a wiped folder or a rewritten history is recoverable.
- **Nothing grades its own work.** The work and the checking are never one session: five auditors read the finished analysis read-only, each answering its own question. The auditors are themselves tested: Loki plants hidden faults in a copy of a project, and Heimdall scores which auditor caught each one, by fault class, so trust in an auditor is measured rather than assumed.
- **A result stands without the agent.** Every result comes from a canonical script that reruns with the pinned image, the pinned data and no agent, and the reproducibility auditor reruns the analysis in a disposable clone and compares the outputs.
- **A lesson learned once is learned everywhere.** A rule starts where the fault was found and is promoted as far as it holds: to one agent, to its type, to a domain, to every agent, with the copies below removed. Each rule is one line with an id, so it can be cited and argued with.
- **Replies are read once, not twice.** One writing skill governs every reply and document, and a program refuses a reply before it is sent: formulaic AI prose, an identifier with no words in front of it, a time in a zone the reader does not work in, a command that cannot be pasted, a bullet headed by a label instead of a finding.
- **Running it is a queue of decisions, not a queue of prompts.** An agent never halts at the first question it cannot answer: it finishes everything that does not depend on the answer and writes each decision to one page the user answers when free, with the options, the costs and a recommendation. What changes a claim, drops data, spends compute or cannot be undone stays the user's.
- **Context is spent deliberately, and measured.** What a session is handed is measured rather than guessed, a separate agent matches every job's requests to what it used without changing what is computed, and a session ends by digesting its conversation into a page, with one roll-up over the digests, so the next session reads a page rather than a transcript.
- **Several conversations, one agent.** Later sessions of an agent are named clones that check out a path before changing it, share only what is on disk, and hand work on through inboxes rather than by interrupting a running session, so nothing is lost when a session ends before it speaks.
- **It runs while the user is away.** Agents start unattended through the job system with every decision written into the item that started them, save what they cannot decide, and reach the user's phone through remote sessions, so time away is time several agents are working.

## Paths in this file

This file is tracked and the repository is cloned on machines whose filesystems differ,
so every block below writes `$TREE` for the folder that holds the whole tree, the
`agent_work` folder that contains this clone. The gitignored `DSB_README.md` beside
this file records this machine's value once and holds each block filled in, ready to
paste; `system/config.yaml` is where the machine's paths are declared for the tools.

## The first start on a new machine, and the start after a move

One script reads nothing but its own location, so a move cannot leave it stale, and it binds one parent folder read-write: the folder that holds the agent definitions, the agents' work, the scratch space and the sign-ins, which is the folder two above this clone. The session it starts follows the `machine-setup` skill: it reads what the script found on the host, asks what the machine cannot tell it, writes `system/config.yaml` with `tools/setup_machine.py`, and ends by giving the ordinary start. On a moved machine the same session runs the repointing command over the whole folder. The parent's write sentinel goes when the script exits, so the broad bind is this one session's.

**On a login node:** clone the repository as `meta` inside an empty `agent_work` folder of the parent you choose, build the image where none is, and start the bootstrap session. The first run under Slurm submits the image build as a batch job of about an hour and prints its job id; run the last line again when `agent_image-<job id>.log` beside the recipes ends with `Done:`. The session comes up with a first message naming the skill.

```bash
PARENT=<the folder that will hold agent_work>
mkdir -p $PARENT/agent_work && cd $PARENT/agent_work
git clone git@github.com:pirl-unc/meta-agent.git meta
bash meta/tools/bootstrap.sh
```

**On your Mac:** the same, with Docker Desktop running; the build runs in the foreground, since there is no scheduler, and the start is the same line. `--print` shows the command and runs nothing; `--check` runs the guard's checks; `--build` builds the image and stops.

```bash
cd ~/agent_work
git clone git@github.com:pirl-unc/meta-agent.git meta
bash meta/tools/bootstrap.sh
```

## If something will not start

Every path here is a host path, typed outside any container. The two rescue routes, for
a broken launcher or a Claude home with no login, are at the end of this file.

**On a login node:** start this agent. The first line defines the shell names and
belongs in `~/.bashrc`; it reads the `agent_work` folder from its own location, so a move of it needs no edit.

```bash
TREE=<where agent_work sits on this machine>
. $TREE/meta/tools/bashrc_agents.sh
meta
```

**On a login node:** after the `agent_work` folder has been moved, repoint every path a start reads,
then ask whether every agent of every project would start. The first command prints
what it would change and changes nothing; the last prints a bind source that is
missing, and nothing when every one is there.

```bash
python3 $TREE/meta/tools/repoint_after_a_move.py
python3 $TREE/meta/tools/repoint_after_a_move.py --rewrite
python3 $TREE/meta/tools/check_bind_sources.py
```

**On a login node:** when no job runs and no unattended session starts, install the
repaired machine config over the running release of the job system and start the
broker again. It prints a job id, and `broker.log` beside the release fills within a
minute.

```bash
J=$TREE/meta/agent_def/shared_resources/jobs
cp $J/repo/site.yaml $J/versions/current/site.yaml
sbatch --export=ALL,JOBS_DIR=$J $J/versions/current/broker.sbatch
```

## Layout

This folder is `meta/` at the top of the one-folder-per-agent tree, mounted at
`/workspace`, beside the machine's domain repository or repositories (on the cluster
`analysis_agent_def/`, on the user's Mac `story_agent_def/`), the domain's projects
(`analyses/` on the cluster), `system/` and `adversarial_runs/`. A domain's own agent
types live in its own repository; what every domain shares lives here.

```text
meta/
├── CLAUDE.md                 # Meta-Agent specification (loaded every session)
├── README.md                 # this file: generic paths, tracked
├── DSB_README.md             # this machine's paths and filled-in blocks; gitignored
├── QUESTIONS.yaml            # every decision, each as the question it answered, with
│                             #   the open ones; tools/questions_check.py checks it
├── WORKLIST.md               # the work this agent has still to do, in the order it goes,
│                             #   each item with whose it is and what it waits on
├── ASKS.md                   # every agent's open asks, rewritten by asks.py; not tracked
├── agent_registry.yaml       # the agents that belong to no project: Loki, Heimdall,
│                             #   the Resource Audit and this agent, each with its binds
├── cheatsheet/               # one folder per machine: the page the user loads that
│                             #   machine's Meta work back from (project-cheatsheet skill)
├── docs/
│   ├── agent_architecture_spec.md   # normative design; changes when the design does
│   ├── agent_registry.md            # what each component owns and does not own
│   ├── decisions.md                 # the archive of decision records written before
│   │                                #   QUESTIONS.yaml; takes no new record
│   ├── components.yaml              # where each component lives
│   ├── projects.yaml                # every project, mounted or not; its last section
│   │                                #   records that the older layout's folders are gone
│   ├── layout.md                    # what each folder of the tree holds
│   ├── setting_up_a_domain.md       # how the next domain is stood up, step by step
│   ├── setting_up_an_agent.md       # how a new agent is, from whether it is one at all
│   ├── setting_up_a_machine.md      # what a machine's system/ folder holds and why
│   ├── system_state.yaml            # generated by tools/system_state.py; never edited
│   ├── system_state.md              # its rendering
│   ├── measured/                    # generated rows about what sessions cost, read by
│   │                                #   the Resource Audit: skill_loads.jsonl and its
│   │                                #   README, which names every field
│   └── meta_agent_build.md          # how to build the image and run the Meta-Agent
├── diagrams/                 # context_ladder/: a measured figure of what a session is
│                             #   handed, generated from its own script, not tracked. The
│                             #   two charts of the architecture are in the analysis
│                             #   domain's repository, under shared_resources/diagrams/
├── tools/                    # what starts every agent (launch_agent.py, start_agent.sh,
│                             #   bootstrap.sh, run_meta_docker.sh), the machine's setup
│                             #   and repair (setup_machine.py, repoint_after_a_move.py,
│                             #   check_bind_sources.py), the channels (inbox.py, note.py,
│                             #   outbox.py, asks.py), the sessions (clones.py,
│                             #   checkouts.py, live_sessions.py, prune_transcripts.py),
│                             #   the state and the pins (system_state.py, pins.py,
│                             #   repin_image.py, questions_check.py), and what sessions
│                             #   cost (skill_use.py, rule_use.py); each tool's header
│                             #   says what it does, and a test_*.py beside it checks it
├── comms/                    # this agent's own channels: inbox/, which is tracked, and
│                             #   outbox/, asks/, NOTES.md and the reader sessions' slots
│                             #   in clones/, which are traffic and are not tracked
├── digests/                  # one page per past session of this agent, written at a
│                             #   sleep from that session's conversation
├── rollup.md                 # the one page over every digest, printed at every session
│                             #   start; the conversations and transcripts it points at
│                             #   stay in this agent's Claude home, which is not tracked
├── agent_def/                # the agent types every domain uses, one folder each
│   ├── shared_resources/     #   the rules every agent follows, the core skills, the job
│   │                         #     system and the image definitions; each versioned
│   │                         #     resource is its own repository and is not tracked here
│   ├── meta/                 #   this agent's own type rules
│   ├── project_manager/      #   the manager and the communicator: the general rules of
│   ├── communicator/         #     each, which a domain's own folder of the same name
│   │                         #     refines
│   ├── loki/                 #   the two that test any domain's auditors
│   ├── heimdall/             #
│   └── resource_audit/       #   a specialist defined and working here: its definition is
│                             #     tracked and its running files are not
├── scratch/                  # temporary material: a handoff between sessions, a running
│                             #   note, a draft, a superseded proposal; not tracked
└── staged/                   # host scripts waiting for the user to run them, with the
                              #   log of each run beside it; the logs are not tracked
```

A domain's repository holds its agent types, whole ones and refinements of the general
ones, and what its work rests on: the analysis domain's holds the Analysis Contract,
the three analysis libraries, the analysis skills' home and the two charts of the
architecture, and the story domain's holds its own types and records on the user's Mac.

## The charts under `diagrams/`

What is kept is each chart's source and its generator; the HTML, PDF and SVG they produce are not tracked, and the one rendering that is tracked is the PNG of the analysis chart's first page, which the analysis domain's README shows on GitHub (`META-D09`). This block, run in `/workspace`, rewrites all of them, the PNG included, and prints the path of every file it writes:

```bash
python3 diagrams/context_ladder/draw_context_ladder.py
G=/managed/agent_resources/skills/repo/core/schedule-gantt-chart/schedule_gantt.py
cd $TREE/analysis_agent_def/shared_resources/diagrams
T="The agent architecture"
for c in adversarial_loop analysis; do
  U=${c^^}
  python3 $G $c --project "$T" -o $c/$U.pdf --html $c/$U.html
done
pdftoppm -png -r 150 -singlefile analysis/ANALYSIS.pdf analysis/ANALYSIS
```

Without `--project` the generator titles each chart after its folder name. The context ladder is a measured figure, so a fresh draw carries today's numbers rather than the ones the last draw found.

## Several sessions of one agent

The first session of an agent that is open is the primary and writes as it always has. A later one is a reader: everything mounted read-only except its own workspace, its own Claude home and the inboxes it may post into, so it reads, answers and queues work, and changes nothing. Which it is is decided by the launcher before the container starts, because write access is a bind (`ARC-CM18` to `ARC-CM21`). Starting a second session is running the same launcher again in another terminal; nothing has to be started first.

* `tools/clones.py list <setup>` says who holds which slot, and `claim` and `release` are what the launcher calls.
* `tools/clone_names.yaml` holds the slot names: ordinals by default, a themed list beside them, and an override per agent.
* A reader signs its replies with its slot name after the agent's short name, which its stop hook checks.

## Reaching an agent

Three channels, and they are not interchangeable.

- **`comms/inbox/`**: an instruction from the Meta-Agent, printed when the
  agent next starts. It arrives with every decision already made, because an
  unattended session cannot stop to ask. Written with `tools/inbox.py`.
- **`comms/NOTES.md`**: a note from the user, for an agent that is busy. Its
  decisions are not made. The agent's `Stop` hook shows it the moment the agent
  would otherwise finish, and its `SessionStart` hook shows it if nothing was
  running. Written with `tools/note.py <agent> "<text>"`, or by editing the file.
  The agent moves each one it has dealt with to `NOTES.done.md`.
- **`comms/outbox/`**: the agent's channel back, read at this agent's start
  and closed with `tools/outbox.py --resolve`.

`python3 tools/note.py --list` names every agent and how many notes are open for it.

## Where this machine's paths are written

Three places, each with one job, and no host path is written into a tracked file here.

- **`system/config.yaml`** declares the machine for the tools: the root of the `agent_work` folder,
  the machine's domain, what lies outside the root, each project's data and how jobs
  run here. `tools/setup_machine.py` writes it; nothing edits it by hand.
- **The registries** declare the binds: `agent_registry.yaml` here for the agents that
  belong to no project, and each project's own registry for its agents.
  `tools/start_agent.sh` builds the run command from both, which is why a session is
  started by naming the agent and never by pasting a bind list.
- **`DSB_README.md`**, gitignored beside this file, is for the person at the keyboard:
  this machine's `$TREE` value and each of this file's blocks filled in, ready to
  paste.

An agent that has not moved into the `agent_work` folder keeps the older pair instead, a tracked
`README.md` beside a gitignored `DSB_README.md` holding its host paths and a complete run
command, because such a setup has a run script of its own and no registry row. The RAFT
assistant's `DSB_README.md` is the one example left on the cluster.

## The image

The Meta-Agent runs in the shared `agent_base` image (no R), built from
`agent_def/shared_resources/images/agent_base.def` as that directory's README
describes, or in Docker from the `Dockerfile` beside it. `docs/meta_agent_build.md`
has both routes, with the one command each takes. This repository keeps no image definition. The Meta-Agent is the only
agent that binds `images/`, so it can maintain the definitions and pin
builds into project locks.

## Starting a session

Every agent under `agent_work` starts the same way, by the entry its registry gives it. This
agent belongs to no project, so it is started with its name alone. The first form opens
the `tmux` session, the allocation and the container; the second is for inside an
allocation already; `--print-binds` prints what it would bind, and from where, and
starts nothing.

```bash
bash meta/tools/start_agent.sh meta
python3 meta/tools/launch_agent.py meta
python3 meta/tools/launch_agent.py meta --print-binds
```

On a machine with no Apptainer and no Slurm, which a Mac is, the counterpart is a Docker build of the same base image and a run command built by hand rather than from the registry:

```bash
cd meta/agent_def/shared_resources/images
docker build -t agent_base:$(tr -d '[:space:]' < VERSION) .
cd ../../..
bash tools/run_meta_docker.sh
```

Mac Meta defaults to Codex. Use `bash tools/run_meta_docker.sh --sign-in` once if Codex needs authentication. Its credentials and sessions live in the private Meta home outside Git. Use `bash tools/run_meta_docker.sh --continue` to resume the newest Codex session or `--resume` followed by a session ID to select one. Use `bash tools/run_meta_docker.sh --claude` for Claude Code with Remote Control. Add `--continue` or `--resume` and a Claude session ID after `--claude` to resume Claude history. The launcher does not start Codex Remote Control.

Use `--print` to inspect the Docker arguments or `--check` to run the container guard without opening a session. The launcher binds Meta, its private home, local domain definitions and configured project folders read-write. Skills and references are read-only. When the Mac container cannot read `system/config.yaml`, the handoff and generated state checks say so. Check those records on the machine that mounts the analysis projects.

The entry named `meta` in `agent_registry.yaml` is the one place this agent's image, its
working tree and every one of its binds are written out, so a change in what a session
can reach is a change there. What each analysis produced is bound read-only on top of the
tree, so no command in this container can change or remove a result. A project's dataset
is bound read-only and at its own host path, so a path written here is the path a host
run resolves. The lab reference root is bound read-write for the convention and the index
at its root; the builds under it are the RAFT agent's to import.

Every path bound read-write must contain `.allow_agent_work`, or the image refuses to
start; the launcher creates the folder and the marker. Anything else the guard finds
wrong (a skill link that does not resolve, a version other than a lock pins) is a warning
on the terminal and in `claude_home/agent_guard_warnings.txt`, and the agent starts so it
can fix it.

The image version in the entry is a pin like any other: `tools/pins.py` counts it, and
`tools/repin_image.py --image agent_base` moves it.

## Starting without the start script

Two routes, in the order to try them. Neither needs `tools/start_agent.sh`, which only opens the `tmux` session and the allocation before calling the launcher.

### The launcher alone, inside an allocation

This is the ordinary start with the shell script taken out: the launcher still reads the `meta` entry of `agent_registry.yaml`, so the session gets every bind that entry names and the usual Claude home at `/claude_home`.

**In an interactive session:** the first two lines open the session and the allocation on the login node, and the third starts the agent. `--dry-run` in place of no argument prints the container command and starts nothing.

```bash
tmux new-session -s meta-1
srun --pty -p interact -t 8:00:00 --mem=16g --cpus-per-task=2 bash
python3 $TREE/meta/tools/launch_agent.py meta
```

### The container by hand, with the stored token

For when the launcher itself is broken, the machine config is unreadable, or the Claude home at `system/homes/meta` has no working login. It mounts the whole of the parent folder that holds `agent_work` read-write, signs in from the stored token instead of the home's login, and runs `claude` directly rather than through the image's guard, so no bind needs `.allow_agent_work` and nothing is checked before the session starts.

**In an interactive session:** the first two lines open the session and the allocation on the login node, and the rest starts the container; it ends at this agent's prompt. If the scheduler is what is broken, the `apptainer` line runs anywhere a container runtime does. Raise the version in `IMG` when the `meta` entry's `image_version` rises; `PARENT` is the folder that holds `agent_work`.

```bash
tmux new-session -s meta-rescue
srun --pty -p interact -t 8:00:00 --mem=16g --cpus-per-task=2 bash
PARENT=<the folder that holds agent_work>
M=$PARENT/agent_work/meta
S=$PARENT/agent_work/system
IMG=$M/agent_def/shared_resources/images/versions/v0.1.19/agent_base.sif
export CLAUDE_CODE_OAUTH_TOKEN=$(cat $S/secrets/jrr.token)
B="--bind $PARENT --bind $M:/workspace"
B="$B --bind $M/agent_def/shared_resources/skills:/managed/agent_resources/skills"
apptainer exec $B --home $M/claude_home --pwd /workspace $IMG claude
```

Two of those binds are there to make the session behave like a normal one: this folder at `/workspace`, which the rule file, the hooks and every tool name, and the skills collection at `/managed/agent_resources/skills`, where the skill links in `.claude/skills/` point, including the communication-style skill that the reply hooks read.

What such a session does not have:

* the Claude home the ordinary sessions use, because `--home` points at `claude_home/` here, so it starts with no memory, no roll-up and none of the digests;
* the read-only view of the analyses' outputs and the read-write boundary around them, since the whole parent folder is mounted read-write and no guard ran;
* the lab reference root, the projects' datasets and the machine config, which sit outside the one directory this mounts.

Point `--home` at `$PARENT/agent_work/system/homes/meta` instead to get the memory and the roll-up back, and drop the `export` line when that home's login works.
