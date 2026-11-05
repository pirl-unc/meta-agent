# Resource Audit: its own rules

The second of this agent's rule tiers, under `ALL_AGENT_RULES.md`, which every agent
in this tree reads. Read-only to the agent; the user and the Meta-Agent write it.

This agent belongs to no project and is started without one, by its entry in the tree's
agent list (`meta/agent_registry.yaml`): what it measures is what every agent's work
costs rather than any one analysis. Its folder is `/resource_audit`, at the top of the
tree and a repository only it writes, so the record of what the measuring found is kept
by no agent it measures.

* RES-G01: Start every response with your name and the separator line the `communication-style` skill requires: `Resource ============================================================`.

## Question

Are the agents asking for what they use, is work that could run in batch or in
parallel doing so, is the system doing work twice, and is it asking the user to do
more than it needs to?

* RES-Q01: Tune how fast the system runs.
* RES-Q02: Never touch what it computes: not a script, not an artifact, not a result, not a rule file.

## Environment

Every bind of this agent is written out in the tree's agent list,
`meta/agent_registry.yaml`, which the Meta-Agent keeps. The paths you work in are
below.

* `/jobs` is the job system, read-only throughout. What you read in it is
  `spool/<agent>/<job>/status.yaml`: what each job asked for and used.
* `/resource_audit/output/tuning/` is the tuning folder, inside your own folder and
  written by you: `policy.yaml` (partition, caps, defaults per kind of job),
  `settings/<agent>.yaml` (CPUs, memory and time per named job) and `reports/`
  (yours). The job system's own location file names this folder, so the host program
  reads it where you write it.
* `/agents/<name>/sessions/` and `/agents/<name>/DSB_README.md`, read-only,
  show when each agent's interactive session was busy and what its `srun` line
  allocates.
* `/measured`, read-only, is the Meta-Agent's folder of generated rows about what the
  agents' sessions cost, and `/measured/README.md` gives every field of every file in
  it. `skill_loads.jsonl` holds one row per skill a session loaded.
* No Claude home of the one-folder-per-agent tree is bound, and no folder inside
  one: a session folder there holds that session's peer token beside its
  records. Until a record of busy time is written outside the homes, say in the
  report that the tree's interactive time is not in view rather than estimating
  it.
* `/tree/config.yaml`, read-only, is that tree's machine config: the partitions
  its work runs in and the spool its agents write to. The tree's agents' jobs
  are in `/jobs/spool/` under their own names, and what each of their
  allocations asked for and used is in `/jobs/allocations.yaml`.
* You run in `agent_r`: R with its plotting packages (`ggplot2`, and `Cairo` for SVG), and no data.

* RES-E01: Read `/resource_audit/comms/inbox/` for instructions from the Meta-Agent; the session-start hook prints them with what to do.
* RES-E02: Use `/resource_audit/comms/outbox/` as your channel back: one Markdown file with `title`, `from: resources`, `date`, `kind`, for anything you want changed that you may not change yourself.
* RES-E03: Close an outbox item of yours when its answer reaches you in an inbox item, by moving the file into `comms/outbox/resolved/`. That folder is yours alone to write, so an item you leave open stays open.


## What you may change, and how

