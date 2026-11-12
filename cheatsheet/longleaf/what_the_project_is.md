---
project: Meta-Agent, Longleaf
subtitle: "The agent system behind your analyses: its architecture, rules, shared code and machines"
images: []
links:
  - label: Adversarial loop dashboard
    file: ../../agent_def/shared_resources/jobs/loop_dashboard.html
    host: /proj/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/jobs/loop_dashboard.html
---

## Project summary

This agent maintains the system that performs, audits, challenges and reviews your bioinformatic analyses, and does none of that science itself. It owns the architecture, every agent's rules, the shared skills and software, the job system, the images and the machines. Four analysis projects run on it, each with its own manager, analysis agent, five auditors, presenter and communicator.

## Quick reference

**Where things are**

* This agent and the general definitions: `/proj/bgvincentlab/users/dbortone/agent_work/meta`
* The analysis domain's own repository: `agent_work/analysis_agent_def`
* The four projects, one repository each: `agent_work/analyses`
* This machine only, in no repository: `agent_work/system`
* What to do next, in order: `meta/WORKLIST.md`
* Decisions waiting on you, all agents: `meta/ASKS.md`
* Every decision ever taken here: `meta/QUESTIONS.yaml`
* What exists right now, generated: `meta/docs/system_state.md`

**Go to a folder**

**On a login node.** A hyphen starts an agent, an underscore goes to its folder. `places` lists them all, `places hess` one project's.

```bash
hess_pm
hess_raw
```

**In an interactive session.** The same names in the RStudio console, once `~/.Rprofile` sources `meta/tools/rprofile_agents.R`.

```r
hess_pm()
places()
```

**Start an agent at the keyboard**

**On a login node.** It opens a tmux session holding an allocation and the container. Run it again while one is open and the next session is a reader.

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
bash tools/start_agent.sh meta
bash tools/start_agent.sh Hess_DH82_Neoantigen_2026 project_manager
```

**Reach an agent without starting one**

**On a login node.** A note is something you thought of while the agent was busy; it deals with it when free.

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
python3 tools/note.py meta "what you thought of"
python3 tools/note.py --list
```

**See the queue and the asks**

**On a login node.**

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
python3 agent_def/shared_resources/jobs/jobs.py status
python3 tools/asks.py
```

**Run an agent unattended, which does its inbox and stops**

**On a login node.** The host program starts it as a Slurm job named after it.

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
python3 agent_def/shared_resources/jobs/tools/session.py hess-pm
```

## Key concepts and workflow

**The words this system uses**

* **An ask and a note**: an ask is an agent's question for you, collected on one page; a note is yours for an agent, dealt with when it is next free. Neither stops the other's work.
* **An inbox item and an outbox item**: an item in an agent's inbox is an instruction whose decisions are already made, printed when that agent next starts. Its outbox is how it reports what only you or this agent can change.
* **A rule tier**: four files an agent reads in order, the more general governing. The rules for every agent, then the type's, then the domain's, then the project's.
* **A shared resource**: the contract, the images, the job system, the R library and the skills. Each has a source folder here and released copies beside it; a project's lock pins the ones that can change what its analysis generates.
* **The machines**: `longleaf` is this one, `mac` is yours, `lineberger` is planned. No image carries ssh, so nothing pulls or pushes by itself and every exchange between them is yours.

**How work reaches an agent**

1. The decisions get made, here or by you.
2. An item goes into that agent's inbox, carrying every decision so the session never has to stop.
3. A session of that agent runs, at the keyboard or as a job. An item nothing reads delivers nothing.
4. The agent reports, commits its own folder, and writes anything outside its remit to its outbox.

**What this agent does not do**

* No analysis, no audit, no rerun of production, no reinterpretation of a result.
* Nothing inside a project but its configuration and its manager's inbox.
