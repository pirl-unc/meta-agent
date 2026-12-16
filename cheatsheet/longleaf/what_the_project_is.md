---
project: Meta-Agent, Longleaf
images: []
links:
  - label: Adversarial loop dashboard
    file: ../../agent_def/shared_resources/jobs/loop_dashboard.html
    host: /proj/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/jobs/loop_dashboard.html
---

## Quick links

* **Meta**: `cd /proj/bgvincentlab/users/dbortone/agent_work/meta; ls`

**Go to a folder**

**On a login node.** A hyphen starts an agent, an underscore goes to its folder. The same names work in the RStudio console, as `hess_pm()`.

* **Hess PM**: `hess_pm`
* **Hess raw data**: `hess_raw`
* **List all**: `places`

**Start an agent at the keyboard**

**On a login node.** It opens a tmux session holding an allocation and the container. Run it again while one is open and the next session is a reader.

* **This agent**: `bash /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/start_agent.sh meta`
* **The Hess project manager**: `bash /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/start_agent.sh Hess_DH82_Neoantigen_2026 project_manager`

**Open RStudio on an analysis**

**On a login node.** The server is a Slurm job in the image that analysis pins, so its packages are the ones its results were computed with. It prints the `ssh -N -L` line to paste on your Mac, the address for the browser, and the `scancel` that ends it. Several at once is fine: each takes its own port, and the second tunnel needs a different first number and its own browser profile.

* **One analysis**: `run_rserver_project hess -t 480`
* **Which analyses there are**: `run_rserver_project`
* **A session in the lab's own image, pinned to no analysis**: `run_rserver -i /proj/bgvincentlab/imgs/benjaminvincentlab-rserver-binfotron-4.4.1.05.img -t 480`
* **End one**: `scancel JOBID`
* **The ones you have running**: `squeue -u $USER -n RS_$USER`

**Reach an agent without starting one**

**On a login node.** A note is something you thought of while the agent was busy; it deals with it when free.

* **Leave this agent a note**: `python3 /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/note.py meta "what you thought of"`
* **Every note still waiting**: `python3 /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/note.py --list`

**See the queue and the asks**

**On a login node.**

* **What is running and what is waiting**: `python3 /proj/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/jobs/jobs.py status`
* **Rewrite your asks page**: `python3 /proj/bgvincentlab/users/dbortone/agent_work/meta/tools/asks.py`

**Run an agent unattended, which does its inbox and stops**

**On a login node.** The host program starts it as a Slurm job named after it.

* **The Hess project manager**: `python3 /proj/bgvincentlab/users/dbortone/agent_work/meta/agent_def/shared_resources/jobs/tools/session.py hess-pm`
