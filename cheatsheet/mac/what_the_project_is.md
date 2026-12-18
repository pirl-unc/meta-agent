---
project: Meta-Agent, Mac
images: []
---

## Background

* This machine is where the story writing domain runs, and the only machine that mounts it. The analysis domain, the adversarial loop and the job system are Longleaf's.
* Nothing starts itself here. There is no Slurm and no job system, so every session and every round is a command you run, and a container stops when its terminal closes.

## Project summary

The Meta-Agent keeps the machinery the agents share: their rules, the skills, the images, the launchers and the records of what was decided. On this machine that work is the story writing domain's agents and the Docker route into a session, and the two machines stay in step through this repository, which both of them clone and neither can push for you.

## Quick reference

**Where things are**

* **This agent's repository**: `~/Documents/Personal/agent_work/meta`
* **The story domain, its launchers and its rules**: `~/Documents/Personal/agent_work/story-writer-agent-def`
* **The stories themselves, one folder each**: `~/Documents/Personal/agent_work/stories`
* **Each agent's Claude home and the writer's Codex sign-in**: `~/Documents/Personal/agent_work/system/homes`

**Start a session of this agent**

**On your Mac.** Docker. An ordinary start runs Codex, in the terminal you start it from; `--claude` starts Claude Code instead, with Remote Control on, so that session is on claude.ai as well.

* **A new session**: `bash ~/Documents/Personal/agent_work/meta/tools/run_meta_docker.sh`
* **Pick up the newest one**: `bash ~/Documents/Personal/agent_work/meta/tools/run_meta_docker.sh --continue`
* **A session under Claude Code**: `bash ~/Documents/Personal/agent_work/meta/tools/run_meta_docker.sh --claude`
* **Sign this agent in to Codex, once**: `bash ~/Documents/Personal/agent_work/meta/tools/run_meta_docker.sh --sign-in`

**Take a story's round a step on**

**On your Mac.** From the story domain's folder. The page says where the round stands, what is waiting on you, and the one step it is at.

* **Go there**: `cd ~/Documents/Personal/agent_work/story-writer-agent-def`
* **Where the round stands**: `./round known`
* **Take the step it names**: `./round known --go`

**Send and take the other machine's work**

**On your Mac.** No session can reach the network, so the exchange between the two machines is yours.

* **Send this machine's commits**: `git -C ~/Documents/Personal/agent_work/meta push`
* **Take the other machine's**: `git -C ~/Documents/Personal/agent_work/meta pull`

## Key concepts and workflow

**Key terms**

* **a round**: one pass of a story's auditors over the manuscript, from the commit it starts at to the writer's reply
* **the hand-off**: the item the editor writes into the writer's inbox, which is the plan of one round
* **the install**: the step that checks what the writer returned and makes it the manuscript
* **a driven session**: one you type to, which is how the editor and the writer run here
* **the binds**: the folders a container is given and in which mode, which is the whole of what an agent may change
* **an item**: a one-time instruction in an agent's inbox, and how the two machines speak to each other

**What runs on this machine**

* The story's agents, each in its own container: the editor, the five auditors and the writer.
* Sessions of this agent, through Docker.

**What Longleaf runs instead**

* The analysis projects, their managers and auditors, the adversarial loop, and the job system that starts them unattended.
* Every image release, so an image carrying something new reaches a project when that machine cuts and builds it.

**What counts as done here**

* A round ends with the manuscript committed, the register's rows marked, and nothing waiting that only you can rule on.

## Pipeline and tools
