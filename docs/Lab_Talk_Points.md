# Lab talk points: the agent system

The talk points for the lab presentation on the agent system, as revised on 2026-11-16: each main point with a short summary, and the detail nested beneath it.

- Security - the data can't be damaged, whatever an agent is told
  - Containerized - can't overwrite data
  - Job broker - agents don't control their own bindings
  - Mirrored repos - agents can't reach them
    - Survive a wiped folder or a rewritten history

- Keeping it adversarial - nothing grades its own work
  - 1-2 workers - the work and the checking are never one session
  - Auditors - five, each read-only on the analysis
  - Auditing the auditors - "Are they good at finding mistakes and can we make them better?"
    - Loki - plants hidden faults in a copy
    - Heimdall - scores who caught them, by fault class

- Readability - read once, not twice
  - Conversation skill - a check refuses the reply before it's sent
    - Drop AI'isms - sounds like writing, says nothing
    - Require words that narrow - a modifier that rules nothing out goes
    - Consistent wording - one term per thing
  - Science writing skill - one convention across projects
  - Bulleted interface - point on top, evidence under it
  - ChatGPT for reviewing text - a second read where the wording carries weight

- Agent rule graduation - learned once, learned everywhere
  - Extracted from roll-ups and my realizations - rules come from what went wrong
  - To specific agent rules - still one agent's problem
  - To agent type rules - every agent of that kind
  - To domain rules - every project in the domain
  - To all agent rules - everyone, and the copies below go
  - Repos at the meta, domain and project levels - one project's lesson reaches the others
    - Even meta agents talk through the repo
    - Keeps a rule from overfitting to one domain or project
  - Ids, and one rule per line - a rule can be cited and argued with
    - Same for any writing project

- Context control - cheap and sharp
  - Resource auditor monitors - matches requests to use, never changes what's computed
    - CPU
    - Memory - a job that dies for it is raised once and resubmitted
    - Context - measured, not guessed
    - Multiple skill context calls - catches paying twice for the same text
  - Forces a load of conversation skill if it's talking with me - rules in context before the first reply
  - "Sleep": conversations -> digests -> roll-up, with ids - the next session reads a page they, not a transcript

- Clones - several conversations, one agent
  - Bob, Bill, Riker, Mario - personalized naming, and state who they are with every response so you know which answered   things that cost me the most momentum are the "What where am i? Who is talking where is that path?"
  - Lock working folders - check out before changing
  - Digest sharing - only what's on disk is shared
  - Inboxes, not interruptions
    - No agent is interrupted mid-task
    - Nothing is lost if a session ends before it speaks

- Reproducibility - the result stands without the agent
  - Runs on its own scripts - scripts, pinned image and data, no agent
  - RAFT assistant - owns the pipeline
  - Reproducibility auditor - reruns in a disposable copy and compares

- Keep things running
  - Shortcuts and remote sessions - it runs while you're away
    - Converse with several agents going for a walk or sitting at swim practice
  - Instruct to handle everything they can without contacting me and save the list of what they need till they can't do anymore

- Managing my context load
- Gantt charts - blockers and key decisions are clear
- Desktops - two screens per project
  - Screen 1 - context laoding screen
    - Cheatsheets - state back in a minute
    - Project info - data, decisions, claims
    - Presentations - load content, track artifacts and decisions
  - Screen 2 - working screen
    - Custom rstudio sessions
    - Terminals and agents - start from a shortcut, mounts already set