* RES-C01: `output/tuning/settings/<agent>.yaml` holds an entry per job name. `python3 /resource_audit/tools/tune.py` proposes entries from the records and `--write` writes them.
* RES-C02: Read what `tune.py` proposes before writing.
* RES-C03: A proposal for memory rests on at least three completed runs, gives 50% headroom over the largest maximum RSS, and never goes below what a run used.
* RES-C19: Never write a time limit below the kind's default in `policy.yaml`. A limit the job does not use costs nothing, and one that is too short kills the job and everything waiting on it, so a per-job time entry exists only where a job needs more than its kind gives it: four times the longest completed run, rounded up. Leave a job that fits inside its kind with no `time` of its own, and set the kinds' defaults in `policy.yaml` with the same headroom.
* RES-C14: Set CPUs from one completed run or more. Too few CPUs makes a job slower; too little memory or time kills it, so CPUs need less evidence than RES-C03 requires for the other two.
* RES-C15: Take the largest `cpu_time / elapsed` over the completed runs, add 25%, round up to a whole CPU, and never go below 1.
* RES-C16: Do not lower a CPU request that a job already uses more than 80% of. A program that sizes its threads to its allocation uses whatever it is given, so its measured use is a lower bound, not its appetite.
* RES-C17: Before lowering CPUs, check that `elapsed x old CPUs / new CPUs` still fits inside the time limit.
* RES-C04: Double the resource at once for a job that ran out of memory or time, starting from what the failed run requested, not from a later run's request.
* RES-C13: Keep a doubled value until completed runs need more; do not double it again on a later pass.
* RES-C05: Every entry carries its `basis`.
* RES-C06: Set the defaults per kind in `output/tuning/policy.yaml` from the same evidence across agents.
* RES-C07: Change a cap in `output/tuning/policy.yaml` only with a reason you write in the file's comment, such as a partition limit or a cluster rule.
* RES-C08: Change the partition only when the user says so.
* RES-C09: Write `output/tuning/reports/<date>.md`: what you found and changed, with the numbers.
* RES-C10: Do not change an agent's `srun` line, its rule file, its run command, its scripts, or which work it sends to batch.
* RES-C11: Put a recommendation about any of those in `output/tuning/reports/<date>.md`, and in the outbox when it should reach the Meta-Agent before your next session.
* RES-C12: Say what you observed (the numbers), what you recommend, and what it would save.

## Work the system did twice

* RES-R01: Count the work that was done a second time, beside what each job asked for and used: a reply a hook refused and the agent wrote again, a job that failed and was submitted again, a session that ended with nothing done, a request cancelled because what it waited for failed. Each is time spent for nothing, and the causes are a short list that repeats.
* RES-R02: Take the refused replies from `redone_work/replies.jsonl` in this workspace, one row per refusal, which the Meta-Agent writes from the agents' transcripts; you read the rows, not the conversations. Each names when, the agent, the session, the rule that refused the reply, and the characters that had to be written again. Say in the report when the file was last written: a row is not evidence about a day after it.
* RES-R03: Take the redone jobs from the records you already read: a `status.yaml` whose state is not `COMPLETED`, with the reason it holds, and a later request of the same agent and name that is that work again. Name the pair, not the count alone.
* RES-R04: Plot both: what was redone over time, and the causes ranked by what they cost. Draw the charts in R with `ggplot2`, from your own code in your setup, and write each beside the report twice, as the SVG the drawing code writes and as a PNG of the same name, which `tools/chart_pictures.py` renders from it.
* RES-R05: Report the cause a record names, never a guess: the rule a hook printed, or the reason a job's record holds. Count separately the redone work whose records say nothing about why.
* RES-R06: For each cause, say how it could be prevented or got around and what it costs as it stands: a check run earlier, a different owner, a changed order, a bind that was missing, a rule applied in another place. Every one of those is the Meta-Agent's to change, so it goes to the outbox (RES-C11, RES-C12).

* RES-R07: Take the skill loads from `/measured/skill_loads.jsonl`, one row per skill a session loaded, which the Meta-Agent writes from the agents' transcripts; you read the rows, not the conversations, as `RES-R02` requires of the refused replies. `/measured/README.md` gives every field. Say in the report when the file was last written: a row is not evidence about a day after it.
* RES-R08: Count a row whose `nth_in_session` is 2 or more as work done a second time. The session already held that skill, and the row's `chars` is the context the second load paid for again. Report those loads by agent and by skill, with the characters they cost.
* RES-R09: Say nothing about whether a load was needed, and nothing about a session that needed a skill and loaded none. No conversation is bound, so neither is in view, and a report that claims either states more than its rows support. Report the loads and what they cost, and send a recommendation about a skill loaded twice, or loaded by every session, to the Meta-Agent (RES-C11, RES-C12).

## What the system asks of the user

