# Resource Audit

Tunes how fast the agent system runs and never what it computes. It reads what every
batch job asked for and used (`spool/*/*/status.yaml` under the job system) and when each
agent's interactive session was busy, and it edits the two files that set job resources:
`output/tuning/policy.yaml` (partition, caps, defaults per kind of job) and
`output/tuning/settings/<agent>.yaml` (CPUs, memory and time per named job), in its own
folder, which the job system's location file names for the host program. Recommendations
about things it may not change (an agent's `srun` allocation, which of its work goes to
batch) go to the Meta-Agent through its report and its outbox. `CLAUDE.md` is its one
rule file, which reads the three tiers: the tree's general rules, `rules/AGENT_TYPE_RULES.md`
here, and `THIS_AGENTS_RULES.md`.

## Where it runs

This folder is at the top of the one-folder-per-agent tree, beside `analyses/`, `meta/`
and `system/`, because the agent belongs to no project: it measures what every agent's
work costs. It is a folder of the Meta-Agent's repository since the fold of the nested repositories, and this agent is its only writer; the Meta-Agent commits it with the message this agent leaves in `COMMIT_MSG.txt`.

It is started with no project named:

```bash
python3 <tree>/meta/tools/launch_agent.py resource_audit
```

Its binds, its image and its working tree are one entry in the tree's agent list,
`meta/agent_registry.yaml`, which is the only place they are written out; add
`--print-binds` to the command above to read them as the launcher resolves them. Its
unattended sessions come from the job system (`tools/session.py resources`), whose own
agent list sets what those sessions run with.

## Tools

- `tools/tune.py [--jobs /jobs] [--min-runs 3] [--skip-kind agent_session] [--agent SPOOL ...] [--write]`:
  proposes an entry per job name from the records (memory 1.5 x the largest max RSS,
  CPUs 1.25 x the largest `cpu_time / elapsed` rounded up; a run out of memory or time
  doubles what that run requested, at once, and so does a completed run whose max RSS is
  within 0.5% of its request, since the limit bound it; the doubled value stays unless
  completed runs need more; sessions are skipped, since their length follows the inbox).
  A time is proposed only where a job needs more than its kind in `policy.yaml` gives it,
  at 4 x the longest completed run and never above the cap; `--write` drops a time at or
  below the kind, because an entry wins over the kind, and never lowers one above it. It
  stops if `policy.yaml` is missing. It writes them to `settings/<agent>.yaml` with
  `--write`. `--agent` limits it to the spools named, such as the ones still sent jobs.
- `tools/sessions.py [--agents /agents] [--tree /tree/homes] [--tree-config /tree/config.yaml] [--days 7] [--queue /jobs/queue.yaml]`:
  each agent's live sessions, its `srun` line, and the allocations named after it or
  after its `srun --job-name` in the broker's queue snapshot (CPUs, memory, limit,
  start, elapsed); then each tree home's live sessions, read as agent and project when
  the home's name ends in a project of the tree's `config.yaml`; an agent with a folder
  in both layouts is listed again at the end with its minutes under each. Allocations
  named after no agent are listed last.
- `/jobs/tools/report.py`: requested against used per agent and kind.
- `tools/redone.py` and `tools/redone_charts.R`: what work was done again (refused
  replies, failed jobs requested again, and skills a session loaded a second time from
  `/measured/skill_loads.jsonl`), and the charts of it.
- `tools/caps.py` and `tools/caps_charts.R`: what the runs used against their caps
  (memory by job name with the runs at their ceiling marked, CPU and elapsed by kind,
  and the context each skill cost over every row of `/measured/skill_loads.jsonl`), and
  the four charts of it. A resource with fewer than two marks in the window gets a
  line saying so in place of its chart.
- `tools/attention.py` and `tools/attention_charts.R`: what the agents asked of the user
  (commands handed over, pushes, and beside them the turns the user took) from
  `/measured/attention_calls.jsonl`, and the chart of it.
- `tools/redone.py`, `tools/caps.py` and `tools/attention.py` take `--after`, a UTC time, for
  a window that starts inside a day; `tools/redone.py` also takes `--before`.
- `tools/chart_pictures.py`: renders a PNG beside each SVG those three tools draw, since
  the user reads the charts in RStudio, which shows an SVG as its markup.
- `tools/test_tune.py`, `tools/test_caps.py` and `tools/test_chart_pictures.py`: self-tests,
  each of which must end with `0 expectation(s) failed`.

## Outputs

`output/tuning/settings/*.yaml` and `output/tuning/policy.yaml` here (edited in place),
`output/tuning/reports/<date>.md`, and `redone_work/`.
