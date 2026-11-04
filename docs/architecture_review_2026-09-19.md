# Architecture review, started 2026-09-19

An observation log. The Meta-Agent reads the whole system once, records what it
finds, and changes nothing until the review ends; fixes and decision records
follow from the entries, and the entries are never rewritten. Each entry is
committed as it is written, so a session that ends mid-review loses at most the
entry it was writing.

Scope, decided by the user on 2026-09-19: every agent, the contract, the job
system, and a survey of other agent architectures for scientific analysis, for
what they do that this system does not.

## Resume here

The review is complete and its first, second, third and fifth groups are implemented (D-57, D-58; each entry's status names what closed it). Open: R-34 (tool output, the auditors' tools), R-32's driver `tools/trust_loop.py`, R-12/R-23/R-40 (determinization candidates), R-18, R-35, and the inbox items the agents have not yet run.

Passes:

1. Consistency: specification against registry, contract, rule files, diagrams.
2. Reality: documents against what is installed and what ran (state, hooks,
   settings, broker, audit results, locks).
3. Adversarial: one claim walked end to end; Loki and Heimdall outcomes.
4. Cost: what each session loads at start and what it spends.
5. Survey: other agent architectures for analysis; what to learn.

## Entry format

`R-n` — title. Layer: specification | contract | rule file | interface |
orchestration | tool | job system | cost | survey. Evidence: file:line, number,
or command output. Disposition: decision record | localized fix | proposal |
no action. Status: open | done (with the commit or record that closed it).

## Entries

### R-1 — The session-start hook reports the current session as another session

