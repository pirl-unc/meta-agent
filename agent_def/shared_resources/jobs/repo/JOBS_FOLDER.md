# The jobs folder

This folder is the job system: how agents get compute on the cluster, and how
agent sessions are started without anyone at the keyboard. The full design and
every rule are in `repo/README.md`; this page is the map.

## How it works

- **An agent asks; the host program runs.** An agent inside its container writes
  a request into its own folder under `spool/`. It cannot run Slurm itself.
- **The broker turns requests into Slurm jobs.** The broker is a program that
  keeps itself running as a Slurm job named `broker`. On each pass it looks
  in `spool/`, builds a Slurm script for each new request, and submits it.
- **A job never gets more access than the agent that asked.** The image and
  every folder the job can see come from the released registry, not from the
  request (D-103).
- **The broker writes back what happened.** It records the Slurm id, the state,
  the exit code, time and memory in the request's `status.yaml`.
- **Unattended sessions are requests too.** `tools/session.py <agent>` asks for
  a session that works through the agent's inbox and stops. The broker holds it
  while that agent already has a session open.
- **Changes take effect only on release.** The Meta-Agent commits changes in the source
  folder and can write nothing the host runs. The user runs `bash release`, which shows
  every changed line, asks, adds a new version under `versions/`, and the broker switches
  to it (D-105).

## What each file and folder is

### Code

- `repo/` — the source: one folder of the repository that holds the agent definitions,
  where the Meta-Agent commits its changes and writes the `site.yaml`, `mirror.yaml` and
  `notify.yaml` it proposes, which stay untracked. Nothing runs from here. The next
  release shows the committed changes to the user and installs them.
- `versions/` — released copies of the source folder, one per version. `current` points
  at the one that runs, and a release keeps that copy and the one it replaced.
- `jobs.py` — link to the released client agents use: submit, wait, status,
  cancel.
- `tools/` — link to the released tools: `session.py` (start an agent),
  `loop.py` (analysis loop), `trust_loop.py` (Loki and Heimdall runs),
  `report.py`, `commit_audits.py`, `loop_metrics.py`, and
  `images_release_host.sh`, which `bash release` in the images folder runs.
- `release` — link to the released version's `tools/release_host.sh`, so the
  release tool that runs is one already reviewed. The user runs `bash release` on
  the host.

### Requests and their records

- `spool/<agent>/` — each agent's requests. One folder per request, holding:
  - `job.yaml`: what the agent asked to run.
  - `status.yaml`: what the broker did and how the job ended.
  - `stdout.log`, `stderr.log`: the job's output. For a session, `stdout.log`
    is the agent's final message.
  - `slurm.sh`: a copy of the submitted script, to read.
- `state/<agent>/` — the broker's own copy of each request and the exact script
  it submitted. Agents cannot write here.
- `control/<agent>/` — permission slips written by `session.py` and the loops
  when a request should run against something other than the usual project,
  such as a Loki copy.

### Settings

- the tuning folder, which `site.yaml`'s `paths.tuning` names — how much CPU, memory and
  time each kind of job gets, and which model sessions run on. It is the Resource Audit's
  own output folder, which that agent writes and the host commits; without that key it is
  `tuning/` here, where it used to be.
- `mirror.yaml` — which agent repositories the broker backs up, and where.
  Installed by a release from the source folder.
- `notify.yaml` — where the alert goes when a loop ends or gets stuck. Installed
  the same way.

### What the broker writes

- `queue.yaml` — the user's current Slurm jobs, for containers that cannot ask
  Slurm.
- `allocations.yaml` — every interactive allocation, with what it used.
- `broker.log` — the broker's log.
- `loop_dashboard.html` — the status page for the adversarial runs and how each
  auditor is doing. Open it in a browser.

### A release's own log

`release-<job id>.log` is the Slurm output of one run of `release`, written here because that is where the user submitted it. The newest stays, as the record of the version now running; every older one goes into `.trash/`, because this folder is bound read-only into every agent's container and a finished release's log is work no agent can act on. Left alone they outnumber everything else in the folder, so a listing of it stops being readable.

### Small marker files

- `.broker.lock` — held by the running broker, so a second one exits.
- `.last_audit_commit` — when the broker last committed auditors' results.
- `.allow_agent_work` — marks the folder as one agents may work in.
- `.trash/` — where anything that must be removed is moved instead of deleted.

## Common tasks

- Start an agent unattended: `python3 tools/session.py <agent>`.
- Start the broker if it is not running: see "Start the program on the host" in
  `repo/README.md`.
- See what is running: `queue.yaml`, or `squeue` on the host.
