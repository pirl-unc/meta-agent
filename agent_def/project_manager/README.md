# Project Manager: its folder in the shared resources

Its type rules are here, in `rules/AGENT_TYPE_RULES.md`, and it is started on a project by the Meta-Agent's `tools/launch_agent.py`, from that project's `agent_registry.yaml`. The rules began as the live Brudno manager's rule file (`project_managers/Brudno_InVivoCART_2026` at `24c1009`), with its Brudno-specific rules moved to that project's tier.

`lib/` is its shared code, read-only to the agent and empty so far. Its channels are in its folder of each project (`project_manager/comms/`), and its Claude home is the machine's (`system/homes/project_manager_<project>`).