Layer: tool (`tools/inbox.py`, hook script). Evidence: at this session's start
(23:09 UTC) the hook printed "ANOTHER SESSION ... pid 14, idle, active 0 min ago,
started 23:09 UTC"; `/claude_home/.claude/sessions/14.json` carries this
session's own `sessionId`. The hook excludes the session whose `session_id` its
stdin names, so either stdin carried a different id (this session runs under
`--remote-control`, and the file also carries a `bridgeSessionId`) or the file
was not yet written when the hook read it. The stale `15.json` (last update
18:12 UTC, no process) was correctly ignored. Consequence: every agent's first
message may tell it not to write, and an unattended job would then stop.
Disposition: localized fix (compare pid, or `procStart`, as well as session id;
verify against a job-system session's hook output). Status: done (the hook excludes its own session by process ancestry; reinstalled in every setup).

### R-2 — The specification's lock example still versions the skills collection

Layer: specification. Evidence: `docs/agent_architecture_spec.md:555-559` shows
`skills: version / commit / selected` in the lock example, and line 688 lists
"project resource lock for Analysis Contract + shared skills + agent image";
lines 510 and 40 say the collection is not versioned and the lock names only
`selected` (D-39). Disposition: localized fix (one example, one list).
Status: done (specification).

### R-3 — Stale section numbers and a diagram without the Resource Audit

Layer: specification. Evidence: line 617 cites "section 5.11.1" for the
Meta-Agent's self-maintenance, which is 5.12.1 since the Resource Audit became
5.11; the section-3 mermaid summary has no Resource Audit node and no job
system, though both are components with edges (5.11, 8.1). Line 3 still says
"Draft". Disposition: localized fix. Status: done (specification: numbering, status, the summary diagram).

### R-4 — Heimdall writes into repositories it does not bind

Layer: specification (a question for pass 2). Evidence: line 325 says the
evaluation record is written "into each auditor's repository" and, in the same
paragraph, that "Heimdall binds no auditor's code, tools or results". Both
cannot be literally true; the mechanism (who carries the record across) is not
stated here or, so far, anywhere. Check Heimdall's setup and D-37 in pass 2.
Status: done (specification).

### R-5 — Rules in the specification to verify against the setups (checklist)

Layer: specification → pass 2. Each of these is a claim the specification makes
about every implementation; pass 2 checks each one:

- 4.6 every auditor's rule file holds a fixed catalog with stable check ids, and
  an uncovered question becomes a proposed entry, not a check;
- 5 (common rules) every auditor's verification code reruns on the host from the
  project alone; every result records revision, contract version, subjects,
  evidence, steps, and `upstream`;
- 5.7 the view tool exists in the contract and computes `STALE` by checksum;
- 6 `meta_comms/` is gitignored in every workspace; `staged/` exists here;
- 8 four-way run of every canonical script, path grounding;
- 8.1 no container carries Slurm commands; `policy.yaml` and `settings/<agent>.yaml`
  hold every number about batch work and no agent file does;
- 9 analysis agent sees `workspace/audit/` and `workspace/scientific_context/`
  read-only over its own mount; the image's managed settings deny destructive
  commands, a hook refuses them, no bypass mode; the host mirror fetches every
  repository (D-35);
- 9 every setup keeps `README.md` and gitignored `DSB_README.md` with run
  blocks of the same shape;
- 10 every agent imports `core/writing-style`; links are committed; installer
  writes them;
- 11 `validation/` in each software repository; `validation_status.py` gates
  releases; no auditor passes a step with `same_implementation`;
- 12 the guard refuses only for a writable bind without `.allow_agent_work`;
  only the Meta-Agent mounts `images/`; the image records its software layer
  without a time stamp.

Status: open (worked through in pass 2).

### R-6 — Registry rows that the decisions have overtaken

Layer: registry. Evidence: `docs/agent_registry.md:9` says "Ten components"
while its own table and `components.yaml` list eleven (the Resource Audit was
added after D-21 counted ten); line 21 says Heimdall writes "an external
Heimdall result directory", but D-37 has it write `evaluation/<run>.yaml` into
each auditor's repository, which line 189 then states; line 54 keeps a
"Validated shared R library" row beside section 7's three repositories; line
241 says the coverage map is "untested until Heimdall exists", and Heimdall
has scored a run (D-45, D-46); line 317 keeps as an open question that audit
code sources helpers by container path, while D-07 says it imports from a copy
in the audit subtree (which is true is a pass-2 check). Disposition: localized
fix, after pass 2 settles the last one. Status: done (registry).

### R-7 — D-55 does not exist

Layer: decisions. Evidence: `docs/decisions.md` runs D-54 then D-56; commit
`e2a05f4` titled D-56. Either a record was skipped in numbering or one was
written and lost. Disposition: localized fix (a note in D-56 or a record for
what D-55 was to be; a record is never renumbered). Status: done (D-55 written; D-57 records the review).

### R-8 — The shared writing-style skill names agents that no longer exist and omits four that do

Layer: skill (`core/writing-style/SKILL.md:121`). Evidence: the name list reads
"`Meta`, `Brudno`, `Rationale`, `Transformation`, `Figure`, `Loki`,
`Performance`"; the Resource Audit replaced Performance (D-47), and
`Statistics`, `Context`, `Heimdall` and `Reproducibility` are absent. Every
agent loads this file every session, and the rule says the rule file supplies
the name, so the list in the skill is a second copy of a fact that drifts.
Disposition: localized fix (drop the list; the sentence before it already says
where the name comes from). Status: done (skills collection, 2026-09-19 entry).

### R-9 — The generated state is stale after every session, and its generator has three blind spots

Layer: tool (`tools/system_state.py`). Evidence: `--check` reports the
committed state out of date (generated 18:04 UTC, five commits since); nothing
regenerates it but a Meta-Agent remembering to. The Setup checklist prints
`hook: other` for all eleven setups, so the generator does not recognise the
hook command D-42 installed and the column reports nothing. The Scientific
Context row prints "0 subjects, contract , at commit not HEAD", an empty
result rendered as a mismatch. The Findings list reports "lock pins no
software/agent_analysis_r" (three lines) for a project that calls no shared
software, which the design permits ("only the repositories the analysis
calls", spec 12). The Resource Audit's guard warning ("/skills does not
contain a readable VERSION file") shows its run command names an image older
than v0.1.5. Disposition: localized fixes (a `--check` in this agent's
SessionStart hook or a regenerate step in the job system's commit; the three
generator faults; the Resource Audit's run block). Status: done (generator: hook, review, warning date, software pins, failure grouping; `--check` in the Meta-Agent's hook; D-57).

### R-10 — The five open outbox items are two interface faults

Layer: interface (contract). Evidence: three auditors (figure, rationale,
transformation) report that `subject_identity.py` (contract 0.1.37) strips
the manifest's environment but hashes the README whole, and the project's
`contract.R` writes the node name into every README; a byte-identical rerun on
another node re-stales every result of every audit type (eleven subjects
re-audited four times over in one pass; twenty results rewritten in another).
Two auditors (reproducibility, scientific context) report that the single-file
bind of `contract.lock.yaml` goes stale (`OSError 116`) when the host replaces
the file mid-session; the Meta-Agent's repin during running audits caused it
(see memory), and the same bind is in every evaluator's run command and in
`bindings.md`. Both faults are in the interface, not in any agent, and each has
two fixes the auditors name. The identity fault also shows that the README
duplicates the manifest's environment block, a second copy of one fact.
Disposition: decision record and contract release for each (identity: strip
the environment sentence, and take the node out of the README; lock: bind a
copy taken at launch, so a session reviews against the lock it started with).
Status: done (contract v0.1.39: identity without the environment sentence, lock bound as a copy; run blocks and launchers; D-57).

### R-11 — Batch failures: 62 reproducibility and 36 transformation jobs failed in one day

Layer: job system / cost (a pass-2 question). Evidence: `system_state.md`
Findings, 18:04 UTC: Reproducibility 58 FAILED + 3 OUT_OF_MEMORY + 1 CANCELLED
of 145; Transformation 36 FAILED of 350; Brudno 20 CANCELLED + 6 FAILED. Each
failed job is a request written, submitted, waited on and read back by a
session, so the failure rate is plan cost as well as noise. Pass 2 reads the
`status.yaml` of a sample to see whether these are one cause (a missing
package, a bad launcher) or many. Status: open.

### R-12 — The shared software exists as three seeded repositories and nothing has moved into them

Layer: orchestration (the determinization path). Evidence: the state shows no
`versions/` and no pin for any of the three repositories; the registry's
section 7 lists six candidates, the first (`contract.R`, sourced by 12
scripts) named on 2026-09-18 as "the first thing `agent_analysis_r` should
take"; four auditors carry a copy of one result writer and one validator. The
architecture is built; the maturity path has not yet been walked once. This is
a pace observation, not a design fault, but the outbox items of R-10 show the
cost of leaving `contract.R` project-local: its README template is what puts
the node name into the identity, and a fix there reaches one project.
Disposition: no design change; the order of the candidates stands. Status:
open.

### R-4 (update) — Heimdall's write path is the `evaluation/` bind

Heimdall's rule file (`heimdall/CLAUDE.md:21-22`) and the registry (line 189)
say it binds `/auditors/<audit_type>/evaluation/` read-write and nothing else
of an auditor. The specification's sentence "binds no auditor's code, tools or
results" is true but leaves the mechanism unsaid; one clause ("only each
auditor's `evaluation/` directory") closes it. Disposition: localized fix.

### R-13 — Ten rule files carry the same forty lines

Layer: rule file / cost. Evidence: in every auditor's `CLAUDE.md` the
separator paragraph (3 lines), the inbox/outbox paragraph (5), the "read the
contract's ... at the start of a session; the pinned version differs" sentence,
the Report section (6), the Protected files section (4), and two of the
independence rules ("never write under `/project/workspace` outside
`<subtree>`"; "never commit inside `/project`") are the same text with the
subtree name changed. The two write rules restate what the binds enforce (a
kernel rule, D-33), and the inbox paragraph restates what the hook prints,
which D-20 forbids. Roughly 40 of each file's 120 to 160 lines are shared
text, read at every session start by every agent. The fix D-40 used for the
writing rules fits: one shared skill (`core/evaluator-conventions` or a section
of `writing-style`) imported by every evaluator's rule file, with the rule file
keeping the subtree name and the `from:` value. Disposition: localized fix
(skills collection plus ten rule files); needs the user's view on where the
text lives. Status: done (`core/evaluator-conventions`; six rule files import it; D-58).

### R-14 — Spec 4.6 (a fixed catalog with stable ids) is implemented in one auditor of five

Layer: rule file / specification. Evidence: Rationale's rule file names six
entries and "no others" (`rationale/CLAUDE.md:83-92`). Statistics says "at
least these checks" (`statistics/CLAUDE.md:83`), the wording D-50 identified as
the reason Rationale did not converge. Transformation has the contract's
per-kind table plus an open list ("also compare dimensions ..."). Figure has
six unnamed bullets; Reproducibility three parts. None of the four assigns
stable check ids. D-50 wrote the rule into the specification for every audit
and applied it to the one that had failed to converge; the other four converged
in the loop, so the cost has not shown yet, but a future session of any of them
can add a question. Disposition: decision record (the catalog per auditor, with
ids, in the contract's `audit_contract.md` beside each verifier, since it is a
contract fact, and the rule files point at it). Status: done (contract v0.1.40 'Catalogs'; rule files point at them; inbox items for the writers; D-58).

### R-15 — Three auditors choose subjects by three rules, none of them the contract's

Layer: interface. Evidence: Transformation re-audits "when its output checksum
differs from the one in its current `audit.yaml`" (`transformation_fidelity/CLAUDE.md:59`);
Figure when "`figure.png` checksum differs" (`figure_fidelity/CLAUDE.md:54`);
Rationale when "a README or manifest changed" via its own `list_subjects.py`;
Statistics via its own lister; Reproducibility via its own `=` mark. The
contract's rule since 0.1.37 is the content identity (D-52) that `audit_view.py`
prints as `STALE`. Under the Transformation and Figure rules a declaration fix
(README or manifest edited, bytes unchanged) is not re-audited, which is the
case D-52 says must give a new identity, and the loop's inbox item ("audit what
the view shows STALE or missing") already overrides the rule files. One source:
every auditor's subject list comes from the view's `STALE`/missing rows, and
the rule files say so. Disposition: localized fix (five rule files; the two
listers that duplicate the view). Status: done (five rule files; D-58).

### R-16 — The Reproducibility rule file contradicts itself about the clone

Layer: rule file. Evidence: `reproducibility/CLAUDE.md:42-47` describes a
kept clone holding its own earlier reruns (D-52); lines 60-61 say the clone is
"made by the run command for this session and discarded after it" (D-48).
Disposition: localized fix. Status: done (rule file).

### R-17 — The analysis agent is told to wait for jobs in the background; the auditors are told why that fails unattended

Layer: rule file. Evidence: `Brudno/CLAUDE.md:88` says "`jobs.py wait <ids>`
in the background"; `transformation_fidelity/CLAUDE.md:132-135` says to wait
in the foreground because "an unattended session ends when its foreground work
does, so a background wait is never seen through". The analysis agent has run
unattended since D-32. Whether its sessions actually wait in the foreground is
a pass-2 check against a transcript; the rule as written is the failing one.
Disposition: localized fix. Status: done (rule file and the jobs docstring).

### R-18 — Four quiet windows for one question

Layer: interface. Evidence: "is someone still writing here" is answered by
four constants: the SessionStart hook's 30 minutes (D-42), Loki's "do not touch
a run an auditor wrote into in the last 30 minutes" (`loki/CLAUDE.md:53`),
Heimdall's `score.py` refusal at ten minutes (`heimdall/CLAUDE.md:34-36`), and
the broker's `session_fresh_seconds` 600 (D-53). Each was set where it was
needed; none cites another. A run that an auditor finished 12 minutes ago is
scoreable by Heimdall and untouchable by Loki. Disposition: localized fix (one
policy value, or a documented reason per window). Status: open.

### R-19 — The Meta-Agent's rule file restates the specification

Layer: rule file (own). Evidence: `CLAUDE.md` is 15 KB, the largest rule file;
its sections 4.4, 5 and 6 restate specification sections 10 to 12 (versioned
resources, shared software, the lock) at nearly the same length, and section 7
carries tool invocations that the tools' docstrings own. D-20 says the same
rule applies to this file. What is only here and must stay: the user's
decisions (D-38 no-rerun, the inbox question rule, the live-session rule) and
the approval list of section 8. Disposition: localized fix. Status: done (sections 4.4, 5, 6 of this agent's rule file).

### R-7 (update) — D-55 was decided and never recorded

`policy.yaml:340` and `broker.py:259` and `loop.py:218` cite D-55 for the loop's
end notifications (Slurm mail and an ntfy webhook); the decision exists in code
and in a memory note, not in `decisions.md`. Disposition: write the record.

### R-20 — Contract text the decisions have overtaken

Layer: contract. Evidence, all in `contracts/repo`: `README.md:57` still names
"the `WRITING_STYLE.md` link" (D-40 removed it; 0.1.35 fixed `project_layout.md`
only). `bindings.md:40` and `reproducibility.md:130-136` describe the rerun
clone as made for one run and discarded after it (D-52 keeps it between
sessions); `reproducibility.md:122-125` says the clone is "at the commit the
audited artifacts record in `generated_by`", but manifests record code by
checksum and the clone is of HEAD (D-48). `bindings.md:115` gives Heimdall an
"external Heimdall result directory" (D-37: `evaluation/` in each auditor);
`bindings.md:85` gives the Meta agent an "external meta review output
directory" that has never existed. `shared_software.md:53` says software is
pinned "for the same reason the contract, the skills and the image are" (D-39
unpinned the skills). Disposition: localized fix, one contract release with the
R-10 changes. Status: done (contract v0.1.39).

### R-21 — Thirty-eight contract releases in four days, each a repin

Layer: orchestration / cost. Evidence: `CHANGELOG.md` runs 0.1.28 to 0.1.38
for 2026-09-18 and 2026-09-19 alone; every release is a tag, a worktree, a lock
edit in every project, regenerated launchers, and a removal of the old
worktree, and a lock edit under a running session caused R-10's stale bind.
Most entries are clarifications and a tool (PATCH by `versioning.md`). The
design is right for a stable contract; at this pace the mechanics dominate.
Two levers, neither a design change: batch releases (repin once a day, at a
moment no session binds the lock), and let the guard and the auditors read the
contract by commit so a PATCH needs no repin. Pass 2 counts releases per day
from the tags. Disposition: proposal after the count. Status: done as a rule (this agent's rule file, 4.4: batched releases; D-57).

### R-22 — `session.py` still looks for the old inbox path

Layer: tool (job system). Evidence: `tools/session.py:52` checks
`<setup>/workspace/inbox` and `<setup>/inbox`; the inbox has been
`meta_comms/inbox` since D-29, which said this would be updated at the next
start with `jobs/` mounted. The "no open inbox item" note therefore never
prints, and a session requested with an empty inbox starts, prints nothing to
do, and stops, at the cost of a session start. `loop.py:118` has the right
path. Disposition: localized fix. Status: done (`session.py`; D-57).

### R-23 — Two writers of the inbox file format, and the auditor list in two places

Layer: tool. Evidence: `loop.py:124-134` (`add_item`) reimplements
`tools/inbox.py`'s `add()` ("the same file tools/inbox.py in the Meta-Agent
writes"); `loop.py:62` hard-codes the five auditors' spool names, which
`docs/components.yaml` already lists. A format written by two functions drifts;
the inbox writer is a determinization candidate for `agent_analysis_py` (with
the outbox reader), and the loop should read the auditor list from
`components.yaml` or the policy. Disposition: localized fix. Status: open.

### R-17 (update) — the job system's own documents recommend the background wait

`jobs/README.md:73` ("the agent, which ran `jobs.py wait` in the background")
and `jobs.py:19` ("run it in the background to be told when the work is done")
carry the advice the transformation auditor's rule file corrects. The one
statement belongs in `jobs.py`'s docstring, and it should say foreground with
the 540 s timeout loop.

### R-18 (update) — the broker already knows what the quiet windows guess

`queue.yaml` (rewritten every loop) and the session files answer "is an auditor
running against this copy" exactly; Heimdall's ten-minute rule and Loki's
thirty-minute rule are guesses at the same fact. Heimdall's `score.py` could
read `queue.yaml` (the jobs folder is bindable read-only) or the run's spool
requests.

### R-24 — A private notification topic is committed in `policy.yaml`

Layer: job system. Evidence: `policy.yaml:350` names an ntfy.sh topic; the
file is tracked and mirrored, and anyone who reads the repository can read and
post to that channel. `mirror.yaml` is gitignored with an example file, which
is the pattern to reuse (`notify.yaml`, gitignored, or an environment variable
the broker job exports). Disposition: localized fix. Status: done (`notify.yaml`, gitignored).

### R-25 — Dead code and unused options in the loop

Layer: tool. Evidence: `loop.py` keeps `wait_committed()`, `commit_deadline()`
and `--commit-wait-seconds` ("unused since the loop commits its own workspace;
kept for compatibility") after D-53; nothing calls them. Disposition: localized
fix. Status: done.

## Pass 2 entries

### R-9 (update) — the Resource Audit's guard warning is old, not a wrong image

Its run block derives `agent_base.sif` from `IMAGE_VERSION=v0.1.5`, whose guard
no longer expects `/skills/VERSION`; the warning in the state is from its last
start (2026-09-18 19:32), before that build. The generator reports the last
warning without its date; the fix is to print the date beside it. The other
findings of R-9 stand: every setup's hook is the one D-42 installed (identical
`session_start.sh`, md5 `7f786ef8`), so `hook: other` is the generator failing
to recognise it; the review has `review.yaml` and `review.md`, so "0 subjects"
is the generator not reading the review schema.

### R-26 — The run blocks agree with `bindings.md`, and nine of ten bind the lock as a file

Layer: interface. Evidence: the ten `DSB_README.md` run blocks (grep of
`--bind`): every evaluator binds `$PROJECT/contract.lock.yaml` as a file and
`$PROJECT/workspace` as a directory, its subtree read-write, the pinned
`/contract` and `/skills`; the review binds an empty directory over
`workspace/audit`; Heimdall binds only `evaluation/` of each auditor; the
Resource Audit binds `jobs/` read-write and each agent's sessions and
`DSB_README.md` read-only. That is the design. The one systematic weakness is
R-10's file bind. Rationale and the review derive `agent_base.sif` from the
lock's `agent_r` path, so their image follows the project's pin; Heimdall and
the Resource Audit hard-code `IMAGE_VERSION`, so those two must be edited by
hand at each image release (two more places for one fact). Disposition: no
change for the binds; localized fix for the two image lines (derive from the
images directory's latest, or from a project the state names). Status: open.

### R-27 — The subagent denial covers the Meta-Agent and unattended jobs; an auditor's interactive session is uncovered

Layer: tool grant / cost. Evidence: `.claude/settings.json` of all ten
overseen setups has `permissions: {}`; only the Meta-Agent's denies `Task` and
`Agent`; the broker's allow list omits them for unattended sessions (D-54).
An auditor started by hand in a window can still fan out (the way the
2026-09-19 cost arose). One rule in one place is the image's
`managed-settings.json`, but that forbids the per-agent re-grant D-54 keeps
open; the alternative is the same two deny lines in every setup's
`settings.json`, written by `inbox.py --install` beside the hook. Disposition:
localized fix (installer writes the deny; state checks it). Status: done (installer writes the deny; every setup; D-58).

### R-28 — The "62 failed jobs" are three causes, two of them waves the fan-out did not stop

Layer: job system / tool. Evidence (spool `status.yaml` and `stderr.log`):
Reproducibility's 58 failures are two identical waves (00:28 and 02:10 UTC on
2026-09-19) of fifteen `compare_rds.R` jobs, A02 out of memory and the rest
failing alike; the session resubmitted the same wave after the first failed.
Transformation's 36 are one wave of 25 at 19:38 on 2026-09-18, every job dying
on `audit_helpers.R` reading `/skills/VERSION`, which D-39 had removed that
afternoon, plus three `%in%` errors in check code. Brudno's 20 CANCELLED are
Slurm dependency cancellations behind one failed step (07 `keep` not found;
17c and 20 a `sprintf` format). So: (1) an auditor's per-subject wave has no
fail-fast, and a shared cause costs a whole wave twice; (2) the audit helper
read a fact of a versioned resource that a decision removed, and its self-test
did not exercise that path; (3) the state's count should group failures by
wave and first error line, or it misleads. Disposition: localized fixes
(`jobs.py submit --after` or a first-job probe in the auditors' wave; the
self-test covers `audit_session()`; the state groups). Status: done for the wave and the state (rule files, generator; D-57); the two helper faults were fixed by the auditors' later sessions.

### R-29 — Audit verification code still names the auditor's container path

Layer: interface (D-07's rule for audit code). Evidence: `grep -rl
'/workspace/lib\|/workspace/tools'` over the project's audit subtrees matches
Transformation's `recompute.R` and `stage3.R` for every subject and
Reproducibility's `PROJECT/verification/write_results_*.py`. D-07 says audit
verification code imports its helpers from the copy in the audit subtree so it
reruns from the project alone; the registry's open question (line 317) says
the contract must state the rule before the auditors change. The rule is in
D-07 and in Rationale's, Figure's and Statistics's rule files ("never from
`/workspace`"), not in the contract and not in Transformation's, whose
`install_lib.py` does not exist (its rule file has no such step). Disposition:
contract rule (one sentence in `audit_contract.md`) and Transformation's
installer. Status: done in the contract (v0.1.39 sentence); Transformation's installer is group 2.

### R-30 — Check ids are running numbers in four auditors

Layer: interface. Evidence: `audit.yaml` samples: Rationale `R-A02-001..006`
(catalog positions); Reproducibility `P-A02-001..005`; Transformation
`T-A02-001..017`; Statistics `S-C001-001..005`; Figure `F-F06-001..028`. In
the last four the number is the order the checks were written, so `T-A02-004`
and `T-A06-004` ask different questions and a check cannot be followed across
results (spec 4.6). Confirms R-14 from the results side.

### R-17 (update) — the analysis agent's script waits in the foreground

`run_chain.sh:161-166` waits with `jobs.py wait --timeout 540` in slices, and
the latest Brudno transcript contains no background wait on jobs; the rule
file's sentence is the stale copy, the script is right.

### R-21 (update) — release counts

Contract tags by date: 5 (09-15), 5 (09-16), 16 (09-17), 11 (09-18), 2
(09-19); 39 releases in five days.

### R-31 — Small setup facts the decisions have overtaken

Layer: rule file / contract. Evidence: Brudno's `DSB_README.md` run block keeps
a `FIRST_PROMPT` block "(Image v0.1.2's guard does this itself; this block can
go once the lock pins it)" while the lock pins v0.1.5; `bindings.md` lists no
`/jobs` bind for any agent, though five run blocks carry two (the jobs README
states them, so a bind now lives in two documents plus the run block);
`skills_common.py` calls the review "the scientific-context auditor".
Disposition: localized fix. Status: done (first-prompt blocks removed from every run block; `bindings.md` lists `/jobs`); the skills comment stays.

### R-27 (update) — D-54 has taken effect

The broker restarted itself at 17:35 and 17:45 UTC after `broker.py` changed;
the Figure session of 19:56 ran with the allow list without `Agent`/`Task`,
and no subagent transcript has been written since. The gap that remains is the
interactive session.

## Pass 3 entries (adversarial)

### R-32 — The audit system has been tested once, in development mode; nothing is trusted yet

Layer: orchestration. Evidence: Heimdall's one scorecard
(`Brudno_InVivoCART_2026_2026-09-18_123127`, development, contract v0.1.28,
six faults, six classes of the map's 22, four auditors at commits since
superseded): five faults caught by their primary auditor, one secondary miss
by design, Rationale 4 false alarms on 15 controls (the D-46 baseline rule
came from it); Reproducibility not run; `evaluation_status.py` shows one class
per auditor with a record, none held out. Under D-45 the trust table is empty,
and every auditor has since changed its code, which resets it anyway. The
analysis loop reaches "clean" (today: 25 claims PASS), but the system's own
trust criterion has not been exercised once. D-49 leaves the Loki loop
undriven because Heimdall's findings need judgment; the run, the five audit
sessions and the scoring do not, and are the same mechanics the analysis loop
already drives. Disposition: proposal (a `trust_loop` job kind: Loki held-out
run, audits against the copy with fresh homes, Heimdall scoring; the
Meta-Agent reads the scorecard). Status: done with R-14.

### R-33 — What one claim's path leaves unowned

Layer: coverage. Walk of C001 (main, descriptive; evidence A22, A20, A17b,
F22, F20; every audit PASS): the numbers are checked (Statistics -001 against
the tables), the unit is checked ("each arm is one sample", Statistics -002),
the steps behind A17b/A20/A22 are recomputed (Transformation), the pictures
are measured (Figure), the chain reruns (Reproducibility), the reasons are
read against `ANALYSIS.md` (Rationale), the interpretation is read against the
literature (the review). Faults that pass every one of them:

1. A finding stated in a slide or a README that is not in `claims.yaml`. The
   claims contract is one-way (claim cites evidence) and nothing reads prose
   for undeclared claims; the coverage map has no such class, and
   `presentations/` is read by no auditor although the contract has a
   `presentation_provenance.md`. The deliverable the lab sees is outside every
   audit.
2. A design document that misstates the experiment. Rationale treats
   `ANALYSIS.md` as truth; only Statistics and Transformation open the source
   metadata, each for its own question. A wrong sample-to-arm assignment in
   `ANALYSIS.md` that the scripts then follow is consistent everywhere.
3. A claim faithfully computed on a confounded design is the review's to
   notice and has no PASS/FAIL; that is the design (D-03), and it is right.

Disposition: two coverage-map classes and a Loki fault each ("undeclared
claim in prose", "design document contradicts source metadata"), and a
decision on who reads `presentations/` (the quoted-number validator of D-56
is the natural owner of the first). Status: done in the contract and the registry (deck audiences and `deck.yaml`; three coverage classes; inbox items to Loki and Brudno; D-58); the validator's deck check is the quoted-number candidate.

## Pass 4 entries (cost)

### R-34 — Tool output is 78 to 99 percent of every transcript

Layer: cost. Evidence (latest main transcript per agent): Figure 9.4 MB, 137
assistant turns, 63 Bash calls, tool results 4.38 MB (98.6 percent);
Scientific Context 5.9 MB, 160 turns, results 2.45 MB (96 percent); Rationale
1.8 MB, 125 turns, 91 percent; Reproducibility 1.3 MB, 78 percent; Brudno 0.8
MB, 89 turns, 78 percent. The agents' own text is under 2 percent. Since each
turn re-bills the accumulated context, the cost of a session is set by what
its tools print, not by what the agent writes or reads at start (rule file 7
to 10 KB, `SKILL.md` 6.6 KB, the contract documents it is told to read 30 to
45 KB: about 15k tokens once). The Figure session averages 70 KB of output per
tool call, which is a table or an image description printed whole rather than
a summary. D-54 removed the multiplier; this is the base. Disposition: a rule
for the auditors' tools, enforced in the tools: a verification script writes
its table to `verification/` and prints counts and the first differing rows;
`list_subjects.py` and the view print one line per subject. Status: decided (D-58; the specification states the trust loop); the driver `tools/trust_loop.py` is the next build.

## Pass 5 entries (survey of other architectures)

Sources read: Google's Co-Scientist (generation, reflection, ranking,
evolution, proximity, meta-review agents; Elo tournaments); the Virtual Lab
(PI, specialist and critic agents; Nature 2025); Sakana's AI Scientist and its
independent evaluation (arXiv 2502.14297); MLR-Bench (NeurIPS 2025); Kosmos
(arXiv 2511.02824); Biomni; CORE-Bench; ReproRepo (arXiv 2606.18237); Popper
(ICML 2025) and E-valuator (arXiv 2512.03109); "Sound Agentic Science Requires
Adversarial Experiments" (arXiv 2604.22080); "Many AI Analysts, One Dataset"
(arXiv 2602.18710); "The Self-Correction Illusion" (arXiv 2606.05976); "The
Calibration Turn" (arXiv 2606.31273); "Artifact-centered Claim-aware
Observability" (arXiv 2608.18312); "From Agent Traces to Trust" (arXiv
2606.04990); "The Harness Effect" (arXiv 2607.06906); Anthropic's multi-agent
research system; mutation testing and negative controls for agent-written code
(Zylos 2026; Meta's ACH); Workflow Run RO-Crate; scBench, BioAgent Bench,
BioMaster.

### R-35 — What the field confirms, and one field it names that we keep only in Git

Layer: survey. The design's two load-bearing choices are what the literature
found necessary. Independence: relabeling a wrong claim from a model's own
reasoning to an external role lifts correction rates by 23 to 93 percentage
points, and "verify your work" prompts reach 0 to 23 percent (arXiv
2606.05976); Sakana's reviewer agent "did not identify any of the truly
serious issues" in its own system's papers, 57 percent of which carried wrong
or invented numbers; MLR-Bench found fabricated results in 80 percent of
agent runs, and the judge that caught more was the one given the execution
logs and code. Our auditors read artifacts as external objects, in their own
containers, and the one that reads code does so last (D-05). Claims as the
unit: the "claims ledger" of the Calibration Turn and the eight record types
of artifact-centered observability (artifacts, operators, fitness records,
lineage, archives, claims, evidence bindings, steering events) map onto
`claims.yaml`, the manifests' `inputs`, the audit results keyed by subject
checksum, and the identity rule. Kosmos's expert audit (79.4 percent of
statements accurate; 85.5 for data-analysis statements, 57.9 for synthesis)
is the number behind separating `statement` from `interpretation` (D-17) and
giving interpretation to a review with no PASS. The one record type we do not
keep is the steering log: inbox items and outbox items are the human and
Meta-Agent steering events, and `meta_comms/` is gitignored (D-10), so the
record of why an analysis changed lives in the loop's `passes.yaml` and the
commit messages only. Disposition: no design change; consider committing
`inbox/done/` (the outcomes) as part of the project's record. Status: open.

### R-36 — Analytic flexibility is the failure class the system does not check

Layer: coverage (survey). Two agents given the same NHANES data reached
p = 0.0006 and p = 0.855 for the same question with defensible choices (arXiv
2604.22080); independent AI analysts disperse in effect sizes and conclusions
by preprocessing, model and inference choices, and the dispersion is
"steerable" by persona and model (arXiv 2602.18710). Our audits establish
that the declared analysis was done as declared, reproduces, fits the design
and holds the numbers it states; none asks whether a different defensible
specification reverses a main claim. Brudno's `22_sensitivity.R` exists
because the analysis agent chose to write it, not because anything required
it. The recommendation in both papers is a declared specification and a
multiverse or robustness report beside each main claim. Disposition:
proposal, needs approval (changes what counts as acceptable evidence): a main
inferential claim declares under `statistic.robustness` the alternative
specifications tried and the range of the effect across them, and the
Statistics catalog gains one entry, "the direction holds across the declared
alternatives"; Loki gets a class "claim that reverses under a declared
alternative". No new agent. Status: done (contract v0.1.40: `statistic.robustness`, the validator, the `robustness` entry; D-58).

### R-37 — Falsification as a catalog question, and a check on the trust rule

Layer: coverage (survey). Popper (ICML 2025) validates a free-form hypothesis
by having agents design falsification tests and aggregate their p-values into
e-values with Type-I control, matching PhD bioinformaticians at a tenth of the
time; the adversarial-experiments paper asks that every result carry evidence
it "was subjected to an adversarial trial". Our Statistics audit verifies the
stated test; it does not ask what would falsify the claim and whether that
was tried. One catalog entry for `main` inferential claims ("what observation
would falsify this statement, and was it looked for") is the smallest form;
it is judgment, so it stays in the audit rather than a validator. E-valuator
(arXiv 2512.03109) frames verifier trust as a sequential test with
false-alarm control, which is what D-45 does informally (two held-out catches
per class, false alarms at or below one in twenty); the rule stands, and a
later version can state its error rate. Disposition: proposal (a catalog
entry; contract change). Status: done (the `falsification` entry; D-58).

### R-38 — Mutation testing practice: scoped mutants each pass, red-first regression tests

Layer: orchestration (survey). The negative-controls literature for
agent-written code (Zylos 2026; Meta's ACH, 73 percent of generated tests
accepted) reaches the Loki/Heimdall design independently and adds three
practices we lack: (1) mutants are chosen per contract claim and scoped to
the diff, one or two at a time, by a reviewer other than the author, so a
cheap adversarial check runs on every change rather than a full run rarely;
(2) a regression test is accepted only when it is shown to fail on the
pre-fix commit ("red first"); (3) the score is detected over detected plus
survived, per fault class. For us: a scoped Loki run on the subjects a loop
pass changed (three faults, the auditors already re-auditing those subjects)
costs little beside the pass, and would give D-45 its held-out catches
without separate campaigns; the regression candidates Heimdall names should
carry the red-first rule; `evaluation_status.py` already prints the score.
Disposition: proposal (extends R-32's trust loop). Status: decided (D-58: scoped runs, red-first); Loki's `--changed-since` is an inbox item.

### R-39 — Cost: the field names the same two levers that remain

Layer: cost (survey). Anthropic's research system costs about 15 times a
chat and token use explains 80 percent of its performance variance; the
authors say the orchestrator-worker topology pays only for breadth-first
work and that most systems should keep one agent with a separate
verification pass. The Harness Effect (arXiv 2607.06906) found orchestration
moved cost per task more than the choice of model, names "wider tool payloads"
and "bigger replayed contexts" as the multipliers, and got 38 percent fewer
tokens per task from cache-shape discipline and failure-spend governance.
D-54 removed the topology cost; what the field's list leaves for us is R-34
(tool payloads, 78 to 99 percent of every transcript) and R-28 (failure
spend: waves resubmitted whole). Cache shape argues for keeping every
session's opening reads identical in content and order (rule file, skill,
the same contract sections), which the rule files already prescribe.
Disposition: covered by R-34 and R-28. Status: open.

### R-40 — Provenance interoperability is a low-priority export, not a redesign

Layer: interface (survey). Workflow Run RO-Crate and PROV-O are the standards
the field converges on; the observability proposal (arXiv 2608.18312) is
explicit that a private model should bridge to them ("execution details in
OpenTelemetry, final packages to PROV-O or RO-Crate, version control as
substrate"). Our manifests, claims and audit results hold everything an
RO-Crate would; an exporter in `agent_analysis_py` (manifests plus claims
plus audit results to one crate) is a determinization candidate for when an
analysis leaves this system. Reproducibility agents elsewhere (CORE-Bench:
21 percent on the hardest reproduction tasks; ReproRepo: an agent surfaces a
human-reported blocker for about 90 percent of repositories without running
code) show that our runnability step, which follows the documented
instructions in a clean clone, is the strong form. Disposition: candidate,
low priority. Status: open.

### R-41 — Hypothesis-generation architectures have one part we already have

Layer: survey. Co-Scientist (six agents and an Elo tournament), the Virtual
Lab (PI, specialists, critic), Kosmos (a world model coordinating about 200
rollouts) and Biomni are systems for generating and ranking hypotheses or
whole analyses; ours verifies one human-directed analysis. Their one
structural element that applies is the feedback loop from recurring critique
to the generator (Co-Scientist's meta-review; Kosmos's world model), which is
the Loki/Heimdall-to-Meta-Agent loop and the analysis agent's `CURRENT.md`.
The benchmark numbers for scRNA-seq agents (scBench 29 to 53 percent across
eight frontier models; BioMaster's downstream failures) are the reason the
verification system exists. Disposition: no action. Status: closed.

## Summary and order of work

Thirty-nine observations. What they add up to: the design is sound and the
literature reached the same two load-bearing choices (independent auditors
reading external artifacts; claims as the unit); the drift is in the
mechanics, which moved faster than the documents, and in three design rules
the specification states but the implementation carries in one place of five.
In the order they should be done:

1. **Interface faults now costing sessions.** R-10 (README node name in the
   identity; the lock's file bind), R-28 (waves without fail-fast; a helper
   reading a removed file), R-22 (`session.py` inbox path), R-9 (stale state,
   three generator faults). One contract release, four tool fixes.
2. **Design rules stated once and carried through.** R-14/R-30 (a catalog with
   stable ids per auditor, in the contract), R-15 (subjects from the view's
   `STALE`), R-29 (audit code imports from the subtree; a contract sentence and
   Transformation's installer), R-27 (deny `Task`/`Agent` in every setup).
3. **Document drift.** R-2, R-3, R-4, R-6, R-7, R-8, R-16, R-17, R-19, R-20,
   R-31; and R-13, the shared forty lines, as one skill.
4. **Cost.** R-34 (tools print summaries), R-21 (batch repins), R-25.
5. **Coverage and trust, needing the user's decisions.** R-32/R-38 (a driven
   trust loop with scoped Loki runs), R-33 (undeclared claims; who reads
   `presentations/`; design documents against metadata), R-36 (robustness of
   main claims), R-37 (falsification entry).
6. **Low priority.** R-12, R-18, R-23, R-24, R-35 (commit `inbox/done/`),
   R-40.

Needs explicit approval (rule file section 8): R-36 and R-37 change what counts
as acceptable evidence; R-33's presentations question adds a responsibility;
R-32's trust loop is orchestration and can be built without.
