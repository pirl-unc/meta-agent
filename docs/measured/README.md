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

## `attention_calls.jsonl`: one row per occasion the system asked something of the user

Written by `python3 /workspace/tools/attention_calls.py --write`, which reads every agent's transcripts. The user's attention is the one resource the system cannot allocate more of, and three occasions are already recorded in what an agent said and did:

- a block the agent handed the user to run, which the writing rules make exact, because every such block opens with one of five bold labels naming where it runs (`COM-C13`, `COM-C14`);
- a push to the phone, which interrupts the user by design;
- a turn the user took, typed at the prompt or sent while the agent was working.

Only the assistant entries' text and tool calls are read. A transcript also holds the request blobs, which carry the rule files, and the writing rules quote all five labels, so a text search over a whole transcript counts the rules instead of the replies: over the same fourteen days that search finds 4,478 labels and this walk finds 136.

| field | what it holds |
| --- | --- |
| `at` | the time the transcript recorded, in its own form (UTC) |
| `at_eastern` | the same time in US Eastern with am or pm, converted once here |
| `at_exact` | false where the entry carried no time of its own and the row is dated from the entry before it, or from the transcript file |
| `agent` | the agent whose session did it, by the name its setup carries |
| `session` | that session's id, which is its transcript's file name |
| `kind` | `a command to run`, `a push to the phone`, or `a turn the user took` |
| `place` | for a command, where it runs, in the words the writing rules fix: `on a login node`, `in an interactive session`, `as a batch job`, `in an agent session`, `on your Mac`. Empty for the other kinds |
| `nth_in_session` | 1 for the first occasion of that kind in that session, 2 for the second, so a session that pushed six times is visible as one that did |

What the rows answer: how often each agent asked the user to do something, what it asked for, when, and how many turns the user spent in the same window. What they do not answer: whether each call had to be made, and a question put to the user in prose, which no marker makes exact, so the count of calls is a lower bound. That reading is the Resource Audit's, from these rows beside what the session was doing.

`python3 /workspace/tools/attention_calls.py` prints the same counts for the last 14 days without writing anything, and `python3 /workspace/tools/test_attention_calls.py` is its check.