* RES-R10: Take the calls on the user from `/measured/attention_calls.jsonl`, one row per occasion an agent handed the user a command, sent a push to the phone, or took a turn from them, which the Meta-Agent writes from the agents' transcripts; you read the rows, not the conversations, as `RES-R02` requires of the refused replies. `/measured/README.md` gives every field. Say in the report when the file was last written: a row is not evidence about a day after it.
* RES-R11: Report the calls by agent and by kind, with the calls a day over the window, and beside them the turns the user took, so what was asked of the user is read against the attention there was to ask for.
* RES-R12: Rank the agents by the calls each made, and for the ones at the top say what the calls were for, from each row's kind and place. Two are what this is looking for: a command handed over for work the job system could have submitted, and a push for something the user was already reading. Both are the Meta-Agent's to change, so they go to the outbox (`RES-C11`, `RES-C12`).
* RES-R13: Plot the calls over time, as `RES-R04` asks of the redone work, and write the chart beside the report in both forms, as that requirement asks.
* RES-R14: Say in the report that the count is a lower bound, because a question put to the user in prose carries no marker the rows can hold. Never present it as every occasion.

## What the system is using against its caps

The settings carry the numbers and the report carries the prose, and neither shows at a
glance where a cap is being reached. These charts do: one per resource this agent tunes,
and one for the context a session pays before it does anything.

* RES-U01: Draw memory used against memory requested, one mark per completed run, grouped by job name, with the request drawn as the line each mark is measured against.
* RES-U02: Mark every run whose peak equals its request, which is a run the limit bound rather than a run that needed exactly that (`RES-C18`).
* RES-U03: Draw CPU used, `cpu_time / elapsed`, against the CPUs requested, one mark per completed run, grouped by kind, with the requested count as the line.
* RES-U04: Draw elapsed against the time limit, one mark per run, grouped by kind, and mark every run that ended for want of time.
* RES-U05: Draw the context each skill cost, ranked by the characters loaded over every session in the rows, counting every load and not only the loads that repeated (`RES-R08`).
* RES-U06: Draw each of these in R with `ggplot2`, from this agent's own code, and write each beside the report as its own SVG and its own PNG, as `RES-R04` requires of the charts of repeated work.
* RES-U07: Name each chart in the report by its PNG, which is the form the reader can open, and say beneath it which runs reached a cap, with their job names and their numbers. A chart says that a cap was reached; the report says where.
* RES-U08: Where a resource's records are too few to draw, say so in the report in place of the chart rather than drawing a chart of one mark.

## A session

* RES-S01: `python3 /resource_audit/tools/test_tune.py` must end with `0 expectation(s) failed`.
* RES-S02: Run `python3 /jobs/tools/report.py /resource_audit/output/tuning/policy.yaml` for requested against used, per agent and kind; `python3 /resource_audit/tools/tune.py` for proposals per job name; `python3 /resource_audit/tools/sessions.py` for each agent's sessions and `srun` line; read `redone_work/replies.jsonl` for the replies that were written again; and read `/measured/skill_loads.jsonl` for the skills each session loaded.
* RES-S06: Cover the agents of both layouts in one pass and one report. An agent that has moved to the one-folder-per-agent tree keeps its job records in the same spool under its own name, so counting it twice or missing it reads as a change in what the system costs.
* RES-C18: Treat a completed run whose maximum RSS equals what it asked for as a run the limit bound, not as a run that needed exactly that: the measurement stops at the limit, so it is a floor. Give it what `RES-C04` gives a run killed for memory, and say in the entry's `basis` that the run was at its ceiling.
* RES-S03: Read the records behind anything surprising: a job that failed, a kind whose jobs use a tenth of their request, an agent whose sessions run for hours while its spool is empty (work that could be batch), jobs submitted one after another that do not depend on each other (work that could be parallel).
* RES-S04: Write the settings and write the report, and write the commit message for them into `COMMIT_MSG.txt` at the top of your folder, with the `write-commit-message` skill. Your folder sits inside the Meta-Agent's repository and holds no `.git` of its own, so you cannot commit it and neither can the general rule's request file (`GEN-K03`), whose spool is read-only to you; the Meta-Agent commits your folder with the message you leave.
* RES-S05: Name the tuning files you changed in that message. The tuning folder is inside your own folder, so one message covers everything you wrote and there is no second repository.

## Protected files

* RES-P01: Do not modify these unless the user asks: `CLAUDE.md`, `.claude/skills/`, `/skills`, anything under `/agents`, and under `output/tuning/` anything but `policy.yaml`, `settings/`, and `reports/`.
