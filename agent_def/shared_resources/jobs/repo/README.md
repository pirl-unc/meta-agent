# Jobs: batch compute for the agents

An agent that needs compute writes a request into its own folder under
`spool/`; a program on the host turns each request into a Slurm job that runs
the command inside that agent's image with that agent's binds, and writes what
happened next to the request. The request says only *what* to run. *How* it
runs (the image, every bind, whether each is read-only) is decided by the host
program from the registry of a released version, which no agent can write: a
submitted job can never have more access than the agent that asked for it
(D-103). Every number that decides how fast a job runs (which partition, how
many CPUs, how much memory and time) is in `tuning/policy.yaml` and
`tuning/settings/<agent>.yaml`, which the Resource Audit edits from what the
jobs recorded; nothing pins those, because they change how fast work runs,
never what it produces (D-24).

## Intended location

```text
<AGENT_RESOURCES_DIR>/jobs/        # beside contracts/, skills/, images/
```

The Meta-Agent mounts it at `/managed/agent_resources/jobs` read-only, with `spool/` and
`control/` read-write, where it requests sessions (D-104, D-105). It writes the source
folder through the repository that holds it, and `versions/` is read-only to it by a row
of its own, so the copy the host runs is one no agent can write. Every agent that submits
jobs mounts this folder read-only at `/jobs`, plus its own spool folder read-write. The
tuning files are not here: they are in the Resource Audit's own output folder, which that
agent writes and site.yaml's `paths.tuning` names (MQ96). The token every unattended
session authenticates with is not here either but in `<AGENT_RESOURCES_DIR>/secrets/`,
which no container binds.

## Layout

```text
jobs/
├── repo/                    the source: one folder of the repository that holds this one
│   ├── agents.yaml          what each kind of agent may touch: image, binds and modes, kinds of job
│   ├── site.yaml            where things are on this host and which agents exist (gitignored)
│   ├── registry.py          reads the two and resolves what one job or session runs with
│   ├── broker.py            the host program; broker.sbatch keeps it running as a Slurm job
│   ├── jobs.py              what an agent runs: submit, wave, status, wait, cancel, list
│   ├── tools/               session.py, loop.py, trust_loop.py, report.py, commit_audits.py,
│   │                        finding_rounds.py, loop_metrics.py, release.sh, and
│   │                        images_release_host.sh, which
│   │                        images/release runs to release and build the agent images (D-106)
│   └── tests/test_jobs.py   the whole path on a fake Slurm and a fake Apptainer
├── release                  link to versions/current/tools/release_host.sh; the user runs it
├── versions/
│   ├── vX.Y.Z/              a released copy of the tag plus its site.yaml: the only code that runs
│   └── current -> vX.Y.Z    moved by tools/release.sh; the broker follows it
├── jobs.py, tools           links into versions/current, so /jobs/jobs.py is the released client
├── README.md               link to repo/JOBS_FOLDER.md, the map of this folder
├── spool/<agent>/           that agent's requests; each agent mounts its own read-write
│   └── <job_id>/            job.yaml, status.yaml, stdout.log, stderr.log, slurm.sh (a copy to read), cancel
├── control/<agent>/         endorsements: the context a Meta-Agent or loop request may name
├── state/<agent>/           the broker's record of each request's context and the script it submitted
├── queue.yaml               the user's Slurm jobs, rewritten by the broker
├── allocations.yaml         every interactive allocation, from sacct
└── broker.log, loop_dashboard.html, mirror.yaml, notify.yaml
```

Nothing in `spool/` is executable authority: an agent's folder holds its requests
and their records, never a launcher.

## What an agent may touch

`agents.yaml` has one entry per kind of agent (a *role*): the image rule, the
kinds of job it may ask for, and every bind as a symbolic source, a target and a
mode. `site.yaml` says where the symbols are on this host, which projects are
here, and which agent has which role. `python3 registry.py show <agent>` prints
what a session of that agent gets; `python3 registry.py check` validates both
files.

A project may name further read-only input locations under `inputs` in
`site.yaml`, typically an earlier project whose data or outputs it reuses rather
than regenerates. The `analysis` role binds each of them at its own host path, as
it binds the project's own data, so a script reaches them through the same
`workspace/` symlinks in a batch job as in an interactive session. A project that
names none gets no such bind.

The rules the broker keeps, and `tests/test_jobs.py` pins:

- Every bind comes from the registry. A request cannot add a host path, change a
  target, change a mode, or name an image; fields that try are never read.
- The image is the released version the project's lock pins (or, for an agent
  without a project, the version its `site.yaml` entry names), checked to be a
  version and not a path.
- A request names a context only by key: `loki:<run>`, `project:<name>` or
  `layout:<name>` for a project, `trust:<run>` for a Claude home or a rerun clone;
  for an agent of a project's `agent_registry.yaml`, `run:<run id>` alone, an
  adversarial run in `agent_work/adversarial_runs/`. Only an *endorsed* request may
  name one other than the default: one beside which `tools/session.py`,
  `tools/loop.py` or `tools/trust_loop.py` wrote a file under `control/`, which
  they can do only in the Meta-Agent's container or on the host. The same holds
  for the two loop kinds, which run on the host.
- A job a session asks for, and a follow-up session, run with the context of
  that session: the broker stamps each request under `state/` the first time it
  sees it, before it refreshes any state.
- The Slurm script is complete when submitted: the apptainer command with every
  bind, then the program and its arguments. The broker submits it from `state/`,
  and Slurm copies it, so nothing an agent writes afterwards is read.
