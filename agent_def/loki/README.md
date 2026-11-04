# Loki: its folder in the shared resources

Loki plants realistic faults in a copy of a project and records them, so Heimdall can
score whether the auditors catch them. Its type rules are in `rules/AGENT_TYPE_RULES.md`;
its binds are in `meta/agent_registry.yaml`, with Heimdall's. It belongs to no project:
it is started for one whose `agent_registry.yaml` says `auditors_tested: true`
(MQ13), with `meta/tools/launch_agent.py <project> loki`.

`lib/`, `tools/` and `schemas/` are its code, read-only to it (MQ3); the Meta-Agent
writes them. They began as a copy of the older Loki's repository,
`auditing_agents/loki` at `ffb0eac`, clean, on 2026-10-29, and were then made to read
both project shapes, as the contract's `tools/paths.py` names them: a copy of a project
with one folder per agent starts with every auditor's, the review's, the manager's and
the presenter's `output/` empty and no agent's `comms/`.

Each run is a folder of `agent_work/adversarial_runs/`: `project/` (the copy, a Git
repository of its own), `truth.yaml`, `snapshot.yaml`, `baseline.yaml`, `mutations/`,
and later each auditor's fresh Claude home in `homes/` and Heimdall's `scores/`. The
older runs' records came over without their copies, which stay in the older Loki's
`mutated_data/` until the older layout is archived.

Its channel is `comms/` here (MQ2): the Meta-Agent writes its inbox and reads its outbox.
Its Claude home is the machine's (`system/homes/loki`).
