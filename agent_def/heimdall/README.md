# Heimdall: its folder in the shared resources

Heimdall scores the auditors against the faults Loki planted. Its type rules are in
`rules/AGENT_TYPE_RULES.md`; its binds are in `meta/agent_registry.yaml`, with Loki's.
It is started on one run of a project whose `agent_registry.yaml` says
`auditors_tested: true`: `meta/tools/launch_agent.py <project> heimdall --run <run id>`.

`tools/` and `schemas/` are its code, read-only to it (MQ3); the Meta-Agent writes them.
They began as a copy of the older Heimdall's repository, `auditing_agents/heimdall` at
`3ae83f3`, clean, on 2026-10-29, and were then made to read a copy of either project
shape and to write where the layout puts each record:

* a run's scorecard and its drawings in that run's `scores/`;
* each auditor's evaluation records in `trust/<auditor>/` here, which no auditor binds,
  so an auditor never reads how it was graded. The 92 records the five auditors held in
  their own `evaluation/` folders were copied here on 2026-10-29; the trust table read
  from here equals the one read from there.

`auditor_improvements.yaml`, which the loop dashboard renders, still sits with the job
system until the trust loop's driver moves.

Its channel is `comms/` here (MQ2). Its Claude home on a run is that run's
`homes/heimdall`.