- A command is a program and its arguments. `jobs.py` submits a command holding
  shell syntax (`&&`, a pipe, a redirection) as `bash -c <command>`, so the shell
  runs inside the container; the broker never parses one.
- The tuning files hold only tuning. A key that would be authority (a bind, an
  image, a path, a Claude home) stops submission, and every tuning value that
  reaches the script is checked for shape.
- From image `guard_exec_since` on, a job runs through the image's startup guard
  (`apptainer run ... --exec`), as a session does, so the write-boundary check
  runs on both.

Not contained: the Meta-Agent, which writes the source folder. What protects the system
from a change there is the release, which shows the user every changed line before any of
it runs or is installed (D-105).

### A project that keeps one folder per agent

Two shapes of project run here. In the older one every agent works in the project's one
`workspace/`, and an auditor writes `workspace/audit/<subtree>`. In the newer one each
agent has a folder of its own in the project and writes its `output/`; the analysis
agent's workspace is `analysis/output/`. A copy of a project is built in the newer shape
beside the original, keeping the project's name, and the original keeps serving until the
copy replaces it.

Because the project's name is the same, the copy is a map of its own in `site.yaml`,
`layout_projects`, and a request reaches it as `--project layout:<name>`. What changes
for that session:

- It gets the role's `layout.binds` instead of its `binds`: the project read-only, this
  agent's folder read-write, its `rules/` read-only above that, the general rule tier at
  `/general_rules`, its own rules at `/agent_rules`, and its code and channels at
  `/agent_lib/{lib,tools,comms}`.
- `{setup}` is the agent's folder in the tree's `shared_resources/`, which `site.yaml`
  names as that agent's `layout_setup`; the folder's own name is the folder that agent
  writes inside every project there.
- It works in that folder rather than in `/workspace`, so the script passes `--pwd` and
  `AGENT_WORKDIR`, which the image's startup guard reads to know the write boundary.
  Images v0.1.16 is the first that reads it, and a project pinning an older one is
  refused with that reason.
- `AGENT_COMMS` names the channels beside its code, so the session's hooks read the one
  inbox the agent has; `AGENT_COMMIT` carries the commit of the library it runs, read on
  the host where that repository is whole.
- Its Claude home is unchanged: one agent has one home while both trees exist.
- The Reproducibility clone is a clone of the copy, so it has the copy's shape: the data
  link goes to `analysis/output/data`, and the clone sits in a folder of its own under
  `rerun_root`, never the directory the original project's clone uses.
- A job that session asks for inherits the context, so a recompute wave runs in the copy
  as well.

A role with no `layout` list cannot be pointed at a copy at all, and an agent with no
`layout_setup` in this location's `site.yaml` cannot either. A location with no such tree
names neither and is unaffected.

## How a job runs

1. Inside its container the agent runs
   `python3 /jobs/jobs.py submit --command "Rscript scripts/08_structure.R" --kind r_step`.
   `jobs.py` finds the one folder under `/jobs/spool/` it can write and creates
   `<job_id>/job.yaml` there: the program and its arguments (`argv`), any leading
   `NAME=value` words as `env`, the kind and the name (by default the script's
   file name).
2. The broker, every `poll_seconds`, sees the new folder and stamps its context.
   It sets the resources in this order: the kind's defaults from
   `tuning/policy.yaml`; then anything the agent asked for (`--cpus`, `--mem`,
   `--time`); then, winning over both, the entry for the job's name in
   `tuning/settings/<agent>.yaml`; then the caps. It builds the Slurm script from
   the registry, writes it to `state/<agent>/<job_id>.slurm.sh`, submits it with
   `sbatch`, and records the Slurm id, the resources and where each came from
   (`resource_source`), the context and the image in `status.yaml`.
3. On the compute node the script creates what the binds need, copies the
   project's lock, and runs the program in the agent's image at `/workspace`.
