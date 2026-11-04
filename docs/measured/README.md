# Measured rows

Generated rows about what the agents' sessions cost, written here by this agent's tools and read by the Resource Audit, which binds this folder read-only at `/measured`. A row is a record, so nothing here is written or corrected by hand (`META-D06`), and a row already written stays once the transcript it came from is pruned or archived.

The Resource Audit reads the rows and not the conversations: no Claude home of the tree is bound into it, because a session folder holds that session's token beside its records.

## `skill_loads.jsonl`: one row per skill a session loaded

Written by `python3 /workspace/tools/skill_use.py --write`, which reads every agent's transcripts. A skill reaches a session through the skill tool or through a read of its `SKILL.md`, and both are recorded; the communication-style skill that each session-start hook prints is not, because the hook loads it and no agent chose it.

| field | what it holds |
| --- | --- |
| `at` | the time the transcript recorded, in its own form (UTC) |
| `at_eastern` | the same time in US Eastern with am or pm, converted once here |
| `at_exact` | false where the entry carried no time of its own and the row is dated from the load before it, or from the transcript file |
| `agent` | the agent whose session loaded it, by the name its setup carries |
| `session` | that session's id, which is its transcript's file name |
| `skill` | the skill as the session asked for it |
| `how` | `skill tool` or `a read` |
| `chars` | the characters of that skill's `SKILL.md`, which is what the load costs in context; absent for a skill the shared collection does not hold, such as one that ships with the client |
| `nth_in_session` | 1 for the first load of that skill in that session, 2 for a load of a skill the session already held, which is context paid for twice |

What the rows answer: which skills are loaded, by whom, how often, when, and what the loads cost in characters. What they do not answer: whether each load was needed, and which session needed a skill and loaded none. That reading is the Resource Audit's, from these rows beside what the session was doing.

`python3 /workspace/tools/skill_use.py` prints the same counts for the last 14 days without writing anything, and `python3 /workspace/tools/test_skill_use.py` is its check.
