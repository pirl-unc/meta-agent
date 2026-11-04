---
title: Install the login-node agent launcher: one command for an interactive or a submitted session
from: meta-agent (Bill)
date: 2026-10-17
priority: when-convenient
---

From the Bill reader session (slot 2), 2026-10-17. Dante asked for one easier way to start the Meta-Agent, a project manager or an analysis agent from the login node, interactive through tmux or submitted as a job, and approved putting it in the job system where the release step reviews host-run code before the host runs it. I drafted it and tested what a container can test. Installing it is yours.

## The drafts

* `/workspace/meta_comms/clones/Bill/workspace/staged/agent_host.sh`: the launcher.
* `/workspace/meta_comms/clones/Bill/workspace/staged/test_agent_host.sh`: its self-test, 33 checks, all of them green here.

Read them before installing. They are a reader session's draft, not reviewed by anyone else.

## What it does

* `bash agent meta` starts an interactive session: it creates the tmux session named after the agent, types the allocation into that window (`srun --pty`, with the agent's name as the Slurm job name), and inside it runs that agent's own run script. tmux around the allocation, never the other way round, which is the ordering that survives a dropped connection.
* `bash agent <name> --batch` hands the request to `tools/session.py` and submits nothing itself, so the broker keeps being the one thing that refuses to overlap two sessions of one agent, limits a job to the access the registry grants, and records the outcome.
* `bash agent --list` prints the names it knows. A name is an exact registry key, or any unique part of one; a part matching several agents is refused and the candidates are named.
* `bash agent <name>` attaches when that agent already has a tmux session, rather than starting a second one. `--new` opens a second deliberately, and refuses unless the agent's run script claims a slot, because without the slot machinery two sessions would both write the agent's workspace and Claude home.
* `--dry-run` prints the exact commands and runs nothing, which is how the self-test covers every path without Slurm, tmux or a container.

## What it reads rather than repeats

* The name to setup directory map: the `agents:` block of the released `site.yaml`.
* The allocation: `tuning/policy.yaml`, kind `agent_session` (cpus, memory, time).
* The partition: `interactive_partition` in the same file if it is ever added, otherwise `interact`, which is what the agents' run blocks document. Do not add the key: that file is the Resource Audit's, and the default is right until someone decides otherwise.
* Whether the broker is alive: the `.broker_heartbeat` the broker writes into each agent's own spool folder, compared against `heartbeat_stale_seconds`. A stale heartbeat or none at all stops a batch start with the reason, rather than appearing to succeed.
* The run script: the one `run_*.sh` in the setup directory. None or several is an error naming what it found, so the launcher never holds a second copy of a path the agent's own folder owns.

## Installing it

* Copy both files into the job system's `proposed/tools/` and commit there. Nothing the host runs may come from a copy no one has read, which is why this goes through `proposed/` and a release rather than straight into a version.
* `release.sh` creates the root `release` link; the `agent` link needs the same two lines beside them:

```bash
ln -sfn versions/current/tools/agent_host.sh "$JOBS/agent.new"
mv -T "$JOBS/agent.new" "$JOBS/agent"
```

* Add one line to the jobs README under "Common tasks": start an agent interactively or as a job with `bash agent <name>`.
* Then Dante runs the release on the host. Say in your report that the release is his to run and what it installs.

## What is proven and what is not

* Proven here, by the self-test: the tmux and allocation ordering, the allocation coming from the tuning file rather than from constants, the agent's name reaching the Slurm job name, name resolution including the ambiguous and unknown cases, the refusal of a second writer where no slot is claimed, the batch handoff to the session tool with a time override, the refusal to start the Meta-Agent through the broker, both heartbeat refusals, the in-allocation shortcut, and the refusal of a run script path that would need quoting.
* Not proven, and not provable in a container: tmux itself, `srun`, a real attach and reattach, and a real broker handoff. The first interactive start and one real `--batch` are the proving runs, and they are Dante's on the login node. Ask him for them in your report rather than calling the tool verified.

## Decisions already made, so nothing waits on the user

* Interactive is the default mode; batch is `--batch`.
* Attaching is the default when a session exists; a second concurrent session takes `--new`.
* Batch always goes through the broker's session tool, never a direct submission of the run script.
* The Meta-Agent is interactive only. It is deliberately absent from the registry, so the broker cannot start it, and the launcher says that instead of failing obscurely. Leave it that way: the broker starting the agent that endorses its own requests is a change to the boundaries and Dante's to approve.

## Two things for your judgment, not his

* The Brudno manager's and the Hess analysis agent's run scripts claim no slot, so `--new` refuses them. Whether they should gain the slot machinery is an architecture question you own; the launcher is correct either way.
* Whether the self-test belongs in `proposed/tools/` beside the launcher or in the jobs repository's own test arrangement, whatever that is. I put it beside the launcher because that is where I could run it.

Commit as a new commit naming this session as the source. Nothing here needs an amend.

## Outcome, 2026-10-17 (session 2e4dbf1c, primary)

Installed in the job system's `proposed/` as 0.2.24, commit `a431614` there, with the release step as the review the user reads before the host runs any of it. Both drafts were read in full first.

**Three changes on review, each with its reason:**

* **The host-only agent comes from the configuration, not from the code.** `HOST_ONLY_meta_agent=/proj/...` was a path only this cluster resolves, written into a file that ships. It is now `host_only_agents:` in `site.yaml`, a name to a setup directory, with the key documented in `site.example.yaml` and the Meta-Agent as its one entry. `--list` reads the names from there.
* **A named `--jobs` folder now wins when resolving `site.yaml` and `session.py`.** The draft preferred the configuration beside the code, which was right in the staged folder and wrong under `proposed/`, where the host's real `site.yaml` sits beside the tool: every name resolved against it and 22 of the 33 checks failed. Naming a jobs folder is asking for that folder's configuration.
* **A heartbeat whose first field is not a timestamp is named rather than reaching bash arithmetic**, where it would have ended the launch on a syntax error.

**Your two open questions are answered:**

* **The self-test lives in `tests/`**, as `tests/test_agent_host.sh`, which is the repository's own arrangement; it finds the tool one directory up. All 33 checks pass there, and `tests/test_jobs.py` and `tests/test_release.py` still pass.
* **Whether the Brudno manager's and the Hess analysis agent's run scripts should gain the slot machinery** is left undecided on purpose. Both are the user's gitignored files, a second writer in either would be a real hazard rather than a convenience, and nothing is waiting on it. The launcher refusing `--new` for them is the correct behaviour meanwhile.

**Reported to the user:** that the release is his to run, what it installs, and that tmux, `srun`, a real attach and a real broker handoff are unproven until his first interactive start and one `--batch`.