4. When the job leaves the queue, the broker reads `sacct` and writes the state
   (`COMPLETED`, `FAILED`, `TIMEOUT`, `OUT_OF_MEMORY`, `CANCELLED`), exit code,
   elapsed time, maximum RSS, CPU time (`cpu_time`, sacct's `TotalCPU`), node,
   start and end into `status.yaml`. Every time in `status.yaml` and
   `queue.yaml` is UTC with a `+0000` offset; the host's local clock, which
   `sacct` and `squeue` report in, is converted as it is read. `queue.yaml`
   lists each of the user's jobs with its CPUs, memory, time limit and start,
   so an interactive allocation can be costed without a session file.
5. The agent, which ran `python3 /jobs/jobs.py wait <job_id>` in the background,
   is told when that file says the job is final; the exit code is the worst job's.

A job that names another with `--after` is submitted with a Slurm dependency and
is cancelled, with the reason written, if that job fails. `jobs.py cancel` writes
a `cancel` file; the next loop runs `scancel`.

A session may name jobs too: `python3 tools/session.py <agent> --after <job id>
...` asks for a session that starts when those jobs have ended. Its Slurm
dependency is `afterany`, not `afterok`, because reading a failure is usually why
the session was asked for, and a failed job therefore does not cancel it. An
agent that submits an hours-long chain asks for its own follow-up session this
way and then ends, rather than holding a session open while nothing happens: an
unattended session ends when its foreground work does, so a background wait is
never seen through (D-76).

A dependency may also name another agent's request, as `<agent>/<request id>`.
That is how one agent's session is made to follow another's: the Scientific
Context Review after the audits of a round, a presentation rebuild after the
audits that settle what it may say. Without it, somebody has to watch for the
first to end and start the second by hand, and a watcher that lives in one
person's open session is lost when that session ends (D-223). Three things hold
for the cross-agent form:

- **It reads another spool and writes nothing there.** Writing a request into an
  agent's spool still needs write access to it, which only the Meta-Agent's
  container and the host have (D-103).
- **It does not relax the rule that one session of an agent runs at a time.** A
  dependency in the agent's own spool is evidence that its previous session ended,
  so the broker may skip the transcript freshness window (D-130); a dependency in
  another agent's spool is not, and the window stands.
- **A request waiting on work that has no Slurm id yet says so**, as `WAITING` with
  the dependency named, so a wait of hours is visible in `status.yaml` and in the
  dashboard rather than looking like a request nothing has picked up.

## A job killed for want of memory or time is asked for again

The tuning is set tight from what completed runs used, so a step whose data has grown dies rather than slows. The broker writes such a job again itself, and an agent no longer waits for someone to notice.

- **Once, with twice what it had.** A job whose allocation ended `OUT_OF_MEMORY` is written again with twice the memory, one that ended `TIMEOUT` with twice the time, and neither above `caps`. A job that already asked for the cap is not repeated, and the log says so.
- **The raise wins over a tuning entry**, which otherwise wins over anything a request asks for: the entry is what completed runs used, and this job has just died above it. The new request carries it as `retry_raise`, says which request it repeats in `retry_of`, and the `status.yaml` of the job that died names its repeat in `retried_as`.
- **CPUs are not raised.** Slurm never kills a job for having too few: one with too few runs slowly and finishes, so a death says nothing about them. They are tuned from the CPU time every completed run records.
- **A job that merely failed is left alone**, because its script is wrong rather than its allocation. So is an `agent_session` that ran out of its hours: that is work half done, which the follow-up session picks up.
- **The chain behind it follows the repeat.** Chained jobs are submitted `afterok`, so a death cancels everything behind it. Each cancelled request is written again waiting on the repeat, one link a pass, and names it in `requeued_as`.
- **An agent waiting on the job waits on its repeat.** `jobs.py wait` follows `retried_as` and `requeued_as`, and `jobs.py status` names the repeat in the row, so a wait that would otherwise end at the death does not have the agent ask for the same raise a second time.
- **`retry_starved: false` in policy.yaml turns it off**, and needs no release.

## Start an agent from the login node

One front door for both ways of starting an agent, so the order of the three commands
an interactive start used to need cannot be got wrong:

```bash
cd <agent_resources>/jobs
bash agent --list                       # the names it knows
bash agent meta                         # interactive: tmux here, the allocation inside it
bash agent Hess_DH82_Neoantigen_2026 --batch    # unattended, handed to tools/session.py
bash agent <name> --dry-run             # print the exact commands and run nothing
bash agent hess-raft                    # an agent serving either analysis: say which
bash agent raft --project brudno        # the same thing said the long way
bash agent hess-pm --batch --rc Hess-PM-job   # a job you drive from a phone
```

A name is a registry key or any unique part of one. An interactive start attaches to
that agent's tmux session when one exists, and from inside a tmux session it switches
that client to the agent's session instead, because tmux refuses to attach from within
one; `--new` opens a second deliberately and
refuses unless that agent's run script claims a session slot, because two sessions
without slots would both write one workspace. `--batch` submits nothing itself: the
broker stays the one thing that refuses to overlap two sessions of one agent. The
allocation comes from `tuning/policy.yaml`, kind `agent_session`, and the agents the
broker may not start are listed under `host_only_agents:` in `site.yaml`, which the
launcher starts interactively only. Short names a person types come from
`agent_aliases:` and `project_aliases:` in the same file, case-insensitive and tried
before any partial match. An alias may be a mapping rather than a name, and then it
carries the analysis too: `hess-raft: {agent: raft, project: hess}` is
`raft --project hess`, and naming both forms at once is refused rather than letting one
win. An agent that serves whichever analysis it is pointed at carries
`needs_project: true`, and a start that does not say which analysis is refused with the
names that do say it, because such an agent's own `project:` is a default that says
nothing about the session a person meant to start. The registry refuses such a request
too, not the launcher alone, so a request written by a project manager or by any other
tool names the analysis as well; and `needs_project` without the role's `copies` is
refused when the registry loads, because that pair refuses every request of the agent,
the one naming a project for want of `copies` and the one naming none for
`needs_project`. A project named by a short name is resolved to the name `projects:`
lists before the request is written, since the registry takes those alone; an
interactive start passes what was typed to the agent's own run script, which resolves it
the same way.

A batch session named with `--rc` is one a person drives: the broker gives it no
prompt, so it waits on a compute node instead of doing its inbox and stopping.

`agent` is a symlink the release creates to `versions/current/tools/agent_host.sh`, the
same shape as `release`: the host runs a copy that has been read and that no agent can
write.

## Run an agent as a job

An agent can run unattended, as a Slurm job, to do its inbox and stop:

```bash
python3 tools/session.py <agent>          # from the Meta-Agent container or the host
python3 tools/session.py <agent> --project loki:<run> --claude-home trust:<run> [--rerun trust:<run>]
python3 tools/session.py <agent> --project project:<name>
```

`--project loki:<run>` runs the session against a Loki copy, `--project project:<name>`
against another project this location lists, which is how one auditor audits every
project,
`<loki_copies>/<run>/project`; `--claude-home trust:<run>` gives it the fresh
home the trust loop made under `<trust_homes>/<run>/<agent>`, holding only
copied credentials, for a run whose memory of the real project must not help
it; `--rerun trust:<run>` gives the Reproducibility Audit the clone of that copy.
The broker honours them only with the endorsement `session.py` writes beside the
request, and the per-subject jobs of that session run against the same copy.

An agent of a project's `agent_registry.yaml` (`brudno-stats`) takes one context
besides the default: `run:<run id>`, for each of `--project`, `--claude-home` and
`--rerun`. Every row of its registry entry is then filled from the run:
`{project}` is the run's copy, `{homes}` the run's `homes/`, its `/rerun` the run's
`rerun/`, its lock the copy's; the jobs it asks for inherit the run. For a project
whose registry says `auditors_tested: true`, Loki and Heimdall join from
`meta/agent_registry.yaml` as `<short>-loki` and `<short>-heimdall`; Heimdall
takes only a run.

This writes a request of kind `agent_session` into `spool/<agent>/`. The broker
submits it as a job named `<agent>` that starts the agent's image with all of
its binds and the guard, and runs Claude Code in print mode with the prompt,
`--permission-mode dontAsk` and the agent's tools: Claude Code prints the inbox
through the agent's SessionStart hook, does the work, writes its report, and
exits when the turn ends. The default prompt says exactly that; `--prompt`
replaces it. Tool use is not confirmed by anyone in such a session: `dontAsk`
denies, rather than asks about, any call the allow list does not cover, and the
image's managed settings (`agent_resources/images/`, "The write boundary") keep
their deny rules and blocking hook in force, so the session cannot remove data
or history even when told to. Bypass mode is disabled by those same settings.
The container's binds are the agent's whole reach.

`--remote-control <name>` asks instead for a session the user drives from a
phone: the agent runs here, with the same binds, the same image and the same
managed deny rules, and the person is at the other end of Remote Control rather
than at a terminal on the host. Such a session gets neither a prompt nor
`dontAsk`, because there is someone to ask. Remote Control is an interactive
session and Claude Code reads that from its terminal, so the broker runs the
container under a pseudo-terminal for this kind of session only: without one it
falls back to print mode and refuses to start without a prompt, which is how the
first phone session ended in 17 seconds with an empty log.

## Be told when one piece of work ends

`--notify` on a request asks for one alert as that job ends: `session.py <agent>
--notify`, or `jobs.py submit --command ... --notify`. It goes to the address
`notify.yaml` names, the same ntfy topic the analysis loop uses, and carries the
agent, how the job ended, its exit code, how long it took and the first line of
what it reported. It is per request and opt-in: nothing else sends an alert for a
single session, and an agent may not wait in a loop for a job (D-54), so this is
how the person who is waiting hears.

## Start the program on the host

On a node with Slurm (a login or interactive node), outside any container, once:

```bash
JOBS_DIR=/path/to/agent_resources/jobs
sbatch --export=ALL,JOBS_DIR="$JOBS_DIR" "$JOBS_DIR/versions/current/broker.sbatch"
```

The job runs the version `versions/current` points at. At its start it queues
its successor with `--dependency=afterany` on itself, so when it ends for any
reason (its one-day time limit, a node failure) the next one begins and picks up
every job still in Slurm. It holds `.broker.lock` for the life of the loop, so a
second submission exits at once without a successor; and a loop that dies
within a minute cancels its successor instead of spinning. When a release moves
`versions/current`, the running loop exits after its pass and the successor
starts on the new version, so a release needs no restart by hand. Its output
goes to `broker.log`. `squeue --name=broker` shows the running job and the
queued successor; `scancel --name=broker` stops both. It rereads the tuning
files on every loop, and writes `queue.yaml`, the user's Slurm jobs, so a
container without `squeue` can read who is running. Interactive allocations are
asked of `sacct` and appended to `allocations.yaml` with their request, length,
max RSS and CPU time; a `--job-name=<agent>` on the `srun` line is what ties a
row to an agent. Each spool folder's `.broker_heartbeat` says when it last
looked; `jobs.py submit` warns when that is missing or older than
`heartbeat_stale_seconds`. (Longleaf's login nodes refuse user crontabs, which
is why the program is a self-renewing job.)

Two sessions of one agent never overlap. Before submitting, the broker checks
`squeue` for a job named `<agent>` that is queued or running, and the agent's
own session files (`claude_home/.claude/sessions/*.json` under its setup) for
one written in the last `session_fresh_seconds` (600). Either holds the request
in state `WAITING` with the reason. For the queue check to see a session you
start by hand, name the interactive allocation after the agent:
`srun --job-name=<agent> ...`. `tools/session.py` refuses a second plain request while
one is queued, waiting or running. A request that waits on other work (`--after`) is
accepted behind a session that is running, and behind one merely queued that waits on
nothing, which is usually the session that submitted what the new request waits for; it
is refused behind a chained request that has not started, so chains do not stack
(`blocking_session`, with `tools/test_session.py`). For the analysis loop and the trust loop, which
have to ask for that same agent next, the refusal is a "not yet" rather than a
failure: `request_session` waits for the open session to end and asks again, saying
so once in the loop's log, for up to two hours. Every other refusal still ends the
loop at once. The Brudno trust loop of 2026-10-15 died on this at its last step,
with Loki's run, five audit sessions and three and a half hours behind it.

An unattended session runs on the model `tuning/policy.yaml` names in
`session_model`, passed as `claude --model`; `tuning/settings/<agent>.yaml` may
name a different one for a single agent (D-101). Which model actually ran is
recorded per session in `status.yaml` (D-99), counted from the transcript lines
the session wrote. If Opus's safety filter flags a session, Claude Code finishes it
on an older model; the session is allowed to continue, the switch is recorded under
`model_fallbacks`, and a line under the agent's final message in `stdout.log` says
so (D-110).

## Release

The Meta-Agent cannot write anything the host runs. It commits its changes in the source
folder, which is one folder of the repository that holds this one, and writes the
`site.yaml`, `mirror.yaml` and `notify.yaml` it proposes in the same folder, where they
are untracked. A change takes effect only when the user releases it. That
is the boundary for everything the Meta-Agent changes here: the user is the only party
that can move code into the place the host runs (D-103, D-105). Reading the change is
theirs to do or skip, and the section below says what is worth reading instead. On the
host:

```bash
cd /path/to/agent_resources/jobs
bash release
```

`release` is a symlink to `versions/current/tools/release_host.sh`, so the release is
run by the release tool of the version already released, never by the one under
review. It runs `release.sh` beside it inside the `agent_base` image that
`release_image.yaml` of the same version names, and first checks that image's
checksum, because the image folder is one the Meta-Agent can write. It runs in an
image because the shared repositories' relative worktree links need a newer Git than
the cluster's; it is two short lines rather than one long `apptainer exec` because
that command split into three when pasted, and the third ran on the login node.

`release.sh` works on the committed content of the source folder, so what is reviewed is
exactly what is released: it refuses an uncommitted or untracked file there, and a
`VERSION` already tagged. It shows every change since the running version in a pager: the
commits that touched the folder, every changed line of code and registry read file by
file against the released copy, and `site.yaml`, `mirror.yaml` and `notify.yaml` against
the ones in use. Then it asks. On yes it tags `jobs-vX.Y.Z`, exports the folder into
`versions/vX.Y.Z` with its `site.yaml`, checks the registry there (and removes the tag
and the folder if it does not load), installs `mirror.yaml` and `notify.yaml` in the jobs
folder, moves `versions/current`, points `release` at the new version, and removes every
released copy but the new one and the one it replaces (`--keep-all` leaves them). The
running broker follows within a pass. `tests/test_release_from_one_folder.sh` and
`tests/test_release_host_paths.sh` pin each of these. Gather what is ready and release
once (the contract's rule, D-57).

The review reads the released copy rather than the history behind it, so it reads the
same whether or not that history still exists: a released copy names the commit it was
exported from, and a commit that no longer resolves is reported and the release carries
on, which is what the discarded histories leave (`MQ96`).

### What the release really buys, and the report that replaces reading it

The release is a write barrier, not a review. The broker runs on the host as the user
and is the one thing that computes every bind of every session and job, so the file it
executes has to be one no agent can write: that is what makes "an agent may touch only
what its binds allow" true rather than conventional. The reading was the part nobody
did, and the sentence that claimed it has gone.

What matters in a release's diff is whether any agent comes out able to write somewhere
new. `tools/bind_diff.py` answers that and nothing else. Each version records the write
access it gives:

```bash
python3 versions/current/tools/bind_diff.py --snapshot state/bind_snapshot.yaml
python3 versions/current/tools/bind_diff.py --old before.yaml --new after.yaml
```

The broker keeps that record itself, in `state/bind_snapshot.yaml`. When a release moves
`versions/current`, the successor runs the new version, writes its own record and
compares: every agent whose writable binds changed is named in `broker.log`, and where
any agent gained one, a line goes to `notify_webhook`. Both records are written by
released code, each by the version that was running when it was taken, so no unreleased
code is ever imported on the host. The report is therefore after the fact: the binds of a
version cannot be computed before it is released without running it.

### Releasing without being asked

`auto_release` in `policy.yaml` decides whether the broker installs what the Meta-Agent
proposes. Off by default. With it on, a version number committed for the source folder
above the released one is installed by the broker with the same script the user runs,
from the released version, inside the checked image, and the attempt is made once per
version so a failed one does not retry every pass. The number is read with `git show
HEAD:<folder>/VERSION`, so a bump written and not committed is not seen at all. The
version trees and tags are written exactly as before, so what ran when stays answerable,
and the bind report above is what fires when the change matters.

## The analysis loop

`python3 tools/loop.py request <project spool name> [--max-passes 5] [--review]`
writes a request of kind `analysis_loop`; the host program runs it as a one-CPU
job on the host (`tools/loop.py run`), no container. Each pass: one inbox item
and one session for the analysis agent (close every finding in the audit view
that is yours to close, run the chain for the steps no longer current, leave the
commit message); then the loop commits the analysis workspace with that message
(D-53); then, if the last
commit that touched the analysis workspace (`workspace/` minus the evaluators'
subtrees; an audit-results commit does not count) is a new one, one session per
auditor, all at once (each audits its stale or missing subjects), and the review
when `claims.yaml` changed; then the count of open findings: every check in an audit result that is FAIL or WARN, or
NOT_RUN for a cause other than `unmeasurable`, plus one for each subject-and-audit
cell the contract's audit view still shows as STALE. It stops when the count is
zero, when it did not fall below the previous pass, when the analysis made no
change, when a session did not complete, or at the pass limit. The view's counts
of claim and subject rows that are not PASS are recorded for the report but are
not the progress test: one open finding on one artifact makes every claim that
cites it non-PASS, so the claim count stands still while findings close (D-50).
When the view shows STALE cells before the first pass (a loop that ended before
its audits ran), the audits run first as pass 0. `passes.yaml` beside the
request records every pass; `loop_outcome.yaml` and `loop.log` say how it
ended. A finding the analysis agent cannot close without a decision stays in
the count, so the loop stops on no progress and the user reads its last report.


The loop commits its own workspace so it never waits on the host program's
quiet-window commit. After each analysis session it commits the analysis
workspace at once (the Reproducibility Audit's clone reruns from that commit), and
it reads the auditors' findings straight from the working tree. The auditors'
results are committed in a batch every `--commit-every` passes (default 5) and
once more when the loop ends; while the loop runs it writes a `.loop_no_autocommit`
marker in the project so the host program leaves the project's commits to it
(D-53). `tools/test_loop.py` is the driver's self-test.

A loop also stops when one finding has survived the round cap. The four stops above
all read the total, and a single finding that persists while others close keeps the
total falling, so none of them sees it: the Rationale Audit's open findings ran 39,
26, 31, 20 across rounds and were answered by rewording checks rather than by a rule
(D-50). `tools/finding_rounds.py` counts, from each project's own audit history, how
many consecutive evaluations each finding has been open for, across every loop and
every audit run outside one, with a finding the user accepted in `dispositions.yaml`
closed from the day it was accepted. After three rounds the loop stops with
`escalate` and names the findings: the project manager then asks the user whether the
approach should change, instead of commissioning a fourth fix (D-298). The same count
feeds the dashboard's Convergence section, which lists what has reached the cap and,
per project, how many rounds findings and whole steps take to close.
`tools/test_finding_rounds.py` is the counter's self-test; run it rather than reading
a project's history by eye.

    python3 tools/finding_rounds.py <project workspace> [--cap 3] [--json]

## One login for every unattended session

Each agent's setup holds the `/login` credentials of its interactive sessions.
Those rotate on every refresh, so a copy made for a run against a Loki copy
revokes the setup's, and an unattended session then fails with "OAuth session
expired and could not be refreshed". The way out is a long-lived token: run
`claude setup-token` once (it opens the browser login and prints a one-year
token that authenticates with the subscription), and write it to the file
`site.yaml` names as `paths.token` (`<AGENT_RESOURCES_DIR>/secrets/jrr.token`,
mode 0600, in a folder no container binds). Every session job reads it at start
and passes it into the container as `CLAUDE_CODE_OAUTH_TOKEN`; the sessions then
never touch the setups' credentials. Interactive sessions the user starts by
hand keep their own `/login`. Remove the file to go back to per-agent logins.

A remote-controlled session is the exception, and the broker leaves the token
out of it. Claude Code opens the Remote Control bridge only for a full-scope
login and refuses it to a session this token authenticated: "Long-lived tokens
(from `claude setup-token` or `CLAUDE_CODE_OAUTH_TOKEN`) are limited to
inference-only for security reasons." Such a session starts all the same, draws
its terminal into `stdout.log` and waits on a compute node no phone can reach,
which is how three were started and never seen (2026-10-18). It signs in instead
from a `/login`, not from the token.

Where that `/login` comes from is the Claude home the session starts in, and
nowhere else. No credentials file is bound into a session, read-write or
read-only. One shared file bound over `/claude_home/.claude/.credentials.json`
was the design of 2026-10-19 (`paths.login`, D-290 and D-293, now gone): bound
read-write the image guard refuses a bound file and the session never starts,
which stopped every session of every agent twice that day, and bound read-only
it cannot take the refreshed token Claude Code writes about six hours in, so the
session loses its login in the middle (D-312). A slot is signed in once, with
`claude auth login` inside it, and keeps that login. The broker refuses to submit
a remote-controlled session into a home that has never been signed in, and says
which home it is, rather than starting a session that waits at a sign-in screen.
Unattended sessions that are not remote-controlled are unaffected: they take the
token.

## The recurring passes

`periodic.yaml` beside this file lists the work that happens on a schedule: a name, an
interval in seconds, and what to do. The host program checks the list on every pass and
runs an entry when its own stamp (`.last_<name>` in the jobs folder) is older than its
interval, so each entry keeps its own clock and a chore that raises never stops the ones
after it. The list is here rather than in `tuning/policy.yaml`, which is the Resource
Audit's file: an interval for recurring work is not resource tuning (D-141, D-281). A
release copies the file beside the code and the program reads only that copy.

Three entries today:

- **digests**, every six hours: each agent whose transcripts are older than
  `digest_age_days` is asked to digest its own sessions (D-274).
- **revisits**, every day: every project manager's schedule is read with the chart
  generator's `--due`, which names a hold, a question or a step that was put off until a
  step now done, and the manager is told through its inbox. It tells; it starts nothing,
  and whether the work runs stays the manager's and the user's (D-281).
- **instruction_set**, every week: the Meta-Agent's `tools/rule_mechanisms.py` appends one
  dated row of counts to `state/instruction_set.tsv`, so a month of rows says whether the
  instruction set is growing or shrinking. It needs no judgment, so it runs as a program
  and not as a session (the user, 2026-10-17).

A `command` entry fills `{name}` in its arguments from the paths block of `site.yaml`,
plus `{jobs}` for the jobs folder. `tests/test_periodic_passes.py` pins the clock, and
`tests/test_digests_pass.py` the digest entry's own work.

## The trust loop

`python3 tools/trust_loop.py request <project spool name> [--max-runs 1] [--faults 8 14]`
writes a request of kind `trust_loop`. Named by an agent of a project's
`agent_registry.yaml` (`brudno-analyst`), the loop runs that project in the
one-folder-per-agent layout: its own `brudno-loki`, auditors and `brudno-heimdall`;
each held-out audit asked for with `run:<run id>` and its inbox item written into
the copy's folder for it; scores in the run's `scores/`, records in Heimdall's
`trust/`; and the production audits the stale-baseline step needs asked of the
project's manager (MQ2) rather than of the auditors, the step finishing in a later
loop once they are done. Otherwise, as follows, the host program runs it as a one-CPU job
on the host, like the analysis loop. Each run: the subjects the analysis changed
since the last run (every subject on the first); a held-out Loki run scoped to
them, with the rest of them as controls; production's current results copied
into the copy for the unchanged subjects, so the auditors re-audit only the
changed set; one session per auditor (all five, or `--one-auditor` for the one with the fewest held-out catches) against the copy, each with a fresh Claude
home under the scratch root (credentials and settings only) and, for the
Reproducibility audit, a clone of the copy made by the driver. A session that
refreshes its token in the fresh home revokes the setup's copy (a refresh
rotates the refresh token), so the driver returns the newer token to the setup
when the sessions end, and on a cancel (SIGTERM) before it dies;
`tools/trust_loop.py return-credentials [run_id]` does the same by hand when
a loop was killed another way and the auditors then fail to authenticate. An auditor's
code is held at its commit for the run (D-62): the driver refuses a run while an
auditor's tracked tree is dirty, writes each auditor's HEAD to
`auditors_at_start.yaml` beside the truth, and the fresh home's settings deny
the editing tools on everything the auditor's repository tracks; a result the
auditor still writes at another commit makes Heimdall's record of the run a
development one for it. Then Heimdall's
scoring once every audit session has ended (its ten-minute quiet rule is for a score requested by hand; the driver's wait on the sessions replaces it). `runs.yaml` beside the
request records each run's scope, sessions, scores per auditor and, per
planted fault, who caught and missed it; `trust_outcome.yaml` carries the
trust table (`evaluation_status.py --trust` over the auditors directory). When
the runs are done, every control Heimdall scored `baseline_stale` (a finding the
copy's checks made that production, audited at older checks, has no record of;
D-60) is resolved: each affected auditor audits those subjects once on
production, Loki refreshes the baseline entries, Heimdall rescores;
`resolve.yaml` records the step and `--no-resolve` skips it. The copies stay
under Loki's `mutated_data/` until discarded. `tools/test_trust_loop.py` is the
driver's self-test. In the one-folder-per-agent layout the dashboard reads the runs in `agent_work/adversarial_runs/`, their scorecards in each run's `scores/`, the trust table from Heimdall's `trust/`, the auditors' code changes from their type folders in the Meta-Agent's repository, and `auditor_improvements.yaml` from Heimdall's folder, which is where it lives; the older Loki's and Heimdall's folders until Heimdall's `trust/` exists. `loop_dashboard.html` (`tools/loop_metrics.py`, regenerated
by the host program each pass; open the file in a browser, from the cluster's
web file browser or a copy) answers how many adversarial runs there have been
and how the auditors are doing: every held-out run scored or awaiting a
score, whichever loop requested it or none, per auditor the faults caught and
missed and the false alarms over counted controls, the trust table by fault
class (Heimdall's `evaluation_status.py --trust` as data), and below it each
loop's own record: per run, the faults planted with who caught and missed each.
Between the auditor table and the trust grid it renders `auditor_improvements.yaml`
from Heimdall's folder,
the record of what each held-out run found wrong in an auditor and what was
done about it, one entry per finding; the Meta-Agent writes an entry when it
resolves a Heimdall change request, and the timeline under it shows the same
fixes as commits between the runs.

## What a job's record says

`status.yaml` beside each request is what the host program recorded: state,
Slurm id, the resources asked for, and after the end the exit code, elapsed
time, peak memory and CPU time from `sacct`, every time in UTC with its offset.
A batch job also writes its own `end.yaml` (`ended_at`, `exit_code`) as its last
act, so a job that finished while the host program was behind or down is not
left `RUNNING`: `jobs.py status` and `jobs.py wait` treat that record as final,
and the host program adopts it when `sacct` has no record. `jobs.py wait` says
when the host program has not looked at the folder for two minutes, so a wait
that returns 124 against a stalled program is not mistaken for a long job. Each
batch job gets a writable HOME (`home/` beside the request, bound at
`/claude_home`) for package caches such as `tools::R_user_dir()`.

## Committing audit results

An auditor writes its results under `<project>/workspace/audit/<subtree>/` but
binds only that subtree, so it cannot commit them, and the analysis agent may
not write there. The host program does it: every `audit_commit_seconds`
(`tuning/policy.yaml`, 300 by default) it runs `tools/commit_audits.py`, which
takes from the registry each agent's read-write bind under its production
project's `workspace/`, skips every agent that has a Slurm job or a session file
or transcript younger than `session_fresh_seconds`, and commits the rest of the
subtrees that have changes, one commit per agent, naming the agent and the
number of files. A terminal session's results are committed the same way once
its session file has gone stale. The analysis agent's `workspace/` (minus the
evaluators' subtrees) is committed the same way, with the message the agent left
in `workspace/meta_comms/commit_message.md` when it left one; the file is
consumed. A Loki copy is not a repository and is never a default context.
`python3 tools/commit_audits.py --dry-run` shows what would be committed;
without `--dry-run` and `--skip` it commits now. `tools/test_commit_audits.py`
is its self-test.

An agent of a project in the one-folder-per-agent layout is committed the same
way: its own folder at the top of the project, which is the one read-write bind
its registry gives it there.

Two things that used to need a person. A file the folder's own ignore rules now
cover but Git still tracks is dropped from the index in the same commit, which
is what `git rm --cached` does by hand; only inside the folder being committed,
and the file itself stays on disk. And an agent that wants its folder committed
at a moment of its own choosing, rather than a minute after its session ends,
writes `commit_now.md` into its own request folder with the message as the
file's content: the next pass commits that folder whether or not the session is
still open, names the agent as having asked, and renames the request to
`commit_now.done.md`. It covers that agent's own folder and no other, so this
gives no agent a way to commit another's work, and the quiet rule still governs
every commit nobody asked for.

## The Git mirror

`mirror.yaml` in the job system's folder (not committed; `mirror.example.yaml` is the
template; the Meta-Agent edits it in the source folder and a release installs it) lists every agent repository and a directory that no container
may write. Every pass, at most once per `every_seconds`, `broker.py` fetches each
repository's branches and tags into a bare mirror there, without force: a
rewritten history is rejected and logged, never mirrored over, and a deleted
branch stays. So the scripts, rule files, claims, decisions and manifests
survive a wiped workspace or a rewritten history, whatever wrote the command.
Artifacts and figures are not mirrored; they regenerate from the data and the
scripts. Git runs inside the agent image the file names, because the host's Git
cannot open the three shared repositories. To restore, clone the mirror.

The list is the whole mechanism and it fails quietly: a component whose
repository is absent from `mirror.yaml`, or listed at a path it no longer has, is
skipped with a log line and nothing else. Adding a component's repository is
therefore a step of setting one up, not a later tidy (D-83).

## Set up at a new location

The repository is the part that travels: it holds the code, `agents.yaml` and the
examples, and nothing about any project or host. Everything else in the job
system's folder belongs to one location and is made there. On the new cluster,
with `AGENT_RESOURCES_DIR` its `agent_resources/` and the agent images already
built there:

1. Put the source folder in place. It is one folder of the repository that holds the
   agent definitions, so on a machine that already has that repository it is there
   already; on a bare one, clone that repository and this folder comes with it:

   ```bash
   JOBS_DIR="$AGENT_RESOURCES_DIR/jobs"
   mkdir -p "$JOBS_DIR" && git clone <remote> "$JOBS_DIR/repo"
   ```

2. Write `repo/site.yaml` from `site.example.yaml`: the paths of this cluster, the
   projects here, and one entry per agent with its role, setup folder and project. It is
   gitignored and never pushed; the release installs it. `python3 repo/registry.py --code
   repo --jobs "$JOBS_DIR" check` validates it, and `... show <agent>` prints what an
   agent would get.

3. Make the folders the broker and the agents use, and the tuning folder that
   `site.yaml`'s `paths.tuning` names, which is the Resource Audit's own output:

   ```bash
   cd "$JOBS_DIR"
   mkdir -p spool control state versions
   touch .allow_agent_work
   TUNING=<the folder paths.tuning names>
   mkdir -p "$TUNING/settings" "$TUNING/reports"
   touch "$TUNING/.allow_agent_work"
   cp repo/policy.example.yaml "$TUNING/policy.yaml"   # then set the partition and account
   for a in <every agent in site.yaml>; do mkdir -p "spool/$a"; done
   ```

4. If unattended sessions should share one login, put a `claude setup-token`
   token in the file `site.yaml` names as `paths.token`, in a folder no container
   binds, mode 0600 ("One login for every unattended session").
5. Release, which reviews the registry and creates `versions/current`, then link the
   released client where it is looked for. Only this first release runs from `repo/`;
   it then points `release` at the released version:

   ```bash
   cd "$JOBS_DIR"
   ln -sfn repo/tools/release_host.sh release
   bash release
   ln -sfn versions/current/jobs.py jobs.py
   ln -sfn versions/current/tools tools
   ln -sfn repo/JOBS_FOLDER.md README.md
   ```

6. Start the broker ("Start the program on the host"). Optionally write
   `repo/mirror.yaml` and `repo/notify.yaml` from their examples; the next release
   installs them.
7. Give each agent that submits jobs the two binds of "Give an agent batch
   compute", step 3, in its own run command.

## Give an agent batch compute

1. Add the agent to `repo/site.yaml` with its role, setup and project, and, if no role
   fits, a role to `repo/agents.yaml` whose binds are the agent's run block's; `python3
   registry.py show <agent>` prints what it would get. Commit `agents.yaml` in the
   repository that holds the source folder (`site.yaml` is not committed; the release
   installs it).
2. Create `spool/<agent>/`. The broker writes its `.allow_agent_work`.
3. Add two binds to the agent's run block in its `README.md` and
   `DSB_README.md`, for its interactive sessions:

   ```bash
   --bind "$AGENT_RESOURCES_DIR/jobs:/jobs:ro" \
   --bind "$AGENT_RESOURCES_DIR/jobs/spool/<agent>:/jobs/spool/<agent>:rw" \
   ```

   The run block documents the interactive session for a person; it is not the
   authority for a batch job. The registry is, and the two should agree.
4. The agent's rule file says which of its work goes through `/jobs/jobs.py` and
   gives each job a stable name (the script's file name is the default), so the tuning
   folder's `settings/<agent>.yaml` can key on it. Two rules the agent keeps: do not
   edit a script or an input a running job reads, and give each job its own
   output so parallel jobs never share a file.
5. Add the agent's repository to `repo/mirror.yaml` (see "The Git mirror"). A
   repository that is not listed is not mirrored, and nothing reports the
   omission. `mirror.example.yaml` shows the shape.
6. Ask the user to release. Until then the broker does not know the agent and
   its requests wait.

## Tune the settings

`python3 tools/report.py <the tuning folder>/policy.yaml` prints, per agent and kind, what
the jobs asked for and what they used. The Resource Audit turns that into
entries in `tuning/settings/<agent>.yaml` and edits to `tuning/policy.yaml`;
`tuning/settings/README.md` shows an entry. An agent's own `--cpus`, `--mem` and
`--time` are recorded but do not override an entry, so tuning is not undone by
the next request. `policy.example.yaml` in the repository shows every key.

## Requirements

Host: Python 3 with `yaml`, Slurm client commands, Apptainer. Container: Python 3
with `yaml` (both images have it).
