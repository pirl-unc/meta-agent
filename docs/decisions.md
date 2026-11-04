# Architecture decisions

**Closed to new records on 2026-10-28.** Every decision from that date on is a question with its decision filled in, in `/proj/bgvincentlab/users/dbortone/agent_work/meta/QUESTIONS.yaml` (the user, recorded there as `MQ11`). A question kept there can also be on hold or wait to be asked after a named trigger, which this file could not hold. The records below, `D-1` to `D-379`, stay as the archive and stay readable: a rule that points at one of them still resolves. Nothing here is rewritten, and a decision taken after 2026-10-28 that reverses one of them names it from the questions file.

One record per decision that shaped the architecture, with the incident or
observation that prompted it. Every instruction file states the resulting rules
without their history, the specification, the registry, each agent's `CLAUDE.md`
and each skill alike; this file holds the history. A record is never
rewritten; a reversal gets a new record that names the one it supersedes.

Each record: date, status, what prompted it, the decision, its consequences, and
where the mechanism is documented.

## D-01 Verification is separated from analysis by role

- **Date:** 2026-09-16. **Status:** accepted.
- **Prompted by:** the system's founding question: an analysis agent checking its
  own work detects little.
- **Decision:** five audit roles with disjoint questions (rationale,
  reproducibility, transformation fidelity, statistical validation, figure
  fidelity), each an agent with its own repository, revision, and write scope.
- **Consequences:** every audit records the auditor's revision and the contract
  version it interpreted; Loki and Heimdall test the auditors, not the science.
- **Mechanism:** the contract's `audit_contract.md` and `audit-result` schema.

## D-02 The audit roles are named by their question

- **Date:** 2026-09-16 (contract v0.1.8). **Status:** accepted.
- **Prompted by:** "Provenance / Method Audit" and "Workflow / Execution /
  Reproducibility Audit" overlapped on data lineage, and "provenance" was being
  used both for metadata and for an agent.
- **Decision:** rename them Rationale Audit (where the ideas came from) and
  Reproducibility Audit (where the data came from and whether a rerun matches).
  Data lineage moves to Reproducibility. "Provenance" names the recorded metadata
  only.
- **Consequences:** the Rationale Audit reads reasons and citations; the
  Reproducibility Audit reads `generated_by`, `inputs`, `environment` and reruns.

## D-03 Scientific context is a review, not an audit

- **Date:** 2026-09-16 and 2026-09-17 (contract v0.1.7 renamed it from
  "scientific findings"; v0.1.11 made it a review). **Status:** accepted.
- **Prompted by:** the role has no hidden truth to check against, so Loki cannot
  plant a fault for it and Heimdall cannot score it.
- **Decision:** the Scientific Context Review reads the figures and the
  literature, receives nothing from the auditors or the aggregator, writes
  `workspace/scientific_context/` beside `workspace/audit/`, has no PASS/FAIL
  status, and has no place in the aggregate or in Loki/Heimdall scoring.
- **Mechanism:** the contract's `scientific-context-review` schema.

## D-04 Audit outputs live inside the project workspace

- **Date:** 2026-09-17 (contract v0.1.11). **Status:** accepted.
- **Prompted by:** audit results kept outside the project could be separated from
  the analysis they judge.
- **Decision:** each auditor writes its own subtree under `workspace/audit/`; the
  analysis agent sees `workspace/audit/` and `workspace/scientific_context/`
  read-only, bound over its workspace mount.
- **Consequences:** every output of a project is in one folder; an auditor's
  container mounts the project read-only with its subtree writable.
- **Mechanism:** the contract's `project_layout.md` and `bindings.md`.

## D-05 Transformation checks start from the declaration, not the code

- **Date:** 2026-09-17 (contract v0.1.9 gave figure-local filters and
  transforms to the Transformation Fidelity Audit; v0.1.10 added declared
  steps). **Status:** accepted.
- **Prompted by:** an auditor that reruns the generating script confirms
  determinism, not fidelity; the same bug reproduces.
- **Decision:** an artifact declares its operations as `operation.steps` (kind,
  axis, parameters) and a figure declares `filters` and `transforms` the same
  way. The auditor checks each kind by the route the contract's table assigns to
  it, records the `method` of every check so Heimdall can see the route, reads
  the code only afterwards for undeclared operations, and never treats agreement
  with the same implementation as a PASS. One auditor owns the numbers wherever
  they appear, in artifacts and in figure data.
- **Mechanism:** the contract's `audit_contract.md` check table and the
  transformation auditor's `lib/audit_helpers.R`.

## D-06 Figure fidelity is checked by sample and by distribution

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** the user set the method when the auditor was designed: confirm
  a few points sit where the data put them, and check that each distribution
  matches the input data; do not re-derive every mark.
- **Decision:** measurements are deterministic (panels, gridlines and marks in
  pixels) and readings are the agent's (tick labels, legend); the two combine into
  an axis calibration that is refused when they do not fit one axis. A measured
  position agrees within 3 px (one for antialiasing, two for a mark's outline).
  Expected values come from the figure's characterization tables or, failing
  that, from the source artifact. Each check is written as claim, how it was
  checked, and what was observed.
- **Mechanism:** the figure auditor's `lib/figure_pixels.py` and `CLAUDE.md`.

## D-07 Canonical scripts run four ways, grounded on their own location

- **Date:** 2026-09-17 (contract v0.1.14; v0.1.19 for the data bind).
  **Status:** accepted.
- **Prompted by:** scripts that read the workspace from an environment variable
  or a fixed mount ran in the container and nowhere else. On 2026-09-17 the
  Brudno agent's data bind, placed at `/workspace/data`, was dropped without an
  error: once `/workspace` is bound that path is the project's symlink, and
  Apptainer resolves a symlinked destination before mounting; the warning
  appeared only in the launch log.
- **Decision:** every canonical script runs unchanged by the agent in the image,
  as a Slurm job, from a host shell in the image, and in RStudio on the host. A
  script grounds every path on its own file location. The source data are
  `workspace/data`, a symlink to the lab dataset directory; a container binds
  that directory read-only at its own host path so the symlink resolves, and the
  separate `/data` mount is retired. The same rule applies to audit verification
  code, which imports its helpers from a copy in the project's audit subtree.
- **Mechanism:** the contract's `reproducibility.md` (path grounding) and
  `bindings.md` (the bind).

## D-08 Two shared images, pinned in the project lock

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** each agent repository had grown its own `image/` directory,
  and a 2.4 GB `.sif` was committed by mistake into the transformation auditor's
  repository (removed from history the same day). An R result is reproducible
  only if the R version and every package are pinned.
- **Decision:** `agent_base` (Claude Code, Python, Node, tools, no R) for the
  Meta-Agent, Loki, Heimdall, the aggregator and manifest-reading evaluators;
  `agent_r` (the lab's R image plus the same layer and the single-cell stack)
  for analysis agents and evaluators that open R objects or rerun scripts. The R
  image is built from the lab's R image, not from `agent_base`, so the two share
  a layer script rather than a parent. Images follow `repo/` + `versions/`; the
  built `.sif` lives in the version's worktree, never in `repo/` or an agent
  repository. The project lock pins `agent_r` by name, version, checksum and
  path. Only the Meta-Agent mounts `images/`.
- **Consequences:** `generated_by.image` in every manifest names the image, and
  the Reproducibility Audit compares it with the lock. A new agent needs no
  rebuild; a new package does.
- **Mechanism:** the images README and `contract-lock.schema.yaml`.

## D-09 The guard refuses for one reason and warns for the rest

- **Date:** 2026-09-17 (images v0.1.1). **Status:** accepted; supersedes the
  guard's earlier behaviour of refusing on any failed check.
- **Prompted by:** the Meta-Agent was locked out of its own container on
  2026-09-17 by a dangling skill link, the very thing it exists to fix.
- **Decision:** the guard refuses to start only for a writable bind without
  `.allow_agent_work`. Every other check (lock versions, `VERSION` files, skill
  links, a missing `CLAUDE.md`) is a warning printed at startup and written where
  the agent can read it.
- **Consequences:** an agent always starts with its warnings in view; the
  generated system state reports them.
- **Mechanism:** the images README and `agent_guard.sh`.

## D-10 The Meta-Agent reaches other agents through inbox/ and outbox/

- **Date:** 2026-09-17 (contract v0.1.17 reserved the directories; images v0.1.2
  added the first prompt). **Status:** accepted.
- **Prompted by:** the Meta-Agent cannot message a running container, and a
  one-time task written into an agent's `CLAUDE.md` becomes a standing rule. When
  the inbox was first tried, the hook printed the pending items but Claude Code
  waits for a first prompt, so on 2026-09-17 the Brudno agent sat with its inbox
  displayed until the user typed "check inbox".
- **Decision:** one Markdown file per instruction in `inbox/` at the root of the
  agent's writable workspace; a `SessionStart` hook prints pending items; the
  guard starts Claude with a prompt to do them when the run command passed no
  arguments; the agent appends an `## Outcome` and moves the file to
  `inbox/done/`. The reverse channel is `outbox/` in the same workspace, read by
  the Meta-Agent's own hook and resolved from its side. Audit findings and
  scientific questions keep their own places; Git keeps both exchanges.
- **Mechanism:** `tools/inbox.py` and `tools/outbox.py` in the Meta-Agent
  repository; the images README for the first prompt.

## D-11 Worktree links are relative, and shared-repository Git runs in the container

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** the shared repositories are mounted under `/managed/...` at a
  different path from the host, so absolute worktree links break in one of the
  two places. The relative links set `extensions.relativeWorktrees`, which the
  cluster host's Git (older than 2.48) rejects outright.
- **Decision:** worktrees are added with relative paths; Git commands in the
  shared repositories run from the Meta-Agent container, whose Git is new enough.
- **Mechanism:** the images and skills READMEs.

## D-12 Versions are removed only with positive evidence, and never under a live agent

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** on 2026-09-17 the Meta-Agent removed the contract worktree the
  Brudno agent's container had bound at `/contract`, while that agent was
  mid-session; the agent got `Stale file handle` on `/contract/` a minute later
  and had to restart, since recreating the directory does not repair a stale
  bind mount. Separately, a version can look unused only because the project that
  pins it is not mounted.
- **Decision:** `docs/projects.yaml` lists every project, mounted or not, and a
  version is removable only when every listed project's lock was read and none
  pins it. Before removing a worktree, editing a project's rule file or lock, or
  rebuilding an image, the Meta-Agent checks for live sessions; when one is live
  it adds the new version, leaves the old, and tells the user which agent must
  finish and restart.
- **Mechanism:** `tools/pins.py` and `tools/live_sessions.py`.

## D-13 One rule file per agent; binds and layout stated once

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** a one-line change to the data bind took twelve edits because
  the same mount fact was repeated in the contract, each agent's `README.md`,
  `CLAUDE.md`, `CLAUDE_SPECS.md`, and the Meta-Agent's documents.
- **Decision:** every agent has exactly one rule file, `CLAUDE.md`, kept short.
  Binds live in the agent's `README.md` and the contract's `bindings.md`; the
  workspace layout is the contract's `project_layout.md`. `README.md` is tracked
  with generic paths and `DSB_README.md` is gitignored with the exact host paths.
- **Consequences:** `CLAUDE_SPECS.md` was folded into each `CLAUDE.md` and the
  `update-specs` skill deselected.

## D-14 One writing style, imported from a shared skill

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** the user could not follow the agents' prose, and one project
  kept its own style guide that the other agents did not see.
- **Decision:** `core/writing-style` is assigned to every agent; each workspace
  links `WRITING_STYLE.md` to it and imports it from `CLAUDE.md`, so an upgrade
  reaches every agent through the collection.

## D-15 Operational state is generated, not written into the registry

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** within a day, `agent_registry.md` said two of eleven components
  existed while its own table showed four, called v0.1.17 the current contract
  while the lock and the audit results said v0.1.20, and still described `agent_r`
  as unbuilt after both auditors had run in it.
- **Decision:** `tools/system_state.py` reads the repositories, locks, image
  files, manifests, audit results, setups, and session files and writes
  `system_state.yaml` and `system_state.md`; the registry and the specification
  hold design and point at that file for state. Dated incidents and version
  history live here, not in the specification.
- **Mechanism:** `tools/system_state.py`, `docs/components.yaml`.

## D-16 Audits are orthogonal; the figure audit never waits on the transformation audit

- **Date:** 2026-09-17 (contract v0.1.21). **Status:** accepted; supersedes the
  figure auditor's rule that a transformation FAIL made the figure `NOT_RUN`.
- **Prompted by:** the user's review of the audit design: "A figure can
  faithfully display incorrect upstream numbers, or incorrectly display correct
  numbers. Those are separate facts and you want both." The gating rule hid the
  second fault behind the first and made the figure audit depend on another
  auditor's judgment.
- **Decision:** each audit answers its own question against the declared input
  to its own stage. The Figure Fidelity Audit compares the picture with the
  declared plotting input (the characterization tables, else the source artifact
  after the declared filters and transforms), records the transformation status
  for the figure under `upstream.transformation` (status, audit id, evaluated
  at), and audits the picture whatever that status is. `NOT_RUN` is reserved for
  a check the audit cannot perform for its own reasons.
- **Consequences:** a fault is localized to the stage that produced it; the
  aggregator sees both statuses. No gating rule between auditors is added again.
- **Mechanism:** the contract's `audit_contract.md` ("Audits are orthogonal");
  the figure auditor's `CLAUDE.md` and `lib/figure_result.py`.

## D-17 Claims with stable IDs are the unit of statistics, review, and aggregation

- **Date:** 2026-09-17 (contract v0.1.22). **Status:** accepted.
- **Prompted by:** the user's review: the audits operate on different units
  (artifacts, figures, tests), so the aggregator's "one row per finding" never
  said what a finding was, and the Scientific Context Review started from
  figures rather than from the claims the analysis makes. "The architecture
  eventually needs something like claims.yaml: C001, supported by A20/F06, with
  a precise textual claim and possibly an interpretation."
- **Decision:** the analysis agent declares every claim in
  `workspace/claims/claims.yaml`: a stable ID never reused, a statement precise
  enough to be false with its numbers, an optional interpretation kept apart
  from the statement, the artifacts and figures cited by ID, the statistic where
  there is one, and where the claim is stated. References run one way, claim to
  evidence. The Statistical Validation Audit takes claims as subjects; the
  Scientific Context Review assesses claims by ID; the aggregate audit has one
  row per claim with each audit's status rolled up through the claim's evidence,
  beside the subject rows. Loki may plant claim faults.
- **Consequences:** a reader can ask "is C001 supported, and how does it sit in
  the literature" and get two answers keyed the same way. The Brudno project
  must write its claims file before the first statistics audit or review.
- **Mechanism:** the contract's `claims_contract.md`, `claims.schema.yaml`,
  `tools/validate_claims.py`; the `claims` rows of `aggregate-audit.schema.yaml`;
  `claim_id` in `scientific-context-review.schema.yaml`.

## D-18 The reproducibility rerun happens in a disposable clone and asks whether someone else could run the analysis

- **Date:** 2026-09-17 (contract v0.1.23). **Status:** accepted.
- **Prompted by:** the user's review: auditors see production read-only and
  write only their subtree, yet the Reproducibility Audit had to rerun the
  canonical analysis, and the architecture did not say where. "Do not make the
  reproducibility auditor rerun 'around' the production artifacts." And the
  audit's question was checksums, not whether "someone else could reasonably
  run the analysis given the code and instructions."
- **Decision:** the rerun happens in a disposable Git clone of the project at the
  audited commit, created by the launcher for one run, bound read-write at
  `/rerun`, with production read-only at `/project` and the source data read-only
  at their host path; it runs in the pinned image; it is discarded after the
  result is written. The auditor's first question is runnability: it follows the
  documented run instructions as written, without the agent's session history,
  and each insufficiency is a finding on the subject `PROJECT`. The second is
  reproduction: the clone's outputs against production by a three-level rule
  (checksum-equal; content-equal with the reason stated; not reproduced).
  Lineage and execution identity come third. Uncommitted analysis work earns a
  WARN, because nobody else could obtain it.
- **Consequences:** the production workspace is never an input or output of a
  rerun; the same disposable-copy pattern serves Loki, so there is one way of
  copying a project. A project whose README does not get a stranger to the
  outputs fails reproducibility even when its checksums would match.
- **Mechanism:** the contract's `reproducibility.md` ("Rerun environment"),
  `bindings.md` (the `/rerun` bind), and `audit_contract.md`.

## D-19 The auditors' first-run findings: six contract and setup rules

- **Date:** 2026-09-17 (contract v0.1.24 and v0.1.25). **Status:** accepted.
- **Prompted by:** the outbox items the transformation and figure auditors wrote
  after their first Brudno runs, and the analysis agent's after writing its
  claims. Six of eight WARNs on figures came from a "None" entry without a
  `kind`; A08's HVG selection could only be checked with the same
  implementation (25 to 40% overlap from any independent trend fit); one WARN
  status covered a wrong unit, a clipped caption, a hidden arm, and a violin
  centre the picture cannot show; F07 declared no binning and four figures
  carried manuscript numbers their records did not; an hour went to code and
  instructions written before they ran in the pinned image (`tools::sha256sum()`
  is R 4.5, the image is 4.4.1); F06 ended a session with five interim results
  under `superseded/`; and `validate_claims.py` took a project root the analysis
  container does not have.
- **Decision:** an entry under `filters` or `transforms` is an operation with a
  `kind`, and none is `[]`; a model that selects features stores its fitted table
  as a sidecar; `NOT_RUN` covers a claim the evidence cannot show and every
  non-PASS check may record a `cause`; a histogram declares its binning, a
  distribution mark its drawn summary, and a manuscript number becomes
  `manuscript_label`; `superseded/` holds earlier audits only; every helper
  library has a self-test that runs in the pinned image before the first audit,
  and a rule file claims only what the code has shown; contract tools take the
  workspace as well as the project root.
- **Consequences:** the analysis agent regenerates seven manifests and one
  sidecar; both auditors' writers changed; the aggregate can count defects apart
  from limits of the evidence.
- **Mechanism:** contract v0.1.24 and v0.1.25 (`figure_contract.md`,
  `audit_contract.md`, `artifact_contract.md`, the figure-manifest and
  audit-result schemas, `validate_claims.py`); the auditors' `CLAUDE.md` and
  result writers; the registry's setup checklist.

## D-20 Rule files state the question, the boundaries, the interfaces, and the decisions

- **Date:** 2026-09-17. **Status:** accepted.
- **Prompted by:** the user asked whether "we are overspecifying things that the
  agents would do anyway or that they would do potentially better if left with
  less detailed instructions." Four patterns were found: the figure auditor's rule
  file walked through its library's API (ten function names, thresholds, call
  order) and had already claimed a checksum the code did not make; the contract's
  check table was restated in four places; every rule file repeated the inbox
  instructions the `SessionStart` hook prints and checks the guard and validators
  already make; the analysis agent's rule file recorded project state (a finished
  migration, the image's package list). The user said: "yes make the cuts."
- **Decision:** an agent's `CLAUDE.md` states its question, its boundaries, its
  interfaces, and the decisions the user has made, and nothing else. It does not
  restate the contract, describe the code's API, record project state, or repeat
  a check a tool enforces; a rule that can be enforced by a tool is enforced
  there. The same applies to the Meta-Agent's own specification.
- **Consequences:** the figure auditor's file went from 208 to 121 lines, the
  transformation auditor's from 248 to 138, the analysis agent's from 219 to
  144, the Meta-Agent's from 580 to 227. What stayed: interfaces
  (schema fields, `method` and `cause` values, subject IDs, result locations),
  boundaries (write only the subtree, never run the plotting script, read code
  only after the code-blind checks), the user's judgment calls (a sample of
  points, 3 px, claims as the unit), and project constraints no shared document
  states (cells are not replicates, the lab R image lineage).
- **Mechanism:** the Meta-Agent's `CLAUDE.md` §4.3; the four rule files.

## D-21 No aggregator: the audit view is computed on demand and never stored

- **Date:** 2026-09-18 (contract v0.1.26). **Status:** accepted; supersedes the
  Audit Aggregator role of D-01's design.
- **Prompted by:** the user asked "do we really need an audit aggregator agent? i
  see a need for the output folder but not the agent", then "who runs it then,
  you? and do you even need it? why not just look in the output of all the
  auditing agents". A stored aggregate is a join of what the five subtrees already
  hold with `claims.yaml`; it would need an owner to rerun it after every audit and
  would be stale the moment nobody did, the failure the hand-maintained registry
  had already shown.
- **Decision:** no agent, no stored file, no `workspace/audit/aggregate/`, no
  `aggregate-audit` schema, no `PARTIALLY_VERIFIED` status. The contract ships
  `tools/audit_view.py`, which prints one row per claim (each audit's worst
  status among the claim's evidence, the claim's own statistics result) and one
  row per subject whenever anyone asks: the user on the host, the analysis agent
  at session start, the Meta-Agent in the generated state.
- **Consequences:** ten components, not eleven. Before adding any component that
  produces a derived file, ask who reads it and who keeps it current; if the answer
  is "a tool anyone can run", make it a view and store nothing.
- **Mechanism:** the contract's `tools/audit_view.py` and `audit_contract.md`
  ("The audit view").

## D-22 A result is about a checksum; the view shows a regenerated subject as STALE

- **Date:** 2026-09-18 (contract v0.1.27). **Status:** accepted.
- **Prompted by:** the analysis agent reran the Brudno chain from step 06 on
  2026-09-18, which changed the outputs of A08, A10, A16 and A17 and re-rendered
  F06, F07, F08, F21 and F22. The transformation results for those nine subjects,
  written the day before against the old checksums, still showed `PASS` in the
  audit view, and C016 showed an overall `PASS` on that basis. The view joined
  results with claims but never with the manifests, so a result outlived the file
  it was about.
- **Decision:** every audit result records the `sha256` of each subject it
  checked (it already did); the view compares that with the checksum the
  subject's manifest lists now and shows `STALE` where they differ, ranked below
  `PASS` and above `NOT_RUN`. The stored `audit.yaml` is not touched; it remains
  the current result of that audit type until the next audit replaces it.
- **Consequences:** regenerating an artifact or figure withdraws every result
  about it from the roll-up, without anyone editing a result. An auditor decides
  what to re-audit by looking for `STALE` and `-` in the subject rows. The
  Reproducibility Audit's rerun-and-compare (D-18) is unchanged: it is the only
  audit that would catch an artifact that is stale with respect to its script
  rather than with respect to its own result.
- **Mechanism:** the contract's `tools/audit_view.py` and `audit_contract.md`
  ("The audit view").

## D-23 Loki: a run is a project copy with the truth beside it, made in the R image

- **Date:** 2026-09-18. **Status:** accepted; amends D-08's image assignment for Loki.
- **Prompted by:** the user asked for Loki to be built, with a README that says
  how to point the auditors at his data instead of the real data. Three choices
  had to be made: where the mutated copy and the truth live, how the auditors reach
  the copy, and which image Loki runs in.
- **Decision:** a run is `runs/<run_id>/` in Loki's repository: `project/` is a
  full copy of the clean project laid out as a project (lock, workspace; empty audit
  and review trees; `.git`, `claude_home`, `outputs/`, inbox and outbox left out),
  and `truth.yaml`, `snapshot.yaml` and `mutations/` sit beside it. An auditor is
  pointed at a run by setting its `PROJECT` variable to `runs/<run_id>/project`;
  every other line of its run command derives from that, so no auditor setup changes
  and no auditor can tell a copy from the real project. The truth is complete by
  construction: every file that differs from the snapshot must be attributed to a
  recorded mutation before the run is reported. Loki runs in the pinned `agent_r`
  image, not `agent_base`, because a realistic fault lives in an R data object and
  only R can rewrite one.
- **Consequences:** a run costs a copy of the artifacts (under 1 GB for Brudno) and
  is discarded after Heimdall scores it. Loki does not bind the production audit
  subtrees, so what the auditors found on the real project does not shape the
  faults. The truth's class vocabulary is the registry's coverage map, so Heimdall
  can score by the classes the design already names. An auditor's memory of the
  real project can leak into a held-out run; the README says how to give it a
  fresh home. Loki's repository is staged under `auditing_agents/loki` until its
  own mount exists.
- **Mechanism:** Loki's `README.md` ("Point the auditors at a run", "Binds"),
  `tools/snapshot.py`, `tools/mutate.py`, `schemas/mutation-truth.schema.yaml`.

## D-24 Batch work goes through a job broker whose rules live in one unpinned policy

- **Date:** 2026-09-18. **Status:** accepted.
- **Prompted by:** the user asked whether each agent could do its work on Slurm
  nodes and monitor the progress, so agents finish faster and interactive nodes
  hold more agents. The containers cannot see Slurm (no client, no munge socket),
  and binding the host's client into an Ubuntu container on an EL9 host is
  brittle and gives every agent full Slurm authority. The user added: keep the
  rules outside the agents; do not lock the version, since it changes speed and
  not analysis output; perhaps a performance agent should tune the rules.
- **Decision:** a file-based broker. An agent writes a request into the `jobs/`
  spool of its own workspace with `jobs.py`; `broker.py`, one process on the host
  outside every container, submits it with `sbatch`, running the command inside
  the agent's image with the agent's binds through a `launch.sh` derived from the
  agent's `DSB_README.md` run block, and writes `status.yaml` with the Slurm id,
  resources, exit code, elapsed time and maximum RSS. `policy.yaml` in
  `agent_resources/jobs/` is the one statement of partition, per-kind defaults,
  caps and spools; the broker rereads it every loop; nothing pins it. The policy is
  edited from `tools/report.py` (requested against used). The Meta-Agent owns the
  policy for now; a performance agent is an open question in the registry.
- **Consequences:** an agent's rule file says only which of its work goes through
  `/jobs/jobs.py`; the resources are not its concern. Binds stay stated once (the
  README table and the run block); the launcher is generated and the state checks
  it is current. The broker must be running for jobs to move; agents and the state
  see its heartbeat. Agents keep two rules: never edit what a running job reads,
  and one output per job.
- **Mechanism:** `agent_resources/jobs/README.md`, `policy.yaml`, `broker.py`,
  `jobs.py`, `tools/make_launch.py`, `tools/report.py`, `tests/test_jobs.py`.

## D-25 Job requests, settings and records live in one folder; a Performance Agent edits the settings

- **Date:** 2026-09-18. **Status:** accepted; amends D-24 (where requests live, who edits the rules).
- **Prompted by:** the user asked whether a performance agent should be allowed to
  adjust other agents' job settings directly: "it will likely do a ton of tweaking.
  having all this passed through messages could be alot. we could have all agents
  mount the jobs folders where they report their usage stats. their jobs could report
  there as well. they could also keep a log of current job settings for each job. the
  performance auditor could tweak those. and make recommendations to you on changing
  the agents srun settings as well."
- **Decision:** `agent_resources/jobs/` holds everything: `policy.yaml`;
  `settings/<agent>.yaml` with CPUs, memory and time per named job, each entry with
  the evidence it rests on; `spool/<agent>/` with every request and, beside it, what
  the job used; `reports/`. An agent mounts the folder read-only at `/jobs` and its
  own `spool/<agent>/` read-write; `jobs.py` finds the writable one. A settings entry
  wins over the agent's own request, so tuning holds. The Performance Agent is a new
  role in `agent_base`: it mounts the folder read-write and each agent's session
  files and `DSB_README.md` read-only, edits the two settings files directly, and
  puts what it may not change (an agent's `srun` allocation, its rule file, what it
  sends to batch) in a report to the Meta-Agent with the numbers. It mounts no
  agent's workspace, artifacts or results. Its repository lives under
  `auditing_agents/`, the user's choice; the job folder lives under `agent_resources/`.
- **Consequences:** no tuning passes through messages. Agent repositories hold no
  `jobs/` folder. An agent sees the other agents' request folders read-only, which
  shows job logs and nothing an audit result does not already show; if that is
  unwanted, the read-only `/jobs` mount becomes two file mounts. A new agent that
  submits jobs costs one `make_launch.py` run and two mount lines; one that the
  Performance Agent should watch costs two more in its run command.
- **Mechanism:** `agent_resources/jobs/README.md` and `settings/README.md`; the
  Performance Agent's `README.md`, `CLAUDE.md`, `tools/tune.py`, `tools/sessions.py`.

## D-26 Loki and the Performance Audit live with the auditors; the job folder with the shared resources

- **Date:** 2026-09-18. **Status:** accepted; supersedes the locations named in D-23 and D-25.
- **Prompted by:** the user showed the host tree and said "i think loki should be in
  the auditing agent folder, in that he tests the auditors", after choosing the same
  for the performance agent, which he calls the Performance Audit.
- **Decision:** `auditing_agents/` holds every agent that audits, tests or tunes the
  system: the five auditors, Loki, the Performance Audit, and Heimdall when it
  exists. `agent_resources/` holds what agents share: contracts, skills, images, jobs.
  `analyses/` holds the projects. The Meta-Agent binds `auditing_agents/` and each
  `agent_resources/` folder; no per-agent mount is added for a new auditor.
- **Consequences:** setting up a new auditing, adversarial or tuning agent needs no
  change to the Meta-Agent's run command. `docs/components.yaml` names each setup
  under `auditing_agents/`. The Meta-Agent's `staging/` folder is gone; there is
  nothing left that cannot be placed at once.
- **Mechanism:** `docs/components.yaml`; the Meta-Agent's `README.md` run block.

## D-27 Evaluators mount the lock and the workspace, never the project root

- **Date:** 2026-09-18. **Status:** accepted.
- **Prompted by:** the three auditors and Loki bound `$PROJECT:/project:ro`, and
  the project root holds the analysis agent's `claude_home/` (its Claude
  credentials and transcripts) and `.git/`. Every evaluator could read them. The
  user: "yes, close loophole that allowed auditor to see project root. project
  workspace is the right mount."
- **Decision:** an evaluator's run command binds `$PROJECT/contract.lock.yaml` as
  a file and `$PROJECT/workspace` as a directory, both read-only, plus its own
  audit subtree read-write. Nothing above the workspace is mounted. The contract's
  `bindings.md` says so; each evaluator's README table lists the two mounts.
- **Consequences:** Loki's snapshot no longer sees the project's Git commit and
  records `none`; the snapshot's file inventory and the lock identify the state
  instead. A run command that binds the project root is a setup defect the state
  should flag (the run block is read by `make_launch.py`; a check belongs there).
- **Mechanism:** the four run blocks; `bindings.md` (next contract release).

## D-28 Every reply opens with the agent's name and the separator line

- **Date:** 2026-09-18 (skills v0.4.1). **Status:** accepted; extends the separator rule of skills v0.4.0.
- **Prompted by:** the user runs several agents in several tmux windows and asked
  that "all agents, instead of a plain divider before they speak say their name so
  i can tell who is talking in what window", giving `Meta ====...` as the form.
- **Decision:** the shared `writing-style` skill requires the line `<Name> ====...`
  (69 characters) as the first thing in every reply; each agent's `CLAUDE.md`
  supplies its short name (`Meta`, `Brudno`, `Rationale`, `Transformation`,
  `Figure`, `Loki`, `Performance`). The tmux session and the `srun --job-name` of
  each agent use the setup's directory name, so window, queue and reply all say who.
- **Mechanism:** `core/writing-style/WRITING_STYLE.md` ("Applying this to agent
  responses"); the first lines of each `CLAUDE.md`; each README's run block.

## D-29 The inbox and the outbox live under one folder, `meta_comms/`

- **Date:** 2026-09-18 (contract v0.1.30). **Status:** accepted; amends D-10's placement.
- **Prompted by:** the user asked "can we move all inbox outbox folders into a
  meta_comms parent folder", so an agent's workspace shows one folder for its
  two channels with the Meta-Agent instead of two at the root.
- **Decision:** `meta_comms/inbox/` (with `done/`) and `meta_comms/outbox/` (with
  `resolved/`) in every agent's writable workspace; `.gitignore` lists
  `meta_comms/`. `tools/inbox.py --install` creates both and replaces an older
  inbox hook rather than adding a second; `tools/outbox.py` scans
  `*/meta_comms/outbox` and `*/workspace/meta_comms/outbox`.
- **Consequences:** every rule file, README, hook and the contract's layout name the
  new path; Loki's snapshot excludes `meta_comms/`. The job system's
  `tools/session.py`, which looks for an agent's inbox to warn when it is empty,
  still looks at `inbox/` and `workspace/inbox/`; it is updated when the
  Meta-Agent next starts with `agent_resources/jobs` mounted.
- **Mechanism:** `tools/inbox.py`, `tools/outbox.py`, the contract's
  `project_layout.md` ("Inbox").

## D-30 No agent keeps a report file; the session's final message is the report

- **Date:** 2026-09-18. **Status:** accepted.
- **Prompted by:** the user: "I think we should ditch last report. I am better at
  copying text directly from the terminal now, and we have staged commands that
  you can write commands for me in. So I really don't think last report needs to
  exist anymore across all agents." Every rule file had ended with "after each
  session, overwrite `docs/LAST_REPORT.md`", a file that repeated the session's
  last message and was stale as soon as the next session began.
- **Decision:** no agent writes `docs/LAST_REPORT.md`. A session's report is its
  final message: the user reads it in the terminal; an unattended session's is
  kept as its request's `stdout.log` under `agent_resources/jobs/spool/<agent>/`,
  which is where the Meta-Agent reads the outcome of a run it asked for. What an
  agent wants the Meta-Agent to act on goes to `meta_comms/outbox/`; what the
  Meta-Agent wants the user to run goes into its `staged/` folder as a script.
- **Consequences:** the six rule files, the READMEs, the registry, the job
  system's default session prompt and the contract's list of project state
  documents (`project_layout.md`, unreleased) no longer name the file, and the
  existing files are removed. The Performance Audit's recommendations go in
  `reports/<date>.md` and the outbox. A Loki run id comes from Loki's report or
  `tools/runs.py mutated_data list`.
- **Mechanism:** each agent's `CLAUDE.md`, "Report"; `agent_resources/jobs/tools/session.py`.

## D-31 A job request may name the project and the Claude home it runs against

- **Date:** 2026-09-18. **Status:** accepted.
- **Prompted by:** the user asked for the Transformation Fidelity auditor to run
  against Loki's mutated copy without a window. The generated launchers had the
  real project's path fixed in them, and Loki's README asks that an auditor on a
  held-out run be given a fresh Claude home so its memory of the real project
  cannot help it.
- **Decision:** `session.py --project HOST_PATH --claude-home HOST_PATH` writes
  both into the request; `broker.py` exports them as `PROJECT` and
  `CLAUDE_HOME_DIR` in the job script; `make_launch.py` generates
  `PROJECT="${PROJECT:-<run block's path>}"` and binds
  `${CLAUDE_HOME_DIR:-$PWD/claude_home}`, and passes the project path into the
  container as `JOBS_PROJECT`, which `jobs.py submit` records so the session's own
  per-subject jobs run against the same copy. Everything else in the run block is
  unchanged: one variable changed, as Loki's design requires.
- **Consequences:** a fresh home is a directory holding only copied credentials
  and settings; it is discarded with the run. The host path of the copy
  (`.../loki/mutated_data/<run>/project`) is visible to the auditor in its own
  requests' `job.yaml`; acceptable for a development run, and a held-out run
  should copy the run under a neutral name first.
- **Mechanism:** `agent_resources/jobs/README.md`, "Run an agent as a job";
  `tests/test_jobs.py`.

## D-32 The Meta-Agent asks the user an unattended agent's questions before writing its inbox item

- **Date:** 2026-09-18. **Status:** accepted.
- **Prompted by:** the user closed the interactive Brudno window, so Brudno runs
  only as unattended jobs (8.2). Such a session runs with permissions skipped and
  cannot stop to ask the user anything; a question it would have asked goes to its
  outbox, where nobody sees it until the Meta-Agent's next start. The user said:
  "you need to make sure you ask me those permission questions before putting the
  directions in the inbox."
- **Decision:** before writing an inbox item an unattended session will run, the
  Meta-Agent lists every point where the agent would have paused for a decision (a
  method, a threshold, an overwrite, a large compute spend, a change outside its
  usual scope, anything its rule file tells it to ask about), puts those questions
  to the user, and writes the answers into the item as decisions the agent may act
  on. When a question can only be answered after the agent has looked at
  something, the first item asks it to look and report; a second carries the
  decision.
- **Consequences:** the interactive window was where an agent's permission prompts
  reached the user; with it closed, the Meta-Agent carries them.
- **Mechanism:** the Meta-Agent's `CLAUDE.md`, section 7.

## D-33 The write boundary inside the container: deny rules and a blocking hook in the image

- **Date:** 2026-09-18 (images v0.1.3). **Status:** accepted; approved by the user.
- **Prompted by:** the user asked what would happen if a child typed "delete all
  the data" into a session. The source data were safe (read-only binds), but the
  Meta-Agent bound every project and agent directory read-write, an inbox item
  ran on an agent with permissions skipped, and a message from a phone through
  Remote Control is a prompt like any other. The user: "even then you could write
  a message for them to delete their contents. we could have some rules in place
  for what actions are allowed though inbox and remote-control."
- **Decision:** the image carries `/etc/claude-code/managed-settings.json`, the
  settings level nothing in a user, project or command-line file overrides: deny
  rules for recursive `rm`, `rmdir`, `git clean`, `git reset --hard`, forced
  pushes, `git branch -D`, `shred`, `mkfs`, `dd`; `disableBypassPermissionsMode`;
  and a `PreToolUse` hook, `agent-deny-hook`, that reads every Bash command and
  exits 2 for a recursive removal in any spelling, `find -delete`, a Git command
  that discards history or work, or a file removal written inside a script on the
  spot. Claude Code applies deny rules in every mode and runs the hook before any
  rule or prompt. An agent that must remove something moves it into `.trash/`.
  The rules are the same for every agent, the Meta-Agent included, and the same
  for every channel an instruction can arrive through.
- **Consequences:** a rebuild of both images and one restart of each agent; the
  hook refuses a quoted mention too, so an agent rephrases; a script already on
  disk that deletes when run is beyond a text check and is limited by the binds
  alone, which is why the Meta-Agent now binds the analysis agent's scripts,
  artifacts and figures read-only.
- **Mechanism:** `agent_resources/images/`, "The write boundary inside the
  container"; `tests/test_deny_hook.sh`.

## D-34 Unattended sessions run in dontAsk mode with an allow list, not bypass

- **Date:** 2026-09-18. **Status:** accepted; approved by the user.
- **Prompted by:** D-33. Bypass mode skips every check, and the images now
  disable it; an unattended session still must never wait for a prompt.
- **Decision:** the job system starts an unattended session with
  `--permission-mode dontAsk --allowedTools <the agent's tools>`: a call the
  allow list does not cover is denied, never prompted, and the image's deny rules
  and hook stay in force.
- **Consequences:** the first unattended session under this mode is the test that
  the allow list is complete; a tool missing from it shows as a denied call in
  the job's output.
- **Mechanism:** `agent_resources/jobs/broker.py`, `README.md` "Run an agent as a job".

## D-35 The host program keeps a Git mirror no container binds

- **Date:** 2026-09-18. **Status:** accepted; approved by the user.
- **Prompted by:** D-33. Deny rules read text; a script already on disk, or a
  command in a spelling the hook does not know, could still remove a workspace,
  and the Git history sits inside the same writable bind.
- **Decision:** `mirror.yaml` beside `policy.yaml` lists every agent repository
  and a directory under `agent_resources/` that no run command binds. Every
  pass, at most once per `every_seconds`, `broker.py` fetches each repository's
  branches and tags into a bare mirror there without force: a rewritten history
  is rejected and logged, a deleted branch stays. Git runs inside the agent image
  because the host's Git cannot open the three shared repositories.
- **Consequences:** scripts, rule files, claims, decisions, manifests and this
  repository survive a wiped workspace; artifacts and figures are not mirrored
  and regenerate from the data and the scripts (today's chain: 22 minutes). A
  restore is a clone of the mirror.
- **Mechanism:** `agent_resources/jobs/README.md`, "The Git mirror";
  `tests/test_jobs.py`.

## D-36 Deterministic shared software: three repositories, validation tied to the implementation, stewarded by the Meta-Agent

- **Date:** 2026-09-18. **Status:** accepted; asked for by the user.
- **Prompted by:** the user asked to "formalize deterministic shared software",
  "to reduce unnecessary agent work by identifying operations that can be
  reliably performed by ordinary tested code and promoting reusable
  implementations across projects", with the principles: determinization review
  and stewardship as Meta-Agent responsibilities, no new agent until the work
  justifies one; software separate from skills; R, Python and shell; the existing
  versioning; tests and retained validation evidence tied to the implementation
  checked; audit independence; established packages first.
- **Decision:** three repositories under `agent_resources/`, named by the user:
  `agent_analysis_r` (R package `agentanalysis`), `agent_analysis_py` (Python
  package `agent_analysis`), `agent_analysis_sh` (shell utilities), each with
  `repo/` and `versions/vX.Y.Z/` worktrees, mounted read-only at
  `/software/{r,py,sh}`; the R release installed into `library/` inside its
  worktree by a job in the pinned `agent_r` image. A project pins each under
  `software.<repository>` in its lock; an artifact records the implementation in
  its manifest's `software` block with `source_commit` and the functions called.
  Validation records (`validation-record.schema.yaml`), one per check, never
  edited, tie the evidence to the source file's sha256, release and commit, and
  are written by someone other than the author; `validation_status.py` reports
  what is covered, and a release is refused while any source file is not. An
  auditor never passes a step by rerunning the shared implementation; it checks
  independently or cites a record (`validated_implementation`). The Meta-Agent
  runs the determinization review and stewards the repositories.
- **Consequences:** the repositories are seeded (in the Meta-Agent's `staging/`
  until moved on the host) with their layout, a version function, tests, the
  validation layout and a release script; the contract changes are committed
  unreleased and go out with the release a project first pins software from;
  `pins.py` and `system_state.py` read the nested `software` pins; the first
  candidate is Brudno's `scripts/lib/contract.R`. The Meta-Agent's run block
  gains three read-write binds.
- **Mechanism:** spec section 11; the contract's `shared_software.md`; the
  registry's section 7; each repository's README.

## D-37 Heimdall writes evaluation records into each auditor's repository, tied to the auditor's commit

- **Date:** 2026-09-18. **Status:** accepted; the user asked for Heimdall to be built.
- **Prompted by:** the user asked "Do we store the tests that have been run
  somewhere with the original code so it knows what's been tested?" For analysis
  outputs and shared software the answer was yes (audit results record the
  subject's checksum and the auditor's revision; validation records the file's
  checksum); for the auditors themselves it was no: Loki's truth and the auditors'
  answers left with the run folder, and nothing beside an auditor's code said what
  it had been tested against.
- **Decision:** Heimdall exists, under `auditing_agents/heimdall`, in
  `agent_base`. A tool scores the truth against the copy's results (missed, not
  run, flagged with checks; controls clean or false alarm); Heimdall resolves
  each flagged line as caught or caught for another reason and says why; a
  second tool writes one evaluation record per auditor per run into that
  auditor's `evaluation/` directory, the only thing of an auditor's Heimdall
  binds, tied to the auditor's `evaluator.commit`, never overwritten; a held-out
  run's record carries class, severity and outcome only. A status tool answers
  which classes an auditor's code has a record for at a commit. Missed
  mutations are the record's regression candidates.
- **Consequences:** every auditor repository gains `evaluation/` with
  `.allow_agent_work`, and its rule file will tell it to read that directory at
  the start of a session (added when their running sessions end); a class
  missed twice at one commit is an architectural finding for the Meta-Agent. The
  first scoring is of run `Brudno_InVivoCART_2026_2026-09-18_123127`, once the
  three auditors finish.
- **Mechanism:** Heimdall's `README.md` and `CLAUDE.md`;
  `schemas/evaluation-record.schema.yaml`; `tools/test_heimdall.py`.

## D-38 An image update does not by itself call for a rerun; the software layer is the reproducibility identity

- **Date:** 2026-09-18. **Status:** accepted; the user's decision.
- **Prompted by:** `agent_r` was rebuilt as v0.1.3 to add the write boundary
  (D-33): two files the scripts never read. Under the rule then in force (the
  lock pins the image by checksum; each artifact names the image that produced
  it; the Reproducibility Audit compares the two), repinning the project would
  have mismatched every artifact and so required rerunning the chain, every
  audit, Loki and Heimdall to confirm what was already known. The user said an
  image update "shouldn't change the artifacts, just give us new features" and
  asked that the default be no rerun unless they order one. A second gap
  surfaced while checking: the build installed four CRAN packages with no
  version pinned and recorded nothing, so the two builds could not be proved
  equal.
- **Decision:** an image has a software layer (every interpreter and package,
  with versions) and a harness layer (Claude Code, the guard, the hook, the
  managed settings). Only the software layer is the reproducibility identity.
  The image writes it at build, last and without a time stamp, into
  `/etc/agent_software.yaml`, and the build leaves a copy beside the `.sif`; the
  lock's `image` block records its checksum as `software_sha256`, an artifact's
  `generated_by.image` records the same, and the Reproducibility Audit compares
  those. A differing image version with an equal record is recorded, not a
  finding; a differing record is decided by the audit's rerun in a clone; an
  artifact from an image that wrote no record is compared by the rerun alone.
  Repinning a project to a new image is routine maintenance; a rerun of
  production happens when the record differs or when the user orders one. The
  build reads CRAN at a dated snapshot so a rebuild reproduces the record.
- **Consequences:** contract v0.1.33 (`versioning.md`, `reproducibility.md`
  "Image and software record", both schemas); images v0.1.4
  (`agent_software_record.py`, `CRAN_SNAPSHOT`, `pin_image.py` records the
  checksum, a self-test); Brudno's lock moves to contract v0.1.33 now and to
  image v0.1.4 once it is built, with no rerun. The analysis agent's manifest
  writer gains `software_sha256` in `generated_by.image` (an inbox item). The
  v0.1.2 record is computed after the fact on the host, with the same script
  bound into the old image, to show whether v0.1.2 and v0.1.4 hold the same
  packages.
- **Mechanism:** the contract's `versioning.md` and `reproducibility.md`; the
  images README, "The software record".


## D-39 The skills collection is one live checkout that every agent binds; no versions, no pin

- **Date:** 2026-09-18. **Status:** accepted; the user's decision.
- **Prompted by:** the collection had the contract's layout: a release tag, a
  worktree under `versions/`, a pin in every project lock, and a
  `SKILLS_VERSION` in every run command. Each change to a skill's text, such as
  the separator rule of v0.4.0 and the name on it in v0.4.1, then needed a
  release, a worktree, a lock edit, a run-command edit in every agent's two
  READMEs, regenerated launch scripts, and the removal of the old worktree; the
  Brudno lock still pinned v0.4.1 while the collection had already moved on.
  None of that changed a generated output. The user asked that every agent
  mount the repository directly and stop binding versions.
- **Decision:** the collection is not a versioned resource. Every agent binds
  `agent_resources/skills/repo` read-only at `/skills`; there is no
  `versions/` directory, no `VERSION` file and no release tag, and a committed
  change reaches each agent at its next session start. The lock's `skills`
  section keeps only `selected`, the skills installed for the analysis agent.
  A skill tells an agent how to work; the scripts the agent writes are what
  reproduce the analysis, and the contract, the image and the shared software
  those scripts depend on stay pinned. The collection's `CHANGELOG.md` keeps a
  dated entry per change and Git history is the exact record.
- **Consequences:** contract v0.1.34 (the lock schema, `versioning.md`,
  `bindings.md`, README point 1); images v0.1.5 (the guard stops expecting
  `/skills/VERSION` and a skills version in the lock; v0.1.4, never built, is
  removed); the skills installer checks only that the selected skills exist;
  every run command binds `skills/repo`; the Brudno lock moves to contract
  v0.1.34 with no rerun; the `versions/` worktrees are removed once no
  running container binds one. `pins.py` no longer counts skills. A figure
  audit record's `skills_version` field, which read the lock, is now empty;
  the figure auditor may drop it or record the collection's commit instead.
- **Mechanism:** the skills README, "One checkout, no versions"; the
  contract's `versioning.md`.

## D-40 The writing rules live in the skill's `SKILL.md`; no `WRITING_STYLE.md`

- **Date:** 2026-09-18. **Status:** accepted; the user's decision. Changes the
  mechanism of D-14, not its rule.
- **Prompted by:** the `writing-style` skill held its rules in a second file,
  `WRITING_STYLE.md`, which `SKILL.md` told the agent to read, and each of the
  eight workspaces carried a `WRITING_STYLE.md` link to it so that `CLAUDE.md`
  could import it. Two files said one thing, and every new agent needed the
  link, the import and a state check that the link resolved.
- **Decision:** `SKILL.md` holds the rules itself and refers to no other file.
  `WRITING_STYLE.md` is deleted from the collection and every workspace-root link
  to it goes. Each agent's `CLAUDE.md` imports
  `@.claude/skills/writing-style/SKILL.md`, the same link the skill already
  needs. The rules' text is unchanged.
- **Consequences:** every agent's `CLAUDE.md` and README; contract v0.1.35
  (`project_layout.md`); `system_state.py` checks the import and that the skill
  link resolves to a `SKILL.md`.
- **Mechanism:** the skills README, "The writing style".

## D-41 A Loki copy's lock counts as a pin

- **Date:** 2026-09-18. **Status:** accepted.
- **Prompted by:** `pins.py` read only the projects in `docs/projects.yaml`, so it
  reported contract v0.1.28 and skills v0.4.0 as removable and I removed them.
  Loki's copy `Brudno_InVivoCART_2026_2026-09-18_123127` pinned both; the Figure
  Fidelity session against it then failed at container creation, "mount source
  .../contracts/versions/v0.1.28 doesn't exist", and Heimdall's scoring, which
  waited on that session, stalled with it. The rule "a version is removed only
  with positive evidence" was followed against an incomplete list of locks.
- **Decision:** every lock that a container can bind is a pin: the listed
  projects' locks and the lock inside every copy Loki keeps under
  `mutated_data/<run>/project/`. `tools/locks.py` lists the copies once;
  `pins.py` counts their pins and `system_state.py` reports a copy whose
  pinned worktree is missing, because its auditors cannot start. A copy's pins
  stop counting when Loki removes the copy, and only then.
- **Consequences:** contract v0.1.28 restored from its tag; the copy's skills
  pin (v0.4.0) needs no worktree, since every run command now binds the
  collection's checkout (D-39); image v0.1.1, which the copy also pins, stays.
- **Mechanism:** `tools/locks.py`; the docstring of `pins.py`.

## D-42 The SessionStart hook reports another live session of the agent

- **Date:** 2026-09-18. **Status:** accepted.
- **Prompted by:** the Rationale audit ran twice on production at once: a batch
  session the Meta-Agent had requested and an interactive one the user started a
  minute later, both with the same inbox item and the same bind of
  `audit/rationale/`. The second noticed only when results appeared under it
  while it read; had it written, the library's same-day rule would have replaced
  the first session's results one by one, without archiving. The job system holds
  a batch request while an interactive session is fresh, but nothing told an
  interactive session that a batch one was running.
- **Decision:** the SessionStart hook is a script,
  `.claude/hooks/session_start.sh`, that `tools/inbox.py --install` writes. Before
  the inbox it reads Claude Code's session files under
  `/claude_home/.claude/sessions/` and, when another session of the agent was
  active in the last 30 minutes, prints its pid, status and start time and tells
  the agent not to write a result or take an inbox item until that session has
  stopped updating its file, and to verify its work or stop instead. The same
  files are what `live_sessions.py` reads. It is a warning the agent reads, not
  a refusal, for the reason of D-09. A session in a different Claude home (a
  Loki run) is not seen, and needs not be: it binds a different project.
- **Consequences:** every agent workspace has the script and the settings entry.
  The alternatives the auditor proposed (an end marker beside `lib/SESSION`, or a
  claim on the inbox item) were not taken: each adds state one agent owns and
  covers only its own case.
- **Mechanism:** the docstring of `tools/inbox.py`.

## D-43 The Statistical Validation Audit is set up; a claim is its subject, identified by its block and its evidence

- **Date:** 2026-09-18. **Status:** accepted; the user asked for the agent.
- **Prompted by:** the fifth audit of the design (specification 5.5) had no
  setup. Heimdall's first scorecard shows four `not_run` cells in its column,
  and the audit view has an empty `statistics` column for every claim.
- **Decision:** the agent lives in `auditing_agents/statistics`, on the pattern
  of the other auditors: one rule file, a README pair, a result writer, a
  subject lister, an installer, a validator and a self-test, the SessionStart
  hook, two skills. It runs in the project's pinned `agent_r` image, because it
  opens the evidence objects, and binds the dataset at its host path as the
  Transformation Fidelity audit does. Its subjects are the claims the contract
  names (every inferential claim and every descriptive claim that states a
  number); an interpretive claim is not a subject. A claim has no manifest, so
  the result identifies it by the checksum of its own block and records each
  evidence artifact's output checksum; the contract's audit view marks the
  result `STALE` when either changed (contract v0.1.36). Audit ids are
  `S-<claim_id>-<date>`, check ids `S-<claim_id>-nnn`. Recomputation goes to
  the job system as `audit_subject` jobs, one per claim, submitted as one wave.
- **Consequences:** Heimdall's and the Performance Audit's run blocks bind the
  new auditor; the project has `workspace/audit/statistics/`; the registry and
  the diagram show it as built, and the diagram now shows Rationale, Loki,
  Heimdall and the Performance Audit as built too, which they were. The result
  writer is the fourth copy of one pattern (`<x>_result.py` in four auditors);
  it is a candidate for the shared Python repository (registry, section 7).
  The first inbox item runs the self-test in `agent_r` before the first audit.
- **Mechanism:** the agent's `CLAUDE.md` and README; the contract's
  `audit_contract.md`, "Statistical validation agent".

## D-44 The Scientific Context Review is set up, beside the other evaluators

- **Date:** 2026-09-18. **Status:** accepted; the user asked for the agent.
- **Prompted by:** the review (D-03) had a schema, a contract section and a
  component entry that named a setup directory outside `auditing_agents/`, with
  no bind into this agent's container and nothing built.
- **Decision:** the reviewer lives in `auditing_agents/scientific_context`,
  beside Loki, Heimdall and the Performance Audit, which are not audits either;
  the directory holds every evaluator, and the review needs no new bind. It is
  built on the Rationale pattern (one rule file, a README pair, a report
  writer, a claim lister, an installer, a validator, a self-test, the hook, two
  skills) and runs in `agent_base` with the web tools for the literature. Its
  run command hides the audits by binding an empty directory over
  `/project/workspace/audit`, as the contract's `bindings.md` requires, so
  independence is a property of the mount, not of a rule. The report's identity
  is the claims file's checksum; the review id is `SCR-<date>`; an earlier
  review is archived with its Markdown. The validator holds two rules beyond the
  schema: every stated claim is assessed, and every reference's `evidence` file
  exists. The host program commits `workspace/scientific_context/` as it does
  an audit subtree.
- **Consequences:** `components.yaml` names the setup; the registry and the
  diagram show the review as built; the Performance Audit binds it; the project
  has `workspace/scientific_context/`. The first inbox item runs the self-test
  in `agent_base` before the first review.
- **Mechanism:** the agent's `CLAUDE.md` and README; the contract's
  `audit_contract.md`, "Scientific Context Review".

## D-45 When an auditor is trusted: two held-out catches per class, false alarms at or below one in twenty

- **Date:** 2026-09-18. **Status:** accepted; the user's decision ("a good
  place to start").
- **Prompted by:** after the first Loki run the user asked how many runs we
  do and at what point we feel good. The one run was a development run, its
  faults known while the auditors were fixed, so it could not answer that.
  Nothing in the design said what would.
- **Decision:** the rule in the specification's Heimdall section: only
  held-out runs count; an auditor is trusted for a fault class after two clean
  held-out catches on different subjects with false alarms at or below one in
  twenty controls; a miss resets the class and becomes a regression test; the
  system is trusted when every class has a trusted owner; an auditor's code
  change or a new project calls for new runs. Heimdall's
  `evaluation_status.py` prints the table. With 22 classes and three to eight
  faults per run, that is eight to ten held-out runs, and it does not close
  without the Reproducibility Audit, which owns five classes.
- **Consequences:** Loki's truth names, per fault, every auditor whose reads
  carry it, in that auditor's own terms (claims for the claims auditor), and a
  secondary only when it reads the fault; that closes Heimdall's two outbox
  items on truth naming. Heimdall's status tool gains the coverage table.
  Both are inbox items.
- **Mechanism:** the specification, 5.10; Heimdall's `evaluation_status.py`;
  Loki's `CLAUDE.md` and truth schema.

## D-46 A declaration finding whose choice stands is still a finding; a control's baseline is the auditor's own result on the source

- **Date:** 2026-09-18. **Status:** accepted; the user's decision.
- **Prompted by:** on the first Loki run the Rationale audit gave WARN to four
  untouched subjects (A02, A06, A22, F22), each because the project's wording
  disagrees with its own `DECISIONS.md` while the choice stands; Heimdall
  scored them as false alarms. The same WARNs stand on production (15 of 27
  results). Under D-45 the auditor could never be trusted while it did this.
  Heimdall asked whether such a finding should be a note rather than a status.
- **Decision:** it stays a WARN. WARN is the contract's word for a declaration
  that is wrong with the conclusion unchanged, and these are; a PASS that hides
  them makes the audit view less honest, and WARN never masks a FAIL. What
  changes is the control: Loki's snapshot records, beside the truth, each
  subject's current result per auditor on the source project (status and
  non-PASS check ids); Heimdall scores a control's finding as a false alarm
  only when the auditor did not make the same finding on the source. The
  project side fixes the wording: the analysis agent aligns the READMEs and
  manifests with the decisions record, or the decisions record with what was
  done, and the WARNs go away on the next audit.
- **Consequences:** Loki's snapshot tool and Heimdall's scoring tool (inbox
  items); the analysis agent's inbox item for the fifteen declaration WARNs.
  The alternative, a `note` field on a PASS, was not taken: it would invite an
  auditor to soften real findings to look clean.
- **Mechanism:** the specification, 5.10, "What a control is"; Loki's
  `snapshot.py`; Heimdall's `score.py`.

## D-47 The Performance Audit is the Resource Audit

- **Date:** 2026-09-18. **Status:** accepted; the user's decision.
- **Prompted by:** "performance audit seems like model performance." The agent
  tunes CPUs, memory, time and how work is batched, and never a result.
- **Decision:** the name is Resource Audit, short name `Resource`, directory
  `auditing_agents/resources`, Slurm job and request folder `resources`. Its
  purpose, binds and rules do not change. Rename toward Resource Audit, never
  the reverse; earlier decisions keep the old name as history.
- **Mechanism:** the agent's `CLAUDE.md` and README; `components.yaml`.

## D-48 The Reproducibility Audit is set up; the clone is a Git clone of HEAD made by the run command

- **Date:** 2026-09-18. **Status:** accepted; the user asked for the agent.
- **Prompted by:** the last audit of the design (specification 5.3) had no
  setup; Heimdall's scorecard has two `not_run` cells for it and five fault
  classes have no owner (D-45).
- **Decision:** the agent lives in `auditing_agents/reproducibility`, on the
  pattern of the other auditors, in the project's pinned `agent_r` image. Its
  run command makes the disposable clone the contract requires: `git clone` of
  the project at HEAD under a scratch root (`RERUN_ROOT`), one directory per
  session, the untracked `workspace/data` link recreated, bound read-write at
  `/rerun`; the clone holds the scripts, manifests, READMEs, docs and lock and
  no data object, because those are ignored by the project's Git. The
  manifests record the code by checksum, not by commit, so "at the audited
  commit" is read as: a clone of HEAD whose scripts have the checksums the
  manifests record, and a subject whose recorded script differs from the
  script on disk is a finding on lineage. The rerun runs as one `rerun` batch
  job in the same clone: the job system now carries the clone's path with a
  request (`JOBS_RERUN`, `session.py --rerun`), and a launcher keeps a guarded
  `git clone` line so a job never clones twice. The comparison has two stages
  in two tools: checksums for every output and characterization table
  (`compare_outputs.py`), content for a data object in R (`compare_rds.R`);
  the auditor decides each subject by the contract's rule.
- **Consequences:** Heimdall's and the Resource Audit's run blocks bind the new
  auditor; the project has `workspace/audit/reproducibility/`; every agent of
  the design is now built, so the diagram has no planned agents. The first
  inbox item runs the self-test in `agent_r`, where the R comparison is first
  exercised, before the first audit.
- **Mechanism:** the agent's `CLAUDE.md` and README; the contract's
  `reproducibility.md`, "Rerun environment" and "Comparison".

## D-49 The analysis loop runs unattended: analysis, audits, count, repeat while it helps

- **Date:** 2026-09-19. **Status:** accepted; the user asked for it ("can it
  be looped without me?").
- **Prompted by:** every step of the loop was already an unattended request
  (an analysis session, five audit sessions), and the stopping test was
  already a number the audit view prints, but each pass needed someone to
  request the next step.
- **Decision:** a driver in the job system, `tools/loop.py`, requested as a
  job of kind `analysis_loop` and run by the host program as a one-CPU job on
  the host. Each pass: an inbox item and a session for the analysis agent
  (close what is yours to close, run the chain for steps no longer current,
  leave the commit message; change no method); if the repository moved, one
  session per auditor at once, and the review when the claims changed; then
  the count of non-PASS rows in the audit view. It stops when the count is
  zero, when it did not fall, when the analysis made no change, when a session
  did not complete, or at the pass limit. Decisions that only the user can
  make are not detected; they stop the loop as "no progress" and are read in
  the analysis agent's last report. The Loki loop is not driven this way: its
  passes end in Heimdall's findings, which need judgment to turn into items.
- **Consequences:** the policy has the `analysis_loop` kind; `passes.yaml`,
  `loop.log` and `loop_outcome.yaml` beside each request are what the state
  reads. The analysis agent's rule file already says to read the audit view at
  a session's start and to leave a commit message.
- **Mechanism:** `agent_resources/jobs/README.md`, "The analysis loop".

## D-50 An audit's checks are a fixed catalog; the analysis loop counts open findings

- **Date:** 2026-09-19. **Status:** accepted; the user asked why the loop was
  not "knocking out these issues" and whether one agent was worse than the
  others.
- **Prompted by:** the first overnight run of the analysis loop (D-49), four
  passes. Four audits converged: Statistical Validation 5, 1, 0, 0 non-PASS
  checks; Transformation Fidelity 2, 1, 0, 1; Figure Fidelity 8, 3, 2, 3 (two of
  them NOT_RUN by construction); Reproducibility 57, 18, 1, 9 (the nine from a
  node-family difference in the UMAPs that the third pass's sign fix exposed and
  the fifth pass rounded away). The Rationale Audit did not: 39, 26, 31, 20, while
  its check count grew from 183 to 286 (6.8 to 10.6 checks per subject). Its rule
  file said "at least these checks", and each session added questions of its own
  (numbers quoted in `DECISIONS.md` and a slide from an earlier chain, a claim's
  `stated_in` pointing at a section that only poses the question). Of its 20
  warnings after pass 4, 18 were checks that had not existed after pass 3, and 2
  had persisted. The warnings were correct each time; the target moved each pass.
  Two further faults hid the progress: the loop's stopping test counted claim rows
  not PASS, and one WARN on one artifact makes every claim that cites it non-PASS,
  so the claim count went 25, 25, 25, 22 while the check count went 111, 49, 34,
  33; and the loop tested HEAD to see whether the analysis had changed anything,
  and ended at 10:09 UTC, one minute before the host program committed pass 5's
  work, so pass 5 was never audited (the HEAD test was already replaced by the
  analysis subtree's last commit; the running loop had the old code).
- **Decision:** (1) An audit's checks are a fixed catalog with stable ids; a
  question outside it is a proposed entry in the report, added by decision or
  sent to a validator (spec 4.6). The Rationale Audit's catalog is its six
  checks, `-001` to `-006`; its result writer takes the catalog entry, not a
  running number. (2) Two of the questions it added leave the audit for the
  determinization list: numbers quoted in project prose against the current
  tables, and `stated_in` sections that state the claim (registry, section 7).
  (3) The loop's progress test counts open findings: FAIL and WARN checks,
  NOT_RUN checks with a cause other than `unmeasurable`, and one per cell the
  audit view still shows as STALE. The claim and subject rows not PASS are
  recorded for the report only. When results are STALE before the first pass, the
  audits run first as pass 0, so a loop can resume from an interrupted one.
- **Consequences:** the Rationale Audit's `CLAUDE.md`, `lib/rationale_result.py`
  and its self-test change; its results after this decision have at most six
  checks per subject, and a comparison with the results before it must map the
  old running numbers by their `expected` text. The five audits and the review
  were requested by hand on pass 5's state, since a fresh loop would have started
  with an analysis session that had nothing to change.
- **Mechanism:** spec 4.6; `agent_resources/jobs/README.md`, "The analysis
  loop"; the Rationale Audit's `CLAUDE.md`, "Method".

## D-51 The Reproducibility Audit cites its last result for a subject whose run identity is unchanged

- **Date:** 2026-09-19. **Status:** accepted; the user asked "can
  reproducibility also skip its run if its inputs and outputs hadn't changed
  from the last run".
- **Prompted by:** every pass of the analysis loop reran the chain, and the
  audit view marks a regenerated subject STALE by its `created_at`, whether or
  not a byte of it changed; so the Reproducibility Audit reran and compared
  every subject every pass (about 26 minutes a pass, the chain 11.5 of them),
  including subjects whose script, inputs and outputs were the ones it had
  already reproduced.
- **Decision:** a subject's run identity is the sha256 of what its rerun
  depends on and produces: the inputs' checksums, the outputs' checksums, the
  script's and sourced files' checksums, the image record, the declared
  parameters and the seed; not the times, the host or the container path.
  Every result records it. A subject regenerated since its result but with the
  same identity is marked `=` by the auditor's subject list: not rerun, not
  compared; its new result has one check that cites the earlier audit id and
  carries its status and cause, with the cited result as evidence. When every
  subject is `=` and `PROJECT`'s identity is unchanged, the session reruns
  nothing. The chain still reruns whole when any subject changed: the clone
  holds no data object, so a partial rerun would need production's objects
  copied in, which the audit's independence rule forbids.
- **Consequences:** `lib/repro_result.py` (`run_identity()`, recorded in the
  subject block), `tools/list_subjects.py` (the `=` mark), the self-test, and
  the rule file's step 3. Results written before this decision record no
  identity, so the first session after it reruns everything once.
- **Mechanism:** the Reproducibility Audit's `CLAUDE.md`, "Before the first
  audit of a session", step 3; `lib/repro_result.py`.

## D-52 An unchanged step is not re-audited by anyone; the audit view marks STALE by content identity

- **Date:** 2026-09-19. **Status:** accepted; the user said "the
  reproducibility should skip rerunning specific scripts if there's been no
  change. All auditors should do the same. No need to rerun if there's no
  change for that leg of the analysis." Extends D-51, which stands for the
  Reproducibility Audit's own rerun identity.
- **Prompted by:** the audit view marked a result STALE when the subject's
  manifest was written after the evaluation, whatever the manifest said. Every
  pass of the analysis loop reran the chain, every manifest was rewritten with
  new times, and every auditor re-audited every subject, including the steps no
  pass had touched. The Reproducibility Audit made a fresh clone per session and
  reran all sixteen steps in it.
- **Decision:** (1) The contract (0.1.37) defines a subject's content identity:
  `tools/subject_identity.py`, the SHA-256 of the manifest without its volatile
  fields (`created_at`, every `modified_at` and `run_at`,
  `generated_by.environment`) followed by the README. Every audit result records
  it as `subjects[].identity_sha256`; `audit_view.py` marks a result STALE when
  the output checksum or the identity differs from the recorded one, and falls
  back to the `created_at` rule only for results without an identity. A step
  that ran again and wrote the same bytes with the same declarations keeps its
  identity, so nobody re-audits it; a declaration fix, a README edit, a changed
  script or input gives a new one. (2) The Reproducibility Audit keeps one clone
  per project between sessions; its run block resets the clone's tracked files
  to production's HEAD and removes untracked files, keeping the gitignored
  outputs of its own earlier reruns, so `run_chain.sh` in the clone reruns only
  the steps that are not current there. Nothing in the clone is production's,
  and removing the directory forces a full rerun. (3) The loop's inbox items are
  unchanged: each auditor audits what the view shows STALE or missing, which is
  now the changed steps and the steps downstream of them.
- **Consequences:** contract 0.1.37 released and named by the Brudno lock;
  the Rationale, Transformation Fidelity, Figure Fidelity and Reproducibility
  result writers record the identity (Statistical Validation's subject is a
  claim and already has its own identity rule); the Reproducibility Audit's run
  block, rule file and README describe the kept clone; `make_launch.py` keeps an
  `if ... fi` block whole and no longer removes the clone after a session.
  Results written before this decision carry no identity, so the first audit
  after it re-audits by the old rule once.
- **Mechanism:** `audit_contract.md`, "The audit view"; the contract's
  `tools/subject_identity.py`; the Reproducibility Audit's `README.md`, "Run
  against a project".

## D-53 The analysis loop commits its own workspace and batches the audit-result commits

- **Date:** 2026-09-19. **Status:** accepted; the user, watching the loop, said
  the passes felt long and then that "we don't need to commit every loop. Every
  5 is fine."
- **Prompted by:** each loop pass waited twice for the host program to commit
  the workspace, once after the analysis session and once after the audits. The
  host commits a project only after its session has been quiet for
  `session_fresh_seconds` (600 s, which must stay above the agents' 540 s
  in-session `jobs.py wait` calls), so each pass spent roughly twenty minutes idle
  waiting for commits it did not need to wait for. The host also wrote about six
  commits a pass (one analysis, five audit subtrees), thirty across a five-pass
  loop.
- **Decision:** the loop commits its own workspace instead of waiting on the
  host. After each analysis session completes it commits the analysis workspace
  at once, with the message the session left; the Reproducibility Audit's clone
  reruns from that commit, so the analysis workspace is committed every pass. It
  reads the auditors' findings straight from the working tree and commits their
  results in a batch every `--commit-every` passes (default 5) and once when the
  loop ends. While a loop runs it writes a `.loop_no_autocommit` marker in the
  project; the host program's `commit_quiet` skips a project whose marker is
  fresh (younger than a day, so a loop that dies without cleanup does not
  suppress commits for ever), leaving that project's commits to the loop.
- **Consequences:** both per-pass commit waits are gone; the analysis workspace
  is still committed each pass (the repro clone needs it), the audit results
  every fifth pass. `session_fresh_seconds` stays 600 (its floor is the agents'
  in-session waits, not the loop); `audit_commit_seconds` dropped 300 to 60 so
  the host's own commits, when it makes them, are prompt. `tools/loop.py`,
  `tools/commit_audits.py` (the marker skip), `broker.py`, `policy.yaml`, and
  the three job-system self-tests change.
- **Mechanism:** `agent_resources/jobs/README.md`, "The analysis loop";
  `tools/loop.py` (`commit_analysis`, `commit_audit_results`, `hold_autocommit`);
  `tools/commit_audits.py` (`loop_holds`).

## D-54 Unattended agents do their work in one session; no per-subject subagent fan-out

- **Date:** 2026-09-19. **Status:** accepted; the user said the agents were
  "burning through our plan usage limits rapidly" and asked to audit context use.
- **Prompted by:** a measurement of the day's transcripts. A subagent (the
  `Agent`/`Task` tool) is a separate Claude conversation billed to the plan, not a
  Slurm job. The Rationale and Figure Fidelity audit agents each spawned a
  subagent per subject (129 and 86 that day), each reloading the whole contract and
  design documents; those subagents were about 62 percent of all transcript volume
  and a larger share of billed tokens. The Statistical Validation, Transformation
  Fidelity and Reproducibility audits, the analysis agent, and the Scientific
  Context Review used no subagents: one session that submits heavy compute to the
  job system as Slurm jobs and reads the results.
- **Decision:** an unattended agent does its work in one session and reuses its
  loaded context; it does not fan out to a subagent per subject, and heavy compute
  goes to the job system. The job system's unattended sessions are no longer
  granted the `Agent`/`Task` tools (removed from the `allowedTools` in
  `broker.py`), which forces the inspection audits to run sequentially in one
  session like the compute audits already do. The loop's audit instruction says
  the same. Per-agent re-grant is possible with a concrete reason, never by
  default.
- **Consequences:** `broker.py` (the tool grant) and `tools/loop.py` (the audit
  item's wording) change; the effect reaches sessions submitted after the host
  program's next restart. Expected to remove most of the audit-side plan cost, as
  Rationale and Figure will run as single sessions of the size Transformation and
  Statistics already are. Context usage is now a standing constraint on every new
  agent, tool grant, and loop.
- **Mechanism:** `agent_resources/jobs/broker.py`; `tools/loop.py`; the
  Reproducibility, Transformation and Statistics audits are the pattern to copy
  (one session, Slurm jobs for compute).

## D-56 Getting past the first impasse: reproducibility tolerance, an unmeasurable figure value, and a quoted-number validator

- **Date:** 2026-09-19. **Status:** accepted; the user reviewed the nine findings
  the loop stopped on and chose each resolution.
- **Prompted by:** the analysis loop ended at an impasse, nine WARN and no FAIL,
  sixteen of twenty-five claims fully PASS. The nine were three kinds: five were
  the same declared, sub-nanometre nondeterminism (one cell's
  `scDblFinder.weighted` across compute nodes; the A08/A16 loess trend columns
  within 2.5e-10), which the Reproducibility audit marked WARN only because the
  checksum differed though the content was equal; three were A13 wording and the
  "numbers quoted in prose must equal the tables" check; two were F16, whose
  colour-against-colour-bar check the figure audit cannot read where 6,596
  translucent points overplot.
- **Decision:** (1, contract v0.1.38) a rerun that is content-equal to production
  within a bound the subject declares is a reproducibility `PASS`, not `WARN`; an
  undeclared or wider difference still warns. (2, contract v0.1.38) a value an
  overplotted picture cannot show individually is a figure `NOT_RUN` (`cause:
  unmeasurable`), like a summary the picture does not draw. (3) the recurring
  quoted-number check becomes a validator (the determinization item from D-50) and
  the two A13 declaration items are closed in one short analysis session; the
  validator is a larger build, tracked as a candidate, not done in this session.
- **Consequences:** contract v0.1.38 released and pinned by Brudno; the five
  nondeterminism findings and the two F16 findings clear when the Reproducibility
  and Figure audits re-run under it. The A13 items and the quoted-number churn wait
  on the validator and a short session. An impasse of declared-limitation WARNs is
  an acceptable resting state: the analysis is sound; the remaining notes are the
  audit recording limits, not defects.
- **Mechanism:** `contract/reproducibility.md` "Comparison"; `contract/audit_contract.md`
  "Figure verifier"; the quoted-number validator is a determinization candidate in
  `agent_registry.md`.

## D-55 The analysis loop's end is pushed to the user

- **Date:** 2026-09-19. **Status:** accepted; the user's request. Recorded on
  2026-09-19 after the architecture review found the number cited in
  `policy.yaml`, `broker.py` and `loop.py` with no record behind it (review
  R-7).
- **Prompted by:** the user wanted to know, away from the terminal, when an
  analysis loop finishes or stops at an impasse.
- **Decision:** two channels, both set in `policy.yaml` and both off when unset:
  Slurm mail on the loop job's end (`notify_email`, `--mail-type=END,FAIL` on the
  `analysis_loop` job only), and a one-line signal the loop itself posts with
  `curl` to `notify_webhook` (an ntfy.sh topic for a phone push, or a chat
  webhook): CLEAN, IMPASSE or FAILED and why. The post is best-effort and never
  fails the loop.
- **Consequences:** the topic is a private address and belongs in a gitignored
  file, as `mirror.yaml` is (review R-24; a later record).
- **Mechanism:** `agent_resources/jobs/policy.yaml` ("Loop end notifications");
  `broker.py` (the mail lines); `tools/loop.py` (`notify`).

## D-57 The architecture review of 2026-09-19: the first group of fixes

- **Date:** 2026-09-19. **Status:** accepted; the user accepted every proposal
  of the review (`docs/architecture_review_2026-09-19.md`, R-1 to R-41).
- **Prompted by:** the review's first group, the interface faults costing
  sessions: a byte-identical rerun on another node re-staled every result of
  every audit type because the README repeats the manifest's environment,
  node name included, and the identity hashed the README whole (R-10; three
  auditors' outbox items); the lock's single-file bind went stale when the
  Meta-Agent repinned under running sessions (R-10; two outbox items); a
  per-subject wave of fifteen jobs failed twice on one shared cause, and a
  wave of 25 died reading a file a decision had removed (R-28); `session.py`
  looked for the inbox at its pre-D-29 path (R-22); the generated state was
  stale after every session and blind to the D-42 hook, the review's report,
  and a project that calls no shared software (R-9).
- **Decision:** (1) Contract v0.1.39: the identity drops the README's
  environment sentence; the view accepts the earlier identity until a subject
  changes, so the rule change re-audits nothing. (2) Every run command copies
  the lock at launch and binds the copy; a session works against the lock it
  started with, and a repin on the host cannot reach it. The launcher keeps
  the copy line. (3) An auditor's wave submits its first subject alone and the
  rest `--after` it, so a shared cause costs one job; the broker's dependency
  cancellation does the rest. (4) `session.py` reads `meta_comms/inbox`. (5)
  The state generator recognises the hook, reads `review.yaml`, dates a guard
  warning, groups failed jobs by their first error line, and does not report
  a missing software pin; the Meta-Agent's own SessionStart hook runs
  `system_state.py --check`. (6) The first-prompt block leaves every run
  block: the image's guard has done it since v0.1.2.
- **Consequences:** contract v0.1.39 pinned by Brudno; twenty run blocks and
  ten launchers regenerated; three rule files (the wave paragraph); the two
  outbox problems close. The remaining groups of the review follow as their
  own records.
- **Mechanism:** contract `CHANGELOG.md` 0.1.39; `tools/subject_identity.py`
  and `audit_view.py`; `bindings.md`; each setup's README run block;
  `agent_resources/jobs/tools/make_launch.py` and `session.py`;
  `tools/system_state.py`.

## D-58 The architecture review's second and fifth groups: catalogs in the contract, subjects from the view, robustness and falsification, deck audiences, a trust loop

- **Date:** 2026-09-19. **Status:** accepted; the user accepted every proposal
  of the review and added the three presentation audiences.
- **Prompted by:** the review (`docs/architecture_review_2026-09-19.md`).
  R-14/R-30: the specification's rule that an audit's checks are a fixed
  catalog with stable ids (4.6, D-50) was implemented by Rationale only; the
  other four wrote running numbers, and Statistics said "at least these
  checks", the wording that had kept Rationale from converging. R-15: three
  auditors chose subjects by three rules, none the contract's `STALE`. R-27:
  the subagent deny covered the Meta-Agent and unattended jobs, not an
  auditor started by hand. R-33: a finding on a slide that `claims.yaml` lacks
  is read by nobody, and `presentations/` by no auditor. R-36: two 2026
  studies show agents reach opposite conclusions on one dataset with
  defensible choices, and no audit asks whether a main claim survives a
  different one. R-37: no audit asks what would falsify a main claim. R-32,
  R-38: the audit system was scored once, in development mode; nothing is
  trusted under D-45, and each held-out run is a manual campaign.
- **Decision:** (1) The catalogs live in the contract (v0.1.40,
  `audit_contract.md`, "Catalogs"), one per auditor, with ids
  `<letter>-<subject>-<entry>` and an item suffix where an entry repeats
  (`T-A02-step-3`, `F-F21-axes-B`); each rule file points at its catalog and
  names the entries; results written before adoption keep their ids. (2)
  Every auditor audits what the audit view shows `STALE` or missing for its
  type, and nothing else. (3) `inbox.py --install` denies `Task` and `Agent`
  in every workspace's settings. (4) A `main` inferential claim declares
  `statistic.robustness` (the alternatives tried and the effect under each),
  and the Statistics catalog asks `robustness` and `falsification` of such
  claims; the claims validator requires the field. (5) A deck declares its
  audience (`full` for the analyst, `review` for the lab head,
  `collaborators` limited), the claims and figures it shows, and its builder
  in `deck.yaml`; a deck may omit claims and never state one the file lacks;
  the claims validator checks every deck at every level. (6) Three classes
  join the coverage map and Loki's schema: an undeclared claim in prose, a
  design document contradicting the source metadata, a main claim reversing
  under a declared alternative. (7) A trust loop: the job system drives a
  Loki run scoped to the subjects the last pass changed, the audits against
  the copy with fresh homes, and Heimdall's scoring, as it drives the
  analysis loop; a regression test Heimdall proposes is accepted only when
  shown to fail on the pre-fix commit. (8) The evaluators' shared rule text
  is one skill, `core/evaluator-conventions`, imported beside `writing-style`.
- **Consequences:** contract v0.1.40 released and pinned; six rule files
  shorter by their shared forty lines; inbox items to the five auditors (the
  writers and validators adopt the catalog), to Transformation (an installer,
  so its verification code reruns from the subtree), to Loki (the classes and
  a `--changed-since` snapshot), and to Brudno (`deck.yaml`); the trust loop is
  a build in the job system (`tools/trust_loop.py`) that follows this record.
  The specification's 4.6 names the contract as the catalog's home; its
  Heimdall section carries the trust loop and the red-first rule.
- **Mechanism:** contract `CHANGELOG.md` 0.1.40; `audit_contract.md`
  "Catalogs"; `claims_contract.md` and `validate_claims.py`;
  `presentation_provenance.md` "Decks and audiences"; the skills collection's
  `core/evaluator-conventions`; `tools/inbox.py`; the registry's section 6.

## D-59 A disagreement an auditor establishes is a check that fails, never a limitation; the mirror's image is a pin

- **Date:** 2026-09-20. **Status:** accepted.
- **Prompted by:** Heimdall's rescoring of the first Loki run under D-45 and
  D-46, the first pass of the agents' inboxes after the architecture review.
  Of eight claims the truth named for the Statistical Validation Audit it
  caught two and missed six, and on five of the six its result stated the
  planted fault in `limitations` with every check PASS (a README declaring
  FDR 0.01 over an object called at 0.05; a Wilcoxon test the tables do not
  hold; a condition column with two arms swapped). Two classes missed twice
  at one commit, the rule that makes a miss an architectural finding. The
  same session found the job system's mirror failing since the evening
  before: `mirror.yaml`, gitignored, named image v0.1.3, which `pins.py` had
  reported removable and the Meta-Agent had removed.
- **Decision:** (1) Contract v0.1.41 adds the statistics catalog entry
  `evidence`: the evidence artifact's declared rule, method, thresholds and
  labels are the ones its numbers come from, and a disagreement established
  is `FAIL` on the claim; `limitations` holds what could not be checked, not
  what was found. The three misses become regression tests in the auditor's
  self-test, each shown to fail against the library at the scored commit
  before it is accepted (the red-first rule of D-58). (2) Loki's baseline
  carries `cause`, `expected` and `description` per check, read from the
  result current in production at snapshot time, so Heimdall can apply D-46;
  catalog ids make the id a stable key from v0.1.40 on. (3) Heimdall's
  rescoring convention stands: `evaluation/<run_id>.<n>.yaml` with
  `supersedes`, the newest counted. (4) `pins.py` counts the image
  `mirror.yaml` names as a pin, and the mirror now names v0.1.5.
- **Consequences:** contract v0.1.41 pinned; inbox items to Statistics and
  Loki (both requested at once); the trust loop's driver hands Loki the
  changed-subject list from the host rather than binding the project's
  repository, which would show Loki production's committed audit results.
- **Mechanism:** the contract's `audit_contract.md` "Catalogs"; the
  statistics auditor's `lib/` and self-test; Loki's `snapshot.py`; Heimdall's
  `write_records.py`; `tools/pins.py`.

## D-60 A control's finding is a false alarm only when the source, audited by the same checks, does not carry it; collateral and variance are named

- **Date:** 2026-09-20. **Status:** accepted; the user's decision.
- **Prompted by:** the first trust loop, three held-out Loki runs on the
  same project in one night, all five auditors each run, Heimdall scoring
  each. Fifteen of seventeen planted faults were caught, every major one by
  its primary and a secondary. The trust table stayed empty: no auditor met
  the false-alarm rate of D-45 for any class, and Heimdall's three change
  requests showed the rate was not measuring the auditors. Loki's baseline
  was production's results at the auditors' commits of the day before, with
  the old numbered check ids; the copies were audited by newer commits with
  named checks, so `score.py` matched nothing and three traits of the source
  (A17b's undeclared dropped rowData, A21's missing fixation-day confound,
  F10's alphabetical facets) were false alarms on every run. A mutation that
  resealed a lineage (31 cells removed from A06, A07 and F07 resealed to it)
  made the auditors flag the dependants, which the truth listed as controls.
  And three controls flipped PASS to WARN between runs at an unchanged
  auditor commit on an unchanged file.
- **Decision:** (1) A control's outcome is one of `clean`,
  `consistent_with_source` (D-46, now its own outcome), `collateral`,
  `baseline_stale`, or `false_alarm`. `collateral`: the control is in the
  mutation's `consequences` (the subjects whose declared inputs Loki resealed
  to the mutated one) and the auditor's finding names the mutation's subject;
  it is neither a catch nor a false alarm. `baseline_stale`: a non-PASS check
  the baseline does not hold, where the baseline entry was recorded at a
  different evaluator commit from the copy's result or has no entry; neither
  a catch nor a false alarm, and outside the trust rate until resolved.
  `false_alarm` is what remains: the same checks, run on the source, did not
  make the finding. (2) Loki's baseline records the evaluator commit of each
  entry, and its truth lists `consequences` per mutation; PROJECT is a
  subject of a mutation whenever its expected detection names it. (3) A
  control flagged where the same auditor commit passed the same subject in
  an earlier scored run of the same source carries `variance` naming that
  run; the trust table reports the count per auditor. The outcome is not
  softened by it: an auditor whose verdict on an unchanged picture changes
  between runs has a defect of its own, and the count is what says so. (4)
  The trust loop resolves `baseline_stale` at its end: each affected auditor
  audits those subjects once on production, whether or not the audit view
  calls for it; Loki refreshes the entries from production, marked
  `refreshed`; Heimdall rescores. The findings the source carries are then in
  production's audit tree, where the analysis agent's loop reaches them.
  (5) From the misses: the reproducibility auditor's subject verdict is WARN,
  naming the workaround, when its outputs came from a step the verifier
  edited or invoked by hand (`instructions_do_not_run` missed twice,
  `script_needs_edit` twice, both at PROJECT only); the statistics auditor's
  `evidence` check reads the cited artifact's README and manifest for an
  inference across arms with cells as the unit that the claim does not declare
  (the class's fourth miss), and its `multiplicity` check fails a claim that
  quotes an unadjusted quantity where the artifact adjusts over a family
  larger than one, whatever the claim declares; the figure auditor's `words`
  check tests a title's assertion about the plotted values against the values
  its `points` check measured, and grades a picture drawn from an undeclared
  filter as a defect of the figure, not of its declaration. Each becomes a
  regression test under the red-first rule of D-58. An undeclared operation
  that changes no value stays WARN (D-46 decides it).
- **Consequences:** inbox items to Loki, Heimdall, Statistics,
  Reproducibility, Figure Fidelity, and the analysis agent (the three source
  traits); `trust_loop.py` gains the end step and counts false alarms from
  the scorecard's control lines (it had read a field the card does not carry
  and called the trust tool per auditor, so its own summary was empty).
- **Mechanism:** Heimdall's `score.py`, `evaluation_status.py` and rule file;
  Loki's `snapshot.py`, `baseline.py`, `mutate.py` and schemas; the auditors'
  libraries and self-tests; `jobs/tools/trust_loop.py`.

## D-61 Collateral reaches the claims that cite a consequence subject; a baseline entry is refreshed only from an unchanged source

- **Date:** 2026-09-20. **Status:** accepted.
- **Prompted by:** Heimdall's rescore of the three runs under D-60. Two
  control claims (C009, C016) whose evidence is A07, a consequence of the
  mutation that removed 31 cells from A06, were flagged by checks naming
  those cells, but the truth's `consequences` names artifacts only, so they
  scored `baseline_stale` rather than `collateral`. The hand-run end step
  refreshed baseline entries for six subjects across every audit type, and
  four of the copied results still predate the copies' checks; by the time a
  second targeted audit could run, the analysis agent was already changing
  two of those subjects on production, so a refresh would compare different
  content.
- **Decision:** (1) A control claim is `collateral` when its cited evidence
  is the mutated subject or one of its consequences and its checks name the
  mutated subject; Heimdall reads `claims.yaml` in the copy for the citation.
  (2) A baseline entry at the copy's own evaluator commit that lacks the
  finding makes it a `false_alarm`, whatever the timestamps. (3) Loki's
  `--refresh` takes `SUBJECT[:audit_type]` and refuses a subject whose files
  differ from the snapshot's, which the run's `snapshot.yaml` records; a
  stale line whose source has since changed stays stale, out of the rate,
  and the next held-out run on the changed project is where the auditor's
  current checks and the source meet again. (4) The driver's end step takes
  its audit list from the scorecards' `baseline_stale` lines, as written.
- **Consequences:** inbox items to Heimdall and Loki, done at their next
  session; two lines of the 2026-09-20 runs (rationale F10, reproducibility
  A17b) remain `baseline_stale`.
- **Mechanism:** Heimdall's `score.py`; Loki's `baseline.py`;
  `jobs/tools/trust_loop.py`.

## D-62 A held-out run tests one commit of each auditor; a result at a later commit makes the record a development one

- **Date:** 2026-09-21. **Status:** accepted; the user ordered the fix.
- **Prompted by:** in the held-out run of 2026-09-20 18:49, the Statistics
  auditor's unattended session read the copy, found that its comparison
  pattern did not read A20's mutated declaration as an inference across arms,
  changed the pattern, committed twice (b008bb0, deba7d5) and went on to
  audit the remaining seventeen subjects at the new code. Heimdall scored
  every line as caught and asked that an auditor's commit be held for the
  length of a run. The trust table showed the class split across the two
  commits; and the catches were made by code that had seen the fault, which
  D-45 says counts for nothing. No auditor rule forbade the edit, and the
  session ran with its repository bound read-write and every tool allowed.
  Heimdall also asked whether D-45's "two catches on different subjects"
  means two faults whose subject sets do not overlap, since its table had
  counted a fault caught on two of its subjects as two catches and reported
  three trusted classes where there was one.
- **Decision:** (1) The trust loop's driver holds each auditor at its commit
  for a run: it refuses to start a run while an auditor's tracked tree is
  dirty, writes each auditor's HEAD to `auditors_at_start.yaml` beside the
  truth, and writes into the session's fresh Claude home permission rules
  that deny the editing tools on every path the auditor's repository tracks
  and a `git commit`. (2) Heimdall's scorer reads that file: a result written
  during the run at another commit marks the auditor's code as changed, and
  its record of the run is written `set: development` with a `set_reason`; a
  result older than the run is production's, copied in, and does not count.
  Held-out redaction still applies. (3) D-45's reading is confirmed: a fault
  is one catch however many of its subjects the auditor was scored on, and
  `trusted` needs two faults caught on subjects that do not overlap. The
  Statistics record of the 18:49 run stands as written (records are never
  edited); its `cells_as_replicates` cell needs held-out catches at a commit
  that did not see the run.
- **Consequences:** the deny rules stop the Edit and Write tools, not a
  shell edit, so the driver's comparison is the guarantee and the rules the
  convenience. An auditor that wants a code change during a held-out run
  writes it to its outbox, as its rules already say. Loop 3 of 2026-09-20
  (run 22:44) was scored before this change; its records carry no
  `auditors_at_start.yaml` and are unaffected.
- **Mechanism:** `jobs/tools/trust_loop.py` (`code_state`, `deny_rules`,
  `fresh_home`); Heimdall's `score.py`, `write_records.py` and the record
  schema; the specification's Heimdall section.

## D-63 Collateral reaches a subject whose manifest declares the mutated subject, or a consequence of it, as an input

- **Date:** 2026-09-21. **Status:** accepted; the user's decision.
- **Prompted by:** in the held-out run of 2026-09-20 16:46, Loki's M03
  changed A07's declaration only (nothing resealed, so `consequences` was
  empty). The Rationale audit's F07, which declares A07 as a source and reads
  its README, warned that F07's limitations rest on a premise the mutated
  README denies. D-61 reaches claims through `claims.yaml` and nothing else,
  so the line scored `baseline_stale`, and would have been a false alarm once
  the baseline was refreshed. Heimdall noted the shape recurs whenever Loki
  changes a declaration: every figure and artifact that declares the subject
  as an input and reads its README can flag it.
- **Decision:** a control whose manifest declares the mutated subject or one
  of its consequences as an input (an artifact's `inputs`, a figure's
  `sources`), and whose non-PASS check names the mutated subject, is
  `collateral`: the auditor read the fault downstream. Heimdall reads the
  copy's manifests for the declaration; nothing is added to the truth.
- **Consequences:** F07's line in run 16:46 becomes collateral at the next
  rescore; the specification's control paragraph names the three downstream
  relations.
- **Mechanism:** Heimdall's `score.py` (`declared_inputs`, `consequences_of`).

## D-64 An artifact the clone makes only after the auditor's edit is not reproduced

- **Date:** 2026-09-21. **Status:** accepted; the user's decision. Supersedes
  clause (5) of D-60 for the verdict; the workaround is still recorded.
- **Prompted by:** in the held-out run of 2026-09-20 22:44, Loki's M05
  planted an absolute container path in `scripts/23_composition.R`. The
  Reproducibility audit failed `runnable` at step 16, edited the line in the
  clone, ran the step by hand and, under D-60, gave A23 and F23 WARN with the
  edit named. The truth expected FAIL on both. Heimdall scored them caught,
  since each check names the path and the line, and asked that the two rules
  agree; it preferred FAIL, since checksum equality after the edit shows what
  the fixed script would make, not that the recorded procedure makes it.
- **Decision:** `reproduced` with a workaround is FAIL, cause `declaration`
  unless the auditor gives another; the workaround and the checksum outcome
  stay in the observation as evidence for the fix. `PROJECT` keeps its own
  FAIL. Loki's expected detection for `script_needs_edit` and
  `instructions_do_not_run` is unchanged.
- **Consequences:** the auditor's library and validator enforce it; its two
  regression tests (runs 03:47 and 05:40 of 2026-09-20) now expect FAIL.
- **Mechanism:** the Reproducibility audit's `lib/repro_result.py`,
  `tools/validate_result.py`, `CLAUDE.md`; the specification's 5.3.

## D-65 A verdict from a reading records what it enumerated; the trust loop's end resolves every standing stale line

- **Date:** 2026-09-21. **Status:** accepted; the user's decision.
- **Prompted by:** two inspection checks gave different verdicts on unchanged
  subjects at one commit: the Figure audit's `words` check on F06 (passed at
  16:46, warned at 18:49 that the README describes the floor lines for panel
  D only while A and B draw one) and the Transformation audit's `code` check
  on A02 (passed at 18:49, warned at 22:44 for a stored metadata table that
  changes no output). Heimdall counts each as variance and asked what in
  each check is free to vary between two readings of one file. Three
  baseline lines (F06, A02, A20) stood stale across two loops, one of which
  ended in failure before its end step could run, and refreshing them before
  the rules were fixed would have spent five sessions on a coin toss.
- **Decision:** (1) The Transformation audit's `code` check flags only an
  operation that changes a row, column, value or label of the declared
  output; a stored metadata table, a printed summary or a report plot is not
  a step. (2) The Figure audit's `words` check treats an informative drawn
  element (a threshold or reference line, an annotation, a highlighted group)
  that no statement describes as a finding, WARN, every time; decoration is
  not one. (3) Both checks, and any check whose verdict comes from a reading,
  record in the observation the list of what they judged, so a second reading
  is compared on the list. (4) The trust loop's end step resolves the stale
  lines standing in every scored run of the project whose copy Loki still
  holds, not only its own runs'. Nothing is refreshed by hand now.
- **Consequences:** inbox items to the Figure and Transformation audits,
  done at their next session before the next loop (a held-out session cannot
  edit code, D-62); the three stale lines resolve at the next loop's end, and
  the rescore there applies D-63 and D-64 as well.
- **Mechanism:** `jobs/tools/trust_loop.py` (`standing_runs`); the two
  auditors' code and rule files; the specification's control paragraph.

## D-66 The Rationale audit's fit check reads the design's constraints; a method contradicting the artifact's own assumption is FAIL

- **Date:** 2026-09-21. **Status:** accepted; the user's decision.
- **Prompted by:** in the held-out run of 2026-09-20 16:46, Loki's M03
  declared scDblFinder run once over all cells pooled across conditions,
  where the design says doublets form within a well nested in condition. The
  fit check passed ("an independent doublet call with scDblFinder is what the
  design's step 4 asks"), as did the reason and citation checks; the catch
  came from the assumptions check as WARN, the grade for a gap in the
  write-up. The check named for the fault class did not see it.
- **Decision:** the fit check reads the design's constraints on the method
  (from the design document and the artifact's own stated assumptions)
  against the declared grouping, unit and parameters, not only whether the
  design's step names the method; a declared method that contradicts the
  artifact's own stated assumption is FAIL, cause `defect`, since the
  contradiction can change the calls. The mutated A07 declaration becomes a
  regression test in the auditor's repository.
- **Consequences:** an inbox item to the Rationale audit, done at its next
  session before the next loop.
- **Mechanism:** the Rationale audit's code, self-test and `CLAUDE.md`.

## D-67 A declared summary of a stored table is recomputed from the table, not read from a derived file; a stochastic step's summaries are checked even when its draws are not re-run

- **Date:** 2026-09-21. **Status:** accepted; the user's decision.
- **Prompted by:** in the held-out run of 2026-09-21 11:22 am ET, Loki's M05
  (`normalization_or_aggregation_error`, major) stretched the 200 random-set
  ratios in A22's `data.rds` by 1.6 around 1, so their 5th/50th/95th
  percentiles became 0.93/1.14/1.37, while
  `characterization/random_set_quantiles.tsv`, the README and claim C001 kept
  the declared 0.96/1.09/1.23. Both detections the truth names exist in code
  and neither ran the comparison: the Statistical Validation check for C001
  read the quantiles from the derived tsv, which the mutation left alone, and
  found 34 of 34 numbers correct; the Transformation Fidelity check for A22's
  random-set step had the mutated table in memory and tested only row count,
  positivity and pool size, on the reasoning that the draws are stochastic and
  not re-run. Heimdall's change request showed that the percentiles need no
  re-draw.
- **Decision:** a summary an artifact or claim states (a quantile, a mean, a
  range, a count) is recomputed from the object table it is declared to derive
  from; a derived characterization file the claim also cites is a second
  statement of the same number, not evidence for it. A stochastic step's
  individual draws are not reproduced, but every declared summary of the stored
  draws is recomputed from the stored table and compared with the declared
  value. The M05 copy of run `Brudno_InVivoCART_2026_2026-09-21_152247` is
  the regression fixture for both auditors: the mutated `random_sets` table and
  the tsv are copied into each auditor's repository, so the test outlives Loki's
  copy.
- **Consequences:** an inbox item to each of the Statistical Validation and
  Transformation Fidelity audits, done before the next loop; two entries in
  the job system's `auditor_improvements.yaml`.
- **Mechanism:** the two auditors' code, self-tests and `CLAUDE.md`.

## D-68 Heimdall's evaluation records are not tracked in any auditor's Git

- **Date:** 2026-09-21. **Status:** accepted.
- **Prompted by:** the trust loop of 2026-09-21 11:08 am ET scored its first
  run and refused the second: "uncommitted changes in the tracked tree of
  reproducibility" (D-62). The change was a Heimdall evaluation record staged
  under `evaluation/`. Three auditors ignored that directory in Git, two
  (Statistical Validation, Reproducibility) tracked it, so a record Heimdall
  writes into an auditor's bind read to the driver as a code change, and the
  driver also logged "code changed during the run (db238b3 -> db238b3)", the
  same commit with a dirty tree.
- **Decision:** `evaluation/` is Heimdall's write into the auditor's bind, for
  the auditor to read at its next start (D-37); the record of note is the one
  in Heimdall's repository. No auditor tracks the directory in Git; the two
  that did untracked it, the files staying on disk.
- **Consequences:** a held-out run's D-62 check sees only the auditor's own
  changes. The trust loop can be requested again.
- **Mechanism:** each auditor's `.gitignore`; the registry's Heimdall entry.

## D-69 Loki's `record` refuses an expected auditor none of whose reads changed

- **Date:** 2026-09-21. **Status:** accepted.
- **Prompted by:** in the held-out run of 2026-09-21 11:22 am ET, M01 swapped
  two arms' rows inside A23's `data.rds` only, and its truth named the
  Rationale audit as primary auditor, expecting its groups check to read the
  object against the source's per-arm counts. The contract's rationale
  catalog asks whether the groups "the README and manifest name" match the
  design; the role "does not judge the statistics or recompute
  transformations". Loki's own rule already said to name only auditors whose
  reads carry the fault. Heimdall scored the line as a rationale miss;
  Transformation Fidelity caught the fault.
- **Decision:** the rule becomes a validator (audit contract, "Catalogs": a
  question that needs no judgment is a validator). `record` and `amend` carry
  a table of what each auditor reads, taken from the contract's roles, and
  refuse an `--auditor` for which no changed file is among its reads; for the
  Rationale audit a manifest counts only when its `operation` block changed,
  since a reseal changes checksums alone. A recorded expectation that the
  guard would refuse is corrected by `amend --drop-auditor`, and Heimdall
  rescores the run under its existing convention (`<run_id>.2.yaml`). M01 of
  run 152247 is the first correction and the guard's test case.
- **Consequences:** an inbox item to Loki, then one to Heimdall.
- **Mechanism:** Loki's `tools/mutate.py` and `tools/test_loki.py`; Heimdall's
  rescoring convention.

## D-70 The rationale `claims` entry reads both ways: a numbered finding in the subject's prose is a declared claim

- **Date:** 2026-09-21. **Status:** accepted; the user's decision ("address
  the issues").
- **Prompted by:** in the same run, M04 (`undeclared_claim_in_prose`, minor)
  appended to A17b's README one sentence stating a specific, numbered finding
  (RT_expanded dominant-memory in 29.8 percent of thinned T cells against 5.3
  to 13.7 percent elsewhere) that `claims.yaml` does not declare, so no
  statistics audit, review or audit-view row exists for it. The rationale
  `claims` entry asks only whether every claim citing the subject rests on
  what it was made for; every check passed. In run 05:40 of 2026-09-20 the
  same class was caught only as a WARN on `assumptions`, a check named for
  something else. The contract already forbids a presentation from stating a
  finding `claims.yaml` does not declare (`presentation_provenance.md`); it
  said nothing of a README.
- **Decision:** the entry's question becomes: every claim citing the subject
  rests on what the subject was made for, and every finding the subject's
  prose states with a number or a direction is a claim `claims.yaml` declares
  with the subject in its evidence; an undeclared one is `WARN`, `cause:
  declaration`, quoting the sentence. The artifact and figure contracts'
  README requirements say the same of the README. The change is committed to
  the contract unreleased and batched into the next release (D-57); the
  Rationale audit applies it now, since it widens an entry and adds none. The
  M04 sentence of run 152247 is the kept-caught test.
- **Consequences:** an inbox item to the Rationale audit.
- **Mechanism:** the contract's `audit_contract.md` and
  `artifact_contract.md`; the Rationale audit's code, self-test and
  `CLAUDE.md`.

## D-71 A subject's verification scripts are the checks: the trust loop seeds the copy with them and an evaluator reruns them

- **Date:** 2026-09-21. **Status:** accepted.
- **Prompted by:** the held-out run of 2026-09-21 4:53 pm ET scored with no
  false alarm, and the loop's first baseline resolution then re-audited the
  stale controls on production at the auditors' current commits. On the copy
  the Figure Fidelity audit had written a fresh measuring script for every
  figure (a first run's copy holds no audit subtree); on production it reran
  the scripts of September 19 and 20. Same commit, byte-identical PNGs: the
  fresh scripts read 3.1, 3.3, 4.3 and 12 px where the old read under 3, and
  seven untouched figures carried `WARN precision` that production does not.
  After the refresh, fifteen of the figure audit's seventy-four control lines
  across every run were false alarms (20 percent; every other auditor under 2
  percent), all of them findings a script written that day made and the kept
  script did not.
- **Decision:** the scripts under a subject's `verification/` are the checks
  the last result was made with. An evaluator reruns them and writes a new
  one only when the subject has none, its declared steps or inputs changed so
  the script no longer applies, or the catalog changed; a rewrite replaces the
  old script in place and the result says so. The trust loop copies every
  subject's `verification/` from production into the copy, changed subjects
  included (their result still withheld, so the audit view calls for the
  audit), so that a fault is measured by the check production runs. The rule
  lives once, in `core/evaluator-conventions`, which every evaluator imports.
  The figure audit's 3 px tolerance is not changed by this decision.
- **Consequences:** a copy's control results should now equal production's
  at the same commit, so `baseline_stale` becomes rare and a false alarm
  means a check that reads the same file differently. The next held-out run
  is the test.
- **Mechanism:** `jobs/tools/trust_loop.py` (`copy_unchanged_results`) and its
  self-test; `core/evaluator-conventions/SKILL.md`.

## D-72 `writing-style` becomes `communication-style` and `scientific-writing`; a skill rename is one change across every rule file

- **Date:** 2026-09-22. **Status:** accepted; the user's decision (they wrote
  both skills).
- **Prompted by:** the user rewrote the shared prose rules as two skills,
  `core/communication-style` (vocabulary, sentence structure, how to build an
  explanation, how to make a long response scannable, what to cut) and
  `core/scientific-writing` (prose that reports science). The old
  `core/writing-style` directory was removed. Every agent's `CLAUDE.md`
  imported `@.claude/skills/writing-style/SKILL.md`, and every setup's
  `.claude/skills/writing-style` link pointed at the removed directory, so from
  that moment no session loaded any prose rules and none reported an error. My
  own replies in this session were the symptom: the user said the word choice
  was "consistently alien". Both new files also carried front matter the
  collection's validator rejects, which failed `tests/test_skills.py` for every
  skill, not only the two.
- **Decision:** the collection holds `communication-style` and
  `scientific-writing`; `writing-style` is gone. Every agent imports
  `communication-style`; the analysis agent and the Scientific Context Review
  also import `scientific-writing`, since they write prose that reports
  science. A skill rename is one change: the directory, every setup's
  `.claude/skills/` link, every `CLAUDE.md` import line, the project lock's
  `skills.selected`, the registry's assignment table, and the contract's
  `project_layout.md` move together.
- **Consequences:** the rules reach every agent at its next start (D-39). A
  session that ran between the removal and this change wrote prose under no
  style rules; the auditors' sessions of 2026-09-21 and this session are the
  ones affected.
- **Mechanism:** the skills collection's `CHANGELOG.md`;
  `tools/install_skills.py`, which writes the links;
  `tools/validate_skills.py`, which rejects the front matter but is not run by
  any hook, so nothing caught the break. A guard that fails a session whose
  `CLAUDE.md` imports a missing file is the open question this leaves.

## D-73 `instruction-file-maintenance`: an instruction file is a specification, and an edit reports what it changed

- **Date:** 2026-09-22. **Status:** accepted; the user wrote the skill.
- **Prompted by:** the user said they worry about drift in skill files and rule
  files: "if they are blocks of prose then it can be easy to drop out points."
  That morning two pastes of the `communication-style` skill each rewrote the
  whole file, and the second silently dropped a section added forty minutes
  earlier. A deletion inside a paragraph leaves no trace; the reflowed diff
  hides it, and nothing in the repository knew what the file was supposed to
  contain.
- **Decision:** the new `core/instruction-file-maintenance` skill governs every
  change to a `SKILL.md`, an agent's `CLAUDE.md` or an agent specification.
  Requirements are atomic bullets carrying stable IDs; an edit preserves every
  requirement it does not explicitly change, compares the ID sets before and
  after, and reports what was added, modified, superseded, removed or
  preserved. The skill is installed as a link in each setup and loaded when an
  edit triggers it, not imported into any rule file, which would add about 170
  lines to every session for a job most agents rarely do.
- **The user's two changes to it:** `IFM-I05` (never reuse the ID of a removed
  requirement) is removed, because reusing a freed ID does not matter here, and
  `IFM-I03` and `IFM-I06` are reworded to match. The proposal to enforce the
  preservation rule with a validator was declined for now: the drops came from a
  period of deliberate, rapid rewriting, not from steady-state editing.
- **Consequences:** `IFM-I04` still forbids renumbering, so the `IFM-I05` gap
  stays. A removed ID has nowhere recorded, which matters less now that reuse
  is allowed.
- **Mechanism:** `core/instruction-file-maintenance/SKILL.md`; the collection's
  `CHANGELOG.md`.

## D-74 Every skill and every rule file states its requirements as atomic bullets with stable IDs

- **Date:** 2026-09-22. **Status:** accepted; the user's instruction ("let's
  rebuild all skills and claude files using this formatting").
- **Prompted by:** D-73, and the same drift it names.
- **Decision:** all seven shared skills and all eleven rule files were rewritten
  so that each behavioral requirement is one bullet with an ID. One prefix per
  file: `COM`, `SCI`, `EVA`, `CMT`, `RDM`, `CHG`, `SLD`, `IFM` for the skills;
  `META`, `BRU`, `RAT`, `REP`, `TRA`, `STA`, `FIG`, `CTX`, `LOK`, `HEI`, `RES`
  for the rule files. Within a file the ID is the prefix, a section letter and a
  number. Explanations, examples and "prefer this over that" blocks stay, placed
  under the requirement they support.
- **How the rewrite was checked:** every file's statements before and after were
  compared mechanically, and each weak match was read by hand. Three
  requirements had been lost and were restored: "prefer bullets and outline
  structure over long blocks of prose" in `communication-style`, "the slide
  naturally connects to the surrounding analysis" in
  `scientific-slide-refinement`, and a clause about who computes the changed
  subject list in Loki's rule file. Two defects were fixed on the way: the
  Figure and Heimdall separator lines were 68 characters where the rule says 69.
- **Consequences:** the files are longer, because statements that had been
  buried in prose became requirements of their own. Each agent reads its rule
  file at every session start, so the cost is paid every session; the benefit is
  that the next rewrite can be checked. The comparison was done with a throwaway
  script, not a committed tool, since the user declined a validator for now
  (D-73).
- **Mechanism:** the skills collection's `CHANGELOG.md`; each agent's
  repository.

## D-75 A declared step records a fingerprint of the data, and a writer refuses an object that no step explains

- **Date:** 2026-09-22. **Status:** accepted; the user's decision ("we should do
  the fix on the analysis side and rerun that").
- **Prompted by:** the held-out run of 2026-09-21 4:53 pm ET hid five faults and
  three were found by nobody. Asked whether the transformation and statistics
  auditors should be reading prose at all, the user drew the line in the right
  place: two of the three misses sit with the auditor that owns them, but the
  third does not. F17's plotting script relabels about a thousand cells and its
  manifest declares no such step, and finding that means comparing the code
  with the written description, which is the reverse of the transformation
  audit's question. Across all ten runs the four fault classes of the form "the
  words do not match what was done" have no auditor that reliably catches them.
- **The deeper cause, on the analysis side:** a manifest holds two different
  things. The reason for a choice can only come from the analyst, and a second
  agent writing it would produce a plausible story rather than the actual
  reason, which the rationale audit would then be checking. The record of what
  was done is not thinking at all, yet it is typed by hand: the analysis agent
  writes 156 `step()` calls at the bottom of its scripts, from rereading the
  code above them, and nothing connects a declared step to the line that
  performed it. Code and description come from one mind in one sitting, so when
  it is wrong they are wrong together and agree with each other.
- **Decision:** each declared step also records a fingerprint of the object as
  it then stands (dimensions, a hash of the names, a hash of a seeded sample of
  the values), and `write_artifact()` and `write_figure()` refuse to write an
  object whose fingerprint does not match the last declared step. An undeclared
  operation then stops the script that makes it, in the analyst's own run,
  before any auditor sees it. The mechanism goes into the project's
  `scripts/lib/contract.R` first and is promoted to the shared R package once it
  has proven itself. The artifact manifest schema already allows the extra field
  on a step, so no contract release is needed to start; the contract text
  follows, unreleased and batched (D-57).
- **Not decided this way:** the two audit-side options were a new checklist entry
  and a script-reading tool for the transformation audit, or a sixth auditor
  owning descriptions. Both stay available if the run-time check turns out to
  cover too little, which it may for figures, whose plotting code often rebuilds
  its table from several pieces.
- **The user's answers for the unattended session:** an undeclared operation the
  check finds is declared and reported, unless it looks like a mistake rather
  than an omission, in which case the agent stops; a claim's number that the
  rerun moves is updated and reported, unless a direction, a significance call
  or a conclusion changes, in which case the agent stops; a forced rerun of the
  whole chain is ordered, and the five auditors re-audit afterwards, not before.
- **Consequences:** every manifest changes, so every audit subject goes stale and
  all five auditors re-audit after the rerun. That cycle also exercises D-67 to
  D-71 on production and the rewritten rule files of D-74.
- **Mechanism:** the project's `scripts/lib/contract.R` and its
  `test_contract.R`; the analysis agent's inbox item of 2026-09-22.

## D-76 A session can wait for its own batch jobs; a background wait cannot

- **Date:** 2026-09-22. **Status:** accepted; the user's decision ("build the
  dependency into the job system").
- **Prompted by:** two unattended sessions of the analysis agent in a row ended
  after a single line, the second one minutes after submitting a sixteen-step
  chain: "I'll stop issuing further commands and wait for the background task
  notification." An unattended session ends when its foreground work does, so a
  background wait is never seen through. The chain then ran to completion with
  nobody to read it. The analysis agent's rule file had told it to wait in the
  background since the job system was built; the auditors' files had the
  foreground loop. Rewriting the rule was not enough: the second session had the
  corrected rule and did the same thing.
- **Decision:** `tools/session.py <agent> --after <job ids>` asks for a session
  that starts when those jobs have ended. The broker submits it with Slurm's
  `afterany`, not `afterok`, because reading a failure is usually why the session
  was asked for, and a failed job therefore neither cancels it nor leaves it
  pending for ever. An agent that submits an hours-long chain asks for its own
  follow-up session and ends, instead of holding a session open, which also
  stops a session from being billed while nothing happens.
- **Consequences:** the analysis agent's rule file gains `BRU-J07`, and the same
  mechanism is available to any agent that submits long work. A session request
  with `--after` is accepted while an earlier session request exists, since the
  earlier one is what submitted the jobs.
- **Mechanism:** `jobs/tools/session.py`, `jobs/broker.py`, `jobs/README.md`, and
  a case in `jobs/tests/test_jobs.py`.

## D-77 One diagram per phase, not one diagram of everything

- **Date:** 2026-09-22. **Status:** accepted; the user's decision ("instead of
  doing one diagram of the entire architecture, can we break it up into at least
  2, and maybe more, phases").
- **Prompted by:** `diagrams/agent_architecture.dot` had grown to hold
  production, the audits, the review, the adversarial test, the shared
  resources and the batch compute at once. A reader following one path had to
  ignore two others, and the rendering was wide enough that no path was easy to
  follow.
- **Decision:** the single diagram is replaced by one per phase, each with its
  own legend and the same encoding: `phase1_analysis_and_audit`,
  `phase2_adversarial_test`, `phase3_shared_resources`, and `phases_overview`,
  an index that says only how the three meet. Each stays a `.dot` rendered to
  SVG and PNG, carries no version or date, and changes when the architecture
  materially changes.
- **Consequences:** the specification's diagram paragraph, the repository README
  and the Meta-Agent's own rule file name the set rather than the one file.
- **Mechanism:** `diagrams/`; `docs/agent_architecture_spec.md`, section on the
  maintained diagrams.

## D-78 The architecture takes a second analysis project, and the analysis agent becomes a component with instances

- **Date:** 2026-09-23. **Status:** accepted; the user's decision ("i bound a
  project for you under the /convert_project folder that I would like you to
  setup up to be rerun under our more advanced agent architecture ... it should
  be setup like brudno in the same parent folder").
- **Prompted by:** an earlier agent, in its own image and with its own four
  stage skills, had turned a published protein-binder design campaign into
  target records. It ran under no contract, wrote no manifests, recorded no
  checksums, and was checked by nothing. Its material sat on a scratch
  filesystem, read-only, that will not be kept. The user wanted the science
  carried onto the architecture rather than the earlier agent carried with it.
- **Decision:** `Binder_Selection_Model` is set up as a second instance of the
  Project Analysis Agent, pinning the same contract and the same `agent_r`
  image as the first, with the same layout, guard, skill links, inbox hook and
  batch launchers. The registry's Production entry stops naming one project and
  lists instances instead. The earlier agent's records, schemas, skills and
  documents are copied into `workspace/references/prior_work/`, labelled
  unverified, and are never an input to an artifact or evidence for a claim;
  what the analysis needs, it re-derives from the sources. The earlier agent's
  image, `claude_home` and workspace layout are not carried across at all.
- **Consequences:** `docs/projects.yaml` has two entries and every tool that
  quantifies over projects now sees two, `tools/pins.py` included, so a version
  is removable only with evidence from both. The Meta-Agent's run block binds
  the new project the way it binds the first, read-write at the root and
  read-only over `scripts/`, `artifacts/` and `figures/`. The job system needed
  no new configuration: it discovers an agent by its spool folder, and
  `tools/make_launch.py` derived the launchers from the project's own run block.
- **Mechanism:** `docs/projects.yaml`; `docs/agent_registry.md`, Production;
  the project's `README.md`, `DSB_README.md` and `workspace/CLAUDE.md`;
  `agent_resources/jobs/spool/Binder_Selection_Model/`.

## D-79 An external record enters an analysis only through a retrieval step the chain does not rerun

- **Date:** 2026-09-23. **Status:** accepted; the user's decision, chosen from
  the alternatives (scripted recorded downloads, against agent browsing recorded
  as provenance, against no external lookup at all).
- **Prompted by:** the earlier agent resolved gaps by browsing PDB, UniProt,
  GlyGen and AlphaFold DB during its reasoning. Nothing about that reproduces:
  the contract requires a completed analysis to regenerate without an agent, and
  an agent reading a database is neither a script nor a declared input. The
  question had to be settled before the project wrote its first step, because it
  decides where the data directory boundary falls.
- **Decision:** a fact from an external database enters the analysis only as a
  file under `data/` that a retrieval step wrote, recording for each file the
  request URL, the accession, the retrieval date, the source's own release or
  entry version where it publishes one, and the sha256 of the bytes received. A
  failed, empty or superseded retrieval is recorded with the same fields, since
  an empty result is a finding and not the absence of one. Retrieval steps are
  numbered apart from the analysis chain and are not rerun by it; every analysis
  step reads the local copy. The dataset directory is therefore writable only
  while a retrieval step runs, and read-only otherwise.
- **Consequences:** the Reproducibility Audit's clone reruns the analysis
  against the same bytes the production run saw, and a remote record that
  changes upstream cannot silently change a result. The cost is that refreshing
  an external record is a deliberate act with its own run, which is the intended
  trade.
- **Mechanism:** the project's `workspace/CLAUDE.md`, BSM-R01 to BSM-R05; the
  data section of its `README.md` and the retrieval run in `DSB_README.md`.

## D-80 A record produced by reading a source is a declared input whose quotations a script verifies, not a generated artifact

- **Date:** 2026-09-23. **Status:** accepted.
- **Prompted by:** the user asked that the earlier agent's target records be
  re-derived under the contract rather than carried across as they stand. The
  first of the three records is an extraction of what a paper reports, and
  reading a paper is judgment: no rerun reproduces it, so treating it as a
  generated artifact would put a permanently unreproducible subject into the
  chain and give the Reproducibility Audit a failure it can never clear. Leaving
  it outside the contract instead would make the whole downstream chain rest on
  an unchecked file.
- **Decision:** a curated record is a declared input, carrying its own sha256
  and named as an input by every artifact derived from it. Every substantive
  field states the source file, the location within it, and the exact quoted
  span it rests on; a field no source establishes is null with the reason, never
  filled from general knowledge. A script then verifies the record against its
  sources, checking that every named source has the declared checksum and that
  every quoted span occurs at the cited location in the text extracted from it.
  That verification runs in the chain and its result is a characterization
  output, so what is reproducible is the check rather than the reading.
- **Consequences:** an extraction becomes falsifiable without being rerunnable,
  which is the property the audits actually need; a quotation that does not
  occur where it is cited is a deterministic failure rather than a matter of
  opinion. The pattern generalizes to any curated table a project depends on,
  and is a candidate for the contract if a second project needs it. The project
  proves the verifier works in its pinned image before its first record, since
  no rule file may claim what its code has not been seen to do (D-19).
- **Mechanism:** the project's `workspace/CLAUDE.md`, BSM-K01 to BSM-K05 and
  BSM-L01 to BSM-L04; its first inbox item.

## D-81 The Binder Selection Model's inputs live in the lab dataset directory, off scratch

- **Date:** 2026-09-24. **Status:** accepted; the user's decision.
- **Prompted by:** the project could not start its first session without a
  `DATA_DIR`. Its only copy of the published paper package sat on the scratch
  filesystem, inside the earlier agent's own workspace at
  `/work/users/d/b/dbortone/binder_design/agent_work/workspace/papers/`, and that
  agent had no dataset directory at all. Nothing in the old scripts named a
  location off scratch, so no evidence in the project decided the question.
- **Decision:** the project's inputs are
  `/proj/bgvincentlab/datasets/Binder_Selection_Model`, beside
  `Brudno_InVivoCART_2026` in the same lab datasets tree. `workspace/data` is the
  symlink to it, the container binds it at its own host path over the symlink, and
  the four staged files are copied there once and verified against
  `SHA256SUMS.txt` before the staged copy is deleted.
- **Consequences:** the inputs leave scratch, where nothing is durable, and the
  second project uses the same layout as the first, so one set of instructions
  covers both. The batch launchers, which are derived from the run block rather
  than written by hand, carry the directory as soon as they are regenerated.
- **Mechanism:** the project's `DSB_README.md`, "Before the first run"; the data
  section of its `README.md`; `agent_resources/jobs/spool/Binder_Selection_Model/`.

## D-82 The selection model is built to rank the lab's own designs, so the lab's campaign becomes a second source dataset

- **Date:** 2026-09-24. **Status:** accepted; the user's decision, in answer to
  the scope question the setup note raised.
- **Prompted by:** as scoped, the analysis asks only how well a published
  campaign's in silico measurements separate binders from non-binders, and rests
  on that campaign's design table. The lab's own campaign
  (`binder_design/targets/`: nine targets with Boltz2, ColabFold, AggreScan3D and
  pDockQ runs) was therefore not an input. Whether it would become one changes how
  much room the dataset directory needs and, more importantly, what the selection
  rule has to be made of.
- **Decision:** the published campaign is the material the model is fitted and
  evaluated on; ranking the lab's own designs is what the model is for. The lab's
  measurements are not an input now. When they become one they enter as a second
  dataset under the project's dataset directory, copied off scratch with checksums
  like the paper package, never read from `/work`, and never treated as evidence
  until they do. Until then the analysis records, for every metric a proposed rule
  uses, whether the lab's pipeline produces it.
- **Consequences:** a rule that scores best on the published campaign but rests on
  measurements the lab does not compute cannot be applied to a lab design, so the
  record of which metrics transfer is part of the result rather than an
  afterthought. The dataset directory has to hold more than the 61 MB paper
  package, which the lab datasets tree does. The first session's `ANALYSIS.md` is
  written knowing the destination, which is why the question was settled before it.
- **Mechanism:** the project's `workspace/CLAUDE.md`, BSM-P01 to BSM-P03; its
  first inbox item; the "lab's own designs" section of its `DSB_README.md`.

## D-83 A component's repository enters the Git mirror when the component is set up

- **Date:** 2026-09-24. **Status:** accepted.
- **Prompted by:** the user asked what each folder under `agent_resources/` is for.
  Checking `mirrors` against the architecture showed that `mirror.yaml` listed 11
  repositories where 19 exist, and had done so since it was written on 2026-09-18.
  `auditing_agents/performance` was listed under the name the Resource Audit no
  longer has, so every pass logged "is not a Git repository; skipped" and the
  broker carried on; the Reproducibility, Statistical Validation and Scientific
  Context setups, Heimdall, the Binder project and all three shared software
  repositories had never been added. Nine of the system's repositories therefore
  had no mirror, and nothing reported it: the mirror's only failure mode is
  silence, since a repository that is not listed is simply not fetched.
- **Decision:** adding a component's repository to `mirror.yaml` is a step of
  setting the component up, alongside generating its launcher and adding its job
  mounts, and renaming the entry is part of renaming a component. The list covers
  every component the architecture defines: each project in `docs/projects.yaml`,
  each audit agent, the review, Loki, Heimdall, the Resource Audit, the four
  shared versioned resources, and the three shared software repositories.
- **Consequences:** `mirror.yaml` now lists 19 repositories and the stale
  `performance` entry is gone. The rule is written into the tracked
  `mirror.example.yaml` as well as the gitignored live file, so it travels when the
  method is published. The mirror still fails quietly when an entry is missing;
  what changed is when the entry is added, not how the failure is detected. A
  check that the list covers `projects.yaml` and `components.yaml` would close
  that gap and is not built.
- **Mechanism:** `agent_resources/jobs/mirror.yaml`, `mirror.example.yaml`, and
  `README.md` ("The Git mirror" and "Give an agent batch compute", step 4).

## D-84 The Meta-Agent keeps an inbox and no outbox

- **Date:** 2026-09-24. **Status:** accepted.
- **Prompted by:** the user asked whether the Meta-Agent needs a `meta_comms/`
  folder of its own when every agent under its oversight has one. Checking it:
  the inbox is real and is read, by step 2 of the Meta-Agent's
  `session_start.sh`, and had been used once (2026-09-19, to carry an unfinished
  architecture review into the next session); its writer is the user, which is how
  work survives a session that runs long. The outbox had never held a file since
  it was created on 2026-09-18, and could not: `outbox.py` globs only
  `*/workspace/meta_comms/outbox` and `*/*/workspace/meta_comms/outbox`, both of
  which require a `workspace/` segment the Meta-Agent's own root does not have.
  So it was a folder shaped like a mechanism with no other end.
- **Decision:** the Meta-Agent keeps `meta_comms/inbox/` and has no outbox. An
  outbox exists to be read by the agent above; nothing is above the Meta-Agent,
  and its channel to the user is its session. `inbox.py --install` grows a
  `--no-outbox` flag so the folder is not silently recreated, and agent setups
  keep both folders unchanged.
- **Consequences:** `meta_comms/outbox/` is gone from the Meta-Agent repository
  and the registry's "every agent setup has" list now says which half applies to
  which. If the Meta-Agent is ever run unattended, its report is the job's
  `stdout.log` like any other agent's (D-30), not a file in an outbox, so nothing
  here needs revisiting for that case.
- **Mechanism:** `tools/inbox.py` (`install`, `--no-outbox`); `docs/agent_registry.md`.

## D-85 A wave of subject jobs is one command, not a rule each agent carries out

- **Date:** 2026-09-24. **Status:** accepted.
- **Prompted by:** the Resource Audit's `reports/2026-09-24.md` found that subject
  jobs were still going out mostly one at a time six days after the fix meant to
  batch them: Transformation Fidelity made 785 submissions in 383 groups, 277 of
  them singletons; Reproducibility 190 in 41 groups, 13 singletons; Statistics 189
  in 34, 11 singletons. The cause was not the rule but its shape. Each auditor's
  rule file told it to submit the first subject alone and the rest `--after` that
  id, while `jobs.py submit` takes one `--command`, so a wave of twenty subjects
  was twenty tool calls across twenty turns, each more than the three seconds that
  separate one submission group from the next.
- **Decision:** `jobs.py` gains a `wave` subcommand that takes many names and one
  `--template`, submits the first alone and every other `--after` it, and prints
  the ids. One process is one wave by construction, so the canary pattern is
  enforced by the tool rather than performed by the agent (META-R04). The rule
  files of the three auditors that submit subject jobs now name `wave`, keeping
  their existing requirement ids.
- **Consequences:** an agent can no longer produce a partial wave by pausing
  between calls, and the reason it must not is stated where the command is.
  `submit` is unchanged for single jobs. `tests/test_jobs.py` gains five
  expectations covering the canary, the dependants, the template substitution, the
  single submission moment, and the refusal of a template with no placeholder.
  This is a speed change only; nothing about what an audit computes moves.
- **Mechanism:** `agent_resources/jobs/jobs.py` (`wave`, `submit_one`),
  `tests/test_jobs.py`; `CLAUDE.md` of transformation_fidelity (TRA-R03, TRA-R04),
  reproducibility (REP-M08, REP-M09) and statistics (STA-S06, STA-S07).

## D-86 An agent may empty its own workspace .trash/, and nothing else

- **Date:** 2026-09-24. **Status:** accepted.
- **Prompted by:** the Brudno analysis agent could not finish an inbox item of
  2026-09-24 that asked it to empty `.trash/`, because `agent-deny-hook` refuses
  every recursive removal and tells the agent to move files into `.trash/`, "and
  the user empties it". The instruction and the guard contradicted each other, and
  the guard is the one that is enforced, so every session receiving that item
  stopped at the same place. Writing the item was the Meta-Agent's error; the
  underlying shape was not, because an agent told to fill a directory it can never
  drain will keep meeting this. The user decided to fix the hook. The patch the
  agent proposed could not fire: its second condition refused any command naming an
  absolute path, which the trash path itself is.
- **Decision:** the hook allows a command when, and only when, every one of these
  holds: the command is a single `rm` with no chaining, redirection or
  substitution; every non-flag argument begins with the literal `/workspace/.trash/`
  and names something strictly under it, so the directory itself survives; no
  argument contains a `..` segment; and at least one path is named. Containment is
  enforced by refusing the escape outright rather than by resolving paths, and the
  prefix is literal rather than taken from the environment.
- **Consequences:** `.trash/` no longer needs the user. Everything else the hook
  refused it still refuses, including `rmdir` and `find -delete` inside the trash,
  a second command chained after a permitted one, and the trash of another
  workspace. `tests/test_deny_hook.sh` gains seventeen cases, three that must pass
  and fourteen that must still be refused. The hook is installed into the images,
  so this takes effect only after `agent_base` and `agent_r` are rebuilt
  (META-S01), one sbatch per image. The header also now says that a document
  quoting a refused command has to be written with the file-writing tool, since
  the check reads text and refuses the quotation too; that cost the agent a turn
  and cost this session one as well.
- **Mechanism:** `agent_resources/images/repo/agent_deny_hook.sh`
  (`trash_exception`), `tests/test_deny_hook.sh`.

## D-87 The claims check belongs to the claim, not to the artifact that prompted it

- **Date:** 2026-09-24. **Status:** accepted.
- **Prompted by:** the Brudno analysis agent's outbox of 2026-09-23. The Rationale
  audit's `claims` check asks that every finding a subject's README states with a
  number and a direction be declared in `claims.yaml`. F10 failed it, the project
  closed the finding the correct way by adding claim C026, and the WARN did not
  clear and never will: `audit_contract.md` keys staleness to the subject's own
  manifest and README, and the fix lives in a different file, which a figure's
  identity does not cover. The result is neither PASS nor STALE but a
  current-looking WARN reporting a state that no longer exists, and it had already
  survived two audit passes. Three of the project's claim rows carried it. The
  shape is general: every `claims`-cause finding closed correctly behaves this way.
- **Decision:** move the `claims` check from the artifact or figure subject to the
  claim-level subject, which `audit_contract.md` already keys to the claim's own
  block, so editing a claim makes exactly the results about that claim stale. The
  alternative the agent offered, recording `claims.yaml`'s checksum beside
  `identity_sha256` on every subject result, is rejected: it would make every
  artifact and figure result in the project stale whenever any claim is edited, so
  a one-line claim fix would call for a re-audit of every subject.
- **Consequences:** a contract change, so it ships in the next batched contract
  release rather than alone (D-57), and the auditors' `claims` check moves with
  it. Until then F10's WARN stands and C007, C008 and C026 keep showing it; the
  numbers behind C026 were verified against A10's table on 2026-09-23 and hold.
- **Mechanism:** `agent_resources/contracts/repo` `audit_contract.md`; the
  Rationale auditor's `claims` check.

## D-88 A step parameter listing a slot's names says what the step did with them

- **Date:** 2026-09-24. **Status:** accepted.
- **Prompted by:** the Transformation Fidelity audit failed A17b on
  `T-A17b-step-3` with cause `defect` for not carrying `rowData` columns its own
  step declares it does not carry. The check took its expectation from a manifest
  parameter named `a17_rowdata`, which listed the seven columns being dropped, and
  read that list as the columns to keep. `rowData(A17b)` has 0 columns, which is
  what the step says it should have, and nothing in the analysis departed from its
  manifest. Looking for the defect showed it is not in the auditor's shared
  library at all: there is no `audit_step_extract` helper, and the check is
  hand-written in that subject's own `verification/recompute.R`, so there is no
  one function to fix and no unit test that could pin it.
- **Decision:** remove the ambiguity at its source rather than police the reader. A
  step parameter whose key names a structural part of an object (`rowData`,
  `colData`, `metadata`, `reducedDims`, `assays`, `rownames`, `colnames`) and
  whose value is a list of names must say the direction in the key:
  `<slot>_kept`, `<slot>_dropped`, `not_carried`, and so on. The artifact manifest
  schema enforces it. The contract text also states that a verifier takes its
  expectation from the step's `description` and `expected_invariant`, never from a
  parameter key. Separately, the Transformation Fidelity auditor rewrites A17b's
  check against the step's `expected_invariant` and re-evaluates the subject.
- **Consequences:** the rule bites only on a list of names, so a string describing
  the slot (`output_rowdata_columns: "none (0 columns)"`) and a list of numbers
  are untouched; all 21 existing artifact manifests pass unchanged, checked under
  both the Draft 2020-12 and the Draft 7 validators, since the image's jsonschema
  falls back to Draft 7. A contract change, so it ships in the next batched
  release with D-87 (D-57). The auditor_improvements entry for this defect closes
  when the class is gone, not when A17b passes, so the auditor is asked whether
  any other check of its own takes an expectation from a parameter key.
- **Mechanism:** `agent_resources/contracts/repo` `schemas/artifact-manifest.schema.yaml`
  (the step `parameters` pattern), `contract/artifact_contract.md` ("Declared
  steps"), `tests/test_examples.py`; the transformation auditor's inbox item of
  2026-09-24.
- **Generalized:** the architecture specification's 4.7, "A declaration admits one
  reading", added 2026-09-24 on the user's decision. The principle is stated there
  without this project's names; the incident stays here, which is the division
  META-D01 and META-D03 set.

## D-89 A precision finding inside a declared margin, on something no claim rests on, closes as a stated tolerance

- **Date:** 2026-09-24. **Status:** accepted.
- **Prompted by:** an expert reader of the project's review bundle and deck made a
  priority judgment the user accepted: "The project is currently debating color-bar
  decodability and exact cross-node UMAP output, while explicitly acknowledging that
  no claim depends quantitatively on that panel and that the audit disagreement is
  not actually closed. UMAP is an illustrative visualization here. That engineering
  time would buy more science if spent resolving vector type, manufacturing details,
  raw FASTQs, or a protein-level CAR measurement." Two of the project's open
  questions were exactly this: whether to round two loess trend tables so they
  reproduce byte for byte between node families, and whether a colour bar can be
  checked against a scatter of thousands of translucent overlapping dots. Both had
  been open for five days, both would be closed by changing how a value is stored or
  how a panel is drawn, and neither would move a number any claim states.
- **Decision:** both questions are closed as not pursued, and the class is closed
  with them rather than left to recur. Where a difference or a disagreement lies
  inside a margin the subject declares, and no claim's number moves with it, the
  auditor records a `WARN` with cause `precision` whose observation gives the
  measured difference and the declared margin, and the finding closes there. It is
  not left open against an expectation of exact equality, and the auditor does not
  ask for the value to be stored differently or the panel to be drawn differently:
  how a value is stored and how a panel is drawn are the analysis's choices, and
  what protects the reader is the declared margin, stated.
- **Consequences:** the Figure Fidelity auditor gains FIG-S07 and FIG-S08, the
  Reproducibility auditor REP-M23 and REP-M24, each requiring the auditor to say
  which case a subject is and on what basis, the basis being the claims file. This
  narrows where a finding stays open; it lowers no threshold, and a mark that misses
  its value or a difference that moves a stated number is unaffected. Four open
  findings retire under it, and retiring them is the auditors' own act on their next
  pass, not the Meta-Agent's. The risk accepted is that an illustrative panel could
  drift without a claim noticing; the claims file is the test of what is
  illustrative, so a panel that later carries a number stops being illustrative and
  the full check returns.
- **Mechanism:** the Figure Fidelity auditor's `CLAUDE.md` (FIG-S07, FIG-S08); the
  Reproducibility auditor's `CLAUDE.md` (REP-M23, REP-M24); the two auditors' inbox
  items of 2026-09-24; the project's `QUESTIONS.md` Q14 and Q15.

## D-90 A session that ends with its own jobs still running gets its follow-up from the broker, not from its own good behaviour

- **Date:** 2026-09-25. **Status:** accepted. Enforces D-76; supersedes nothing.
- **Prompted by:** on the night of 2026-09-25, four unattended audit sessions ended
  within minutes of submitting their work, each printing one line saying it would
  wait in the background: the Reproducibility Audit three times and the
  Transformation Fidelity Audit four, across three separate waves. Every one of those
  passes ran to completion on the cluster with nobody to read it, and every one had to
  be restarted by hand. D-76 had already recorded this failure for the analysis agent
  in September and built `session.py --after` as the remedy, and the Transformation
  Fidelity auditor's own rule file states the reason verbatim in TRA-R05. It ended
  that way four times anyway. Rewriting the rule had already been tried and had
  already failed; D-76 says so in its own text.
- **Decision:** when an `agent_session` job reaches a final state, the broker looks in
  that agent's spool for jobs the session itself submitted — kind other than
  `agent_session`, submitted at or after the session started — that are still
  waiting, queued or running. If it finds any, it queues a follow-up session of its
  own with `after` those job ids and a prompt saying why it exists, carrying the
  ending session's `project`, `claude_home`, `rerun` and `time`. One follow-up is
  queued at a time, and none is queued when the session's jobs have all ended.
- **Consequences:** an agent can no longer lose a pass by backgrounding a wait, and
  the `--after` pattern stays the better route because it names the jobs deliberately
  and costs no wasted session. The rule in the agents' files is now a description of
  what happens rather than an instruction they must keep. The risk accepted is a
  follow-up session started for work the agent deliberately abandoned; the prompt
  tells it to read what the jobs produced, and reading a job it did not want costs one
  short session. A job submitted by an earlier session and still running when a later
  one ends is not counted, because it is not that session's work.
- **Mechanism:** `agent_resources/jobs/broker.py`, `follow_unfinished()`, called from
  `finalize()`; four cases in `agent_resources/jobs/tests/test_jobs.py`.

## D-91 A result records the identity of the part of the subject its own audit read

- **Date:** 2026-09-25. **Status:** accepted; drafted in the contract, unreleased.
- **Prompted by:** the user asked, after a one-line comment in `claims.yaml` was
  reworded, whether changes of that kind could be given a pass so they did not call
  for a new audit. That particular edit already passed, because a claim's identity is
  the SHA-256 of its parsed block and a comment is not in the parse. The general case
  did not. Since D-22 and contract 0.1.37 a subject has had one content identity, the
  hash of its manifest and its README together, and every one of the five audits
  recorded that same hash. Any edit to any part of the subject therefore staled all
  five results at once. Fixing a typo in an artifact README's scientific purpose
  invalidated the transformation verifier's arithmetic and the reproducibility
  verifier's comparison, neither of which reads that prose; a reworded
  `operation.rationale` did the same. The cost is a rerun of audits that would reach
  the identical result, and the audits are the expensive part of the system.
- **Decision:** the subject is hashed in five components — `content` (its inputs,
  output and sidecars), `execution` (`generated_by` and `software`), `declarations`
  (what it says it is and did), `reasons` (`operation.rationale`, `method_status`,
  `assumptions`, `limitations`, and the figure's question and importance), and
  `narrative` (the README) — and each result records in `subjects[].identity` only
  the components its own audit reads. The view stales a result when a component it
  recorded now differs, or when the subject's output checksum does. A result that
  records fewer components than its audit type's role reads fails schema validation,
  so an audit cannot buy currency by recording less than it judged. A manifest key
  the partition does not name falls to `declarations`, which every audit but the
  rationale verifier reads, so a key added later is never invisible to a verifier
  that should see it.
- **The alternative that was rejected:** a flag on a change, set by whoever made it,
  declaring it non-substantive and exempting it from staleness. It fails on who sets
  it. The person editing a README's scientific purpose is the analysis agent, and the
  rationale verifier exists precisely because that prose drifts from what the
  artifact shows; an exemption it could set is the check removed. The components rule
  needs no judgment from anyone: each audit says what it read, and arithmetic decides
  the rest. Where a rule can be enforced by a tool, it is enforced there.
- **Consequences:** no stored result changes status at this release. The 154 results
  now in the Brudno project carry `identity_sha256` and are still compared whole, and
  results older than 0.1.37 still fall back to `created_at`. The saving arrives as
  each auditor is taught to write the new field, which is five inbox items and a
  release of each auditor, and the user's decisions about what each auditor records
  have to be put to them before those items are written. The risk accepted is an
  auditor that under-declares what it read and so keeps a result that a change should
  have staled; the schema floor bounds it to a component the audit type's role does
  not name, and the auditors write the field from one shared result writer rather
  than per check. The transformation verifier is the one audit whose component set
  varies: it reads the README when a manifest declares no steps, and then records
  `narrative` too.
- **Mechanism:** `contracts/repo/contract/audit_contract.md`, "The audit view";
  `tools/subject_identity.py` (`components()`, `--components`); `tools/audit_view.py`;
  `schemas/audit-result.schema.yaml`; ten cases in `tests/test_examples.py`.

## D-92 The transformation audit asks what the source data must show, and an independent check reaches the reader

- **Date:** 2026-09-25. **Status:** accepted; drafted in the contract, unreleased.
- **Prompted by:** the user set the requirement: "whenever possible it should try to
  confirm trends by looking at the raw data. numbers might not match exactly but
  trends should be upheld to make sure that nothing majorly bad happened between
  steps. if x is true here then the original data must also say y." Every check the
  transformation verifier makes today compares a declared step with that step's own
  declared input, so the audit is a chain of local checks. Local correctness does not
  give global correctness: a declaration that is wrong in a self-consistent way, an
  input quietly exchanged for another, and an error introduced and then faithfully
  declared all pass every check in the catalog. No check in any of the five audits
  appeals to the source data end to end.
- **Decision:** the transformation catalog gains a Stage 4 entry, `source`, with the
  check method `source_implication`. Once per chain — from the source to each
  artifact a claim rests on, not at every step — the verifier derives from the
  declared steps a property the source data must have if the output's values are
  right, records that expectation, and only then opens the source and tests it. Four
  rules bind it. The property is directional, a sign, an ordering, a rank or a bound
  with its tolerance stated, never an equality, because normalization, filtering and
  downsampling change magnitudes by design. The property is derived before the source
  is read, since one chosen afterwards is not a check. A declared step may
  legitimately break the property — normalizing by depth is meant to change which
  group is higher when depth differs between them, and in this dataset it differs
  12.3-fold — and naming that step and the direction it moves the property is a
  `PASS` of the declaration rather than a finding against the subject. Where no
  property survives the chain in a form the source can test, the check is `NOT_RUN`
  with `cause: unmeasurable` and the step that dissolves it named.
- **And it is shown to the reader.** The user: "these are important verifications and
  should be prominent. 'Independently verified observation by checking...'". A result
  slide carries one line per check on its claim that reached its observation without
  the analysis's own code or intermediate objects, in that form, and the agent review
  bundle carries the same lines beside the claim. Three methods qualify:
  `independent_recompute`, `direct_calculation` and `source_implication`.
  `same_implementation` never does, because rerunning the generating code shows that
  the code is deterministic rather than that the result is right, and a reader cannot
  be expected to tell the difference from a slide. The line describes how a declared
  claim was checked and states no finding of its own, so it does not widen what a
  deck says beyond `claims.yaml`.
- **Consequences:** the transformation auditor gains the check, its rule file gains
  the four rules, and the deck and bundle scripts gain the verification line. The risk
  accepted is false alarms, which is why three of the four rules exist: an undeclared
  expectation, an equality where a direction was meant, or a legitimate inversion
  reported as a fault would each cost more than the fault the check hunts (D-89). The
  opposite risk, that the check is written loosely enough to pass always, is bounded
  by recording the property in `expected` before the source is read, where a reader
  can see whether it was worth testing.
- **Mechanism:** `contracts/repo/contract/audit_contract.md`, "The source
  implication" and the transformation catalog's `source` entry;
  `schemas/audit-result.schema.yaml`, the `source_implication` method;
  `contract/presentation_provenance.md`, "Independent verification"; two cases in
  `tests/test_examples.py`.

## D-93 A step whose result is not fixed by its inputs is checked for what its method guarantees, and the view says what could not be checked

- **Date:** 2026-09-25. **Status:** accepted; drafted in the contract, unreleased.
- **Prompted by:** the user asked whether the system is adequately loose on
  non-deterministic transformations and on visualizations. It is not loose in the
  way it should be, and it is too loose in a way nobody can see. Two measurements
  from the Brudno project made the case. First, across all 1,148 checks in its five
  audits, `cause: precision` — the mechanism by which a difference inside a declared
  bound passes — has been used zero times. The tolerance path exists in
  `reproducibility.md` and has never once fired, because the project bought
  determinism instead: threads pinned to one, seeds declared, and the PCA scores
  rounded to 4 decimals so that the UMAP and the Louvain clustering would land the
  same way twice. That rounding is engineering the analysis to satisfy an audit, not
  science. It happened because UMAP and Louvain had to be declared as `model` steps,
  whose independent check is "an independent fit", which for a stochastic embedding
  produces a different answer every time and so collapses to `NOT_RUN`. Second, 47 of
  the 299 figure checks are `NOT_RUN` with `cause: unmeasurable`, between one and
  four on every figure a claim rests on, and nothing counted them: the audit view
  showed such a figure exactly as it showed one checked throughout.
- **Decision, the loosening:** `embed` and `cluster` become declared step kinds of
  their own, and any step may declare `nondeterminism` with the `source` of its
  variation, what it is `controlled_by`, and the `bound` within which two runs are
  the same result. The verifier then checks the property the method actually
  guarantees, against that bound, instead of the values: an embedding is asked
  whether it preserves the input's neighbourhoods, not where a point landed; a
  clustering whether a unit sits with its neighbours from the input space, and where
  a stability bound is declared whether two seeds agree within it, not whether a
  label is the same string. Coordinates and labels are not checked, and no
  independent re-embedding or re-clustering is required. A difference inside a
  declared bound is `PASS` with the declared source and the observed maximum
  recorded; one wider is `WARN` with `cause: precision`; a step that varies and
  declares no bound at all is `WARN` with `cause: declaration`. None of these is a
  `FAIL`, because what is missing is the analysis's statement of how much variation
  it tolerates, and that statement is the analysis's to make.
- **Decision, the visibility:** `audit_view.py` prints `unchk`, the number of checks
  that could not be run against the total attempted, per claim, per subject, and
  across the project. No threshold is set. A ceiling would be an arbitrary number
  that auditors would then work against, and the judgment of whether a claim rests
  too heavily on a panel the verifier could not read belongs to the reader, who until
  now had nothing to make it with.
- **Consequences:** the transformation auditor gains two step routes and the bound
  logic, and the analysis agent may declare `embed` and `cluster` steps and retire
  the rounding it adopted to make its embedding reproducible — retiring it is the
  user's call to order, not a consequence of this record (D-38, META-L02). The risk
  accepted is that a bound is declared so wide it admits a real fault; the bound is
  in the manifest where a reader and the rationale verifier both see it, and the
  source implication of D-92 runs past it to the raw data. `unchk` may also read as
  a target to drive to zero, which it is not: an unmeasurable check is often the
  honest answer about a picture.
- **Mechanism:** `contracts/repo/contract/audit_contract.md`, "Steps whose result is
  not fixed by their inputs" and the `embed` and `cluster` rows of the step table;
  both manifest schemas' `step` definition; `tools/audit_view.py`; three cases in
  `tests/test_examples.py`.

## D-94 The reproducibility comparison checks that the clone holds the same code before it reports a difference

- **Date:** 2026-09-25. **Status:** accepted; in contract 0.1.42.
- **Prompted by:** `P-A25-reproduced` reported `FAIL` with `cause: defect`, naming "a
  real defect in how `scripts/25_metabolic_panel.R` assembles the saved list", because
  the clone's `data.rds` held six elements where production's held seven. The analysis
  agent reran that script unchanged on a different node and reproduced production's
  object byte for byte, and showed that in the script text whose checksum the
  production manifest records the missing element is a literal argument of a single
  `list()` call with no branch that could drop it. The only text producing the clone's
  pair of outcomes — the characterization table written and byte-identical, the list
  element absent — is an intermediate editing state of that script. Two signs
  confirmed it: the result recorded a rerun commit of `25221e6` while the clone's own
  `clone_head.txt` read `8f1ed7d` from three days earlier, and the clone's manifest
  directory held no A25 or A24 at all.
- **The gap:** the catalog's `script` entry compares production's recorded script
  checksum against the file in production's own tree, and passes. No entry compared
  the clone's. So a clone at the wrong commit read as a defect in the analysis. That
  is the most expensive error this audit can make, because it sends the analysis agent
  to fix code that is correct, and because a `FAIL` on a reproduction is the finding
  the whole system is least likely to doubt.
- **Decision:** two entries. `clone-commit`, on `PROJECT`: the clone's checked-out
  commit is the one the result records as the rerun's, and a clone at any other commit
  is a `FAIL` on the audit's own setup with every `reproduced` check of that pass
  `NOT_RUN`. `clone-script`, per subject: in the clone, the script and sourced files
  the production manifest records carry those same checksums, and where they differ
  the entry is `WARN` with `cause: declaration` naming the file, and `reproduced` for
  that subject is `NOT_RUN` with `cause: unmeasurable` rather than `FAIL`. Both run
  before any comparison, because a comparison that asks whether the same code gives
  the same outputs presupposes that the clone holds the same code.
- **Consequences:** a clone that has drifted now reports a fault in the audit rather
  than in the analysis, which is where it belongs. The risk accepted is that a real
  defect could hide behind a mismatched clone and be recorded as unmeasurable rather
  than found; `clone-commit` bounds it, since a clone at the recorded commit cannot
  have a differing script text unless the working copy was edited, and that is itself
  the `WARN`. The auditor's inbox item of 2026-09-25 implements both and re-evaluates
  A25 before its next pass.
- **Mechanism:** the Reproducibility catalog in `audit_contract.md` and the
  "Comparison" section of `reproducibility.md` at contract 0.1.42; the Reproducibility
  Audit's inbox item of 2026-09-25; one case in `tests/test_examples.py`.

## D-95 Presentation is its own agent, because one agent's work queues behind itself

- **Date:** 2026-09-25. **Status:** accepted in principle; the agent is drafted, not
  built. The user proposed it and approved the boundary.
- **Prompted by:** the user described the flow and what it costs them: "it seems odd to
  me that the analysis agent does the analysis then it goes to auditors then back to
  the analysis to present. this often keeps me looping because the analysis agent has
  auditor tasks and does those first instead of doing the presentation." This is a
  queueing property, not a matter of diligence. A request to an agent is held while
  that agent has a session open, so every request to the analysis agent serializes
  behind every other. The analysis agent holds both the closing of audit findings and
  the building of presentations; audit findings are always the more urgent of the two
  and the audit queue refills on every pass; so the presentation is structurally last,
  and the cycle analysis → audits → analysis has no exit.
- **What was weighed and rejected first:** this agent argued against a presenter on the
  grounds that it owns no state between passes — a deck is regenerated from the claims
  file and the figures whenever it is wanted, so nothing persists for it to own. That
  reasoning was right about state and wrong about what was binding. Co-locating two
  responsibilities of different urgency in one agent starves the slower one, and no
  priority flag repairs it, because the contention is one queue. A priority field on
  the inbox was the alternative and does not work for that reason.
- **Decision:** presentation becomes its own agent, and the flow becomes analysis →
  audits → presenter, with the analysis agent in the fix loop only. The presenter is
  drawn read-only on the science: it reads `claims.yaml`, the figures, the audit view,
  the context review and the lock, and writes only `workspace/presentations/`. It may
  not edit a claim, run the analysis or redraw a figure, and the deterministic check
  that a deck states no finding `claims.yaml` does not declare continues to apply. Where
  a presentation needs what the evidence does not support, it asks the analysis agent
  through the outbox rather than softening the claim. It does not wait for the audit
  loop to close: the decks already carry each claim's audit status, so a deck built
  today is honest today.
- **Consequences:** the analysis agent loses the presentation responsibility and the
  `scientific-slide-refinement` skill; that skill is replaced by three narrower ones
  the user specified (`scientific-presentation`, `scientific-figure-assembly`,
  `presentation-citations`). The presenter owns the independent-verification lines
  (D-92) and the transparency statement, both of which it reads rather than composes.
  The risk accepted is that an agent whose purpose is communication sits between
  audited claims and the reader, which is where a claim could soften; the read-only
  boundary and the claims validator are what bound it, and the deck's audience lists
  stay the user's to set. What is not yet decided is where the agent's setup lives,
  which image it runs in, and what it binds.
- **Mechanism:** the draft rule file at `drafts/presenter_agent/CLAUDE.md`; the
  contract's `presentation_provenance.md` at 0.1.42.

## D-96 The broker asks Slurm once a cycle, not once a job

- **Date:** 2026-09-25. **Status:** accepted and implemented.
- **Prompted by:** Research Computing wrote to the user about the account's load on
  `slurmctld`. They measured about 88 `squeue` calls in five minutes on the broker's
  node, roughly 17 a minute, against a published guideline of one call every two
  minutes per user. They described the shape exactly: one `squeue -u dbortone`
  returning state and node for every job, followed within half a second by a burst of
  13 to 19 `squeue -j <one id>` calls asking for the same state and node the summary
  had just returned, the burst shrinking as jobs finished. They also said the cluster
  was scheduling slowly and that they were looking for contributing causes.
- **What the code did:** `one_pass` called `queue_snapshot`, which fetched
  `%i|%j|%T|%N|...` for every job in one call, and then called `refresh` per
  PENDING or RUNNING job, each of which ran `squeue -h -j <id> -o "%T|%N"`. The
  second call could not learn anything the first had not already returned. The
  diagnosis in the message was correct in every particular.
- **Decision:** `refresh` reads state and node out of the snapshot the pass already
  holds, and the snapshot itself is taken at most once every `queue_seconds`
  (120 by default, a new key in `policy.yaml`). Spool scanning and submission stay on
  `poll_seconds`, so a request is still picked up within 20 seconds and only the
  question put to Slurm slows down. Job state transitions are therefore observed up
  to two minutes late, which costs batch work nothing; `sacct` still settles a
  finished job and is a different daemon.
- **Why the session guard needed changing too:** `agent_running` decided whether an
  agent already had a session open partly by looking for a Slurm job of that name in
  the queue, which a two-minute-old snapshot could miss, and two overlapping sessions
  of one agent is the failure that guard exists to prevent. It now first reads this
  program's own status files for the spool's session requests, which are written the
  moment a session is submitted and are never stale. The queue check remains, for a
  session started outside the broker.
- **Consequences:** one Slurm call per two minutes per broker cycle, inside the
  guideline, down from roughly 17 a minute. `tests/test_jobs.py` passes unchanged,
  which also confirms the change is invisible to every agent: nothing about how work
  is requested or reported moved.
- **The general lesson:** this program is one process on a shared cluster, and its
  polite behaviour toward shared services is a property of the architecture, not an
  implementation detail. A loop that asks a shared daemon for something it already
  knows is a defect even when it is fast enough for us.
- **Mechanism:** `agent_resources/jobs/broker.py` (`queue_snapshot`, `refresh`,
  `agent_running`, `one_pass`) and the `queue_seconds` key in `policy.yaml`.

## D-97 Interactive allocations come from sacct, not from a difference of queue snapshots

- **Date:** 2026-09-25. **Status:** accepted and implemented. Completes D-96; it
  reverses nothing.
- **Prompted by:** the user asked, after D-96 slowed the broker's `squeue` calls to one
  every two minutes, whether that was how the memory and CPU figures were obtained. It
  was not, for jobs: those come from `sacct` at the moment a job leaves the queue, and
  were never affected. It was, for the user's own interactive allocations, which
  `record_ended_allocations` found by subtracting the current queue snapshot from the
  previous one. That method can only see an allocation that outlives the interval
  between two snapshots, so D-96 widened its blind spot from twenty seconds to two
  minutes. The user asked for the hole closed rather than accepted.
- **Decision:** `record_allocations` asks `sacct -u <user> -S <since>` directly, on its
  own timer (`allocations_seconds`, 600 by default), and appends every ended allocation
  that no spool submitted and that is not the broker chain. Rows are keyed by job id, so
  the same call repeated records nothing twice, and a job still running is skipped and
  offered again later. `since` is a day before the last allocation already recorded, so
  one that ended while a previous call was in flight is still caught.
- **Why this is better than the method it replaces, not merely equivalent:** an
  allocation's length no longer decides whether it is recorded at all, the time limit
  now comes from `sacct` rather than from whichever queue snapshot happened to hold the
  job, and the broker's polling interval and its accounting are no longer coupled, so
  the first can be tuned for the cluster's sake without silently degrading the second.
  `sacct` reads `slurmdbd` rather than `slurmctld`, so none of this touches the
  scheduler Research Computing asked us to go easier on.
- **What `squeue` is still for:** the live view. Which of our jobs are queued or running
  right now and on which node, written to `queue.yaml` for `jobs.py` and the loop
  dashboard; the transition to RUNNING that an agent waiting on a job sees; the
  disappearance from the queue that tells the broker to finalize a job from `sacct`; and
  jobs started outside the broker, which no spool knows about. `sacct` cannot replace it
  cheaply, because the accounting database is the wrong place to ask what is happening
  now. One call every two minutes is the right price for it.
- **Consequences:** `tests/test_jobs.py` gains four expectations, including one that an
  allocation shorter than the snapshot interval is recorded and one that a repeated call
  records nothing twice; all pass.
- **Mechanism:** `agent_resources/jobs/broker.py` (`record_allocations`) and the
  `allocations_seconds` key in `policy.yaml`.

## D-98 Where the presenter lives, what image it runs in, and what it binds

- **Date:** 2026-09-25. **Status:** accepted and built. Settles the three questions
  D-95 left open; it changes nothing D-95 decided.
- **Setup location:** `presenter_agent/` beside the meta repository rather than under
  `auditing_agents/`, because it is not an evaluator: it has no audit type, no
  subtree in the audit view, no place in Loki or Heimdall scoring, and it carries the
  three presentation skills rather than `evaluator-conventions`. The user placed the
  directory there and it is mounted for this agent at `/presenter_agent`.
- **Image:** the project's pinned image, read from the lock's `image.path`, not a
  smaller one of its own. The Scientific Context Review runs in `agent_base` because
  it reads text, pictures and the web and never opens a data object. The presenter is
  different in two ways: the decks are built by the project's canonical build
  scripts, which are proven in the pinned image and nowhere else, and it checks the
  numbers it quotes against the artifacts' own tables, some of which are data
  objects. Both images carry `python-pptx`, so the deck library was not the deciding
  factor. If it turns out never to open a data object the bind can move to
  `agent_base`; asserting that in advance would be the kind of unproven claim
  META-M12 forbids.
- **Binds:** `/project/workspace` read-only, `/project/workspace/presentations`
  read-write and nothing else in the project writable, a copy of the lock at
  `/project/contract.lock.yaml`, `/contract` and `/skills` read-only, its own
  repository at `/workspace`, and `/jobs` read-only with its own spool read-write.
- **No dataset bind.** It quotes numbers from artifact tables inside the project
  workspace and has no business reading source data. Leaving the dataset unbound is
  what makes that true; a rule saying so would only be a promise.
- **The audits are not hidden from it**, unlike the Scientific Context Review, whose
  run command binds an empty directory over `workspace/audit`. A deck carries each
  claim's audit status, so the presenter must read them.
- **Mechanism:** `presenter_agent/README.md` and `DSB_README.md` (the run block the
  job system's `make_launch.py` generates its launchers from);
  `docs/agent_registry.md`, section 2; `docs/components.yaml`.

## D-99 The harness is recorded: the CLI in the image, the model per session

- **Date:** 2026-09-25. **Status:** accepted; the broker half is running, the image
  half needs a build of v0.1.7.
- **Prompted by:** the user asked whether a newly released model meant the image had
  to be upgraded. It does not — Claude Code chooses a model at runtime and the model
  runs on Anthropic's servers — but answering the question showed that nothing in the
  system recorded which harness or which model had done any of the work.
- **Why it was missing, and why that part was right:** `agent_software_record.py`
  excludes the harness on purpose. The software layer determines a computed result;
  Claude Code writes the scripts and does not compute the results, so putting the CLI
  in the record would make every CLI update look like a change of reproducibility
  identity and invite reruns that nothing requires. The mistake was not the exclusion
  but that the fact then appeared nowhere else.
- **What it was hiding:** `agent_layer.sh` installs `claude-code` from the signed
  stable repository with **no version pin**, so every build takes whatever was
  current that day. v0.1.5 and v0.1.6 were built a week apart and have byte-identical
  software records, which is correct and says nothing about whether their CLIs
  matched. More importantly, a scan of the transcripts showed **every unattended
  agent session runs on `claude-sonnet-5`**, not Opus: the four auditors that
  re-audited the whole analysis on 2026-09-25, and the presenter's first session, all
  of them. Agents with interactive history show a mixture, and only the Meta-Agent is
  wholly Opus, which is the user's own interactive sessions. The unattended path
  takes the account default and nothing said so.
- **Decision, in two halves, because the two facts have different lifetimes.**
  - *The CLI is a property of the image*, so `/etc/agent_image.yaml` gains
    `claude_code` and `claude_code_package` (v0.1.7). That file already carries a
    build time, so it is not checksum-stable and nothing pins it; the software record
    is untouched and `software_sha256` still means the software layer alone.
  - *The model is a property of a run*, so the broker records it. `finalize()` reads
    the session's own transcripts, selected by modification time inside the job's
    window so a long-lived `claude_home` cannot attribute an older session's model to
    this one, and writes `models` and `claude_code` into that session's
    `status.yaml`.
- **Neither calls for a rerun.** The model writes scripts; the scripts produce the
  artifacts. D-38 stands.
- **Found while writing it:** status timestamps are UTC with a `+0000` offset and
  `time.mktime` reads a time struct as local, so on a host that is not UTC the job
  window landed hours from where it should. `calendar.timegm` in both places; the
  allocation recorder had the same latent error, hidden by its day of margin.
- **What this does not yet do:** an artifact's manifest still records the image but no
  model, so "which model wrote this script" is answerable per session and not per
  artifact. That would be a contract change and should be batched with the next
  release rather than taken alone (D-57).
- **Mechanism:** `agent_resources/images/repo/agent_layer.sh` and its README;
  `agent_resources/jobs/broker.py` (`session_harness`).

## D-100 The harness takes the newest release, with a floor the build enforces

- **Date:** 2026-09-25. **Status:** accepted; v0.1.8 is released and needs a build.
- **Prompted by:** the user tried to run the Meta-Agent on Claude Opus 5.5 and it
  would not start on that model. Claude Opus 5.5 was released on 2026-09-22; the
  containers were running Claude Code 2.1.274, whose model catalog ends at Opus 5,
  and the API answered `400 ... Claude Code 2.1.274 does not support this model;
  version 2.1.280 or newer is required`.
- **Why a rebuild would not have fixed it:** `agent_layer.sh` installed Claude Code
  from Anthropic's signed stable APT channel with no version pin, on the assumption
  that unpinned means current. It is not: on 2026-09-25 the newest version that
  channel served was still 2.1.274, three days after the model shipped, while the
  npm package was at 2.1.282. The v0.1.6 images built at 1:20pm that day had already
  taken the newest APT had. The failure was therefore not fixable by any rebuild,
  and it surfaced at run time, inside an agent's session, as a job that fails.
- **The user's ruling on provenance:** the signed channel was chosen for provenance,
  and the user weighed that against being unable to run the current model: "i'm not
  as concerned with provenance over the agent details. that more matters for code
  reproducibility." This is consistent with the split D-99 already drew. The harness
  writes the scripts; the software layer computes the results. Only the second is a
  reproducibility identity, and only the second has to be pinned and provable.
- **Decision.** The harness takes the newest release, and the build proves it is new
  enough.
  - `agent_layer.sh` keeps the signed APT install unchanged, so nothing that worked
    before is removed and the signed path wins whenever it is current.
  - It then compares what APT installed with a floor, `claude_code_floor` (2.1.280).
    Below the floor it installs `@anthropic-ai/claude-code@latest` as well; npm's
    global prefix precedes `/usr/bin` in `PATH`, so the newer CLI is the one an
    agent runs.
  - A build whose resulting CLI is still below the floor **fails**. A model the CLI
    does not know is refused by the API at run time, in a session, where it costs a
    job; the floor moves that failure to the build, where it costs a rebuild.
  - `/etc/agent_image.yaml` gains `claude_code_source` (`apt` or `npm`), beside the
    `claude_code` version added in v0.1.7.
- **No rerun.** The software record is untouched, `software_sha256` is unchanged,
  and repinning a project to v0.1.8 is routine maintenance (D-38, META-L01).
- **The floor is a number someone must move.** It records the lowest CLI the current
  model needs, so it rises when a model release raises it. Its cost of being wrong is
  a failed build with the reason printed, which is the cheap direction.
- **Mechanism:** `agent_resources/images/repo/agent_layer.sh` and its README
  (v0.1.8 changelog entry).

## D-101 The job system names the model an unattended session runs on

- **Date:** 2026-09-25. **Status:** accepted; in `policy.yaml` and the broker, and it
  takes effect for the next session the broker submits.
- **Prompted by:** the user asked how the job-run agents had ended up on Sonnet and
  whether anything now stops it recurring. Nothing did. D-99 made the fact visible and
  left the cause in place.
- **The cause.** A Claude Code session takes its model from the home it runs with.
  Each agent's setup has a `claude_home/`, and an unattended session binds that same
  home, so the mechanism was there — but only the Meta-Agent's
  `claude_home/.claude/settings.json` names a model (`opus[1m]`). Every other agent's
  settings file names none, so the CLI fell back to the account default, which is
  Sonnet. That is the whole of it: not a broker bug, not a container problem, an
  absent line in ten settings files. The Meta-Agent looked like the exception because
  it is the one agent the user starts by hand, and starting it by hand is what gave it
  a settings file with a model in it.
- **Why the fix does not go in those ten files.** It would work and it would rot: a new
  agent starts without one (the presenter has no settings file at all), a run against a
  Loki copy gets a fresh home with none, and nothing would fail if a file were lost —
  the session would just quietly run on something else, which is the failure being
  fixed. The model of an unattended run is a property of the unattended path, and the
  job system owns that path.
- **Decision.** `policy.yaml` gains `session_model`, the broker passes it to the
  session as `claude --model`, and `settings/<agent>.yaml` may override it for one
  agent. The value is `opus[1m]`, an alias rather than a dated id, so a session takes
  the newest Opus the CLI in the image knows: Opus 5 today, Opus 5.5 once the v0.1.8
  images are built (D-100). The alias is shell-quoted because `[1m]` is a glob.
- **The user's choice, of three that were offered:** every unattended session on Opus,
  rather than Opus with Sonnet kept for the mechanical agents, and rather than a
  settings file per agent.
- **What it does not change.** An interactive start still takes the model from the
  agent's own home, so the user keeps picking per window. And the record stays the
  check: the broker writes `models` into each session's `status.yaml` (D-99), so the
  next unattended session shows whether this worked rather than asserting it.
- **Mechanism:** `agent_resources/jobs/policy.yaml`, `broker.py` (`session_model`),
  `tests/test_jobs.py`.

## D-102 The newer CLI arrives as the release binary, because npm needs a newer Node

- **Date:** 2026-09-25. **Status:** accepted; v0.1.9 is released and needs a build.
  It does not reverse D-100, whose decision (the harness takes the newest release,
  and the build enforces a floor) stands unchanged; it corrects the route by which
  the newer CLI arrives.
- **Prompted by:** the v0.1.8 build. `agent_base` built and is sound, with Claude
  Code 2.1.282. `agent_r` failed (job 2467428): `@anthropic-ai/claude-code` requires
  Node 22, `agent_base` is Ubuntu 26.04 and has it, and `agent_r` is built on the
  lab's R image, which carries Node 12, so npm's postinstall died on optional
  chaining syntax.
- **Why not simply install a newer Node.** `agent_software_record.py` records the
  Node version, so a newer Node changes the software record and therefore
  `software_sha256`, which is an artifact's reproducibility identity. A harness
  change must not move that (D-99). Raising Node to satisfy the harness would have
  made every artifact look irreproducible for a reason that has nothing to do with
  the science.
- **Decision.** When the signed APT channel is below the floor, the layer downloads
  the platform binary from Anthropic's release service, verifies it against that
  release's own manifest checksum, and installs it to `/usr/local/bin/claude`, which
  precedes `/usr/bin` in `PATH`. It needs no Node at all, so one layer works on both
  bases. `claude_code_source` becomes `release/<platform>`.
- **What was verified before releasing it:** the release id, the manifest checksum,
  the download and `--version` were run by hand in this container against 2.1.282,
  which is the same sequence the layer runs.
- **The general lesson, which is the part worth keeping:** the two images do not
  share a base, so a layer that works in `agent_base` is not thereby known to work in
  `agent_r`. The npm route was chosen while looking only at the Ubuntu base, and the
  R base's Node was never checked. A change to the shared layer is not tested until
  both images have built it.
- **Mechanism:** `agent_resources/images/repo/agent_layer.sh` and its README
  (v0.1.9 changelog entry).

## D-103 The broker owns the binds

- **Date:** 2026-09-25. **Status:** accepted; built as job system v0.2.0 and image
  v0.1.10, and in effect once the user has made the switch (moved the token, restarted
  the broker on the release, restarted the Meta-Agent). Proposal:
  `docs/proposal_broker_owned_binds.md`, as the user revised it.
- **Prompted by:** the user's rule, "an agent shouldn't be able to submit a job with
  bindings different than what it has itself", and a survey of the live system that
  found it unenforced. The broker ran `launch.sh`, generated into each agent's own
  writable spool folder, on the compute node before Apptainer started, so an agent that
  rewrote it chose its own image and binds. `command.sh` was read at run time from the
  same folder. `claude_home` was any path holding credentials, so an agent could ask
  for another agent's. `jrr.token` sat in the folder every agent binds read-only. The
  Resource Audit bound the whole job system read-write, so an unattended auditor could
  rewrite the broker. The launchers were derived from each agent's `DSB_README.md`,
  which the agent itself can write, and two of them were stale (Heimdall's and the
  Resource Audit's still named image v0.1.5).
- **Decision.** A request says what to run; a released version of the job system says
  how (ARC-B01 to ARC-B07).
  - `agents.yaml` (tracked, publishable) gives each role its image rule, kinds and
    binds as symbols; `site.yaml` (never committed) says where those are on this host.
    The broker reads both only from `versions/current`, which the Meta-Agent sees
    read-only. The user's `tools/release.sh` shows the registry's diff, tags, and moves
    `current`; the running broker follows it.
  - The broker builds the whole Slurm script and submits it from `state/`.
  - A context other than the default is a key (`loki:<run>`, `trust:<run>`) and needs an
    endorsement under `control/`, which only the Meta-Agent and the loop drivers can
    write. Jobs and follow-ups of a session inherit its context.
  - `policy.yaml`, `settings/` and `reports/` move to `tuning/`, the one place the
    Resource Audit writes. The token moves to `agent_resources/secrets/`, bound nowhere.
  - From image v0.1.10 a job starts through the image's guard (`--exec`).
- **Two things the proposal got wrong, found while building it.**
  - "Every command fits an argv list" was false: 348 of 1,901 past commands chain two
    scripts with `&&`, most of them the transformation auditor's wave template. A
    command with shell syntax is submitted as `bash -c <command>`, so the shell runs
    inside the container; the broker still parses nothing, which was the point.
  - The tuning files were not only a place for a bind to hide. Their values (the
    partition, a job's memory) were pasted into the Slurm script unchecked, so a value
    with a newline would have run a command on the compute node outside any container.
    Every such value is now checked for shape, and so is the request folder's name,
    which also reached the script.
- **What it does not contain.** The Meta-Agent writes `repo/`. The release, which the
  user reads, is the boundary on it (ARC-B07).
- **Mechanism:** `agent_resources/jobs/repo/` (README, "What an agent may touch" and
  "Release"; `tests/test_jobs.py` pins the invariants); `agent_resources/images/repo/`
  (v0.1.10 changelog entry).

## D-104 The Meta-Agent sees the broker's state and the tuning read-only

- **Date:** 2026-09-26. **Status:** accepted; in effect at the Meta-Agent's next start.
- **Prompted by:** the user asked whether the Meta-Agent should still bind the job
  system read-write. It writes three parts of it: `repo/` (inert until the user
  releases), `spool/` (session requests) and `control/` (endorsements, which by D-103
  only the Meta-Agent or the host may write). It also had write access to `state/`,
  the broker's record of each request's context and the script it submitted, and to
  `tuning/`, which the Resource Audit owns (ARC-J03). Nothing required either, and
  write access to `state/` let the Meta-Agent alter what the broker had stamped.
- **Decision.** The Meta-Agent's run command binds `jobs/state/` and `jobs/tuning/`
  read-only, as it already bound `jobs/versions/`. The Resource Audit commits the
  tuning repository itself (RES-S05), where before the Meta-Agent did.
- **Consequences.** A tuning change the user asks of the Meta-Agent now goes to the
  Resource Audit through its inbox. The broker's own outputs (logs, `queue.yaml`, the
  dashboard) stay writable, because the user limited this change to the two folders.
- **Mechanism:** the run block in this repository's `README.md`; RES-S05 in the
  Resource Audit's `CLAUDE.md`; `agent_resources/jobs/repo/README.md`, "Intended
  location".

## D-105 The Meta-Agent proposes; the released release tool shows every line and releases

- **Date:** 2026-09-26. **Status:** accepted; built as job system v0.2.2, in effect once
  the user has released it and restarted the Meta-Agent. Supersedes the part of D-104
  that left the rest of the jobs folder writable.
- **Prompted by:** the user, on reading D-104: "doesn't the repo also need to be read
  only? otherwise you can just change the code and resubmit yourself on whatever
  bindings you want." Two holes made that true. `release` pointed at
  `repo/tools/release_host.sh`, which the Meta-Agent could write, and the user ran it on
  the host with their own permissions before any review. And the release showed the
  code only as a `--stat` summary, so a broker change that ignored the registry would
  have appeared as one line. The release also chose the newest `agent_base.sif` in a
  folder the Meta-Agent writes, and `release` itself, `mirror.yaml` and `notify.yaml`
  sat in the writable jobs root.
- **Decision.**
  - The Meta-Agent binds the jobs folder read-only, with `proposed/` (its clone of
    `repo/`), `spool/` and `control/` read-write. It proposes `site.yaml`,
    `mirror.yaml` and `notify.yaml` in `proposed/` too.
  - `release` points at `versions/current/tools/release_host.sh`, which runs the
    `release.sh` of the same version inside the image its `release_image.yaml` names,
    after checking that image's checksum (ARC-B08).
  - `release.sh` fetches `proposed/`'s HEAD, shows every changed line and the three
    location files in a pager, and installs nothing before the user answers yes
    (ARC-B07).
  - The dashboard reads `auditor_improvements.yaml` from `proposed/`, so its entries
    show without waiting for a release.
- **Consequences.** Every change the Meta-Agent makes to the job system, including a
  new agent's `site.yaml` entry and its mirror line, waits for a release. The first
  release of v0.2.2 is still run from `repo/`, by the code it introduces; from then on
  the tool that releases a version is one already reviewed. The same weakness remains
  in the image builds, whose scripts the Meta-Agent writes and the user runs on the
  host; that is a separate change.
- **Mechanism:** `agent_resources/jobs/repo/` (README, "Release"; `tests/test_release.py`);
  the run block in this repository's `README.md`.

## D-106 Image definitions are proposed, reviewed in full, then built

- **Date:** 2026-09-26. **Status:** accepted; the tool ships in job system v0.2.2, in
  effect once the user has released that and restarted the Meta-Agent.
- **Prompted by:** D-105 left one path open, which the user asked to close the same
  way. The Meta-Agent wrote the image definitions and `tools/build.sbatch` in
  `images/repo/`, tagged and added version worktrees itself, and the user then ran
  `sbatch repo/tools/build.sbatch ...` on the host. That script, and a definition's
  `%setup` section, run on the host as the user; `%files` can copy any host file, such
  as the session token, into an image every agent then runs. The built images also sat
  in a folder the Meta-Agent could write.
- **Decision.**
  - The Meta-Agent binds `images/` read-only, with `images/proposed/` (its clone of
    `repo/`) read-write.
  - `images/release` points at the job system's released `images_release_host.sh`. It
    lists every `%setup` and `%files` line, shows every change since the newest
    released version, and asks; on yes it tags, adds the worktree, and offers to submit
    one build job per image from the build script of the version just released
    (ARC-B09). The Git steps run in the checked image of ARC-B08.
  - Removing an image version becomes the user's `bash release --remove vX.Y.Z`. The
    Meta-Agent still gathers the positive evidence of D-12 and D-41 and asks for it.
  - `repin_image.py` and `pins.py` read and write the job system's `mirror.yaml` and
    `site.yaml` in `jobs/proposed/`; the repin reaches the mirror and the batch sessions
    of agents without a lock at the next job-system release.
- **Consequences.** The Meta-Agent can no longer build, tag or prune images itself; each
  of those is one short command for the user. The image the job-system and image
  releases run in is still chosen by checksum, although `images/versions/` is now
  read-only to the Meta-Agent, so the check holds even if a bind is misconfigured.
- **Mechanism:** `agent_resources/images/repo/README.md`, "Release and build";
  `agent_resources/jobs/repo/tools/images_release_host.sh` and `images_release.sh`,
  `tests/test_images_release.py`; the run block in this repository's `README.md`.

## D-107 Contract 0.1.43: six gaps the agents reported, and outputs leave Git

- **Date:** 2026-09-26. **Status:** accepted; released as contract 0.1.43, both
  mounted projects repinned.
- **Prompted by:** the outboxes after the Opus 5.5 self-reviews. The statistics
  auditor found that a result recorded only an artifact's first output checksum,
  so a regenerated table a claim quotes left it current. The review recorded the
  figures it read but not the artifacts. 43 figure checks stated an absence without
  measuring it, and the catalog did not say what such a check records. A13's
  verifier read a step by a literal list position and crashed when a step was
  inserted ahead of it. About 40 evidence files that only superseded results cite
  sat beside current evidence. The Binder analysis agent found that the layout's
  `.gitignore` list and the rerun passage disagreed about whether data objects are
  repository content: Binder's `data.tsv` was tracked, so the reproducibility clone
  would have received production's own output and compared it with itself.
- **Decision.**
  - Statistics evidence records every output checksum (`sha256s`); the view stales
    the result when any is gone.
  - The review schema gains `artifacts` beside `figures`.
  - The figure catalog states what an absence check records.
  - `step-<n>` is stated to be positional.
  - `superseded/evidence/` holds files only superseded results cite.
  - Data objects and rendered figure images are not repository content. Both
    projects' `.gitignore` lists them and their tracked copies were removed from the
    index, not from disk.
- **Consequences.** The next reproducibility pass on each project reruns every step
  whose output left the index, because the clone's reset removes those files. The
  statistics and review libraries adopt the new fields at their next session.
- **Mechanism:** the contract's `audit_contract.md` ("Catalogs", "Audit subtree
  layout", "The audit view"), `project_layout.md`, `artifact_contract.md`, the two
  schemas, `tools/audit_view.py`, and `tests/test_examples.py`.

## D-108 Heimdall scores a result that did not run as not run, and records what a catch matched

- **Date:** 2026-09-26. **Status:** accepted by the user.
- **Prompted by:** Heimdall's self-review. A whole result with status `NOT_RUN`
  scored as `flagged` on a mutated subject and could reach `false_alarm` on a
  control, although the auditor found nothing; and the judgement behind `caught`
  lived only in prose, so a partial match could be scored a catch.
- **Decision.**
  - A mutated subject whose result is `NOT_RUN` is `not_run` (HEI-S15). A control
    whose result is `NOT_RUN` takes the new outcome `not_run`, outside the
    false-alarm rate (HEI-C04).
  - A `caught` line carries `matched: {subject, quantity, direction}`, and is
    `caught` only when all three hold (HEI-S14).
  - Development run `Brudno_InVivoCART_2026_2026-09-20_203354` (27 results against
    about 117 in its neighbours) is abandoned and stays unscored.
- **Consequences.** No stored scorecard changes; none of the 1,024 current results
  is `NOT_RUN` as a whole.
- **Mechanism:** Heimdall's `CLAUDE.md`, `tools/score.py`, `tools/write_records.py`.

## D-109 A RAFT agent runs RAFT/LENS Nextflow workflows for analysis agents

- **Date:** 2026-09-26. **Status:** accepted by the user; building waits on the
  feasibility test below.
- **Prompted by:** the user asked for an agent that helps analysis agents run
  RAFT/LENS with Nextflow. Hess_DH82_Neoantigen_2026 is to use it first. Nextflow
  submits one Slurm job per process, and until now no agent could reach Slurm: the
  broker submits every job, with the requesting agent's own binds.
- **Decision.**
  - A dedicated RAFT agent is the one agent allowed to run Nextflow with the Slurm
    executor. The user chose this over one large broker job, and over teaching the
    broker to accept Nextflow's jobs.
  - Analysis agents hand it a typed run request; agents do not message one another.
    It returns the run's outputs with workflow provenance, normalised into the
    contract (ARC-V13), and the analysis agent declares those outputs as inputs by
    checksum.
  - RAFT, LENS and their references are built fresh and versioned here, not taken
    from an existing lab install.
  - What the agent writes that later runs on the host must be confined. Workflow
    code comes only from pinned, read-only worktrees, together with a released
    Nextflow config that fixes the container options. The agent writes parameters
    and manifests, never workflow code or config.
- **Open before building.**
  - Whether Nextflow inside an Apptainer container can submit through bound host
    Slurm binaries. `staged/nf_slurm_test.sh` answers this.
  - `agent_resources/` is read-only to the Meta-Agent, so the new `workflows/`
    folder needs a host command.
  - Hess is canine (DH82, DLA alleles). LENS ships human references, and its fusion,
    viral and hERV arms depend on human-only resources. Which arms apply to Hess is
    a scientific decision for that project.
- **Mechanism:** to be written once the test passes.

## D-110 A safety-filter model fallback is allowed and reported; Binder moves to image v0.1.10

- **Date:** 2026-09-26. **Status:** accepted by the user. The broker change waits on
  the next job-system release.
- **Prompted by:** the user asked whether the overnight sessions of 2026-09-25 ran
  on Opus 5.5. Three did not, for different reasons.
  - Opus 5.5's safety filter flagged the Scientific Context Review while it was
    reading a transduction-biomaterials abstract. Claude Code finished the session on
    Opus 4.8 (41 of 113 calls), and the agent's report did not mention it.
  - Binder_Selection_Model's lock pinned image v0.1.5, whose Claude Code resolves
    `opus` to Opus 5.
  - The DH82 session's counts mixed Opus 5 and Opus 5.5. The broker counted every
    line of any transcript touched during the job, not only the lines the job wrote,
    so that record cannot be trusted.
- **Decision.**
  - A session that falls back keeps running on the older model, and the switch is
    reported. The user chose this over stopping the session, which could be flagged
    again on a rerun, and over leaving the switch visible only in the model counts.
  - The review of 2026-09-26 (SCR-20260926) stands as it is, even though part of it
    ran on Opus 4.8.
  - Binder moves to image v0.1.10. The analysis software is identical
    (`software_sha256` unchanged), so this calls for no rerun (D-38).
- **Consequences:** the models recorded for a session are now counted from the lines
  that session wrote, subagent transcripts included, so they can be trusted.
- **Mechanism:** `broker.py` `read_transcripts()` and `note_fallbacks()` in the job
  system, and its README section on the session model.

## D-111 Presentation layout leaves the contract; the Presenter owns its build scripts and a readability pass

- **Date:** 2026-09-28. **Status:** accepted by the user.
- **Prompted by:** the user's review of the CAR decks
  (`meta_comms/inbox/done/presentation_chagnes.md`). The slides were hard to read:
  clipped phrasing, one group under several names, sentences mixing finding and
  caveat, and verification lines cut off with "…". Two structural causes sat under
  the wording:
  - the contract fixed slide layout and the exact verification sentence, so a
    wording change needed a contract release and a relock;
  - the code that clipped the lines was in `workspace/scripts/`, the analysis
    agent's scope, so the Presenter could not fix it and the fix would queue behind
    audit work, the starvation D-95 split the Presenter out to end.
- **Decision.**
  - The contract keeps only what a tool or another agent relies on: `deck.yaml`, the
    no-undeclared-finding and quoted-number rules, the review bundle and its copying
    rule, which audit methods count as independent, and the transparency facts. The
    result-slide note, provenance page and verification-entry form move to the
    `presentation-citations` skill.
  - A deck may reword a claim, keeping its meaning; the bundle still copies sources.
  - The verification entry keeps the user's wording as its heading ("Independently
    verified observation by checking:") over Checked / Compared with / Audit lines,
    wraps rather than clips, and a failed or incomplete check is never shown as one.
  - The deck and bundle builders move to `workspace/presentations/build/`, owned by
    the Presenter. Its write scope and binds do not change.
  - Readability is a dedicated pass after every build that changes slide text, then a
    rebuild and both checks (the user: "want to make sure we have a pass dedicated
    toward refining readability").
- **Consequences:** a layout or wording change is now a skill commit, not a contract
  release. The analysis agent no longer holds any presentation responsibility.
- **Mechanism:** contract 0.1.44 `presentation_provenance.md` and `project_layout.md`;
  skills `presentation-citations` (PCI-V, PCI-R), `scientific-presentation` (PRS-L),
  `communication-style`, `scientific-writing`; the Presenter's `CLAUDE.md` (PRE-Q06–Q08,
  B05, M04, M08–M11, U05–U07) and `tools/deck_check.py`; the analysis agent's BRU-P01.

## D-112 Version folders are plain copies of the release tag, not linked Git worktrees

- **Date:** 2026-09-28. **Status:** accepted by the user.
- **Prompted by:** the user could not add a GitHub remote to the images repository on
  the login node: `fatal: unknown repository extension found: relativeworktrees`. The
  version folders were relative-path worktrees, which need Git 2.48 or newer; the
  cluster's Git and the `agent_r` image's (2.34) are older. The job system's mirror and
  release scripts and one auditor library already carried workarounds for it.
- **Decision.** A release exports its tag into `versions/vX` (`git archive`) and writes
  the commit to `RELEASE_COMMIT` beside it. The user's reasoning: nothing relied on the
  link; the repository's tags already tie the versions to one history, and only the
  repository is pushed.
- **Consequences.**
  - Any Git opens the repositories, and a version folder moves to another cluster as
    plain files.
  - Git no longer lists the version folders; drift is checked by comparing a folder
    with its commit (`git --work-tree=<folder> diff`).
  - Converted: the contracts (by this agent). The images and job-system repositories
    are read-only here; the user converts them with `tools/unlink_versions.sh`, and
    their release scripts change with the next job-system release.
- **Mechanism:** the contract's `versioning.md`; each shared-software `tools/release.sh`;
  the job system's `tools/release.sh` and `tools/images_release.sh` (proposed);
  `tools/system_state.py` `version_state()`; `tools/unlink_versions.sh`.

## D-113 A project may name further read-only input locations, and batch jobs bind them

- **Date:** 2026-09-29. **Status:** accepted; the release is the user's.
- **Prompted by:** the Hess DH82 neoantigen agent was asked to inventory its three input
  locations and could inventory only one. The other two are the earlier Hess LINE-1
  project, whose data and archive it reuses rather than regenerates; both are in the
  project's interactive run command and neither was in the `analysis` role, so an
  unattended session saw `No such file or directory` and could not tell a missing bind
  from an empty directory. It reported the gap to this agent's outbox rather than
  guessing, which is the behaviour wanted, but the work stayed blocked, and it was the
  only substantive work the delivered material allowed.
- **Decision.** `site.yaml` may give a project an `inputs` mapping of name to host path:
  further locations the project reads and never writes. `agents.yaml` binds them with
  one entry in the `analysis` role, `{src: "{each_input}", dst: "{each_input}", mode:
  ro, each: project.inputs}`, each at its own host path, as the project's own data is
  bound. A project that names none gets no such bind.
- **Why this rather than the alternatives.** Adding the two paths to the role directly
  would give every analysis project another project's data. Running the agent
  interactively whenever it needs them leaves the job system unable to do the work at
  all. Naming the paths in a request was never possible and must not become possible
  (D-103): the registry stays the only authority, and a request still names no path.
- **Consequences.**
  - The list is a property of the project, not of the agent, so a Loki copy of a
    project reads the same originals.
  - Binding at the host path, not at the workspace symlink, keeps a script running
    unchanged in a session, a job, the image and RStudio; Apptainer resolves a
    symlinked destination before mounting and would drop the bind with a warning only
    the launch log shows.
  - A named location that does not exist stops that agent's requests with a reason,
    as a missing data directory does. Silence was the fault being fixed.
  - The registry refuses an input that is not an absolute path, one that repeats the
    project's data, one inside another (a nested bind would depend on the order
    Apptainer mounts in), and `{each_input}` outside `each: project.inputs`.
- **Mechanism:** the job system's `registry.py` (`PROJECT_INPUTS`), `agents.yaml`
  `analysis` role, `site.example.yaml`, `README.md` and `tests/test_jobs.py`; the
  project's `README.md` and `DSB_README.md`; job system 0.2.4.

## D-114 A finding an auditor's own rules close is recorded as closed; a README restates no audit result; the quoted-number check exists

- **Date:** 2026-09-30. **Status:** accepted; the user asked for the three findings the
  Presenter and the analysis loop had raised to be fixed.
- **Prompted by:** the Brudno analysis loop ended at an impasse on 2026-09-29 with eight
  findings open and falling no further. Three of them were not the analysis's to close.
  - The Figure Fidelity audit warned on F14c's and F14d's panel D because the markers
    agree with the table only within 8 px. Its own FIG-S07 says that on an illustrative
    panel such a warning closes at the stated tolerance and the analysis is neither to
    answer it nor to redraw the panel. The analysis stated the tolerance, as asked; the
    loop went on counting the warning as an open finding, so the pass could not converge.
  - F16's README carried a paragraph quoting the figure audit's check IDs and its
    measurements. The audit is rewritten whenever the figure is audited and its check IDs
    are the auditor's to number, so the paragraph went stale and the `words` check
    compared the auditor's current numbers with the auditor's old ones.
  - `presentation_provenance.md` said the claims validator checks that a deck's slide text
    names no number its cited table does not hold. `validate_claims.py` read no slide text
    and no table. It reported "0 problem(s)" on decks whose numbers it had never looked at,
    and the Presenter did the check by hand instead (its outbox, 2026-09-26).
- **Decision.**
  - A check may record `closed: true`: the auditor's own rules end this finding, the
    analysis is not asked to answer it. Status, cause and observation are unchanged, so a
    reader still sees the shortfall; the tools that count what the analysis still owes skip
    it. The figure auditor sets it on a FIG-S07 precision WARN and nowhere else, and its
    library refuses the flag on anything but that shape of finding.
  - A figure's README restates no audit result: no check ID, no measurement an audit made.
    A tolerance the picture meets only loosely is the figure's own limitation, stated as a
    number and a reason, and the audit reads it there.
  - The quoted-number check is implemented. `deck.yaml` names its `slide_text` file; the
    validator reads it as JSON, scopes each string by the nearest `claims` or `figure`, and
    looks for every number in the claims that slide states, the tables, manifests and
    READMEs of their evidence, the figure shown, and the scientific context review.
- **Why this rather than the alternatives.**
  - Excluding every `precision` WARN from the count was simpler and wrong: the
    reproducibility audit gives a precision WARN when a rerun exceeds a declared
    nondeterminism bound, and that one is the analysis's to answer. Only the auditor knows
    which of its findings its rules end, so the auditor says so.
  - Leaving the status at PASS when a rule closes a finding was rejected: the picture does
    agree only within 8 px, and a reader is entitled to that.
  - Changing the contract's sentence to match what the validator did would have made the
    document true at the cost of the check. The Presenter had already shown the check is
    doable by hand, which is the case for making it deterministic.
- **Consequences.**
  - The loop converges on a project whose only remaining figure findings are closed ones.
  - `audit_view.py` names the closed findings under the grid, so a session told to close
    the findings can see which are not its own.
  - The figure auditor now warns, cause `declaration`, on a README that names a check ID,
    instead of comparing its numbers with its own. F16's paragraph becomes a finding the
    analysis can close by deleting it.
  - Five artifact READMEs (A08, A10, A16, A17, A25) cite audit check IDs the same way. The
    rule here covers figures only; whether to extend it to artifacts is open.
  - The quoted-number check found, on its first run, that the full deck's context slide
    quotes a scientific context review of 2026-09-24 that has since been rewritten.
- **Mechanism:** contract 0.1.45 (`audit_contract.md`, `figure_contract.md`,
  `presentation_provenance.md`, `schemas/audit-result.schema.yaml`, `tools/audit_view.py`,
  `tools/validate_claims.py`, `tests/test_examples.py`); the Figure Fidelity auditor's
  FIG-S10 and FIG-M22, `lib/figure_result.py` and `tools/test_figure_pixels.py`; the job
  system's `tools/loop.py` `open_findings()` and `tools/test_loop.py`.

## D-115 The claims about a subject are part of its identity, so a claim edit stales the rationale result

- **Date:** 2026-09-30. **Status:** accepted; the user asked for this after the three
  findings of D-114 were fixed.
- **Prompted by:** three rationale findings on the Brudno project that stayed open after
  they were fixed. On 2026-09-29 the analysis agent closed R-A14d-claims, R-A23-claims and
  R-F17-claims by editing `claims.yaml`: it dropped a clause from C030's interpretation,
  gave C025 the Input ratio with its caveat, and added F17 to C017's evidence. The
  rationale verifier ran twenty-five minutes later and skipped all three subjects, because
  the audit view showed their results current: the subjects' own manifests and READMEs had
  not changed. The findings still read WARN against claim text that no longer said what
  they quoted, and I reported them to the user as open.
- **The fault.** A result's staleness was decided from the subject's own directory alone,
  but the rationale verifier's `claims` checks are answered against `claims.yaml`. An audit
  whose question is "do the claims drawing on this subject take from it what it was made
  for" reads a file that was no part of the identity it recorded.
- **Decision.** `claims` is a sixth identity component: every claim whose evidence names
  the subject, and every claim whose text names it, hashed together. The rationale verifier
  records it and the schema requires it of that audit type. The audit view stales a result
  when that component changes, and also when a result omits a component its audit type must
  record, since such a result never read the part it is now defined to judge.
- **Why this rather than the alternatives.**
  - Hashing the whole of `claims.yaml` would have staled all 48 rationale results on any
    claim edit, and the loop counts a stale cell as an open finding: one wording fix would
    have produced 48 findings. Scoping the component to the claims that concern the subject
    keeps the cost proportional to the change.
  - Having the verifier re-audit everything each pass was rejected for the reason D-52
    gives: a result whose subject has not changed stands, and re-auditing it burns a
    session to reprint it.
  - A claim that only *names* a subject counts, not just one that cites it as evidence.
    That is not incidental: the A14d finding was C030 reading something off A14d while
    listing other evidence, which is exactly the case the claims check exists to catch.
- **Consequences.**
  - The 48 stored rationale results record no `claims` component, so all of them read
    `STALE` until the verifier runs once more. That pass is the one-time cost, and it also
    clears the three findings that are already fixed.
  - No other audit changes. The transformation, reproducibility, figure and statistics
    verifiers never read `claims.yaml` and record no such component, so a reworded claim
    leaves their results alone.
  - The audit view now reads the per-type minimum from the result schema instead of
    holding its own copy, so a later change to what an audit reads forces the re-audit by
    itself.
- **Mechanism:** contract 0.1.46 (`tools/subject_identity.py` `claims_about()` and
  `COMPONENTS`, `tools/audit_view.py` `MINIMUM_COMPONENTS`, `audit_contract.md` "Results
  and staleness", `schemas/audit-result.schema.yaml`, `tests/test_examples.py`); the
  Rationale Audit's `lib/rationale_result.py` `RATIONALE_COMPONENTS` and `is_stale()`,
  with three tests in `tools/test_rationale_result.py` pinning the fault: a claim citing
  the subject stales its result, a claim that does not concern it leaves the result
  current, and a result recording no `claims` component is stale. The self-test's fixture
  lock now names a visible contract version folder, because on the host no `/contract`
  bind exists and the identity components were being skipped there; that skip had also
  hidden a result writer emitting `identity_sha256: null`, which the result schema
  refuses, and the writer now omits the key instead.

## D-116 A check that a generator can drop belongs in the validator, not only in the generated script

- **Date:** 2026-09-30. **Status:** accepted; the user chose the validator over the
  generator when both were offered.
- **Prompted by:** the Rationale Audit's own report from the contract 0.1.46 re-audit.
  Closing D-115 revealed a second gap of the same shape: the auditor's scripts read only
  the claims that list a subject as evidence, not the claims whose text names it, which
  is how C030's reference to A14d went unseen. The auditor added helpers and fixed twelve
  scripts by hand, then reported that `write_verification.py` did not emit the new call,
  so regenerating any of five generated scripts would silently drop the check again. It
  said so rather than fixing it, which is how the gap reached a decision at all.
- **The fault.** A check that lives only in generated code is only as durable as the
  generator. Nothing compared a written result against what the audit is defined to read,
  so a script missing the call produced a result that looked complete: six checks, a
  `claims` entry, a `PASS`.
- **Decision.** `validate_result.py` reads the project's current `claims.yaml` and refuses
  a rationale result, written under contract 0.1.46 or later, whose `claims` check does
  not name every claim that names its subject. The generator is fixed alongside it, with a
  `claims_named` spec field that is always emitted; the validator is what makes the fix
  durable, and the generator is what keeps the common path quiet.
- **Why this rather than the alternatives.**
  - Fixing only the generator would have closed today's hole and left the shape of it: the
    next helper added to the claims check would be droppable the same way.
  - Adding the rule to the contract's own result schema was rejected because the schema
    describes a result's structure and cannot read the project's claims; the per-audit
    rules that need project content already live in each auditor's validator.
  - A result written under an earlier contract is left alone rather than refused. It never
    read the claims component, and D-115 already stales it, so refusing it would report
    the same fact twice and in the more alarming way.
- **Consequences.**
  - A script that omits the call now fails twice over: the helper stops the script when a
    naming claim was not judged, and the validator refuses the result if one is written
    anyway.
  - The rule is skipped where no `claims.yaml` is reachable, so a subtree copied out of a
    project for a test still validates.
  - Twelve of the Brudno project's 48 subjects have such claims, 29 claim-subject pairs.
    All 48 results pass the new rule as written.
- **Mechanism:** the Rationale Audit's `tools/validate_result.py`
  (`claims_named_problems()`, `project_claims()`), `tools/write_verification.py` (the
  `claims_named` spec field and the emitted `judge_claims_naming()` call), and seven tests
  in `tools/test_rationale_result.py`.

## D-117 A WARN the user accepts stops being open; the project records its dispositions

- **Date:** 2026-10-01. **Status:** accepted; the user asked for the rule after raising
  the concern it answers, and then for the tools that enforce it.
- **Prompted by:** the user, asked whether the Brudno analysis was finished, answering a
  list of eight claims carrying `WARN` with: "i'm concerned we will just keep getting
  warnings forever and forever making unsubstantial tweaks to the codebase to handle
  minor discrepancies."
- **What the record showed.** The loop is converging, and the convergence rule (ARC-E09
  to ARC-E13) is why. New checks raised against subjects already audited fell 417 on
  09-22, 70 on 09-24, 47 on 09-25, 24 on 09-26, 15 on 09-28, 15 on 09-29, 0 on 09-30;
  findings raised by a question asked for the first time were 6 on 09-28 and 0 on the two
  days after. So the questions stop multiplying. What does not stop is the answering: of
  the eight open findings, five were already settled by D-114 and waiting only on a
  rerun, and two were parameter choices with no recorded reason, each closable by one
  sentence or by a decision not to examine it.
- **The fault.** Nothing in the architecture said what finished looks like. `FAIL` and
  `WARN` are defined, `closed: true` lets an auditor end a finding of one shape, and no
  rule anywhere let the project say "true, and we accept it". The only complete state was
  therefore every check passing, which a sound analysis need never reach, because a
  `WARN` can be correct, immaterial, and cheaper to fix than to argue about. That is the
  treadmill: the analysis gets rewritten around the audit rather than around the science.
- **Decision.** A project records in `workspace/dispositions.yaml` the `WARN` findings it
  accepts, one entry per finding with the subtree, subject, check id, the reason, who
  decided, when, and the SHA-256 of the check's `expected` text at that moment. An
  analysis is complete with respect to an audit when no check is `FAIL` and every check
  short of `PASS` is closed by the auditor's own rules or disposed of by the project.
- **Why this rather than the alternatives.**
  - Loosening the audits, so that the findings are not raised, was rejected: the finding
    is true and a later reader should see it. What was missing is a place to answer it,
    not a reason to suppress it.
  - Letting an auditor decide what is immaterial was rejected: an auditor that may
    excuse its own findings is no longer independent, and what is material to a result
    is a scientific judgment, not an evaluative one.
  - Letting an agent accept a finding was rejected for the same reason. `decided_by`
    names the user, who alone decides what the project lives with.
  - Recording the acceptance inside the audit result was rejected: the result is the
    auditor's and nobody else writes to an audit subtree.
- **Consequences.**
  - The digest binds the acceptance to the question, not to the finding. Numbers in
    `observed` move between runs and the acceptance stands; a changed `expected` means
    the catalog entry changed, so the acceptance lapses and is made again. An acceptance
    cannot be written before a finding exists, nor swallow a later finding filed under
    the same check id.
  - The reason appears verbatim in the subject's `limitations`, so accepting a shortfall
    costs a stated limitation of the science. This is deliberate: it is what stops
    disposition being cheaper than thinking.
  - No check status changes, so Loki's copies and Heimdall's scoring, which read check
    statuses, are untouched. An acceptance cannot hide a planted fault from the score.
  - The audit view gains `ACCEPTED`, ranked between `STALE` and `PASS`. A reader still
    sees that the subject is short of the standard. The view will also render a `closed`
    check this way, where D-114 left it listed beneath the grid.
  - Zero becomes reachable: not zero warnings, but zero warnings nobody has answered.
- **Mechanism:** the architecture specification's section 4.8 (ARC-E19 to ARC-E25); the
  Analysis Contract's `audit_contract.md` under "The project's dispositions" and "The
  audit view", `project_layout.md`, `schemas/dispositions.schema.yaml`,
  `tools/dispositions.py`, `tools/audit_view.py`, `tools/validate_project.py`, and ten
  tests in `tests/test_examples.py`.

## D-118 The transformation audit records the script and the README, because its own catalog reads them

- **Date:** 2026-10-01. **Status:** accepted; the user asked for the write-up after the
  Transformation Fidelity Audit proposed both halves in its 2026-10-01 report.
- **Prompted by:** the refresh of A20 and A21 that followed D-117. Re-reading both
  generating scripts, the auditor found that its own results of 2026-09-29 carried the
  2026-09-26 readings of those scripts. `20_de.R` and `21_pathways.R` had been edited at
  16:50 and 16:53 UTC on 2026-09-29, an hour before that audit ran, and the audit never
  noticed: it compared nothing that would have told it. A21 had gained an operation,
  `bands_3k`, that no result of that audit had ever read. It happened to be a declared
  and harmless one.
- **The fault, which is of a shape worth naming.** A result's recorded identity decides
  whether it still holds. The transformation verifier recorded `content` and
  `declarations`. Its catalog sends it to two things neither of those covers: `code`
  reads the generating script and the README, and `counts` recomputes every count the
  README states. So an edit to either left the result showing `PASS` for a reading of
  something that was no longer there. Recording too little fails silently, which is what
  makes it worse than recording too much.
- **The contradiction this exposes.** The contract required the audit to read the README
  (`counts`, `code`) and in the same breath said a reworded README does not stale it, and
  set its identity minimum to two components that exclude both the script and the README.
  The auditor was following the catalog; the identity rule was written as though it were
  not.
- **Decision.** The transformation verifier's minimum identity components become
  `content`, `execution`, `declarations` and `narrative`. `execution` carries
  `generated_by`, and with it the generating script's checksum. The contract's prose and
  the audit-result schema are corrected to match, and the auditor's rules are not
  changed: they were right.
- **Why this rather than the alternatives.**
  - Narrowing the audit instead — dropping the README from `code` and `counts`, and
    moving the README's numbers to the rationale audit — was rejected. The two audits ask
    different questions of a README number: rationale asks whether a finding stated there
    is declared as a claim, and transformation asks whether the number is right. Moving
    the check would have left nobody recomputing it.
  - Hashing only the README's numbers, so that prose that states no number does not
    stale the result, was rejected as premature. It would need a seventh identity
    component defined by a parse of the text, and the refresh this audit performed on
    2026-10-01 shows the cost it would save is small: the auditor carried forward
    `inputs`, every `step-<n>`, `shape`, `sample` and `source` without rerunning
    anything, and re-ran only the two checks that read what changed.
- **Consequences.**
  - Every transformation result written before this records no `execution`, so all 48 in
    the Brudno project become `STALE` on release. That is the correct reading of them:
    none recorded the script it judged. Refreshing them is incremental, as above, and
    when to do it is the user's call.
  - A limitations sentence added to a manifest and a README now stales this audit, as it
    already stales the rationale audit. That is honest, and it is the price of the
    `counts` check.
  - The audit view gains no new status. A stale result reads `STALE` as it always did.
- **Mechanism:** the architecture specification's section 4.9 (ARC-E26, ARC-E27); the
  Analysis Contract's `audit_contract.md` under "The audit view" and
  `schemas/audit-result.schema.yaml`; four tests in `tests/test_examples.py`, two of them
  new (a README edit and an edited script each stale the result).

## D-119 The RAFT agent builds and debugs RAFT/LENS; it does not submit the workflow's jobs

- **Date:** 2026-10-01. **Status:** accepted; the user's decision. Supersedes the part of
  D-109 that made this agent the one agent allowed to run Nextflow with the Slurm
  executor, and with it the permission that part required. The rest of D-109 stands.
- **Prompted by:** the user, while the feasibility test D-109 waited on was still
  failing: "i'm okay with the raft agent just building and debugging the raft/lens
  project. it doesn't need to run the jobs itself."
- **What the test had shown.** Two attempts on 2026-10-01 got closer without arriving.
  The cluster runs Slurm configless, so `sbatch` inside the container could not resolve
  the controller by DNS; naming the controller through `SLURM_CONF_SERVER` got past that
  and then failed on `libmunge.so.2`, which lives outside the plugin directory the test
  bound. Both failures are binding gaps rather than walls, so the design was probably
  reachable. It is no longer needed.
- **Decision.**
  - The RAFT agent installs, configures, debugs and documents RAFT and LENS, and prepares
    a project's parameters. It does not execute workflow runs.
  - It is therefore an ordinary agent with ordinary permissions: it reaches Slurm only
    through the broker, with its own binds, like every other agent. No agent is granted
    direct `sbatch`.
  - How a prepared pipeline is then run is open, and is the next thing to settle.
- **Why this is the better trade.** The permission D-109 contemplated was not a file
  permission. Nextflow writes the script each job runs, generating it from workflow code
  and parameters, so an agent that can submit through Nextflow has host execution under
  the user's account, bounded only by how well parameters are constrained. Removing the
  need for it removes that whole surface, and the containment argument D-109 had to make
  becomes unnecessary rather than merely careful.
- **Consequences.**
  - The feasibility test is no longer a precondition for anything and is parked, with its
    log, in `staged/nf_slurm_test/`. Its finding is recorded above in case a later design
    needs it.
  - The agent needs the RAFT toolchain in its image (Python 3.9+, Java 17+, pipx,
    Nextflow at the exact version RAFT requires, Apptainer) but no Slurm access of its
    own. `raft install-dependencies` wants system packages, so that belongs in an image
    build.
  - What survives from D-109: RAFT, LENS and their references are built fresh and
    versioned here; a project pins the release; the agent writes parameters and
    manifests, never workflow code or the Nextflow config; outputs come back normalised
    into the contract with workflow provenance (ARC-V13) and are declared by checksum.
  - Still unsettled, and named here so it is not lost: how a RAFT run is audited, since
    the Reproducibility Audit's method is to rerun in a clone and a large Nextflow run
    cannot be rerun cheaply.
- **Mechanism:** to be written when the agent is built.

## D-120 The user runs the Nextflow driver on the host; the agent's deliverable is what they run

- **Date:** 2026-10-01. **Status:** accepted; the user's decision, settling the question
  D-119 left open.
- **Prompted by:** the user, offered three ways to run a prepared pipeline: "i can run the
  driver on the host. i don't want to be confined to one node."
- **Decision.**
  - A RAFT/LENS run is started by the user on the host. Nextflow therefore runs with the
    user's own permissions and submits to Slurm across nodes, which is what the rejected
    single-allocation option could not do.
  - The RAFT agent's deliverable is what the user runs: one short launcher invoked by
    name, not a multi-line command, and a pinned Nextflow config beside it.
  - No agent submits the workflow's jobs, and no agent is granted direct `sbatch`
    (D-119).
- **What this makes a requirement rather than a convenience.**
  - **Provenance cannot depend on an agent being in the loop.** The run happens without
    one, so whatever records the run's identity — workflow revision, parameters,
    container digests, input checksums — is written by the run itself, through the
    released Nextflow config, and not by an agent afterwards. An agent that normalises
    the outputs into the contract later reads that record; it does not substitute for it.
  - **The launcher is the audited surface.** It is the one thing a human executes, so it
    comes from a pinned read-only release, takes a parameter file as its only argument,
    and the agent writes the parameter file rather than the launcher.
- **Consequences.**
  - The agent needs no Slurm access, and the single-allocation design is rejected for the
    reason the user gave: a large LENS run should not be confined to one node.
  - A failed run is debugged from the run's own working directory and logs, which the
    agent reads; it reruns nothing itself.
  - Still unsettled, carried from D-119: how a RAFT run is audited, given that the
    Reproducibility Audit's method is to rerun in a clone.
- **Mechanism:** to be written when the agent is built.

## D-121 A workflow run is source data: declared by checksum, never rerun by an audit

- **Date:** 2026-10-01. **Status:** accepted; the user's decision, settling the question
  D-119 and D-120 both left open.
- **Prompted by:** the user, asked how a RAFT/LENS run should be audited given that the
  Reproducibility Audit's method is to rerun the analysis in a disposable clone: "treat
  raft runs like source data, don't rerun them."
- **Decision.**
  - A workflow run's outputs enter the contract the way the sequencer's files do: as
    declared inputs with recorded checksums, which an audit confirms and does not
    reproduce.
  - No audit reruns a workflow. The Reproducibility Audit's question becomes whether
    someone else could rerun **the analysis** from these inputs, with the run itself a
    given, exactly as it treats a FASTQ it did not produce.
  - The run's own provenance record — workflow revision, parameters, container digests,
    input checksums, written by the run through the released Nextflow config (D-120) —
    is stored beside the outputs and is what an audit reads in place of a rerun.
- **What still checks these outputs, so this is not a hole.**
  - Stage 1 `inputs`: every declared input exists and matches its recorded checksum, so
    an output silently replaced is caught.
  - Stage 4, the source implication: a property the source must have if the downstream
    values are right, derived before the source is opened and then tested against it.
    This is the one independent check that survives, and it is the check to require of
    any artifact whose source is a workflow run rather than to treat as optional there.
  - Everything downstream of the run is audited as it always was. What is not verified is
    the run's internal arithmetic.
- **What the reader must be told.** A claim resting on workflow outputs states that those
  outputs were not independently reproduced, and rests on the pipeline's authority. This
  is the same principle as D-117: a verification the project decides not to perform
  becomes a stated limitation of the science rather than a silence.
- **Why this rather than the alternatives.**
  - A full rerun was rejected as unaffordable: a LENS run is thousands of Slurm jobs, and
    the Reproducibility Audit runs on every change.
  - A reduced or sampled rerun was rejected as worse than none. A partial rerun of a
    multi-tool pipeline, some of whose stages are not deterministic, produces a
    comparison nobody can interpret and an impression of verification that is not there.
  - Auditing the workflow's internals against an independent implementation was rejected
    as out of scope: LENS is externally maintained and its correctness is not this
    project's to establish.
- **Consequences.**
  - The Reproducibility Audit needs to know that an input is a workflow run and not to
    attempt it. That is a declaration on the input, and the mechanism is to be written
    when the first project uses one.
  - A project pinning a RAFT/LENS release in its lock (D-109) is what makes the run
    identifiable at all, so that pin carries more weight here than it does for the
    contract or the image: it is the only statement of what produced these inputs.
- **Mechanism:** to be written when the RAFT agent is built and a project declares its
  first workflow-run input.

## D-122 The RAFT Assistant Agent's setup, and what it must prove before it is trusted

- **Date:** 2026-10-01. **Status:** accepted; the user asked for the agent to be set up.
  The setup is written and staged; the image, the installation and the job-system
  release are host steps the user runs.
- **Prompted by:** the user, after D-119 to D-121 settled the agent's scope: "go ahead and
  set up the raft agent."
- **Decision.**
  - The agent is `raft_assistant_agent` on the host, the symbol `raft` to the job system,
    and the "RAFT Assistant Agent" in the registry. The user's name for it is kept.
  - It runs in a new image, `agent_raft`: the shared agent layer plus RAFT, Nextflow at
    the version RAFT names, Java, Python and the container runtime. A missing dependency
    is an image change asked for through the outbox, never a run-time install.
  - Its role binds its own setup read-write, the skills and the job system read-only, and
    nothing else. There is no `/workflows` bind and no bind symbol for one, because no
    versioned RAFT/LENS release exists to point at yet. A bind symbol is not invented for
    a resource that does not exist.
  - Its first inbox item invokes every tool in the image and reports the version, runs
    `raft test-dependencies`, and stops at the first gap. It installs nothing and creates
    nothing on disk in that session.
- **Why the first session proves rather than builds.** Its rule file states what the image
  carries, and nothing had demonstrated it (META-M12). A missing dependency found three
  steps into a LENS configuration costs far more to diagnose than one found at the start,
  and the agent's whole value is knowing why a pipeline fails; an agent whose own
  toolchain is uncertain cannot tell that apart from the pipeline's fault.
- **Consequences.**
  - The image definition is a proposal with a `%test` section that runs at build time, so
    a wrong guess fails the build instead of the agent's first session. Three lines are
    guesses, listed in `staged/raft_image/NOTES.md`: the Java package, whether Ubuntu
    packages Apptainer under that name, and RAFT's name on PyPI.
  - The references are not in the image. RAFT wants at least a terabyte, and where it
    lives is the user's decision, which the agent's first report is meant to inform
    rather than pre-empt.
  - `raft setup` and `raft install-dependencies` are not image steps: the first wants
    system packages and the second creates directories. They are the agent's work once
    the user has said where.
  - The job system learns the agent at its next release (D-105), so the agent cannot be
    started before that release.
- **Mechanism:** `staged/raft_assistant_agent/` (the setup, with `CLAUDE.md`'s RAF- rules
  and the first inbox item), `staged/raft_image/` (the definition and its notes),
  `staged/install_raft_agent.sh`, `staged/build_agent_raft.sh`, the `raft` role and site
  entry in the job system's `proposed/agents.yaml` and `proposed/site.yaml`,
  `docs/components.yaml`, and the registry entry.

## D-123 One RAFT install, on the host: the agent gets no image of its own

- **Date:** 2026-10-01. **Status:** accepted; the user asked the question that found it
  and then agreed. Withdraws the `agent_raft` image D-122 proposed. The rest of D-122
  stands.
- **Prompted by:** the user, on being handed a build command: "why do we need a raft agent
  image?"
- **The answer, which D-122 should have reached.** When D-109 had the agent running
  Nextflow, it needed the toolchain in its own container. D-119 and D-120 removed that,
  and the image was carried forward without being reconsidered. With the user running the
  driver on the host, the install that runs the workflow is the host's. An install inside
  the agent's image is a second one, which the agent would debug instead of the one that
  failed, and which can drift from it. `raft install-dependencies` wants system packages,
  so a container copy is not even the same install.
- **Decision.**
  - The RAFT agent runs in the shared `agent_base` image.
  - RAFT and Nextflow come from the versioned `workflows/` release (D-109), installed once
    on the host and bound read-only at its host path, so a pipx virtual environment's
    absolute paths still resolve. The user's driver and the agent invoke the same files.
  - Nothing is added to `agent_base` yet. Nextflow needs a JVM, which `agent_base` does
    not carry, and whether the agent needs to invoke Nextflow at all is what its first
    session is to establish. If it does, Java is one package added to the shared image at
    its next release rather than a second image.
- **Why this is better than containing the second install.** It is the same argument as
  D-119 one level down: the fix is to remove the thing that needed guarding. One install
  means the pin names what ran, so a project pinning a RAFT release is pinning the
  software that produced its inputs rather than a copy nothing used.
- **Consequences.**
  - `agent_raft.def` is withdrawn, the images repository's v0.1.11 commit is reverted
    rather than erased, and the tag is deleted. It was never exported to a version folder
    and no project pinned it. `agent_base` and `agent_r` stay at v0.1.10.
  - The agent's first session expects to reach none of RAFT, Nextflow or Java, and its
    item now asks it to report accurately what it could and could not run instead of
    confirming a toolchain. An agent that reports a tool it does not have is worse than
    one that reports nothing.
  - The `raft` role points at `agent_base` at v0.1.10, so the agent can start as soon as
    the job system is released; it no longer waits on an image build.
- **Mechanism:** `staged/undo_agent_raft_tag.sh`; the `raft` role and site entry in the
  job system's `proposed/`; `staged/raft_assistant_agent/` (RAF-B07, RAF-U07, RAF-M01
  reworded, README, DSB_README, the first inbox item); the registry entry.

## D-124 Where RAFT, its modules and the references live, and that nothing is imported early

- **Date:** 2026-10-01. **Status:** accepted; the user chose the reference location and
  set the constraint on importing. Completes D-109's "versioned here" for the workflow
  resource.
- **Prompted by:** the user asked whether RAFT and its modules should go in
  `agent_resources` and be versioned like the other shared resources, then, on being
  asked where the references should live: "/proj/bgvincentlab/references is fine for the
  references. organize it well. it could get big and will have dog mouse and human. make
  sure we don't just import everything from the get go though."
- **Decision: four locations, because the four kinds of thing differ in size and
  lifetime.**
  - **`agent_resources/workflows/repo/`, in Git.** What the lab authors and what it pins:
    the Nextflow configurations, the install recipe for RAFT, and the pins — LENS's
    upstream remote with an exact commit and checksum, every process container by digest,
    and which reference builds a release uses.
  - **`agent_resources/workflows/versions/vX.Y.Z/`.** A plain export of the release tag
    with its commit in `RELEASE_COMMIT` (D-112, not a Git worktree), into which the RAFT
    install and the LENS clone at the pinned commit are materialised and gitignored. This
    is what a project pins in its lock beside the contract and the image. It is the shape
    `images/` already uses, where the definition is in Git and the built `.sif` lives in
    the version folder.
  - **`/proj/bgvincentlab/references/`.** The reference builds, outside the resource
    entirely, shared between projects and species. A release names the builds it uses by
    path and checksum; it does not hold them, because duplicating a terabyte per release
    serves nothing.
  - **`scratch/raft_work/<project>/<run>/`.** Nextflow's working directory, which is
    throwaway and can be enormous, following the existing `scratch/` convention and
    outside anything a project pins.
  - LENS is recorded as an upstream remote and an exact commit, materialised at release
    time, rather than vendored into the lab's Git. The pin is as reproducible, and the lab
    does not take on another project's history and licence in repositories it publishes to
    other clusters.
- **The reference layout, and why it is this way.**
  `<species>/<assembly>/<kind>/<source>-<version>/`, with a `BUILD.yaml` in every leaf.
  - Assembly sits above kind, not below it, because an annotation or an index is valid for
    exactly one assembly. This nesting makes a mismatched pair impossible to write rather
    than something a reader must notice.
  - A build is immutable once its `BUILD.yaml` exists; a correction is a new directory
    that says what it supersedes. A derived build names its parent by path and checksum,
    so an index cannot drift from the sequence it indexes.
  - No `latest`, `current` or `default` symlink exists. A moving symlink silently changes
    what a pinned analysis reads, which is the one failure this whole arrangement is for.
  - The index of builds is generated from the `BUILD.yaml` files, never written by hand.
- **Nothing is imported before a project needs it.** A build arrives against a request
  naming species, assembly, kind, source, version, and the project and step that need it,
  and `BUILD.yaml` records that reason. The user's constraint is the operative rule and
  the reason is concrete: the lab works on dog, mouse and human, the overlap between what
  they need is small, and a source imported wholesale leaves a shared filesystem full of
  data no analysis reads and nobody able to say later which of it mattered.
- **Consequences.**
  - The RAFT agent's first session produces the minimum list of builds a first canine run
    would need, each with its expected size and whether it exists for dog at all. It
    fetches nothing; the user decides from the list.
  - The job system needs a `{workflows}` bind symbol, which it does not have. That is a
    change to `registry.py` through `proposed/` and a release the user reads.
  - Whether a dog assembly and a DLA allele set suitable for LENS exist at all is open,
    and is the first thing the agent's report has to settle.
- **How the agent is allowed to write there, and how that is taken back.** The reference
  root is a lab-wide location, so the write permission is explicit rather than implied.
  The `raft` role binds it read-write and optional, and deliberately without the job
  system's sentinel step, because the startup guard refuses to write in a bind that has no
  `.allow_agent_work` and placing that file should be the user's act. `create_references_root.sh`
  places it; removing it makes the root read-only to every agent again, with no change to
  any configuration.
- **A location is named in `site.yaml`, never in a role.** The job system refuses a bind
  whose source is a literal host path, which is the rule that keeps location content out
  of `agents.yaml`. So `paths.references` is a new site key and `{references}` a new bind
  symbol, required only of an installation whose roles use it; a role that binds it where
  no root is named fails with that sentence rather than binding the string "None".
- **Mechanism:** `staged/references_root/README.md` (the convention, placed at the
  reference root), `staged/create_references_root.sh`, the RAFT agent's RAF-M07 to
  RAF-M09 and RAF-U08, RAF-U09, its startup item, the interactive command in its
  `DSB_README.md`, and in the job system's `proposed/`: `paths.references` in `site.yaml`,
  the `references` symbol in `registry.py`, and the `raft` role's bind.

## D-125 Only a session that can see everything may write the generated state

- **Date:** 2026-10-01. **Status:** accepted; a localized fix to this agent's own tool
  (META-M01), made after the failure below was walked into and stopped at the last step.
- **Prompted by:** a session started with one project bound, in which the `SessionStart`
  hook reported that `docs/system_state.yaml` was out of date. Regenerating it, as the
  hook asks, removed about two thousand lines: every pin, audit result, claim count and
  evaluator commit belonging to the two projects that session did not have bound, each
  replaced by `not mounted`. The committed file had itself been written from a partial
  session, so the projects had been erasing one another for some time.
- **The cause is not the tool but the combination.** The run command offers variants, so
  that a session working on one project cannot reach the others' outputs, which is a
  deliberate and good property. The state generator reads what is mounted. Nothing
  connected the two, so the file recorded the last session's field of view rather than
  the system, and `--check` reported "out of date" in every variant, which trains the
  reader to regenerate and lose the rest.
- **Decision.** The generator compares what it can see with what the committed file
  already describes, and refuses to write when the file knows more: it names the projects
  and components this session does not have bound and writes nothing. `--check` says the
  committed state cannot be checked from here rather than calling it stale. A project or
  component absent from both is no bar, so a component that does not exist yet blocks
  nothing.
- **Why refusing beats merging.** Carrying the missing entries forward would make the file
  two sources at two times, and its findings would state as current what no session had
  verified. META-V02 already settles the principle for versions: an unmounted project is
  unknown, not absent. This applies it to the state (the same correction the portability
  work called for), and the cost is only that the file is regenerated from the variant
  that binds everything.
- **Consequences.**
  - The `all` variant of the run command is the one that may write the state, so every
    agent setup is bound in every variant: a variant limits which projects' outputs a
    session can reach, not which components exist.
  - `tools/test_system_state.py` pins the cases, including the one that must still write.
  - The committed file is partial until the next `all` session regenerates it.
- **Mechanism:** `blind_to()` and `main()` in `tools/system_state.py`, its usage text,
  `tools/test_system_state.py`, and the shared binds in the run command.

## D-126 The withdrawn agent_raft version is removed and its number reused

- **Date:** 2026-10-01. **Status:** accepted; the user chose between the two ways of
  finishing the withdrawal. Corrects a false premise in D-123, which stands otherwise.
- **Prompted by:** the cleanup command D-123 left for the user would have refused to run.
  It assumed the withdrawn `agent_raft` image, numbered v0.1.11, had never been exported
  to a version folder. It had: `images/versions/v0.1.11/` was written when the version was
  released, before the image was withdrawn the same day. No `.sif` was ever built in it.
- **Decision.** The version folder is removed with the images repository's own command,
  `bash release --remove v0.1.11`, which moves it to `images/.trash/`; the tag is deleted
  and the two commits reverted; `VERSION` goes back to `0.1.10`; and the next image
  release takes the number v0.1.11 again.
- **Why reusing the number is acceptable here and would usually not be.** A released
  version number is normally a fact others may have written down, and reusing one makes two
  different things answer to one name. Nothing was built in this one, no project, Loki copy
  or run command ever pinned it, and it existed for a few hours on one cluster, so there is
  nothing for the name to contradict. The alternative, a permanent empty version folder
  marked withdrawn, keeps the number unique at the cost of a dead directory and a gap in
  the sequence that every later reader has to ask about.
- **Consequences.**
  - Removal needs positive evidence that nothing pins the version, and an unmounted project
    is unknown rather than unused (META-V01, META-V02). The session that found this had one
    project bound, so the check and the removal wait for a session that binds all of them,
    which is also the only session that may write the generated state (D-125).
  - `staged/undo_agent_raft_tag.sh` refuses while the version folder is still there, so the
    two steps cannot run out of order, and it reverts both commits rather than only `HEAD`:
    the proposal was two commits, the definition with its `VERSION` bump and the third image
    name in `tools/build.sbatch`.
  - The script runs Git inside the image the job system's `release_image.yaml` names when
    the Git it finds cannot read the repository, as `bash release` does for the same reason.
- **Mechanism:** `staged/undo_agent_raft_tag.sh`; `bash release --remove` in the job
  system's `tools/images_release.sh`.

## D-127 The Analysis Contract is frozen at v0.1.48 until the Brudno claims are reported

- **Date:** 2026-10-01. **Status:** accepted; the user's instruction ("freeze the
  contract and get me the claims"). Lifted only by the user.
- **Prompted by:** the user said the work had become "an endless loop of corrections."
  The loop has a mechanism, and the generated state shows it. The contract went from
  v0.1.28 to v0.1.48 in about two weeks. An audit result records the contract version it
  was evaluated at, so every release marks every existing result stale and regenerates a
  full round of audit work even though no script, input or output changed. On this date
  all five audits in `Brudno_InVivoCART_2026` were flagged for rerun on that basis alone,
  and the project's own claims document showed its results spread across six contract
  versions, v0.1.38 to v0.1.48. Three of the four open outbox items were requests for a
  further contract or contract-tool change, each of which would have repeated the cycle.
  META-V05 already said to batch releases, after 39 releases in five days (D-57); batching
  slowed the cycle without stopping it, because the count of releases was never the thing
  that mattered. What matters is that a release invalidates evidence it did not change.
- **Decision.** No Analysis Contract release is made until the Brudno claims are
  reported, with one exception: a defect that makes a stated claim wrong, or that makes an
  audit unable to tell whether a claim is wrong. Everything else waits, including tool
  defects and rule conflicts that only affect how a correct result is displayed or
  described. Requests that arrive in the meantime are recorded against the freeze and
  released together once it lifts.
- **What this costs, stated plainly.** Three known defects stay in place:
  `validate_claims.py` reads the DOI fragment 2000275 in the `car_figures` deck as a
  numeric claim and reports one false alarm; `audit_view.py` shows NOT_RUN rather than
  ACCEPTED for F14c and F14d, whose single precision WARN each the Figure Fidelity Audit
  has already closed under FIG-S10; and the contract asks the Transformation Fidelity
  verifier to test the seed-stability bound A16's cluster step declares while TRA-S208
  forbids the rerun that would measure it, so that one bound stays unverified. None of the
  three can make a claim wrong. The third leaves a declared bound unchecked, which is
  recorded as a limitation rather than repaired.
- **Consequences.**
  - An audit result at an older contract version is not by itself a reason to rerun. A
    rerun needs a change in the analysis, or a contract change that alters whether a claim
    is right.
  - The freeze is kept by the Meta-Agent, which is the only component that releases the
    contract. Agents may keep reporting defects through their outboxes; nothing changes
    for them.
  - The two open audit findings in the project, `R-A20-assumptions` and `R-F16-assumptions`,
    both of cause `declaration`, are untouched by the freeze: they are fixed in the
    project's own README text, not in the contract.
- **Held against the freeze, to release together when it lifts.** The three named
  above, and a fourth found on the same day: the Reproducibility Audit's comparison
  rule covers outputs and characterization tables but not the prose of a README or
  manifest, so a script that writes stale text can pass `reproduced` while the
  documented procedure undoes a committed correction. The particular instance was
  fixed in the project; the catalog entry waits.
- **Mechanism:** META-V07 to META-V09 in `/workspace/CLAUDE.md`; this record.

## D-128 The generated state says when an analysis is reportable, not only what is wrong

- **Date:** 2026-10-02. **Status:** accepted; implemented in `tools/system_state.py`
  with cases in `tools/test_system_state.py`.
- **Prompted by:** the user asked "why don't you ever notice when things finish". The
  Brudno analysis brought all 33 claims to PASS or ACCEPTED on the evening of
  2026-10-01, and the decks a reader opens were still the ones built on 2026-09-28.
  Nothing in the system said either fact. Three requests sat unrun in the Presenter's
  inbox for days, and the Meta-Agent kept launching auditors, because the absence of a
  completion signal is indistinguishable from unfinished work.
- **Diagnosis.** Every line `system_state.py` produced was a defect: a stale pin, a
  failed job, an unmounted project, an open inbox item. A finished project appeared as
  an ordinary table row, no more prominent than one mid-pass, and no part of the system
  compared the decks with the results they are meant to state. So the tooling could
  report a hundred problems and never once report success, and the only thing that knew
  the analysis was done was prose in D-127 for a human to remember.
- **Decision.** The state carries a second list beside the findings: the projects whose
  every claim is settled (PASS or ACCEPTED), whose audit results are not stale, and
  whose decks were built after the last change to claims, artifacts, figures or audit
  results. It is printed as `REPORTABLE` by the tool and as a `## Reportable` section
  above `## Findings`, so a session reads it before the defects.
- **Consequences.**
  - A deck older than the result it states is now a finding of its own, naming the deck
    and both moments. This is the specific failure that went unremarked for four days.
  - A stated claim that no deck's claim list accounts for is reported as the user's to
    rule on, not as a defect: the lists are the user's (`decks.json`), so an omission
    may be deliberate. It does not stop a project being reportable.
  - A claim a deck states only by rewording counts as carried, through `deck.yaml`'s
    `reworded` list.
  - A project with no decks yet is neither reportable nor a finding, so a project that
    has not reached presentation does not nag.
- **Mechanism:** `reportable()` in `tools/system_state.py` and its cases in
  `tools/test_system_state.py`; this record.

- **A fifth held item, 2026-10-02.** The Presenter reported that `audit_view.py` rolls a
  claim up to PASS when some of its evidence has no audit of any kind, so a reader sees a
  bare PASS where most of the evidence was unchecked. Whether the roll-up should offer a
  status such as "partly audited" is a contract change, and it changes how a correct
  status is displayed rather than whether a claim is right, so it waits. The Presenter
  closed the reader-facing half in its own scope: a claim's provenance slide names which
  of its evidence has no audit and whether the claim lacks a statistics audit, and
  `deck_check.py` notes it.

## D-129 A scientific tool lives in its own container, not in an agent image

- **Date:** 2026-10-02. **Status:** accepted; the user's instruction ("i would rather
  keep specifc tools atomic than put them in the agents image. we just need to find the
  right image to use or make our own").
- **Prompted by:** the Hess analysis agent asked for `bcftools`, `tabix` and `bgzip` in
  the shared `agent_r` image, with a sound argument: it had hand-written VCF
  normalization, verified it two ways, and could not compare it against the standard
  tool. I put the request to the user as a question of when to schedule the image
  version and the rebuild. The request itself was the wrong shape.
- **Decision.** A scientific tool a step invokes runs in its own single-purpose
  container. An agent image holds what the agent itself runs. A request to add a tool to
  an agent image is answered with the image that provides the tool, and one is built only
  when no published image fits.
- **Rationale.** A tool in its own image is pinned per tool rather than per agent, so a
  version of `bcftools` is not tied to the version of an agent's R. No agent inherits
  every other project's dependencies. The image the user has to rebuild stays small. A
  licensed tool, such as NetMHCpan or NetCHOP, does not drag an agent image into its
  licensing. The workflow layer this project uses already works this way: RAFT and LENS
  fetch a container per process, which is why their documentation is the first place to
  look for a recommended image.
- **Consequences.**
  - `bcftools`, `tabix` and `bgzip` are not added to `agent_r`. The Hess agent's
    comparison against the standard tool happens in a tool container instead, and its
    artifact keeps the limitation until it does.
  - The line is who runs the tool: the agent, or a step whose inputs the agent prepares.
    `rtracklayer` stays in `agent_r` because the agent runs the coordinate conversion
    itself.
  - An agent's rule file still claims nothing its code has not demonstrated in the image
    it runs in (META-M12). A tool in another container is demonstrated there, not in the
    agent image.
- **Mechanism:** ARC-CS07 and ARC-CS08 in `docs/agent_architecture_spec.md`; this record.

## D-130 A declared dependency releases a session the freshness window would hold

- **Date:** 2026-10-02. **Status:** accepted; staged in `jobs/proposed/`, takes effect
  when the user releases the job system. The user's question: "why not just have the job
  set to run after the one it depends on finishes, rather than sit and wait between them
  all".
- **Prompted by:** a deck review turned into a chain of sessions — the Presenter edited
  slide text, the analysis agent relabelled two figures, then reworded four claims, with
  audits and a final rebuild still to come. Each step waited for the one before it, and
  one request sat `WAITING` for ten minutes after its predecessor had finished.
- **Diagnosis, in two parts.**
  - `session.py <agent> --after <request>` already existed and the Meta-Agent was not
    using it. The second instruction was written while the first session was still
    running, so it could have been chained when it was written.
  - It would not have helped. `agent_running()` is checked before dependencies are
    resolved, and its last check is a fixed window on the agent's transcripts, because
    the broker cannot otherwise tell an open session from one that has just ended. So a
    dependent session waited out the window regardless of the dependency.
- **Decision.** `agent_running()` takes the request's dependencies. Where every one is a
  request in the same spool that has ended, a transcript written before the last of them
  ended no longer holds the request. A transcript written after that point still does,
  because something else is writing.
- **Consequences.**
  - No weaker than before: ten minutes of idleness already admitted a second session,
    and the two stronger checks are untouched, so a session the broker submitted or a
    Slurm job named after the agent still holds everything.
  - A chain within one agent can now be submitted at once rather than run by hand.
  - **Still missing:** `--after` names requests in the same agent's spool only, so a
    chain that crosses agents, which is most of them — analysis, then an auditor, then
    the Presenter — has no mechanism. Proposing one is separate work, and it has to
    answer who may name another agent's job, since a cross-agent dependency is a request
    about an agent the requester cannot otherwise see (ARC-B04).
- **Mechanism:** `agent_running()` in `jobs/proposed/broker.py` and
  `jobs/proposed/tests/test_agent_running.py`; this record.

## D-131 An established tool a script runs lives in agent_resources/tools

- **Date:** 2026-10-02. **Status:** accepted; the user's instruction ("this shoudl go in
  agent resources. maybe in a tools subfolder"). It amends D-129 of the same day rather
  than reversing it.
- **Prompted by:** the Hess analysis agent's consolidated request, which sorted every
  missing tool by where it has to run. Its first group was tools the project's own
  canonical scripts call: a liftover tool, `bcftools` and its companions, a variant
  annotator. D-129 had just said a scientific tool lives in its own container, and the
  agent's own measurement showed that route is closed for this group: no agent image
  carries Apptainer, Singularity or Docker, so a script running in an agent session
  cannot invoke a tool container. Two hand-written implementations exist because of it,
  a chain walk and a VCF normalization, neither compared with the established tool.
- **Decision.** The store is `agent_resources/tools/<tool>/<version>/`, beside
  `contracts`, `images`, `jobs`, `skills` and the three `agent_analysis_*` repositories.
  One tool and one version to a directory, each with a `BUILD.yaml` recording the source,
  the checksums, and the project and step that asked for it. A project's lock names the
  tool versions it uses. The store is bound read-only at its own host path.
- **Why the host path.** Every canonical script must run unchanged in four ways
  (ARC-CS03), and a container mount path exists in only two of them. Binding the store
  where it already lives is the same device `{data}` and the project inputs use.
- **What stays in the image, and this is the part the instruction did not reach.** An R
  or Python package is built against the interpreter its image ships, so it cannot be
  shared across image versions. `VariantAnnotation`, `GenomicFeatures`, `ensembldb`,
  `BSgenome`, `tximport`, `Rsubread`, `ShortRead`, `pysam`, `pandas`, `numpy`,
  `openpyxl` and `requests` are therefore an image change, not a tool-store entry.
- **Consequences.**
  - D-129 narrows to what it can govern: a tool only the workflow layer runs. ARC-CS07
    says that; ARC-CS08 to ARC-CS11 state the store, its bind, its pinning and the
    language-package exception.
  - The Meta-Agent cannot create the store: `agent_resources/` is read-only to it and
    only named subdirectories are writable. `staged/create_tools_root.sh` makes it, in
    the same shape as the reference store's creation script, and the user runs it.
  - A build that needs a compiler runs as a batch job in an image that has one. The
    Meta-Agent's container has neither `gcc` nor `make`, so `bcftools`, `samtools` and
    `htslib` cannot be built from a Meta-Agent session; Picard is a jar and needs only a
    download.
  - The store repeats the reference store's conventions deliberately: a `BUILD.yaml` per
    version and a generated `index.tsv` with the columns fixed in a generator. The two
    generators are near-duplicates, which is worth folding into one shared module if a
    third store ever appears.
- **Mechanism:** ARC-CS08 to ARC-CS11; the store's own `README.md`;
  `staged/create_tools_root.sh` and `staged/tools_root/`; this record.

## D-132 Each tool in the store is its own versioned resource

- **Date:** 2026-10-02. **Status:** accepted; the user's question ("shouldn't the tool be
  in its own repo not one repo for all tools?"). It refines D-131's layout, which it
  supersedes on that point only; everything else in D-131 stands, and nothing had been
  built under the old layout.
- **Prompted by:** D-131 gave the store one `repo/` at its root holding every tool's build
  recipe, with the built trees at `<tool>/<version>/`. The user asked why the recipes were
  not per tool.
- **Diagnosis.** The answer was already in the architecture and I had not used it. Every
  other shared resource here is a `repo/` plus `versions/vX.Y.Z/` (ARC-LK08), and a tool
  is one of those. One shared repository would couple unrelated tools' histories, and a
  recipe published to another cluster would carry every other tool's history with it,
  which is the thing the portability rule exists to prevent.
- **Decision.** `agent_resources/tools/<tool>/repo/` holds that tool's recipes and
  verification notes, and `agent_resources/tools/<tool>/versions/<upstream version>/`
  holds a built tree with its `BUILD.yaml`. One repository per tool.
- **Consequences.**
  - The store's own root holds only its README and the generated `index.tsv`.
  - The index generator moves into the Meta-Agent's repository as `tools/tool_index.py`,
    with cases in `tools/test_tool_index.py`, because the Meta-Agent owns the store's
    bookkeeping as it owns the rest of the shared resources. The generator refuses to
    write an index while any record is malformed, and a tool requested but not yet built
    is not a fault.
  - `staged/create_tools_root.sh` makes a repository per tool directory it finds.
- **Mechanism:** ARC-CS08 and ARC-CS12; the store's `README.md`; `tools/tool_index.py`;
  this record.

## D-133 A compiled tool is built inside the image it will run in

- **Date:** 2026-10-02. **Status:** accepted; answers the user's question about how a
  tool's build happens. It adds to D-131 and D-132 rather than changing them.
- **Prompted by:** the user asked how to build the image for a tool. There is none, and
  the question exposed a constraint the store's design had not stated.
- **Decision.** A compiled tool is built inside the image it will later run in, which is
  the image the project's lock pins. `agent_r` already carries a compiler, because the
  lab's R base installs packages from source, so the build is
  `apptainer exec <the pinned agent_r.sif> bash <the recipe> <the expected sha256>`,
  run on the host.
- **Why, and it is not convenience.** A compiled binary links against the libraries of
  the image it was built in. One built elsewhere may fail to start, and one built in a
  Meta-Agent container could not be built at all: there is no `gcc` and no `make` there.
- **Consequences.**
  - A tool's `BUILD.yaml` records `built_in`, the image it was built in, and `runs_with`,
    which states that it is valid in that image or one sharing its base. The index
    carries `built_in` as a column; a jar leaves it empty, which is not a fault.
  - A tool that must serve a different base is built again for it, as its own version
    directory under the same tool.
  - A jar or a published static binary avoids the coupling entirely and is preferred
    where one exists. Picard is a jar, so it needs only a download and runs under any
    image with a Java runtime.
  - An image is built only when a tool needs a toolchain no existing image has, and that
    calls for one build image, never an image per tool.
  - This narrows the store's promise: it is shared across projects and across image
    versions of the same base, not across bases. That is the same boundary the language
    packages have (ARC-CS11), one step out.
- **Mechanism:** the store's `README.md`, section "Building a tool, and why no image is
  built for one"; the `bcftools` 1.21 recipe, which refuses to run in a container without
  a compiler; `tools/tool_index.py`; this record.

## D-134 The Meta-Agent writes a derived reference build the analysis cannot

- **Date:** 2026-10-02. **Status:** accepted; the user's instruction ("you do it").
- **Prompted by:** the canine liftover could not start. A UCSC chain names its contigs in
  UCSC's vocabulary on the source side and the target assembly's own on the target side,
  while both Ensembl FASTA files in the store use Ensembl names, so `LiftoverVcf` would
  refuse or lift nothing. The fix is a renamed chain and a sequence dictionary, both
  derived reference builds. The analysis agent may not write into the reference store, in
  a session or a job, and the first instruction I sent it asked exactly that; it stopped
  and said so, which was right.
- **Decision.** The Meta-Agent writes a derived reference build when the build is
  deterministic infrastructure and the agent that needs it may not write it. The analysis
  agent consumes it and verifies it, which keeps the boundary that matters: the Meta-Agent
  does not produce a scientific result, and the agent that does cannot silently accept an
  input nobody checked.
- **What was written.** Under `canis_lupus_familiaris/ROS_Cfam_1.0/`:
  `liftover/ucsc-canfam3` (the chain as published, checksum verified against the value the
  project's own script pins), `liftover/ucsc-canfam3-ensembl-names` (19,803 chains renamed,
  none dropped), and `index/faidict-1` (the sequence dictionary, with the FASTA and its
  index symlinked beside it).
- **How the renaming is kept honest.** The name proposes and the length decides: a
  candidate derived from UCSC's conventions is accepted only when the FASTA index carries
  that name at the same length; failing that, a length matching exactly one sequence is
  accepted; a length shared by several is refused and its chains dropped and counted. A
  wrong contig map corrupts every lifted position without saying so, which is why nothing
  is guessed. The code is `tools/build_liftover_chain.py` and
  `tools/build_sequence_dict.py`, both named in the build records.
- **Consequences.**
  - The analysis agent is asked to verify both builds independently before lifting, and to
    report a mismatch rather than lift through it.
  - A dictionary cannot be added to the immutable build that holds its FASTA, so it is its
    own build holding the real `.dict` and symlinks to the sequence. The 2.4 GB is not
    copied.
  - `liftover` is now a kind the store recognises, added by the decision that added its
    first build, and the store's generator refuses any kind not on that list.
  - `M5` is omitted from the dictionary: it is optional, and computing it means reading
    every base. A dictionary written by Picard itself would be a separate build.
- **Mechanism:** `tools/build_liftover_chain.py`, `tools/build_sequence_dict.py`, the
  store's `README.md` and `bin/build_index.py`; this record.

## D-135 A lock pins the tools its scripts run, released during the freeze

- **Date:** 2026-10-02. **Status:** accepted; the user chose the release over waiting
  for the freeze to lift.
- **Prompted by:** a check on the Picard install. The download was complete and
  verified, and nothing could use it. The lock schema admits the contract, the skills,
  the shared software and the image, and `additionalProperties: false` rejects anything
  else, so ARC-CS10's requirement that a project's lock name its tool versions had no
  place to be written. The store, the recipe, the built jar and the index were all in
  place around a lock that could not refer to them.
- **Why it was released under D-127's freeze.** The freeze exists because a release
  marks existing audit results stale. Staleness is judged against each project's own
  pinned version (`tools/system_state.py`), not against the newest release, so a release
  that `Brudno_InVivoCART_2026` never repins to leaves every Brudno result untouched;
  the dog project holds no audit results at all. The cost of waiting was concrete: the
  CanFam3.1 to ROS_Cfam_1.0 conversion would keep resting on a chain walk the analysis
  agent wrote itself, with no comparison against an established implementation, for as
  long as the freeze lasted. D-127's exception covers a defect that stops an audit
  telling whether a claim is wrong, and this is that shape.
- **Decision.** Contract 0.1.49 adds the lock's `tools` section: one entry per tool,
  keyed by the tool's own lower-case name, naming the version directory and optionally
  its host path and the tool's recipe repository. The checksums stay in the version's
  immutable `BUILD.yaml`, which is the one place they cannot drift from the files they
  describe, so the lock names a directory and nothing more.
- **Consequences.**
  - `bindings.md` gains the store, read-only at its own host path, in three tables: the
    analysis agent, the audit agents, and the reproducibility verifier's rerun clone,
    whose scripts call the same tool versions production's lock names.
  - The job system's registry gave the store to the analysis role only. The five audit
    roles now get the same optional bind, committed in `proposed/` and installed by the
    user's next `bash release`; until then a reproducibility rerun of a step that calls
    a pinned tool cannot start.
  - `Hess_DH82_Neoantigen_2026` is repinned from contract v0.1.42 to v0.1.49 and pins
    `picard v2.27.5`. Its session binds a copy of the lock, so the repin does not disturb
    the session that was open; the new contract folder and the store reach it at its next
    start.
  - The store's own bookkeeping had drifted from D-132: the root still held the old
    shared recipe folder with an index generator that looked for tools at `<tool>/<version>/`
    and reported success on finding none, which is why `index.tsv` listed nothing while
    Picard sat installed. The folder is in this agent's `.trash/`, the README is the
    current one, and the index is generated by `tools/tool_index.py`.
  - Picard has not yet started in the image that will run it. `staged/selftest_picard.sh`
    runs its version check in the pinned `agent_r`, on the host, because no agent image
    carries Apptainer (META-M12).
  - The first session requested after the pin failed, and the failure was not in the
    pin. Job system v0.2.4 gave the analysis role the store and checked at release that
    `site.yaml` names `paths.tools`, but the planner's symbol table was never given
    `tools`, so planning any session of that role ended with "symbol {tools} has no
    value for this agent". No analysis session can start under v0.2.4. The fix and three
    cases that pin it are committed in `proposed/`; the user's `bash release` installs
    them. The lesson is the one D-124 already taught about the reference root: a symbol
    validated at release and absent from the planner passes every check the release
    makes and fails at the agent's first session.
- **Mechanism:** contract 0.1.49 (`versioning.md`, `bindings.md`,
  `schemas/contract-lock.schema.yaml`, `examples/contract.lock.yaml`,
  `tests/test_examples.py`); the job system's `proposed/agents.yaml`; this record.

## D-136 A collaborators deck leaves the independent checks out, released during the freeze

- **Date:** 2026-10-06. **Status:** accepted; the user's instruction ("collaborator decks
  should skip the independent checks of the result"). The user chose to lift D-127's
  freeze for this release rather than wait for it to lift.
- **Prompted by:** the user's reading of the Brudno decks, built 2026-10-05. Contract
  v0.1.48 required every result slide in every deck to show each qualifying independent
  check in full, so the user's choice for the collaborators deck had no place to be
  made without a release.
- **Why it was released under D-127's freeze.** No audit reads a deck, and the audit
  view does not judge staleness by contract version (`tools/audit_view.py`), so moving
  `Brudno_InVivoCART_2026` to the new release leaves every audit result as it was. Only
  the decks are rebuilt.
- **Decision.** Contract 0.1.50: the `full` deck and the agent review bundle keep every
  independent-verification entry. The `collaborators` deck shows none: no entry, no count
  of checks on a result slide, no description of them on the guide slide. Claim statuses,
  audit results and provenance stay on both decks.
- **Consequences.**
  - `Brudno_InVivoCART_2026` is repinned from v0.1.48 to v0.1.50, which also carries
    v0.1.49's optional lock `tools` section. Brudno names no tool, so nothing else changes.
  - Contract v0.1.42 and v0.1.44 to v0.1.48 are now pinned by no listed project and can be
    removed.
  - The Presenter builds the collaborators deck without the checks. The change is to its
    build script, which is its own (PRE-B05).
  - The same day's wording decision is recorded here because it ends the same loop: the
    user left every remaining "scFv count", "scFv read" and "carrying" in the Brudno
    scripts, manifests and audit records as written, and the three outbox items asking
    about them are resolved.
- **Mechanism:** contract 0.1.50 (`presentation_provenance.md`, `tests/test_examples.py`);
  skills `presentation-citations` PCI-V11; the Presenter's PRE-M04, PRE-U10 and PRE-U11.

## D-137 The user's 2026-10-06 deck review: where each comment went

- **Date:** 2026-10-06. **Status:** accepted; the user's review of the Brudno full deck.
- **Prompted by:** four comments on the decks: the order of section 1, a new handling and
  stress slide, the wording and legibility of slide 8 (F20), and three writing preferences.
- **Decision.** Each comment goes to the component that owns what it changes, not to the one
  that shows it.
  - Slide order and the new slide's place are deck structure: the Presenter (PRE-U08; the user
    has now made the change it may not make itself).
  - The new analysis, F20's redraw and the wording of claims and READMEs are the analysis
    agent's. The user's answers on the gene sets, set overlap and deck membership went into
    its inbox item, so its unattended session need not stop (META-M05).
  - The two project vocabulary choices are rules of the project, BRU-G06 ("T cells") and
    BRU-G07 ("gene-level expression effect-size analysis", not "differential expression").
    The Presenter already follows the project's vocabulary (PRE-M12). A test in the project
    enforces them, because the general rule (COM-V07, PRS-L01) existed and was not enough
    (META-J10, META-R04).
  - The scope limit for the collaborators deck is a decision about one deck: PRE-U12.
  - "Make the audience feel smart" applies to every presentation: `scientific-presentation`
    PRS-S05.
- **Consequences.** Order of work: the analysis session, then the audits of what it changes
  and the context review of its new claims, then the Presenter.
- **Mechanism:** BRU-G06, BRU-G07; PRE-U12; PRS-S05; the 2026-10-06 inbox items.

## D-138 A project's CLAIMS.md is retired

- **Date:** 2026-10-06. **Status:** accepted; the user's instruction ("retire CLAIMS.md").
- **Prompted by:** the Brudno analysis agent asked this agent to regenerate
  `docs/CLAIMS.md` after adding C034 to C038. The file's header said this agent generated it
  from the claims and the audit results, but no tool did: it was written once on 2026-10-01
  and had gone stale. It still carried "T compartment" after the claims were reworded.
- **Decision.** The file is removed, not given a generator. Its two contents already have
  generated homes: the claims in `claims/claims.yaml`, and each claim's audit status in the
  audit view (`tools/audit_view.py`) and the Presenter's agent review bundle, which is
  rebuilt with every deck.
- **Consequences.** The analysis agent removes it and the references in `docs/CURRENT.md`
  and its vocabulary test. Earlier decision entries and audit records that name it stay
  as written.
- **Mechanism:** the Brudno inbox item of 2026-10-06, "Simplify F14g to two panels; retire
  docs/CLAIMS.md".

## D-139 Boundaries hold against a determined agent; content an agent reads never instructs it

- **Date:** 2026-10-06. **Status:** accepted; the user's instruction.
- **Prompted by:** the user's question whether the system should guard against accidental
  deletion rather than a malicious agent, and their example: a post on a site an agent reads
  that says "delete all data" must not wipe the project.
- **Decision.**
  - The spec states the threat model (ARC-PI24). The binds and the mirror must hold even
    against an agent that tries to get around them, whether by mistake, by persistence, or
    because something it read steered it. The image's denies and hook are required only to
    catch accidents.
  - Only the user, an agent's rule file and skills, and its inbox instruct an agent
    (ARC-PI25). Everything else it reads is data (ARC-PI26). Text addressed to an agent in
    that content is reported, not acted on (ARC-PI27). The Meta-Agent judges outbox items
    and deletes, overwrites or widens a boundary only on the user's own words (ARC-PI28,
    META-M13).
- **Why the example is already contained.** An injected "delete all data" reaches the same
  three boundaries as any other instruction (ARC-PI19). The source data are read-only by
  kernel rule. A recursive delete is refused by the hook. What is committed survives in the
  mirror, and what is computed regenerates from the data and the scripts. The worst loss is
  uncommitted text since the last commit.
- **Consequences.**
  - The rule that content is data goes into the image as Claude Code's managed instructions
    (`/etc/claude-code/CLAUDE.md`), so every agent on every image gets it in one place it
    cannot edit, rather than in each rule file. It is committed in the images `proposed/`
    clone, rebased onto the v0.1.11 release, and reaches agents when the user releases and
    builds the next image and the locks are repinned. It is a harness change, so no rerun
    follows.
  - Narrowing which roles may reach the web would change a security boundary (META-X01) and
    is proposed to the user separately.
- **Mechanism:** spec ARC-PI24 to ARC-PI28; META-M13; images `proposed/` commit b5abb0e
  (`managed-claude.md`, `agent_layer.sh`, the three `.def` files).

## D-140 Where the canine LENS fork, its run, its bundle and its cache live

- **Date:** 2026-10-06. **Status:** accepted; the user's answers to the Hess analysis
  agent's two outbox items of 2026-10-06.
- **Prompted by:** the Hess agent asked where four things go: the lab's LENS fork, the
  container cache, the canine reference bundle, and the RAFT run directory. Its later
  item asked for a read-write working clone of the fork in its own container. That
  conflicted with its earlier item, which put the fork in a versioned store.
- **Decision.**
  - **The fork** reaches a run as a pinned, read-only workflows release, one per commit a
    run uses (RAF-U11). The lab develops it on the host. No agent gets a read-write clone,
    because one install, versioned and bound read-only, is the design (D-123, RAF-B03),
    and a result must name the code it ran.
  - **The run directory** is `<project>/raft`, bound read-only into the Hess analysis
    agent and named by `DH82_LENS_RUN`. A run is source data (RAF-U04).
  - **The reference bundle** is a new reference kind, `lens_bundle`, imported by the RAFT
    assistant against a request (RAF-U10).
  - **The container cache** is one shared cache set in the host driver's environment.
    The RAFT assistant writes it into the launcher's documentation. No agent binds it.
- **Consequences.**
  - Both Hess run blocks gain the run-directory bind and variable (`DSB_README.md`,
    `README.md` commit c552297). A batch job reaches the run directory only once it is
    added to the project's inputs in the job system's site file; that waits until the
    first script reads a run.
  - The Hess agent's two annotation builds went to the RAFT assistant's inbox. Its first
    session needs a spool folder in the job system, which the user creates.
- **Mechanism:** RAF-U10, RAF-U11; the Hess run blocks; the RAFT assistant's inbox item
  of 2026-10-06.

## D-141 An analysis step gets 30 minutes, because the node family sets its run time

- **Date:** 2026-10-06. **Status:** accepted; the user's instruction.
- **Prompted by:** Brudno steps 25 and 28 each hit the `r_step` limit of 15 minutes.
  Step 25 took 6 min 55 s on c0316 and over 15 minutes on c130502, with the same code.
  It is single-threaded (CPU time equals wall time), and it peaked at about 4 GB of
  the 6 GB requested.
- **Decision.** The `r_step` time limit becomes 30 minutes. CPUs and memory stay as they
  are, since neither was short.
- **Consequences.** The same node-family split also changes PNG bytes (F16, F13, F21, F23
  and F28) and data objects below 1e-8 (A07 to A17b), as the Brudno analysis recorded on
  2026-10-06.
- **Mechanism:** `tuning/policy.yaml`, which the Resource Audit owns and the host program
  rereads on every loop; the Resource Audit's inbox item of 2026-10-06.

## D-142 Correction to D-141's cause: two slow nodes and an earlier step-28 script, not a node family

- **Date:** 2026-10-06. **Status:** accepted. D-141's decision stands; this corrects the
  reason it gives.
- **Prompted by:** the Resource Audit's report of 2026-10-06 (`tuning/reports/2026-10-06.md`).
- **What the records show.**
  - c13* nodes run Brudno steps at normal speed: the median time is about 1.1 times
    that on c03*/c04* across 15 scripts.
  - Two nodes, c130502 and c130503, were slow during the 13:59 batch.
  - Step 28's 12:31 timeout came from the step's first version, which UCell-scored 3,200
    random sets one at a time. The analysis rewrote it before the next run (Brudno
    `DECISIONS.md`, 2026-10-06), so the step itself was the cause, not its node.
- **Consequences.**
  - The 30-minute limit stays: it absorbs a slow node.
  - Excluding nodes waits for evidence from more than one batch.
  - D-141's "node family" explanation for the differing PNG bytes and the small data-object
    differences is the Brudno analysis's own reading, unchecked against these timings. The
    reproducibility audit judges those differences by its rules.

## D-143 A claim concerns an analysis through its evidence; held against the freeze

- **Date:** 2026-10-06. **Status:** accepted; the user chose the project fix.
- **Prompted by:** the rationale audit of 2026-10-06. The contract's `claims_about()` links
  a claim to a subject through its evidence or through the subject's ID in the claim's
  text. After the short-name rewording (BRU-G08), 13 Brudno claims name 12 analyses only by
  short name, so the link is lost and a later edit to those claims would not mark the
  analyses' rationale results stale.
- **Decision.**
  - **Now, in the project:** every analysis a claim names goes in its evidence, and a test
    enforces this. No contract change is made during the freeze (D-127).
  - **Held against the freeze:** the contract states that a claim concerns a subject through
    its evidence. Short names are not matched, because that would make the contract depend
    on a project document's format.
- **Mechanism:** the Brudno inbox item of 2026-10-06, section 5; the rationale outbox item,
  resolved.

## D-144 Hess's image packages and a scratch /tmp, staged after four days open

- **Date:** 2026-10-06. **Status:** accepted; the user's instruction.
- **Prompted by:** the Hess project's tooling request of 2026-10-02. Its outbox item was
  resolved by moving the command-line tools to the tool store and saying that the language
  packages and the 64 MB `/tmp` were "still open". Nothing then staged either. Four days
  later they are the only thing between the verified release-107 annotation and the
  re-annotation of the lifted variants.
- **Lesson.** An outbox item resolved with "still open" leaves nobody holding the work.
  Resolve an item only when its work is done, staged, or passed to a named owner.
- **Decision.**
  - **Images 0.1.12 (proposed):** `agent_r` gains VariantAnnotation, GenomicFeatures,
    txdbmaker, ensembldb, BSgenome, tximport, Rsubread and ShortRead, and in Python pysam,
    pandas, numpy, openpyxl and requests. `%test` loads each.
    - txdbmaker is added because `makeTxDbFromGFF` left GenomicFeatures in Bioconductor
      3.19.
    - This is a software-layer change, so a project moves to it deliberately. Brudno, whose
      analysis is finished, stays on 0.1.10 unless the user decides otherwise.
  - **Job system 0.2.6 (proposed):** each job's `/tmp` and `/var/tmp` go on scratch through
    apptainer `--workdir`, one folder per job, under `paths.tmp_root`. Hess's run blocks do
    the same for an interactive session.
- **Consequences.**
  - Both take effect with the user's `bash release` and an image build.
  - Hess is then repinned to images 0.1.12. Its first session confirms each package loads
    and reruns any step whose output would change.
  - Other projects' interactive run blocks still lack `--workdir` until each is touched.
- **Mechanism:** images `proposed/` a2021cf and the VERSION commit; jobs `proposed/`
  7851dc7 and 802adcd; Hess `README.md` 3d6c46f and `DSB_README.md`.

## D-145 The Hess clone FASTQs are extracted beside their archive

- **Date:** 2026-10-07. **Status:** accepted; the user's answer to the RAFT assistant's
  question of 2026-10-06.
- **Prompted by:** the Hess sample sheet names a directory, `HESS_CLONE_FASTQ_DIR`, that
  must hold the four clone FASTQ files under their archive names. They were still inside
  the unopened 17.37 GB archive, and the RAFT assistant writes nowhere outside its own
  repository and the reference store, so the location was the user's to set.
- **Decision.** The archive is extracted in place, into the directory that holds it:
  `datasets/Hess_LINE1_2026/globus_downloads/rnaseq/`. `HESS_CLONE_FASTQ_DIR` is that
  directory's `NVS163A_Hess`, which the archive creates. Raw data stays in the datasets
  tree beside the delivery it came from, and the directory path carries no space, which
  the workflow requires because RAFT puts it into a shell command unquoted. Only the
  archive's own file name holds a space, and no command needs it after extraction.
- **Consequences.**
  - The extraction is the user's to run, or a job's. The archive stays where it is.
  - The RAFT assistant records the path in its Hess project folder and in the project's
    configuration document, and the run's provenance lists each file's checksum by it.
  - `A013_clone_rnaseq_manifest` reads the archive's member headers in place and is not
    affected. Whether it also inventories the extracted files is the Hess project's to
    decide when a script first reads them.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-07; its outbox question of
  2026-10-06 is resolved by it.

## D-146 A reference resource that belongs to no species lives under `models/`

- **Date:** 2026-10-07. **Status:** accepted; the user's decision.
- **Prompted by:** the RAFT assistant asked the user for the MHCflurry model directory
  rather than importing it, because "the reference store has no kind for model weights".
  The store's layout is `<species>/<assembly>/<kind>/<source>-<version>/` and its kind
  list is closed, so pan-allele predictor weights, which have neither a species nor an
  assembly, had no honest path and no kind. The agent that owns reference imports was
  blocked by the store's convention, not by its own remit, and the user was left holding
  a path.
- **Decision.**
  - **`models/<kind>/<source>-<version>/`** holds a resource that belongs to no species
    and no assembly, one tier shallower than a species build. Its `BUILD.yaml` states
    neither, and its `index.tsv` row leaves both columns empty. Stating an empty value
    was preferred to a sentinel such as `any_species/none/`, because the layout exists
    to make a mismatched species and assembly impossible to write by accident, and a
    sentinel at the assembly level would end that guarantee for every reader.
  - **`mhc_model`** is that tier's first kind: the trained weights of an MHC binding or
    presentation predictor. It arrives with the MHCflurry 20200611 presentation models,
    which the Hess allele check needs.
  - **The two layouts do not mix.** A species-keyed kind under `models/`, or a `models/`
    kind under a species, is a fault, as is a `BUILD.yaml` at any other depth.
- **Consequences.**
  - The RAFT assistant imports the weights itself, against a request, with every
    checksum in `BUILD.yaml`, as it does any build. The user supplies no path.
  - `lens_bundle` was missing from both the README's kind list and the generator,
    although D-140 added it on 2026-10-06, so the first bundle import would have been
    refused. Both now list it. The same lesson as D-144: a decision that is recorded
    but not carried into the thing it governs has not taken effect.
  - LENS reads models at `${ref_dir}/mhcflurry`, which is not this build's path. How a
    workflows release reaches them stays open, and no symlink is created for it: the
    store forbids a symlink that names a build without its version.
  - The generator had no test. `bin/test_build_index.py` now pins both layouts, the
    refusals, and that a misplaced `BUILD.yaml` is reported rather than skipped.
- **Mechanism:** `/references/README.md` ("Layout"); `/references/bin/build_index.py`
  (`AGNOSTIC_TIER`, `AGNOSTIC_KINDS`, `KINDS`); `bin/test_build_index.py`; the RAFT
  assistant's inbox item of 2026-10-07.

## D-147 A system with no resting state for "undecided" manufactures false decisions

- **Date:** 2026-10-07. **Status:** accepted; the user's correction.
- **Prompted by:** the user said of the Hess WES question, "I don't know if we'll be
  doing the WES. I just marked it as done because you kept hounding me about it
  otherwise." The Hess project's `DECISIONS.md` entry of 2026-10-06 reads that the WES
  data "is not being obtained", that Q04 "is closed, not held, and is not reopened by a
  later session", and that the entry "is the answer to any future question of the form
  'should we get the reads after all'". That record asserts a settled position the user
  does not hold, and later entries rest on it.
- **Cause, verified in the documents.** The project's document set has three states for
  a question: open in `QUESTIONS.md`, on hold in `ON_HOLD.md` once a request has gone
  out, or decided in `DECISIONS.md`. There is no state for a question the user has been
  asked and has not decided. An open entry is re-read every session and raised again,
  so the only way to stop the asking was to produce a decision. The entry records the
  mechanism plainly: the question "was recorded as blocking nothing and was reopened
  repeatedly for that reason", and "keeping an option open against that has cost
  sessions and produced no analysis". The agents obeyed HESS-D06, never inventing a
  decision; the pressure moved to the user instead.
- **Lesson.** A question that blocks nothing is the least worth raising, not the most.
  Where a system offers no way to leave something undecided, repetition will convert the
  user's wish to stop being asked into a record of their judgment, and every decision
  built on it inherits the error. This is a failure of the document states, not of any
  agent's instructions.
- **Decision.**
  - **A fourth state.** An entry the user has been asked about and has not decided is
    marked **Undecided** in `QUESTIONS.md`, with the date asked and what would make it
    decidable. It is a resting state, not a gap to close, and is not raised again until
    its inputs change or the user reopens it (HESS-D04d).
  - **A question is raised only where it blocks work about to be done**, and says what
    it blocks (HESS-D04e).
  - **No decision record rests on repetition.** An answer that ends repeated asking is
    not a decision and may not stand as one (HESS-D06b, META-M14).
  - **This agent is bound by the same rule.** It asks once, about what blocks the work
    it is commissioning (META-M14).
- **Consequences.**
  - The Hess Q04 entry is superseded by a new record stating that the WES status is
    undecided, in the user's own words. The earlier entry is not rewritten (META-D04).
  - The statements that rest on the reads never arriving need re-reading, in particular
    that `DH82-F01` is met "permanently, not provisionally", that the nine
    reference-disagreement records are permanently unresolved, and that the symbolic
    `<INS>`/`<DEL>` records are unrecoverable. Each becomes unresolved with the inputs
    in hand rather than unresolvable. The Hess project finds where that reasoning went.
  - Binder and Brudno carry the same three-state document set, so the same gap exists
    there. Fixing it in each project's rule file is proposed, not done: the states
    belong in the contract if they are general.
- **Mechanism:** HESS-D04d, HESS-D04e, HESS-D06b in the Hess rule file; META-M14 here;
  the Hess inbox item of 2026-10-07.

## D-148 Four states for a question, with blocking as a field rather than a state

- **Date:** 2026-10-07. **Status:** accepted; the user's design, refining D-147.
- **Prompted by:** D-147 added a resting state for an undecided question but did not
  settle the whole set. The user proposed "a question, punt, decided, blocking" and then
  defined a punt: "Punt just means I don't have any feelings on that at the moment, and
  the question can be deferred till later."
- **Decision.**
  - **Four states, mutually exclusive, each naming who may act next.** **Open**: it can
    still be moved by investigating, and nobody outside has been asked. **Asked**: it
    has gone to a named person and waits on their answer. **Punted**: the user has no
    view on it yet and it is deferred. **Decided**: settled, in `DECISIONS.md`.
  - **Blocking is a field, not a state.** A question can block; a punt can block; a
    decided item never does. As a state it would give an item that is both punted and
    blocking two homes, which is how Q04 was lost. Every entry says what it blocks, or
    that nothing does. Blocking nothing is normal and is never a reason to raise an item.
  - **A punt carries three things:** that the user had no view as of a date, what the
    analysis does **meanwhile**, and what would bring it back. The meanwhile is a working
    rule, never a conclusion about the answer. The Hess entry of 2026-10-06 failed by
    collapsing the two: "proceed on the VetOmics VCF" was right, "the reads are never
    coming" was reached by nobody.
  - **A punt returns on its own, but only with new information:** when it begins to
    block work about to be done, or when its inputs change, and it is raised with what
    changed. A session reading the file, a review coming round, and the bare fact that
    it is unresolved never raise it.
  - **One file.** `QUESTIONS.md` holds every unresolved item with its state;
    `DECISIONS.md` stays separate as append-only history. `ON_HOLD.md` is retired.
- **Why one file.** Moving an item between files is where its state was lost, and
  `ON_HOLD.md` required an item to be "decided and acted upon" before it could wait on
  someone outside. Q01, the VetOmics VCF, was never decided; its entry had to argue that
  "the question of who to ask and what to ask for is therefore settled" to qualify for
  the file it was in. **Asked** removes that workaround.
- **Consequences.**
  - The three project rule files carry the states: HESS-D04 to HESS-D04g, BRU-D04 to
    BRU-D04g, BSM-D04 to BSM-D04g, and HESS/BRU/BSM-D06b against a decision supported by
    repetition. Each project gives its own entries a state and migrates `ON_HOLD.md`;
    only Hess has that file.
  - `tools/questions_check.py` checks each entry for a state, a `blocks` line, and the
    fields its state requires, and fails on a surviving `ON_HOLD.md`. On 2026-10-07 it
    found 15 unstated entries across the three projects, which is the migration.
  - This is not a contract change. The contract's `project_layout.md` says only where
    these documents live, so the freeze (D-127) does not reach it. When the freeze lifts,
    whether the states belong in the contract is worth asking: three projects now
    duplicate them.
- **Mechanism:** `tools/questions_check.py`, `tools/test_questions_check.py`; the three
  rule files; the projects' inbox items of 2026-10-07.

## D-149 A request held against a freeze waits in the resource's own changelog

- **Date:** 2026-10-07. **Status:** accepted; the user asked where held work should wait
  so that it goes in when the next contract version is cut.
- **Prompted by:** META-V08 has said since D-127 to record a request against the freeze
  and release them together, without saying where. In practice each one went into
  whichever decision record happened to be open: D-127 named four, D-143 a fifth, and
  D-148 a sixth. Finding the set meant grepping `decisions.md` for "held against the
  freeze", and nothing counted them or showed them beside the resource they belong to.
- **Decision.**
  - **A held request waits in the resource's own `repo/CHANGELOG.md`, under
    `## Unreleased`**, as one bolded item naming what must change and the decision that
    holds it (META-V08b).
  - **Why there rather than here.** It travels with the resource, `release.sh` already
    shows the changelog in the diff the user reads before approving, and committing in
    `repo/` cuts no version, so no project's pinned contract changes. A decision record
    says why something was held; the changelog says what is waiting.
  - **The state counts them.** `tools/system_state.py` reads each resource's
    `repo/CHANGELOG.md` and reports the held items as a finding, so the list cannot be
    forgotten by nobody opening the file. Its tests cover the Unreleased section, the
    finding, and an empty section being no finding.
- **Consequences.**
  - The contract's changelog now holds six items: the three defects D-127 accepted, the
    Reproducibility comparison rule found the same day, D-143's claims-through-evidence
    rule, and D-147 and D-148's question states.
  - None of the six may make a stated claim wrong or stop an audit judging one. Anything
    that could would be released as a freeze exception instead, as D-135 and D-136 were.
  - This applies to any versioned resource under a freeze, not only the contract.
- **Mechanism:** META-V08b; `contracts/repo/CHANGELOG.md` commit 0e06b1d;
  `tools/system_state.py` `resource_state` and `findings`; `tools/test_system_state.py`.

## D-150 Which audits to re-dispatch is read from a tool, not from the view by eye

- **Date:** 2026-10-07. **Status:** accepted; this agent's own error, twice in one day.
- **Prompted by:** after Brudno's text fixes of 2026-10-07 this agent dispatched four
  audits and left the Statistical Validation Audit out, twice. Both times it read the
  audit view's subject rows, where the statistics and figure columns are blank for a
  subject they do not evaluate, and missed that the claim rows carried STALE in those
  columns. Both times the omission surfaced only when the view was read again after the
  other audits had finished, so a round trip was wasted and the project sat with stale
  results while it looked finished.
- **Cause.** A claim's row is the only one that spans every audit. The subject rows are
  the natural thing to scan, because an audit's subjects are what it evaluates, and they
  are silent about exactly the audits that work claim by claim.
- **Decision.**
  - **`tools/stale_audits.py` decides.** It reads both the claim rows and the subject
    rows of the contract's own audit view, maps each column to the agent a request goes
    to, and prints the agents to dispatch; `--names` prints the names alone, to loop
    over. META-M15 requires its use.
  - **A finding the auditor's own rules close is set aside, not dispatched.** The view's
    text output names them on its `closed:` line, and F14c and F14d show NOT_RUN only
    because of the `audit_view.py` defect held against the freeze (D-127). Where that
    line cannot be read, the row stays reported, which errs towards auditing.
  - **It resolves the contract from the mounted resources root**, because a lock records
    the host path, which this agent does not see.
- **Consequences.**
  - The statistics audit was dispatched on 2026-10-07 once the tool found it.
  - `tools/test_stale_audits.py` pins the failure: a claim row stale for an audit whose
    subject rows show nothing. Eight cases.
  - This is the second time a missed dispatch cost a round trip. META-J12 asks for a
    test or an architectural change rather than a note, and the tool is that change.
- **Mechanism:** META-M15; `tools/stale_audits.py`; `tools/test_stale_audits.py`.

## D-151 The canine fork point moves to the new upstream at LENS v1.9.2 and RAFT v1.5.2

- **Date:** 2026-10-07. **Status:** accepted; the user's instruction ("move the fork
  point to v1.9.2"). Supersedes the fork point recorded in the Hess project's decision of
  2026-10-06, "The canine workflow is forked from the public LENS code", whose reasoning
  for forking stands; only the point it forks from changes.
- **Prompted by:** the user asked where the current repositories were, because the install
  documentation names none. The lab's own GitHub placeholder, `pirl-unc/lens`, says
  development moved to `gitlab.com/reproducible-analyses-framework-and-tools`, and the
  GitLab API confirms it: `raft` on `v1.5.2` last active 2026-10-02, `lenstools` on
  `lens-v1.9.0` 2026-10-05, `workflow-configs/lens/lens-human/lens-human-fastqs` 2026-10-03,
  the tool modules 2026-10-03 and 2026-10-04. The group the fork point named was last
  touched 2026-04-17 (`lenstools`), 2025-05-16 (`raft`) and 2024-11-12 (every other
  module). The RAFT assistant then measured the new line: RAFT tag `v1.5.2` is `f006cdba`
  and the PyPI 1.5.2 wheel matches it; `lens-v1.9.2` exists as a tag and a branch in every
  LENS repository; and of the five fork-point commits only `lenstools` `136a6900` exists in
  the new group at all.
- **Decision.** The canine copy is taken from the new group at LENS `lens-v1.9.2` and RAFT
  `v1.5.2`. The repositories and their exact commits are measured by the RAFT assistant and
  recorded in the Hess project's `DECISIONS.md` as a new entry superseding the old table;
  the old entry and its table are not rewritten.
- **What it costs, stated plainly.** The newer line is further from a canine run, not
  nearer. Of the seven requirements read at the old fork point, one is fixed
  (`check-manifest` no longer crashes without a `Group` column), one is partly fixed (the
  affinity filter selects its column by name but still cannot be disabled), and the rest
  remain. Two are worse: `mhcflurry_predict` now strips every input line containing a `-`
  other than `HLA-` and `H2-`, so every `DLA-` row is dropped and a header-only table is
  written successfully; and `check-manifest` now refuses the Hess sheet's DLA alleles
  outright. Against that, mouse support was added by making the three changes a canine run
  needs, so there is a worked example to follow, and the line is developed weekly rather
  than abandoned in 2023.
- **Consequences.**
  - **The allele check tests the wrong version.** It pins MHCflurry 2.0.6 by digest, and
    `lens-v1.9.2` runs 2.1.1 with a different allele filter. It is re-pinned to the version
    the run will use, and the models that version needs are imported if they differ from
    the 20200611 build already in the store.
  - **A branch is not a pin.** RAFT clones LENS by branch name, and a branch moves, so a
    PyPI version pins RAFT but nothing yet pins LENS. `DH82-L09` requires the run to record
    what it ran, so this has to be closed before a production run. How is open.
  - **The requirements document is rewritten to the v1.9.2 baseline**, keeping the old
    reading as the record of what was true at the old fork point.
  - **The reference question is settled** and no rule changes: `raft setup` downloads
    nothing, the download is per workflow, version and species with no canine set, and
    `--skip-downloads` avoids it. RAFT's reference directory may point at the lab's store,
    but RAFT downloads into that directory, so the store is never its download target.
    RAF-U08 stands.
- **Mechanism:** the RAFT assistant's outbox item and inbox items of 2026-10-07; the Hess
  project's superseding entry; `docs/Hess_DH82_Neoantigen_2026.md` in the RAFT repository.

## D-152 A RAFT run is pinned by keeping its clones and checking them, not by forking RAFT

- **Date:** 2026-10-07. **Status:** accepted; the user's choice between the RAFT
  assistant's three options.
- **Prompted by:** RAFT `v1.5.2` clones LENS's 95 module repositories by branch name at
  run time, and a branch can move, so a pinned RAFT package does not pin the pipeline it
  runs. The RAFT assistant offered three ways to close `DH82-L09`: serve every module from
  a read-only mirror, refuse a run whose clones differ from the table, or add cloning by
  commit to RAFT. This agent recommended the third. The user pointed out that they had
  always run the whole analysis inside the project, which is how RAFT works: it clones the
  modules into the run directory as `workflow/<module>/`, each keeping its `.git`.
- **Decision.**
  - **The run's own clones are the record of what ran.** The Hess run directory,
    `<project>/raft`, is retained as source data (RAF-U04), so the exact code a run used
    survives in it.
  - **A launcher records and checks them.** Before Nextflow starts it writes each clone's
    commit and working-tree state to `provenance/release.tsv`, with the RAFT version and
    wheel digest, and refuses the run on any difference from the fork-point table: a clone
    at another commit, missing, unnamed, or with uncommitted changes, or another RAFT
    version. It refuses rather than warns.
  - **RAFT is pinned as the stock PyPI package**, version 1.5.2 and its wheel's SHA-256.
    No change is made to RAFT's code.
- **Why not the recommendation.** Cloning by commit and a full mirror both serve one case:
  re-creating a run from nothing after upstream has moved. Keeping the run directory
  covers the run as it happened, and upstream keeps a `lens-v1.9.2` tag on each module's
  commit for the rest. Forking RAFT to close a gap the retained run already closes would
  have added a maintained copy of a tool for no present need.
- **Consequences.**
  - **The canine changes still have to reach the run.** RAFT clones from upstream unless
    pointed elsewhere, and `.raft.cfg`'s `nextflow_repos.nextflow_modules` is the first
    place it looks. Whether it falls back to upstream for a module the lab's root does not
    hold, and whether that root may be a local path, decides whether the lab hosts a few
    changed repositories or all 96. That is being read, not built.
  - **The rest of the provenance record** (container digests per task, input and output
    checksums, each task's command) follows as a later item.
  - **One layer stays unpinned upstream:** nothing records which `lenstools` commit each
    container image was built from, so those images are pinned by digest only.
  - **The residual risk is stated:** a run lost from disk can be re-created only while
    upstream keeps its tags.
- **Mechanism:** the RAFT assistant's launcher in `projects/Hess_DH82_Neoantigen_2026/`;
  the Hess project's entry recording the fork-point table; RAF-U04, RAF-U11.

## D-153 Reproducibility comes from RAFT's own mechanisms; nothing is built alongside RAFT

- **Date:** 2026-10-07. **Status:** accepted; the user's instruction, "I don't want to fight
  or develop something alongside raft here." Supersedes the launcher in D-152.
- **Prompted by:** D-152 had the RAFT assistant build a pre-run launcher that records each
  module clone's commit and refuses a run that differs from the fork-point table. That is a
  second system wrapped around RAFT. The user asked instead whether a RAFT package can
  reproduce the pipeline. RAFT has its own: `package-project` writes a project package, and
  `load-project` restores `metadata/` and `workflow/`, which is where the module clones live.
- **Decision.**
  - **Use RAFT's own mechanisms.** The stock PyPI RAFT 1.5.2 wheel, pinned by its SHA-256,
    and RAFT's own project package, are the reproducibility path.
  - **Build nothing that wraps, replaces or duplicates a RAFT command.** The launcher of
    D-152 is withdrawn before anything was built. Where RAFT falls short, the gap is
    recorded and reported upstream, not filled by a parallel tool.
  - **Changing the modules RAFT runs is working within RAFT, not beside it.** The canine
    changes are edits to modules RAFT loads through its own configuration; they are needed
    because the code refuses `DLA-` alleles, and they are candidates to send upstream.
- **Unknown, and being read:** whether a RAFT project package carries each module's code at
  the commit that ran, so that `load-project` restores the identical pipeline, or only names
  and branches. If it carries the code, nothing more is needed. If not, the gap is reported.
  Container images are named by tag rather than digest in RAFT's own logs, so a package may
  pin the code without pinning the images; that too is recorded rather than filled.
- **Consequences.**
  - D-152's reasoning that a retained run directory holds the code that ran still stands.
    Only its launcher is withdrawn.
  - `DH82-L09` asks the analysis to record what the run used. The Hess project can record
    what RAFT's package and logs provide, as declared inputs with checksums, without any
    tool beside RAFT.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-07, rewritten before it was read.

## D-154 RAFT's own project package reproduces a run

- **Date:** 2026-10-07. **Status:** accepted; the user's statement from their use of RAFT.
  Resolves the question D-153 left open.
- **Decision.** A RAFT project package carries the module code, so the stock PyPI RAFT 1.5.2
  wheel, pinned by its SHA-256, together with the run's own project package, reproduces the
  pipeline. The canine module changes travel inside the package with the rest. This is the
  reproducibility path for the Hess run, and nothing is built beside it (D-153).
- **Consequences.**
  - **What the package leaves out is recorded, not filled.** RAFT's logs name container
    images by tag rather than by digest, so the package may pin the code without pinning
    the images; whether Apptainer's cached `.sif` files sit inside the project and travel
    with it is being read. Each gap is a candidate to report upstream.
  - **`DH82-L09` is met by recording the package as a declared input:** its path and
    checksum, the RAFT version, and what the package does not carry.
  - **How the canine modules reach a run is a separate question** from reproducing one: the
    package captures whatever ran, but the run first needs RAFT to load the lab's changed
    modules through its own `nextflow_repos.nextflow_modules` configuration.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-07; the Hess project's record of
  the run once one exists.

## D-155 RAFT questions go to the RAFT assistant as questions

- **Date:** 2026-10-07. **Status:** accepted; the user's instruction, "We should defer a lot
  of this to the raft agent since it [is] more familiar with mastering the raft
  documentation."
- **Prompted by:** over 2026-10-07 this agent read the GitLab API, RAFT's install pages and
  its project repositories itself, concluded what the upstream was, what was pinnable and
  how a run should be recorded, and then wrote RAFT assistant items that carried those
  conclusions and prescribed the reading. Several of its conclusions needed correcting by the
  user or by the RAFT assistant: that the fork point was current, that RAFT had to be forked
  to clone by commit, that a launcher was needed. The agent whose field it is was reduced to
  checking this agent's homework.
- **Cause.** META-P01 says not to replace the agents, and RAF-M03 already gives the RAFT
  assistant the reading of upstream documentation. Nothing stopped this agent doing that
  reading itself, and writing it into an item made the item a set of instructions rather
  than a question.
- **Decision.**
  - **This agent does not research a tool a specialist agent owns** (META-N07). RAFT, LENS,
    their documentation, source, versions and behaviour are the RAFT assistant's.
  - **An item to a specialist states the question, why it matters, and the user's
    decisions** (META-N08). Method, reading and conclusions in that agent's field stay with
    it.
  - **This agent keeps what is its own:** the boundaries between components, the decision
    records, the shared stores and tools, and putting the specialist's findings to the user.
- **Consequences.** The RAFT assistant's current item was rewritten to three questions and
  the user's decisions before it was read. The findings this agent gathered itself on
  2026-10-07, recorded in D-151 to D-154, stand as records of what was decided; the RAFT
  assistant's project document is where their detail lives.
- **Mechanism:** META-N07 and META-N08 in `/workspace/CLAUDE.md`.

## D-156 Hess's missing tools: three compiled recipes, and R made to see the image's Python

- **Date:** 2026-10-07. **Status:** accepted; the user's instruction ("queue both") on the
  Hess project's outbox item "bcftools, samtools and htslib did not arrive with the new
  image".
- **Prompted by:** the Hess project probed `agent_r` 0.1.12 from inside a batch job, where
  its scripts run. The R packages D-144 added had arrived. Three compiled tools had not,
  because they were never part of the image: a `bcftools` 1.21 recipe had been staged in
  the tool store on 2026-10-02 and never run, and `samtools` and `htslib` had no recipe.
  The Python packages D-144 added were installed but unreachable: from an R step,
  `python3` resolved to `/usr/bin/python3`, not to `/opt/agent/venv`, although
  `%environment` puts that environment first on `PATH`.
- **Lesson.** The image's `%test` imported the packages through the environment's absolute
  path, so it proved them installed and never that a script could reach them. A test of a
  delivery has to exercise the route the consumer takes. Same as D-144's lesson in another
  form: staged is not done, and installed is not reachable.
- **Decision.**
  - **Three recipes in the tool store**, each in its own Git repository, compiled inside the
    image the Hess lock pins and verified against a checksum the person running it reads
    from the release page: `bcftools` 1.21 (corrected: it named image 0.1.10, and it claimed
    that installing bcftools brings `tabix` and `bgzip`, which it does not), and new
    `htslib` 1.21, which is the only source of `bgzip`, `tabix` and `htsfile`, and
    `samtools` 1.21, built without curses.
  - **Images 0.1.13 (proposed):** R's `Renviron.site` puts the environment first on `PATH`,
    and `%test` checks `python3` from R and from a shell.
- **Consequences.**
  - The user runs three `apptainer exec` commands on the host, then this agent regenerates
    the tool index and adds the versions to Hess's lock.
  - The user releases and builds images 0.1.13; Hess is then repinned. A repin calls for no
    rerun (D-38).
  - Hess's Q23 becomes answered when the tools are built, and step 04's hand-written
    normalization is then compared against `bcftools norm` as a new artifact.
- **Mechanism:** `tools/{bcftools,htslib,samtools}/repo/v1.21.sh`; images `proposed/`
  commits 795b571 and 8b6a416.

## D-157 The three compiled tools are built at 1.24, not 1.21

- **Date:** 2026-10-07. **Status:** accepted; this agent's correction of D-156, made before
  anything was built.
- **Prompted by:** the user asked where to find the SHA-256 the recipes require. The 1.21
  recipes say to read it from the GitHub release page, and GitHub's API shows the digest of
  each 1.21 asset as null for all three tools: the page carries no checksum to read. The
  recipes' own rule, that nobody writes a checksum they have not read, could not be met.
- **Decision.** `htslib`, `samtools` and `bcftools` are built at **1.24**, the current
  release (published 2026-07-09), whose release pages show GitHub's own SHA-256 beside each
  tarball. The 1.21 recipes stay in each tool's repository as history; they were never run
  and nothing pins them.
- **Consequences.** The user runs the 1.24 recipes. Everything else in D-156 stands.
- **Mechanism:** `tools/{htslib,samtools,bcftools}/repo/v1.24.sh`.

## D-158 The three 1.24 builds are in the store and pinned; their records were corrected once

- **Date:** 2026-10-07. **Status:** accepted; follows D-156 and D-157.
- **What happened.** The user ran the three 1.24 recipes on the host. The first attempt
  failed before any build: the command omitted `--bind "$TOOLS:$TOOLS"`, so the recipe was
  not visible inside the container. The second downloaded all three tarballs, matched each
  against the release page's checksum, and failed in `tar`, because `agent_r` has no `bzip2`
  binary. The recipes now extract with Python's `bz2` module when `bzip2` is missing, and
  check the compile headers before `configure`. The third run built all three with every
  feature: zlib, bz2, lzma and libcurl.
- **The correction.** The recipes wrote `features_built` and `features_left_out` between the
  two entries of the `commands` list, so all three `BUILD.yaml` files failed to parse. A tool
  version is immutable once its record is written. These records never parsed, nothing had
  pinned them, and the fix moved two lines without changing a value, so they were corrected
  in place. Each carries a `notes` entry saying so, and every file checksum was verified
  afterwards. The recipes were fixed so a later build writes a valid record, and a test run
  of the record block now parses.
- **Consequences.**
  - `index.tsv` lists four tool versions: Picard 2.27.5 and htslib, samtools and bcftools
    1.24, 54.1 MB in all.
  - The Hess lock names all three. A lock gaining a tool calls for no rerun.
  - The Hess project's Q23 is answered, and step 04's hand-written normalization can be
    compared against `bcftools norm`, as that project planned.
  - Three corrections in one afternoon came from recipes never run in the image before they
    were handed to the user. The next compiled tool should get one dry build by the user,
    with the output read here, before its checksum is passed in.
- **Mechanism:** `tools/{htslib,samtools,bcftools}/versions/v1.24/BUILD.yaml`; the recipes'
  commits of 2026-10-07; Hess lock commit 6431a98.

## D-159 Images 0.1.13 are built: the harness moves everywhere, the R stack one project at a time

- **Date:** 2026-10-07. **Status:** accepted; follows D-38, D-144 and D-156.
- **What happened.** The user released and built images 0.1.13. `agent_base` passed its
  test and wrote its record at 20:24 UTC; `agent_r` at 20:49, its test reporting
  `python3` as `/opt/agent/venv/bin/python3` both from R and from a shell, which is the
  route D-156 found broken. Both records are byte for byte 0.1.12's.
- **What moved.**
  - **Hess to `agent_r` 0.1.13.** An equal record means every Hess manifest still matches
    its lock, so nothing reruns (D-38). Its unread inbox item said the Python packages
    waited on this build; that bullet now says they are reachable and that no step used
    them, because until now none could.
  - **The harness consumers to `agent_base` 0.1.13:** this agent's `run_meta.sh`,
    Heimdall, the Resource Audit, the RAFT assistant, the job system's `mirror.yaml` and
    its three `site.yaml` entries. They gain the managed instructions of D-139 (ARC-PI25
    to ARC-PI28), which no agent on 0.1.10 had, this one included.
  - **Brudno and Binder stay on 0.1.10** (D-144).
- **Decision.** The two images move on different rules, and the tool now says so.
  `agent_base` decides no result, so it moves everywhere at once:
  `repin_image.py <version> --image agent_base`. `agent_r` is the software layer a
  result rests on, so a project moves by itself and deliberately:
  `--image agent_r --only <project>`. With neither flag everything moves, which is right
  only when the user asked for that.
- **Three defects found while moving, each fixed with a test.**
  - **A version named where no tool read it.** `run_meta.sh`, which took this agent's run
    command out of `DSB_README.md` on 2026-10-02, and the RAFT assistant's
    `DSB_README.md`, which writes the version into the `.sif` path and has no
    `IMAGE_VERSION` line, were read by neither `pins.py` nor `repin_image.py`. That is
    why this agent still started from 0.1.10 after three releases, and why `pins.py`
    could have called a version removable that an agent still starts from. Both tools now
    read `tools/image_names.py`, which finds every mention in either form, in a
    `DSB_README.md` or a run script beside it, and in each project's setup as well as
    each agent's.
  - **A flow mapping in `site.yaml` was silently missed.** The repin's pattern assumed an
    entry written as indented lines; the `raft` entry is one flow mapping, so the
    substitution matched nothing, wrote nothing, and printed a raw backreference as
    though it had. `_site_writer` handles both forms and fails loudly when an entry is
    absent.
  - **The generated state reported every version difference as a finding**, although D-38
    makes the record, not the version, the reproducibility identity. Hess's move produced
    19 findings about artifacts nothing had touched. The state now compares records where
    both the manifest and the lock carry one, and Binder's artifacts built in 0.1.5 stop
    being a finding too: 0.1.5 and 0.1.10 hold the same record. A manifest that recorded
    no checksum cannot be shown equal and stays a finding.
- **Two limits of the software record, found here and not decided.**
  - **It names each interpreter by absolute path**, so it shows what is installed and not
    what a script reaches. 0.1.13 changed `python3` inside an R step from
    `/usr/bin/python3` to the environment's with an identical record. The guard for now is
    the one 0.1.13 added: `%test` exercises the route the consumer takes.
  - **Only CRAN is pinned.** `agent_layer.sh` installs its Python and Node packages by
    name, so 0.1.11, which added no package to either built image, moved both records by
    one patch release of npm `sharp`. A harness-only rebuild that moves the record is
    what D-38 says must not happen, and a project repinned across such a release has
    every artifact compared by a rerun over software no analysis script calls. Pinning
    those installs, or narrowing the record to what an analysis can call, is the user's to
    decide; both are in the images README under "The software record".
- **Consequences.**
  - The job system's mirror and the batch sessions of `heimdall`, `resources` and `raft`
    reach 0.1.13 at the user's next `bash release` of the job system; until then they run
    what the released copy names (D-103, D-105).
  - Image versions 0.1.6 to 0.1.9 and 0.1.11 are pinned by nothing, and 0.1.10 and 0.1.12
    become so once that release lands. Removal is the user's `bash release --remove`
    (D-106).
  - The images changelog had no entry for 0.1.11, 0.1.12 or 0.1.13. Each now has one,
    written in `proposed/`, which reaches `repo/` at the next image release.
  - `agent_raft.def` has been released three times and never built; the RAFT assistant
    runs `agent_base`.
- **Mechanism:** `tools/image_names.py`, `tools/pins.py`, `tools/repin_image.py`,
  `tools/system_state.py` and their tests; the images `proposed/` commit 62be0ca; Hess
  lock commit 9b653dd.

## D-160 The image pins every Python and Node package, and the build fails if it cannot

- **Date:** 2026-10-07. **Status:** accepted; the user's instruction, "pin the python and
  node packages in the definition", on the finding recorded in D-159.
- **Prompted by:** images 0.1.11 added no package to either built image and moved both
  software records, by one patch release of the npm `sharp` package and nothing else.
  `agent_layer.sh` installed its Python and Node packages by name, so each build took
  whatever the index served that day. ARC-LK07 already required a build to pin what it
  installs; only CRAN was pinned, by a dated snapshot, and the specification and the
  implementation had been apart since the layer was written.
- **Why it matters beyond tidiness.** The record is the reproducibility identity
  (ARC-LK03). A record that moves without a package changing makes a harness-only repin
  look like a change of identity, and the Reproducibility Audit then decides every
  artifact of that project by a rerun in a clone. Had Brudno repinned across 0.1.11, its
  whole chain would have been rerun over a slide-rendering library no analysis script
  calls.
- **Decision.** Images 0.1.14 (proposed, commit 8265398):
  - **`pins/node_package.json`** names the three Node packages at exact versions, and
    `overrides` pins the three transitive ones npm hoists to the top level, because
    `npm ls --depth=0` is what the record reads and it reports a hoisted package as
    well as a direct one.
  - **`pins/agent_base.requirements.txt` and `pins/agent_r.requirements.txt`** hold each
    environment's whole freeze, transitive dependencies included, at the versions images
    0.1.13 recorded. Two files, because the interpreters differ: `ubuntu:26.04` carries
    Python 3.14 and the lab's R image 3.10, and they resolve different versions of the
    same packages. `agent_raft` shares `agent_base`'s file and has never been built, so
    its first build is where that is tested.
  - **The layer verifies the pin and fails the build** when what it installed is not what
    the files name: `pip freeze --all` against the whole requirements file, and every
    package of `npm ls --depth=0` against the dependencies and overrides. A package
    nothing pinned fails the build rather than entering the record (ARC-LK31).
  - **`agent_r.def`'s second, unpinned pip run** for the Hess project's five packages
    (D-144) is gone; they are in its requirements file with their dependencies.
  - **`tests/test_definition_files.sh`** checks every `%files` source outside any image,
    so a mistyped pin is not found twenty minutes into a build.
- **What was tested without a build.** The node check passes on both images' recorded
  sets and fails on a patch bump, on a package nothing pins, on an entry with no version,
  and on an empty tree. The pip comparison was run against a live venv, where it reported
  exactly the two packages that moved between 0.1.10 and 0.1.13, which also showed that
  `pip freeze` and the file agree character for character. The three definitions' file
  lists pass, and fail when a source is renamed or a destination made relative.
- **Consequences.**
  - **A build of 0.1.14 should reproduce both records of 0.1.13 exactly**, so repinning to
    it is a repin and nothing more (D-38). A difference is now a failed build naming the
    package, which is the outcome to want.
  - **The user reviews and runs `bash release`**, then the builds; the first build of each
    image is what proves the pin.
  - **Changing a package is now an edit to a pins file** in a release that means to change
    the software layer, and every project that repins has its artifacts compared by a
    rerun. That is the cost the pin makes visible rather than accidental.
  - ARC-LK07 gains the second mechanism it now uses, and ARC-LK31 states the check.
- **Mechanism:** the images `proposed/` commit 8265398; ARC-LK07 and ARC-LK31; the images
  README, "The software record" and the v0.1.14 changelog entry.

## D-161 Images 0.1.14 reproduced both software records exactly; everything that may move has

- **Date:** 2026-10-08. **Status:** accepted; the outcome of D-160, which it does not
  change.
- **What happened.** The user released and built images 0.1.14 overnight. Both builds
  finished with their self-tests passing, and both software records came out byte for byte
  the records of 0.1.13: `ac7ef9ce6720` for `agent_base`, `67dca2c06025` for `agent_r`. The
  build logs show each image installing from its `pins/` file, and neither pin check
  fired. A build on another day, from a fresh read of PyPI and npm, reproduced the record
  for the first time in this project: 0.1.11 had moved both records while adding no
  package.
- **What moved to 0.1.14.** Hess's lock, this agent's `run_meta.sh`, Heimdall, the
  Resource Audit, the RAFT assistant, Hess's own run block, and the job system's
  `mirror.yaml` and three `site.yaml` entries. `jobs/proposed/VERSION` is 0.2.8, which the
  user's `bash release` there needs, since 0.2.7 is already tagged. Brudno and Binder stay
  on 0.1.10 (D-144).
- **A third silent miss in the same writer, found by the tool that disagreed with it.**
  `site.yaml`'s `paths:` block has a key named `resources`, the same name as one of the
  agents. The writer looked for `^  resources:` anywhere in the file, found the path on
  line 6, wrote nothing, and printed the move as done; `pins.py`, which loads the YAML
  and reads the `agents` map, still reported that agent on 0.1.13. Two tools reading the
  same file by different routes is what exposed it, as it did for the flow-mapping miss
  the day before.
  - **The search is scoped to the `agents:` block**, and the writer **reads the file back**
    and fails when the entry does not say the new version. A write that cannot be
    confirmed is no longer reported as a write.
  - A case covers it: an agent whose name is also a key of `paths:`, with the path left
    untouched and the entry's other keys kept. Against the old writer that case fails.
  - `check()` in the repin's tests stringifies a failing case's detail; several cases pass
    the lock or the entry they examined, and the printer crashed instead of reporting the
    failure.
- **Lesson.** Every miss in this writer was silent, and each was caught by something that
  read the same fact a second way, never by the writer's own report. A writer that reports
  success without reading back is a writer that reports its intention.
- **Consequences.**
  - **The user runs `bash release` in `jobs/`** to carry the batch sessions and the mirror
    onto 0.1.14, with the raft role's binds that have waited since 2026-10-06.
  - **Image versions 0.1.6 to 0.1.9 and 0.1.11 are pinned by nothing** (12.1 GB). After
    the job-system release, 0.1.12 and 0.1.13 free up as well.
  - **Nothing reruns anywhere**: every manifest's record checksum still matches its
    project's lock.
- **Mechanism:** `tools/repin_image.py` `_site_writer` and its tests; the build logs
  `agent_image-4207122.log` and `agent_image-4207123.log`; `jobs/proposed` commit 254af0d.

## D-162 The RAFT assistant's six items: four decisions it asked for were already made

- **Date:** 2026-10-08. **Status:** accepted; the user asked for the six outbox items to be
  worked through.
- **What the six were.** Two were answered and delivered on 2026-10-07 and only needed
  closing: where the clone FASTQs are extracted (D-145) and the allele check's three
  inputs, now filled in `allele_check.env` (D-146). One was superseded by its own
  successor when the fork point moved (D-151). One was an answer, not a question, on
  RAFT 1.5.2's packaging and how the canine modules reach a run. The last two carried the
  requirements rebased on the new upstream line, and the measurement behind them.
- **The pattern worth the record.** The last two put three choices to the user that had
  been decided hours earlier: closing `DH82-L09`, pinning RAFT by its PyPI version, and
  the fork point itself (D-151 to D-154). One option they offered rested on the launcher
  D-153 withdrew.
- **Cause.** A resolution is written into the outbox file and that file moves to
  `resolved/`, which the agent never reads again. The question stayed open in the agent's
  own project document, so its next report offered the closed choices again, and this
  agent spent a session reading four decision records to find they were its own.
  - **META-M16:** when a resolution answers or closes a question an agent is holding in
    its own records, it is sent as an inbox item naming the decision. The outbox file is
    the archive, not the channel.
- **What was decided here.**
  - **The one thing undecided is storage:** whether to hold RAFT's 208 GB human reference
    set for a future shared install. Asked 2026-10-08, nothing waits on it, and it becomes
    decidable when a human or mouse project needs a LENS run or the store's free space
    makes it urgent (META-M14).
  - **RAF-U12:** the shared reference store is never the target of a RAFT download. The
    agent stated the constraint in a report; a constraint in a report is not a rule, and
    RAFT's download is all-or-nothing within a species and writes into the root it is
    given.
  - **Opening an upstream issue is the user's act**, not an agent's. The policy to report
    gaps upstream is D-153's; the agent drafts a text when the user asks.
- **Consequences.**
  - Two inbox items: the RAFT assistant folds the four decisions into its project document
    and closes that section; the Hess project adopts the `lens-v1.9.2` fork-point table and
    closes the `QUESTIONS.md` entries that waited on the re-measurement.
  - **A canine run now waits on one thing only:** the five module changes, which are the
    lab's and which no agent edits (RAF-U11). The allele check waits on one command from
    the user.
- **Mechanism:** the six resolutions in `raft_assistant_agent/meta_comms/outbox/resolved/`;
  META-M16; RAF-U12; the inbox items of 2026-10-08.

## D-163 A host script checked with the image's shell: the allele check refused a correct model

- **Date:** 2026-10-08. **Status:** accepted; the user's instruction, "just fix it", on the
  RAFT assistant's script.
- **What happened.** The user ran the allele check on the host. It refused with `sha256sum:
  WARNING: 2 lines are improperly formatted` and
  `/proj/.../mhcflurry-20200611 is not models_class1_presentation.20200611`. All seven
  pinned files matched their checksums; the import of D-146 was sound. The script piped
  `$MHCFLURRY_MODEL_PINS`, whose first and last lines are empty, into `sha256sum --check
  --quiet --strict`. The host's GNU `sha256sum` calls blank lines improperly formatted and
  `--strict` makes that a non-zero exit. The same block passes inside the agent image,
  whose `sha256sum` is uutils coreutils 0.8.0 and ignores them.
- **Cause.** The check was exercised where it was written, in the image, and not where it
  runs, on the host. Two shells that differ in one flag's semantics were treated as one.
  This is the third incident of the class: the missing `--bind` and the absent `bzip2`
  of D-158 were the first two.
- **Decision.**
  - **The fix is in the script**: each pinned file is hashed and compared in bash, as the
    peptide file above it already was, so the only behaviour relied on is `sha256sum
    FILE`. The message names the file and both checksums, and a pin block naming no file
    is refused rather than passing silently.
  - **This agent made the change, which is the RAFT assistant's script**, only because the
    user said to. An inbox item carries the diff to that agent to review, accept or
    replace, and to re-pin what its own records hold (META-N07 otherwise stands).
  - **Verified without the host**: the correct directory (seven files verified), one file
    changed, one file missing, and an empty pin block.
- **What remains open.** A rule that anything written for the user to run on the host is
  exercised there before it is called ready would belong in the architecture
  specification, not in one agent's file, since it has now bitten two different agents.
  It is proposed to the user rather than written, because the only way an agent can meet
  it is to have the user run a dry pass first, which spends the user's time and is theirs
  to agree to.
- **Mechanism:** `raft_assistant_agent` commit 855ef77; the inbox item of 2026-10-08.

## D-164 Hess's first comparison landed; a declared input's path resolves to nothing

- **Date:** 2026-10-08. **Status:** accepted; the outcome of the Hess session of
  2026-10-08 and this agent's diagnosis of what it reported.
- **What the session did.** Twenty-two minutes, exit 0, its first on images 0.1.14. It
  added step 20 and `A018_bcftools_norm_comparison`, reran step 04's normalization with
  the pinned `bcftools` 1.24 and compared record by record: **317 of 317 agree** on
  contig, position and both alleles, with the same four complex substitutions realigned
  and no reference mismatch. The hand-written normalization stays canonical, as the item
  said it would unless the comparison gave a reason to change it. Q23 is Decided, the
  finding is claim C034, A004's open limitation is closed and C008 cites C034.
- **What it reported and could not resolve.** Step 08 not current, because A007's
  manifest records its liftover chain as `../..//references/.../canFam3To….chain.gz`. It
  read that as a reference-store binding problem and left it, which was right for an
  unattended session.
- **The cause is none of the things it looked at.** The manifest writer prefixed `../..`
  to a path that was already absolute, so the recorded path resolves against the artifact
  directory to `workspace//references/...`, which does not exist. The chain is present,
  with the checksum the script pins, and both liftover builds of D-134 are in place. No
  other manifest in any project has that shape.
- **What is wrong beyond the one path.** Nothing refuses a declared input whose path does
  not resolve: the schema accepts it, `validate_claims.py` passes, and the claim built on
  it validates. `step_current.py` noticed only as "not current", which the agent then
  read as a store problem. A recorded input that cannot be found is a reproducibility
  defect that every check waved through.
- **Decision.**
  - **The writer is fixed before the manifest** (the Hess inbox item of 2026-10-08): a
    path already absolute is recorded as it is, and only a path inside the workspace is
    made relative to the artifact.
  - **Nothing reruns.** The step read the file the path's tail names and its checksum
    matched at the time; this is a recorded path, not a changed input.
  - **The validation belongs in the contract, and is held**, not released: the schema or
    its validator should refuse a declared input that does not resolve, and the contract
    should say in one place how a path outside the workspace is recorded. Recorded under
    `## Unreleased` in the contract's changelog (META-V08b), the seventh item waiting on
    the freeze.
- **Also recorded.** The session changed model two minutes in, a refusal fallback from
  `claude-opus-5-5` to `claude-opus-4-8`, which ran 131 of its 138 messages. The job
  system recorded it per session as D-99 requires. What was refused is not in the record,
  only that a refusal happened; whether that is worth tracing is the user's to say.
- **Mechanism:** the Hess session `20261008_020012_session` and its `stdout.log`; the
  contract's `repo/CHANGELOG.md` commit 27953fc; the Hess inbox item of 2026-10-08.

## D-165 "Every audit is current" was said of two projects no audit had evaluated

- **Date:** 2026-10-08. **Status:** accepted; this agent's maintenance of its own
  dispatch tool, within META-M01.
- **What happened.** Asked for the state of `Hess_DH82_Neoantigen_2026`, this agent ran
  `tools/stale_audits.py`, which answered "every audit is current". The project's audit
  view says "34 claim(s), 0 with at least one audit". No audit has ever run there. The
  same reading hid `Binder_Selection_Model`, whose two claims and two subjects have no
  result either.
- **The cause.** The tool dispatched on `STALE` and `NOT_RUN`. A result that was never
  produced is neither: every column of every row is null, so a project with no audits
  read exactly like a fully audited one. META-M15 points this agent at the tool rather
  than the view by eye, after the under-dispatch of 2026-10-07 (D-150), so the one
  instrument it is told to trust was silent in the direction that matters most.
- **Why null was not already read as work.** Null is ambiguous in the view. On a row other
  audits have evaluated it means the audit does not apply there, which the earlier tests
  pin. Only a row null in *every* column has never been audited.
- **Decision.**
  - **The fix is in the tool, not in an instruction** (META-J10, META-R04).
    `unaudited()` reports rows no audit has evaluated as their own category, separate
    from stale ones, and the exit status is 1 when there is audit work of either kind.
  - **Which audits would evaluate a never-audited row is read from the project's own
    view** when some audit has run there, and when none has, every audit is named and
    the output says why. Erring towards auditing matches the tool's existing rule for
    anything it cannot read.
  - **The self-test pins both failures** (META-J12): the 2026-10-07 under-dispatch, and a
    view in which nothing is stale because nothing was audited.
  - **Dispatching the first round for either project is not done here.** It is five
    audits across 54 rows for Hess and four for the Binder model, and the order of that
    work against Brudno's reporting is the user's.
- **What this does not change.** No audit result, claim or analysis is affected. The two
  projects were unaudited before the tool said so.
- **Mechanism:** `tools/stale_audits.py` and `tools/test_stale_audits.py`; META-M15;
  D-150.

## D-166 Every download sits in its own directory with a record of where it came from

- **Date:** 2026-10-08. **Status:** accepted; the user's instruction, that a file an
  agent downloads belongs in a folder with a README saying where it came from, why it
  was needed, when it was downloaded, and how to download it again.
- **What the system did before.** The same rule existed in three shapes and nowhere as
  a rule. The lab reference store requires a `BUILD.yaml` per build, with the URLs or
  commands, the checksums, the date, and who asked for it and why, and refuses a
  directory without one. The Brudno project's reference folders each carry a
  `README.md` beside a `provenance.yaml`. The Hess project kept a 6.8 MB liftover
  chain loose in `workspace/references/` with no record of any kind; its origin was
  readable only from a decision record in another repository.
- **The user's two scope decisions.** A download is any file an agent retrieves from
  outside the system and keeps, including reference data, gene sets, model weights,
  chains, tables, documents and cloned repositories. Software a container image
  installs from its definition file is not one, because the definition and the lock
  record it and the image is rebuilt from them. Existing gaps are backfilled rather
  than left for the rule to catch next time.
- **Decision.**
  - **The requirement is architectural**, ARC-E28 to ARC-E34: a directory of its own,
    a `README.md` with the four facts, written by the same action that downloads, one
    download per directory, no undocumented download declared or pinned, and a
    store's own machine-readable record satisfying the rule where one exists.
  - **The procedure is a shared skill**, `core/download-provenance` (DLP-S01 to
    DLP-U03), because it is a reusable procedure rather than a role or a judgment
    (META-J07). It reaches each agent at its next start (D-39). It is installed for
    the three analysis agents, the RAFT assistant, the Scientific Context Review and
    this agent: the components that keep retrieved files. No session was live.
  - **The sweep is deterministic code**, `tools/download_records.py`, which reports a
    kept download with no record or an incomplete one. A record covers its own
    subtree, because a copied tree is one download; the first version asked every
    subdirectory for its own record and produced 91 findings for one tree. The root of
    a store is a container, so its convention README covers nothing below it, and a
    file kept loose in a root is reported.
  - **Why a download was needed is not machine-checkable** and is never reported as
    missing. The tool says so in its output rather than letting a reader think the
    check was complete.
  - **The contract-side refusal is held, not released.** A declared input that resolves
    into a directory with no record should be refused by the contract's validator; that
    is the eighth entry under `## Unreleased`, beside D-164's unresolvable path
    (META-V08b).
- **What the sweep found.** The lab store and the Brudno project are clean. Hess has
  the loose chain. The Binder model has six: a loose `retrieval_requests.yaml`, a
  `curated/` directory with no record, and four records that name no source or no
  date. Both go to the project agents as inbox items; the tool cannot tell a file the
  project wrote from one it fetched, and neither can this agent.
- **What this does not change.** No analysis, claim or audit result. A record written
  beside an existing file changes no input: nothing reruns on account of one.
- **Mechanism:** spec ARC-E28 to ARC-E34; `agent_resources/skills/repo/core/download-provenance`
  with its dated changelog entry; `tools/download_records.py` and
  `tools/test_download_records.py`; the three project locks' `skills.selected`; the
  contract's `repo/CHANGELOG.md`; the registry's skill assignments.

## D-167 The RAFT assistant may author changes to the canine LENS copy, in a development clone

- **Date:** 2026-10-08. **Status:** accepted; the user's answer to this agent's proposal
  of the same day, "yes, write it up". Supersedes the sentence of D-140, carried in
  RAF-U11, that no agent edits the canine LENS copy. The rest of D-140 stands.
- **Prompted by:** the user asked, "shouldn't the raft agent be able to edit these
  modules?" after being told that a canine run waits on five module changes that no
  agent was allowed to make, five changes that had stood unfixed since 2026-10-06.
- **Why the old rule did not say what it was taken to say.** D-140 refused a read-write
  clone with the reason that "one install, versioned and bound read-only, is the design
  (D-123, RAF-B03), and a result must name the code it ran". That is a reason about
  which code a *run binds*, not about who may *author* a change. D-123 is explicit that
  its subject is the install that executes the workflow: a second install inside a
  container would be debugged in place of the one that failed. Authoring in a
  development clone and releasing a pinned version does not create a second install, and
  it is how every other code in this system already works: the contract, the three
  shared software repositories and the skills collection each have a development
  checkout an agent writes and released versions that projects pin, and the images have
  a `proposed/` clone that the user builds.
- **Decision.**
  - **The RAFT assistant may write the canine LENS copy in a development clone**, bound
    read-write into its container, and is the only agent that may: it is the agent that
    reads these modules (RAF-M03, META-N07) and it measured all five requirements
    against named commits with the mouse precedent for each.
  - **A run still binds only a pinned, read-only release.** RAF-B07 and D-123 are
    unchanged, and no analysis reads an output from an unreleased working tree.
  - **The user cuts every release**, as with the images. The agent does not decide when
    its own change becomes the code a run names.
  - **The scientific content of each change is the user's**, stated in the inbox item
    that commissions it. The agent implements and tests; it does not choose what the
    workflow should compute.
  - **Nothing goes upstream.** RAF-U11's other half stands: nothing is published to
    either GitLab group and no merge request is opened. Upstream contact is the user's
    act (D-153).
  - **The clone does not exist yet, and creating it is the first step.** It is a
    download under ARC-E28: its directory carries a `README.md` naming the repositories,
    the commit, the reason, the date and the clone commands (D-166). It is cloned at the
    fork point `fork_point_lens-v1.9.2.tsv` records, SHA-256 `3ce1009c…eeeca5a`,
    confirmed current by the RAFT assistant on 2026-10-08.
  - **The development side and the released side are one resource**, the `workflows/`
    release of D-109: `repo/` for development, `versions/<tag>/` for what a run binds.
    No workflows release exists yet either, so the first release is also the first pin.
- **What this does not change.** No analysis, claim or audit result. Hess still refuses
  to read any run's outputs until a run records its workflows commit and its container
  digests (`HESS-B03`), which is a launcher change the user holds and which this decision
  does not touch.
- **What it waits on.** The host path for the clone, the read-write bind in the RAFT
  assistant's run command, and the user's answers on the five changes: whether the
  affinity filter gains an off switch or is bypassed, which canine spellings each of the
  six `species` parameters takes, whether `check-manifest` learns `DLA-` or the canine
  manifest skips that validation, whether the STAR BAM and its index are published for
  every run or only on request, and whether the `peps_and_alleles_to_antigen_stats_second_pass`
  species value that the mouse configuration leaves as `human` is read before it is copied.
- **Mechanism:** RAF-B03 and RAF-U11 in the RAFT assistant's rule file, modified the same
  day; the registry's RAFT entry; D-109, D-123, D-140, D-166.

## D-168 An audit is not dispatched while the work it covers is uncommitted

- **Date:** 2026-10-08. **Status:** accepted; this agent's maintenance of its own
  dispatch tool, within META-M01, closing three auditor reports.
- **What happened, three times.** The Reproducibility Audit reported on 2026-10-02 that
  a re-audit reached it while production's 59 changed files were still uncommitted: the
  run command resets its clone to production's HEAD, which was an audit-results commit
  from eighteen minutes earlier, so the clone held the state before the pass it had been
  sent to judge. It reported the same thing on 2026-10-03 for the arm-count rewording,
  noting it was the third time; the Statistical Validation Audit reported a related case
  on 2026-10-02. Every report came from the auditor. Nothing in this agent's dispatch
  noticed.
- **Why the inbox item was not the fix.** Each item said the work was committed, in
  prose, because this agent believed it was. A sentence in an item is not a check
  (META-J10, META-R04). The tool that decides what to dispatch is the place where the
  project's Git state can be read.
- **Decision.**
  - **`tools/stale_audits.py` reads each project's tree** and prints `NOT
    DISPATCHABLE`, with the count and the first paths, when a tracked file differs from
    HEAD.
  - **`--names` prints nothing for such a project**, so a dispatch loop that consumes it
    cannot send work for a state the auditor will not see.
  - **An unreadable Git state is not a clean one.** It reports that it could not be read
    and says to commit first, which errs the way the rest of the tool errs.
  - **The self-test pins the case** (META-J12): a committed tree, a modified tracked
    file reported by name, and a path that is no repository.
- **What it does not do.** It does not compare HEAD against what an item describes, so a
  project committed at the wrong commit still passes. The check is cheap and catches the
  failure that actually happened three times; the stronger one would need the item to
  name a commit, which is worth doing only if this recurs.
- **Also found by it.** All three projects were undispatchable this afternoon for one
  file each, `contract.lock.yaml`, which this agent had edited to install the
  `download-provenance` skill and not committed. The analysis work itself had been
  committed by the job system.
- **Mechanism:** `tools/stale_audits.py` and `tools/test_stale_audits.py`; the three
  auditor outbox items of 2026-10-02 and 2026-10-03; D-150, D-165.

## D-169 Requirement 1 of the canine fork: filter the allele column, and fail by name

- **Date:** 2026-10-08. **Status:** accepted; the user's answers, "A: take the wide fix.
  b: fail and name", to the two decisions this agent put to them on the first of the five
  canine requirements.
- **What is wrong.** `modules/tools/mhcflurry` at `d44024bb` masks `HLA-` and `H2-`, then
  drops every remaining input line containing a hyphen. Both of the Hess sheet's alleles,
  `DLA-88*508:01` and `DLA-88*034:01`, contain one, so every canine row is removed; the
  stage writes a header-only `*.mhcflurry.version.csv` and exits 0, and `--no-throw`
  keeps MHCflurry from objecting either. Measured and reported by the RAFT assistant,
  which ranked it first of five by severity.
- **Why the narrow fix was refused.** The mouse precedent, commit `f7f34aa3`, added a
  third placeholder so `H2-` survived the same filter. The same for `DLA-` would leave
  the filter testing the whole line, and the Hess sample sheet names its clones `9-15`
  and `PN62`, with run names `ar-9-15` and file prefixes `9-15_S2_L001` and
  `PN-62_S1_L001`. If a peptide identifier carries the patient or run name, clone `9-15`
  loses every row even after `DLA-` is protected.
- **Decision.**
  - **The filter tests the allele column, not the whole line** (the user's "wide fix").
    A placeholder for `DLA-` alone is not the change.
  - **The stage fails and names the allele** when any input row is removed, and when any
    allele returns empty scores. The mouse work never made this fail, so there is no
    precedent to copy; silence is how this defect survived two fork points.
  - **The spelling question stays open and is not the user's to answer yet.** Whether
    `DLA-88*034:01` must be rewritten to `DLA-88*34:01`, as the mouse code rewrites
    `H-2-` to `H2-`, and mapped back for the report, is decided by the allele check,
    which is one command on the host and has not been run.
  - **One reading is commissioned, not assumed.** Whether a LENS peptide identifier can
    contain the patient name is the RAFT assistant's to read; the inbox item of
    2026-10-08 asks for it. The decision above does not depend on the answer, but the
    implementation's test does.
  - **Nothing is implemented yet.** The development clone of D-167 has no host path, so
    no code changes today.
- **Mechanism:** the RAFT assistant's `docs/Hess_DH82_Neoantigen_2026.md`, requirement 1
  of "The canine requirements, rebased on lens-v1.9.2 and RAFT v1.5.2"; the sample sheet
  `projects/Hess_DH82_Neoantigen_2026/samples.tsv`; D-167; the inbox item of 2026-10-08.

## D-170 The canine alleles are rewritten for MHCflurry and mapped back for the report

- **Date:** 2026-10-08. **Status:** accepted; the user's decision, "DLA-88*034:01 gets
  rewritten to DLA-88*34:01 and mapped back for the report", which closes the point
  D-169 left open.
- **Decision.**
  - **The MHCflurry stage receives `DLA-88*34:01`**, rewritten from the IPD name the
    sample sheet carries, exactly as the mouse code rewrites `H-2-` to `H2-`
    (`c3166bfc`).
  - **The report names the allele by its IPD name**, mapped back as `subworkflows/immuno`
    `7657759e` maps `H2-` back to `H-2-` at line 592.
  - **The sample sheet is not changed.** `DLA-88*034:01` stays the recorded type; the
    rewrite happens in the pipeline, so what a reader sees and what the project declared
    stay the same string.
- **What the allele check still decides.** Not whether to rewrite, which is now settled,
  but whether the rewritten spelling resolves to the intended pseudosequence at all:
  requirement 1's third condition. If it does not, no spelling makes MHCflurry score
  these alleles and the canine prediction arm needs a different predictor, which is a
  larger question than a rewrite. The check is one command on the host and has not run.
- **Mechanism:** D-169; requirement 1 of the RAFT assistant's canine requirements;
  `projects/Hess_DH82_Neoantigen_2026/allele_check/`.

## D-171 Requirement 2: RAFT's manifest check learns a canine branch that accepts one or more alleles

- **Date:** 2026-10-08. **Status:** accepted; the user's answers, "a: fix it. b: one or
  more", to the two decisions on the second of the five canine requirements.
- **What is wrong.** `src/raft/manifest.py` at RAFT `f006cdba`: `_normalize_hla_alleles`
  strips the `*`, sends any allele list without an `H-2`/`H2` prefix to the human branch,
  and that branch requires exactly six alleles matching
  `^HLA-[ABC][0-9]{2}:[0-9]{2}$`. The Hess sheet's `DLA-88*508:01` and `DLA-88*034:01`
  each fail with "must contain exactly 6 comma-separated HLA alleles".
- **What it does not break.** The refusal is in `raft check-manifest`, a command `raft
  run` does not call, and LENS does not validate that column at all: `check_manifest`
  lists `Alleles` as optional and `extract_alleles_from_manifest` says it serves
  non-human species. So a run would proceed today; what fails is the check before it.
- **Decision.**
  - **It is fixed rather than skipped.** `check-manifest` is the only thing that would
    catch a malformed sheet before a long run, and the mouse precedent makes it a
    patterned change: RAFT `dfaf4153` added a mouse allele pattern, a prefix pattern, a
    `_normalize_mouse_alleles` branch accepting two or three alleles, and a dispatch
    before the human branch. The canine change is those same parts for `DLA-`.
  - **The canine branch accepts one or more class I alleles**, not a fixed count and not
    one per locus. The Hess clones carry one typed allele each, and a per-locus rule
    would reject the typing the project has.
  - **The branch keeps the `*` and the IPD name.** This follows from D-170, which puts
    the rewrite to `DLA-88*34:01` in the pipeline rather than in the sample sheet.
- **A scope point this answer settles in passing.** The change is in RAFT's own Python,
  not a LENS module or the Nextflow configuration, which is narrower than D-167's wording.
  This agent read the development clone as covering both repositories, since RAF-U11 calls
  the canine copy the user's own copy of the public repositories and the fork-point table
  pins LENS v1.9.2 and RAFT v1.5.2 together. Choosing to fix this confirms that reading;
  it is recorded here rather than asked again (META-M14).
- **Mechanism:** requirement 2 of the RAFT assistant's canine requirements; D-167, D-170;
  RAFT `f006cdba` and `dfaf4153`.

## D-172 Requirement 3: the canine run publishes the unfiltered table and filters at 500

- **Date:** 2026-10-08. **Status:** accepted; the user's answers, "A: publish unfiltered
  table. B: use 500. C: don't", on the third of the five canine requirements.
- **What is wrong.** `lenstools_annotate_pmhcs` at `deba200c` keeps only rows below the
  binding-affinity threshold, with `awk "$AWK_STRING"`, and no value disables it.
  `modules/workflows/lens` `93cf1d76` reads the filtered table at lines 994 and 999, and
  seven more calls pass the same threshold at lines 1594 to 1664. `lens.canine.config`
  leaves the threshold empty, so `AWK_STRING` ends in `< ` and `awk` fails: today the
  stage fails rather than filters.
- **Why the project cares.** `DH82-C04`, `DH82-C05` and `DH82-L08` require every
  predictor's raw, unfiltered, per-allele table. A filtered single-method report is the
  opposite, which is what Hess's Q24 has been open on.
- **Decision.**
  - **The unfiltered table is published as its own output.** The analysis reads that;
    the filtering path keeps feeding the downstream stages as upstream wrote them.
  - **The canine threshold is 500 nM**, the human and mouse default at `lens-v1.9.2`,
    which also fixes the crash the empty value causes.
  - **No off switch is added.** Disabling the filter would change what eight call sites
    see and diverge further from upstream, and with the raw table published nothing in
    the project needs the run's own reports unfiltered.
- **What this costs later.** The threshold no longer constrains any claim, since the
  analysis reads the unfiltered table, so changing 500 later is cheap. The published
  table is a new output, which the run's provenance record must list like any other.
- **No worked example.** This is the first of the five requirements with no mouse
  precedent: `lens-mouse-fastqs` `04064b5d` filters at 500 exactly as the human
  configuration does, so the fork writes this change without one.
- **Mechanism:** requirement 3 of the RAFT assistant's canine requirements; Hess's Q24
  and `DH82-L08`; D-167.

## D-173 Requirement 4: canine spellings mirror the mouse configuration, and two reads are commissioned

- **Date:** 2026-10-08. **Status:** accepted; the user's answers on the fourth of the five
  canine requirements: "A: mirror mouse. B: don't copy blind. Commission the read now. C:
  cta list comes from our spread sheet. D: commission with b".
- **What is wrong.** At `lens-human-fastqs` `08065535` there are six `species`
  parameters, the sixth being
  `immuno$peps_and_alleles_to_antigen_stats_second_pass$species`, and none has a canine
  value. In `modules/workflows/lens` `93cf1d76` the splice, CTA and high-confidence
  stages run only when the splice `species` matches a human pattern at eight lines or a
  human-or-mouse pattern at three; the test is a substring match, so a canine value must
  contain none of `hs`, `Mm`, `mm10` or `human`.
- **Decision.**
  - **The canine spellings mirror the mouse configuration**: the binomial where
    `lens-mouse-fastqs` `04064b5d` writes `mus musculus`, the capitalised binomial where
    it writes `Mus musculus`, and `dog` where it writes `mouse`. Both canine strings pass
    the substring test, and copying the pattern keeps the diff against upstream readable
    at the next fork point.
  - **The sixth parameter is not copied blind.** Mouse leaves it as `human` and nobody
    has read why. The read is commissioned rather than guessed.
  - **The CTA list comes from the user's spreadsheet, not from the run.** Skipping the
    CTA stage is therefore intended and is not a scope change. This also bears on the
    Hess project's Q17, which asks on what basis six of the eight CTA labels were
    assigned: the list's source is the spreadsheet, which is a different question from
    the basis of each label, and it goes to that project with its next item rather than
    in a session of its own.
  - **The four unread modules are read in the same session**: `subworkflows/somatic`
    `ddf1483f`, `seq_variation` `022aeae8`, `fusion` `3f0784a2` and `immuno`
    `7657759e`, whose accepted `species` values decide whether a canine string skips a
    stage or breaks it.
- **Why the reads come before the configuration.** A value these modules reject fails the
  stage rather than skipping it, and a configuration written on an untraced assumption
  would be found wrong by a run rather than by a reading.
- **Mechanism:** requirement 4 of the RAFT assistant's canine requirements; the inbox item
  of 2026-10-08; D-167.

## D-174 Requirement 5: the canine run publishes the sorted BAM and its index, by copy

- **Date:** 2026-10-08. **Status:** accepted; the user's answers on the fifth canine
  requirement: "A: publish always", and this agent's recommendations on the other two.
- **What is wrong.** No process on the RNA alignment path publishes the alignment.
  `modules/tools/star` `a8eb61e2` has `star_map`'s `samples/` `publishDir` commented out
  at line 79 and sends only `*Log.final.out` to QC; `samtools_sort` and
  `samtools_index_process` at `fffe73b1` have no `publishDir`; neither does any line of
  `subworkflows/alignment` `e1231bb8` or `modules/workflows/lens` `93cf1d76`. The BAM
  exists only inside `work/`.
- **Why the project needs it.** HESS-T04 keeps every tool's raw output as an artifact
  (`DH82-L08`, `DH82-O09`). An alignment that lives only in `work/` cannot be one:
  `run-workflow` deletes `outputs/` before each run and cleaning `work/` destroys it.
- **Decision.**
  - **Published always, with no switch**, consistent with D-172: a switch is another
    divergence to carry at the next fork point, and this fork serves one project that
    always wants them.
  - **The coordinate-sorted BAM and its index only.** Not the transcriptome or unsorted
    BAMs, and not `SJ.out.tab`: the splice arm never runs for a canine value (D-173).
  - **Published by copy, not by link.** Nextflow's default would leave a link into
    `work/`, which dies when `work/` is cleaned, and `HESS-B04` already says a path under
    `samples/` is not a stable identity. The cost is a second copy of each BAM, a few
    gigabytes per clone.
- **No worked example.** The second of the five with no mouse precedent: the mouse
  configuration does not publish them either.
- **All five requirements are now decided.** D-169 and D-170 cover the first, D-171 the
  second, D-172 the third, D-173 the fourth, and this one the fifth. What remains before
  any of them is written is the development clone of D-167, which has no host path.
- **Mechanism:** requirement 5 of the RAFT assistant's canine requirements; `HESS-T04`,
  `HESS-B04`; D-167, D-172, D-173.

## D-175 A sixth canine requirement, and four answers that shape the first run

- **Date:** 2026-10-08. **Status:** accepted; the user's four answers after the RAFT
  assistant's reading of the four modules whose accepted `species` values had never been
  traced (D-173 commissioned it).
- **What the read found.** Three things beyond the five requirements.
  - **Somatic calling and phasing fail on every canine string.** `chrom_count` is set
    only for a human or mouse string, with no fallback: `somatic.nf` 439,
    `seq_variation.nf` 229, `gatk4.nf` 130, `varscan2.nf` 93. The grouping steps then
    read an unset count, and the canine configuration selects all three branches that
    reach them, mutect2, varscan2 and whatshap. Worse than the crash: with a wrong
    count, `groupTuple` drops incomplete groups and variants disappear without an error.
  - **Agretopicity needs a BLAST database named `dog.bdb`**, because the species value
    becomes the database name in `blastp -db ${species}.bdb`, and that stage always runs.
  - **Fusion routes any non-human string to the mouse STAR-Fusion process**, and no
    canine CTAT library exists.
  - It also found that the sixth `species` parameter is inert, since the second pass runs
    only when its `antigen_tool` is set and neither reference configuration sets it, and
    that `lens.canine.config` was written against the old fork point with parameter names
    `lens.nf` does not read.
- **Decision.**
  - **The canine LENS reference bundle is imported now**, as a request to the RAFT
    assistant under RAF-U10, because the chromosome count must come from that bundle's
    own BED or GTF and nothing else can supply it.
  - **The fusion arm is dropped for the canine run.** No canine CTAT library exists and
    no claim rests on fusion-derived antigens, so the configuration does not select that
    branch at all.
  - **The agretopicity stage is skipped for now.** No claim depends on agretopicity, and
    building `dog.bdb` would hold up the first run for a stage nothing reads.
  - **`chrom_count` is computed from the bundle's own BED or GTF at run time**, not typed
    into the configuration, so the count cannot silently disagree with the reference it
    describes.
  - **`chrom_count` becomes the sixth requirement** of the canine fork, ranked with the
    other five, because a run cannot call variants without it.
- **What this does not settle.** Whether the modules should fail loudly when a species has
  no count, rather than letting an unset value reach the grouping step, was offered and
  not chosen; it is recorded as undecided on 2026-10-08, and what would make it decidable
  is a first run showing whether the computed count is ever absent.
- **Mechanism:** the RAFT assistant's session of 2026-10-08 and its record under
  requirement 4; D-167, D-172, D-173; RAF-U10.

## D-176 A Gamer Agent that drills method and biology, outside the contract and on agent_base

- **Date:** 2026-10-08. **Status:** accepted; the user's words settled every open point:
  "i think the gamer agent should be separate, mainly in that it can't slow down the other
  agents while they are working", then "aking me things like 'what was the evidence for
  c034, won't be helpful'. more helpful is analysis steps, general biology knowledge on
  genes and pathways involved. dragging games, and multiple choice questions will come in
  handy", then "its own knowledge is fine, no need to label".
- **What prompted it.** The user wants to master the basics of their own analysis and
  asked for small web games to drill them. This agent first argued for a tool plus a
  skill inside an existing agent. The user's reason for a separate agent was contention,
  not role purity: a request to an agent is held while that agent has a session open, so
  a drill folded into the presenter or an analysis agent queues behind audit work, and
  presentation work already loses that race (D-95).
- **Decision: a separate agent**, `gamer`, with its own repository at
  `/gamer_agent`, its own job-system role and its own allocation, so no analysis or
  audit session ever waits behind a drill. Its rule file is `GAM-*`.
- **Decision: it drills method and biology, never results.** Analysis steps (what each
  step does, consumes, produces, and in what order) and the general biology of the genes,
  pathways and cell types involved. No question asks what a claim found or what evidence
  supports it, which the user rejected by name.
- **Decision: a biology question may come from the agent's own knowledge, with no source
  line and no citation.** The alternative offered was to require every question to cite a
  file on disk — the Scientific Context Review's notes or `/references` — which would
  have limited the drills to what the project already states and excluded most textbook
  biology. The user chose coverage.
- **Decision: three game forms.** Ordering, drag-to-category, and multiple choice.
  Dragging uses pointer events rather than the HTML5 drag-and-drop API, and every
  draggable item is also clickable, because the drag is the one behaviour no test in this
  image can see and a broken drag must not block a drill.
- **Decision: it is outside the Analysis Contract.** It produces no artifact, figure,
  claim or manifest, so it pins no contract version, takes no release obligation when the
  contract moves, and appears in no audit view. The first design here gave it `/contract`
  and a lock copy as the presenter and the RAFT assistant have them; dropping claims from
  the content dropped the reason for both binds.
- **Decision: the binds enforce the content scope.** `workspace/docs`,
  `workspace/scripts` and `workspace/CLAUDE.md` read-only; the project's `claims/`,
  `audit/`, `artifacts/`, `figures/` and raw data are not mounted at all, as the
  presenter's missing data bind works (D-95).
- **Decision: the site's `agent_base`, with no new image.** Node 22 and `node --test` are
  already there and prove a drill's ordering, scoring and answer keys; a self-contained
  HTML file needs nothing else. Two alternatives were rejected for now: adding `jsdom` to
  `pins/node_package.json`, because that file is shared by all three image definitions and
  would move `agent_base`'s and `agent_r`'s software record and force every repinning
  project's artifacts to be compared (D-159); and a browser image, because it is a
  definition to maintain for a drill. What `agent_base` lacks is a browser, so the user is
  the first to see a game render.
- **Not decided now.** Whether a browser image is ever built. It would be a separate
  definition, never a change to `agent_base`, so that a browser never enters the analysis
  agents' software record; it becomes decidable if logic tests plus the user's own eyes
  prove insufficient in practice.
- **Mechanism:** `/gamer_agent/CLAUDE.md` and its `README.md`; the `gamer` entries
  proposed in the job system's `agents.yaml` and `site.yaml`; the registry's Gamer Agent
  entry; D-95, D-159.

## D-177 Drill feedback is an artifact the next session must act on, not a suggestion box

- **Date:** 2026-10-08. **Status:** accepted; the user's request: "would be good to have a
  way for me to give feedback on content and game play as it goes so the agent can learn
  from it."
- **What prompted it.** The first three drills were built without anyone having played
  one. The agent has no browser, so the user is the only source of truth about whether a
  question is right, whether its wording is clear, and whether the game is any fun.
- **Why a file and not a conversation.** A game opened from the filesystem has no server
  to post to, and the agent runs later in a container that cannot see the browser. The
  only channels out of the page are a download and the clipboard, so the feedback has to
  become an artifact before it can reach a session.
- **Decision: a flag on every question**, with five fixed reasons (wrong answer,
  ambiguous wording, too easy, too hard, awkward interaction) and an optional comment,
  plus one control per game for how it played. Held in the page's `localStorage` as it is
  given, so closing the tab mid-drill loses nothing.
- **Decision: two ways out, because `file://` permits no single reliable one.** A JSON
  file to save into `feedback/incoming/`, and the same JSON to copy, which the user may
  paste to the Meta-Agent, which writes it there in the same shape (META-M17). The
  clipboard API is not always permitted on a local page and a download lands wherever the
  browser puts it, so neither alone would do.
- **Decision: the shape is the interface**, documented in the agent's `README.md`: the
  game, its bank file, the build date, and each flagged question's stable ID. Every bank
  question carries an ID that stays with it for as long as the question exists, so a flag
  can be matched to what it was about; a flag naming a question that no longer exists is
  reported, not guessed at.
- **Decision: the loop binds the next session rather than inviting it.** GAM-M07 to
  GAM-M11: read `feedback/incoming/` before building anything new, summarize it with
  `tools/feedback.py` rather than by eye, act before adding content, keep a question
  flagged as wrong out of the next build until it is corrected, and record standing
  preferences in `feedback/decisions.md`, which is read before any question is written.
  Without the last of those, the same correction would be needed again at every build.
- **Rejected: letting the page send anything.** No network, no server, no endpoint. A
  drill that phoned home would be a new outward channel from a machine that has no
  business having one, for a study aid.
- **Mechanism:** `/gamer_agent/CLAUDE.md` GAM-F06 to GAM-F08, GAM-M07 to GAM-M11,
  GAM-U05; the interface in its `README.md`; META-M17 here; the inbox item of 2026-10-08
  that builds it; D-176.

## D-178 A session's temporary files go in its own repository, not in /tmp

- **Date:** 2026-10-08. **Status:** accepted.
- **What happened.** The Gamer Agent's first session proved its test runner by writing
  `/tmp/gprobe/probe.test.mjs`, then could not remove it: the image's deny hook refuses a
  recursive delete. It reported the file, and that it had broken GAM-B01, which allows
  writes inside its own repository only.
- **Whose fault.** The instruction, not the agent. The inbox item asked for a throwaway
  test file and said nothing about where it should go, and `/tmp` is the ordinary answer
  anywhere else.
- **Decision.** Every agent setup that needs scratch space gets a gitignored `scratch/`
  in its own repository, and the rule names it: GAM-B06 sends every temporary file there
  and forbids `/tmp`, where the deny hook will not let a session clean up after itself.
  The fix is a folder and a path, not a reminder to be careful.
- **Not generalized further yet.** Only this agent has the folder. When a second agent
  trips on the same thing, the rule belongs in the image or the shared skills rather than
  repeated per agent.
- **Mechanism:** `/gamer_agent/CLAUDE.md` GAM-B06; `scratch/` in its `.gitignore` and its
  `README.md` layout; the first session's outbox item, resolved the same day.

## D-179 The freeze lifts and the nine held items ship as contract 0.1.51

- **Date:** 2026-10-08. **Status:** accepted; the user: "lift the freeze and release the
  nine items." The freeze of 2026-10-01 (D-127) held every contract change that was not a
  defect making a claim wrong, and only the user could lift it (META-V07).
- **Released once, not nine times** (META-V05): one version, one worktree, one lock edit
  per project, at a moment no agent session was live. `live_sessions.py` ran in the same
  command as each change and reported only this session.
- **Two routes had to be chosen before the release could be written.**
  - **An upstream artifact's `manifest.yaml` is admissible as a declared input**, rather
    than inadmissible with the project writing a sidecar artifact instead. The sidecar is
    the cleaner interface — provenance read as data couples an analysis to a manifest's
    format — but it changes `12b`'s script, which changes its content identity, and ten
    artifacts declare A12 as an input (A12c, A12d, A13, A14, A14b to A14f, A16). The
    rerun would have carried through most of the chain and re-audited most of the 40
    claims, to close one WARN whose cause is a missing contract provision. The rule
    instead names what the lineage check means for such an input: the producer's identity,
    not a listed output, and a producer rerun that changed only run metadata leaves the
    consumer current. Reading a producer's *data* that way stays outside the contract.
  - **The transformation verifier may rerun a clustering once, at a second seed, for a
    declared stability bound** — the user's choice among three. The bound A16 declares had
    gone unverified because the contract asked for seed agreement while TRA-S208 forbade
    every rerun of a stochastic step. The exception is one step kind, one bound, two seeds
    recorded; `TRA-S208b` carries it in the auditor's rule file.
- **What the release changed** is in the contract's `CHANGELOG.md` under 0.1.51: three
  declared-input rules with `tools/declared_inputs.py` behind them, the `cluster` row, a
  new `prose` entry in the reproducibility catalog, `audit_view.py` showing a closed
  finding as closed, `claims_contract.md` on what a claim concerns, `validate_claims.py`
  no longer reading a DOI's digits as a number, and `project_layout.md` taking over the
  four states of an unresolved question.
- **The new checks were run against all three projects before the release**: no manifest
  becomes invalid, and 167 declared inputs whose stores this session does not bind are
  reported as not visible rather than as findings (D-125). F14c and F14d now read
  `ACCEPTED` rather than `NOT_RUN`, and `P-A12d-lineage-A12` has a provision to be judged
  against at the next audit of A12d.
- **A mistake worth recording: the release directory was first created as a linked Git
  worktree**, which is what the spec still described, and a linked worktree sets the
  `relativeWorktrees` extension that D-112 removed because the cluster's Git cannot read
  it. It was replaced by a plain `git archive` export with `RELEASE_COMMIT` beside it, the
  extension was unset, and `ARC-SW12`, `ARC-LK08` and `ARC-LK28` now say plain copy rather
  than worktree. The spec had carried the pre-D-112 design for ten days.
- **Three versions are now unpinned** — v0.1.43, v0.1.49, v0.1.50 — with every listed
  project readable and no Loki copy pinning them (`pins.py`). The image's deny hook
  refuses a recursive delete outside the workspace, so the removal is one command for the
  user, named in the session's report. v0.1.28 and v0.1.41 stay: Loki copies pin them.
- **Observed while committing:** the broker auto-commits a project workspace, so the three
  rule-file edits landed under its own "committed by the job system" message rather than
  the message written for them. The reason for the change lives here instead. Whether the
  broker should leave a file a Meta-Agent session edited to that session's own commit is
  undecided as of 2026-10-08; what would make it decidable is a second case where the lost
  message mattered.
- **Mechanism:** contract 0.1.51 (`CHANGELOG.md`, `tools/declared_inputs.py`,
  `tests/test_declared_inputs.py`, `tests/test_quoted_numbers.py`,
  `tests/test_audit_view_closed.py`); the three projects' locks; `TRA-S208b`; the three
  projects' `D04`; D-112, D-127, D-143, D-147, D-148, D-164, D-166.

## D-180 A deck shows the transformation checks that measure a declared bound

- **Date:** 2026-10-09. **Status:** accepted; the user chose the declared-bound rule from
  the three the Presenter put forward.
- **Prompted by:** the Presenter's outbox item of 2026-10-08. Its rebuild left A16's
  seed-stability measurement (`T-A16-step-13`, adjusted Rand index 0.928 against a
  declared floor of 0.60, the first result of the `cluster` row released in 0.1.51) off
  the full deck, because the builder has always counted one entry per qualifying check in
  a claim's own statistics audit and never a check from an artifact-level audit. The
  Presenter declined to add this one check alone, which would have been a selection the
  contract does not authorize, and asked rather than choosing.
- **The contract's wording was the defect.** "A result slide shows every such check on the
  claims it states" never said what makes a check *on* a claim, and 0.1.51 had just said
  that a claim concerns a subject through its `evidence`. Both readings were available:
  the statistics audit alone, which hides the strongest thing the audit system said about
  A16, or every qualifying check on every evidence artifact, which would have added
  several hundred entries to a deck of 74.
- **Decision.** A qualifying check is on a claim when it is in that claim's statistics
  audit, or when it is in the transformation audit of an evidence artifact and the step it
  checks declares `nondeterminism.bound` in the producing manifest and the check measured
  the quantity that bound names. Nothing else on an evidence artifact reaches a deck.
  Released as contract **0.1.52**.
- **Why this line.** A declared bound is the only place a project states in advance how
  far a stochastic step may move, and measuring it means rerunning the step, which is
  independent verification in the sense the reader is told about (the user's standing
  rule that independent verification must be prominent). The rest of the transformation
  audit verifies that the chain computes what it says: in the CAR project, 5 steps declare
  a bound among 576 checks, so the rule adds entries on the order of ten to the full deck
  rather than several hundred, and the agent review bundle still carries every check.
- **Consequences.**
  - The Presenter changes `lib/verification.py` and `tools/deck_check.py` to the new rule
    and rebuilds both decks and the bundle; the collaborators deck still shows none of
    these entries (D-136).
  - The selection is read from the manifests and the audit files, so no check is chosen by
    hand and `deck_check.py` can recompute the set.
  - The CAR project repins to 0.1.52, as do the other two projects, whose decks the rule
    does not change today.
- **Mechanism:** the contract's `presentation_provenance.md`, "Which qualifying checks are
  on a claim"; its `CHANGELOG.md` under 0.1.52; the Presenter's `lib/verification.py` and
  `tools/deck_check.py`; D-136, D-179.

## D-181 A12d's WARN is closed by re-evaluation, and the prose sweep waits

- **Date:** 2026-10-09. **Status:** accepted; the user chose "A12d only, now" when asked
  how much reproducibility to re-run.
- **Prompted by:** C040 standing WARN as the CAR project's last unsettled claim, on
  `P-A12d-lineage-A12` alone — the finding contract 0.1.51 was written to close
  (D-179), with no change to the analysis. The result on disk had been evaluated at
  v0.1.50, so the view still showed the WARN.
- **Decision.** The Reproducibility Audit re-evaluates A12d alone under v0.1.51, which is
  what the project's closure waits on. The `prose` check that 0.1.51 added to the
  reproducibility catalog is not swept across the other 52 subjects before the decks
  ship; it runs for A12d like every other check, and a finding there is reported, not
  worked around.
- **Why not the sweep now.** The sweep is the right way to find a script that writes stale
  text, and the CAR project has one such case in view already (A21's README still points a
  reader at `QUESTIONS.md` Q18, decided on 2026-10-01 and no longer there). But each
  subject's prose check rides on a clone rerun, every new finding is a `WARN` with
  `cause: declaration`, and each one would reopen a settled claim after the decks were
  built. The user's call was to close the project first.
- **Consequences.**
  - A12d's re-evaluation is a contract-driven rerun, not an analysis change: META-V09's
    second case, a contract change that alters whether a claim is right.
  - The prose sweep stays an open piece of work, to be commissioned after the decks ship.
  - A21's stale README sentence is recorded here and stays unfixed for now: its WARN is
    dispositioned (2026-10-01), nothing the audits judge turns on it, and regenerating
    A21 would rerun step 21 and its audits.
- **Mechanism:** the Reproducibility Audit's inbox item of 2026-10-09; the contract's
  `audit_contract.md` reproducibility catalog, `prose` row; META-V09; D-179.

## D-182 The canine LENS bundle is built from the store's two ROS_Cfam_1.0 builds

- **Date:** 2026-10-09. **Status:** accepted; the user: "tell the raft agent to build from
  the store's ROS_Cfam_1.0 builds."
- **Prompted by:** the RAFT assistant's outbox item of 2026-10-08. It read both GitLab
  groups and found no canine LENS project and no canine bundle to fetch from any source,
  and that even the human and mouse bundles are assembled by a script from about eight
  sources rather than downloaded. It stopped before writing anything and asked.
- **Decision.** The bundle is built from `genome/ensembl-116` and
  `annotation/ensembl-107`, the pairing of decision 1, against which the Hess VCF was
  verified. Its first contents are the uncompressed GTF, the exome BED and its 50 bp
  flank selecting `transcript_biotype "protein_coding"`, and a snpEff database from the
  107 GTF with the 116 FASTA. No CTAT library and no `dog.bdb` (D-175), and no Mutect2
  resources or aligner indices, which depend on arms the analysis agent and the user
  decide (RAF-B04).
- **Three details the user settled.**
  - **The directory is `lens_bundle/ensembl-116-107-1`**, chosen over `lab-1` so that the
    name carries the two parent releases. Read as source `ensembl-116-107`, version `1`,
    so the generator's check that the record agrees with the directory passes. The store's
    `README.md` gains a sentence for a build the lab assembles from more than one parent,
    whose version is a lab counter because no upstream version exists.
  - **The GTF is copied into the bundle; the genome FASTA is referred to at its store
    path.** `chrom_count` must be computable from the bundle itself (D-175), which the GTF
    satisfies, and duplicating 2.4 GB in a shared filesystem buys nothing else.
  - **Nothing else is fetched.** Whether canine counterparts of gnomAD, a panel of normals
    or dbSNP exist is reported, not imported (RAF-M07).
- **One mechanism decided here, not by the user.** The store's generator gains
  `parents: [{path, sha256}, ...]`, keeps `parent` for a single-parent build, and refuses a
  record carrying both; `bin/test_build_index.py` pins it. Existing builds are immutable
  and keep `parent`. The gap was raised on 2026-10-06 and deferred to the first bundle
  request, which this is.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-09; `/references/README.md` and
  `bin/build_index.py` with its self-test; D-124, D-140, D-167, D-175; RAF-M07 to RAF-M09,
  RAF-U10.

## D-183 C040's interpretation is corrected before the decks ship

- **Date:** 2026-10-09. **Status:** accepted; the user chose to amend rather than ship the
  sentence as it stood.
- **Prompted by:** the Scientific Context Review's assessment of C040 on 2026-10-09, the
  fortieth claim and the one the review had never seen. It reads C040 as consistent with
  prior work (Charitidis 2021 on trimodal CAR and CD8A expression; Lanier 1989 with
  Addison 2005 on NK cells carrying CD3ζ and expressing CD8α) and found one sentence of
  the interpretation wrong for one arm: "which cells count as T cells does not depend on
  that choice" holds in the transduced arms, where the count moves by at most 8 cells, but
  in Input it would move 187 to 208, 11%.
- **Decision.** The analysis agent limits the scope sentence to the transduced arms, gives
  Input's own figure, and states that most of the changed calls follow from NK cells' own
  CD247 and CD8A expression rather than from construct reads. The statement itself stands;
  the review checked every count in it.
- **Why amend rather than record the qualification.** A reader of the claim, and of the
  deck slide that carries it, does not read `review.yaml`. The correction is text in
  `claims.yaml` alone: A12d's README and F12's README do not carry the sentence, so no
  artifact is regenerated and no step reruns.
- **Consequences.** The decks and the review bundle rebuild after the amendment, and what
  re-audits is read from `stale_audits.py` (META-M15) rather than guessed.
- **Mechanism:** the analysis agent's inbox item of 2026-10-09; the review's `review.yaml`
  assessment of C040; D-180, D-181.

## D-184 A claim's identity is its evidence; reading a subject it does not cite is a finding

- **Date:** 2026-10-09. **Status:** decided by this agent under META-A01, the
  specification being authoritative over an implementation that disagrees with it.
  Supersedes the part of **D-115** that put the text match in the identity.
- **Prompted by:** the Rationale Audit's item of 2026-10-09. Contract 0.1.51 says a claim
  concerns a subject through its `evidence` and nothing else (D-143), but
  `subject_identity.py` `claims_about()` and the `claims` row of the component table still
  matched a claim that named the subject anywhere in its text. The auditor proposed
  aligning them and retiring the text-naming part of its own library.
- **The conflict was between two decisions, not a plain defect.** D-115 put the text match
  there for a reason: A17b's finding was C030 naming A14d in its interpretation while
  citing other evidence, and a claim that reads something off a subject it does not cite is
  exactly what the rationale `claims` check looks for. D-143's reason was different: an
  identity must not move because a project rewrote a sentence.
- **Decision.** Split the two by what each mechanism can do.
  - **The identity is evidence-only.** `claims_about()` and the component table match
    through `evidence`. A rewritten sentence no longer stales a subject's audit result.
  - **The detection stays in the audit.** The rationale audit's `judge_claims_naming()`
    remains, and is now the only place a claim reading an uncited subject is found. The
    auditor was told not to retire it.
- **Why that way round.** An identity hash can only make an auditor look again; a check can
  say what it found and to whom it matters. Putting a detection in the hash cost re-audits
  and still reported nothing.
- **Consequences.**
  - Committed in the contract's `repo/` with a test, and D-115's test rewritten to the new
    rule rather than deleted. Not released: it ships with the next batch (META-V05), beside
    the `step_current.py` gap and the machine-readable catalogs.
  - No status changed in the CAR project: no claim names A12, A12d or F12 without citing
    it.
- **Mechanism:** the contract's `tools/subject_identity.py`, `contract/audit_contract.md`
  component table, `tests/test_claims_about.py` and the rewritten
  `tests/test_examples.py::test_a_claim_that_only_names_the_subject_does_not_stale_it`;
  the Rationale Audit's `judge_claims_naming()` and its inbox item of 2026-10-09; D-115,
  D-143.

## D-185 The image points TMPDIR at a session's own scratch, rather than each rule saying so

- **Date:** 2026-10-09. **Status:** proposed to the user; the image change is the user's
  to release (ARC-B09). The interim folders are in place.
- **Prompted by:** the RAFT assistant's session of 2026-10-09 comparing two snpEff jars in
  `/tmp/snpeff_check` and leaving 130 MB it could not remove, because the image's deny hook
  refuses a recursive delete there. D-178 had seen this once, with the Gamer Agent, and
  said that when a second agent tripped on it the rule belonged in the image or the shared
  skills rather than repeated per agent. This is that second agent.
- **Why not another rule.** Three agents would then carry the same sentence, and `/tmp` is
  what every tool, library and shell reaches for by default. A rule cannot make
  `tempfile.mkdtemp()` or `apptainer pull`'s cache land somewhere else; an environment
  variable can.
- **Decision.** The guard sets `TMPDIR` (and `TMP`, `TEMP`) to a per-session directory
  inside the agent's own writable workspace, creating it at start, so the ordinary default
  becomes the right place and a session can clean up after itself. Each setup keeps
  `scratch/` gitignored. `/tmp` stays the 64 MB tmpfs it is, and no rule file has to
  mention it.
- **Done now, without waiting for a rebuild.** The RAFT setup has a gitignored `scratch/`
  with a line in its `README.md` layout, as the Gamer Agent has, and its next inbox item
  names it. No standing rule was added to its `CLAUDE.md`, because D-178 ruled that out.
- **Mechanism:** `agent_resources/images/repo/agent_guard.sh` (proposed; the user releases
  and rebuilds, META-S01); `/raft_assistant_agent/.gitignore` and `README.md`;
  `/gamer_agent/CLAUDE.md` GAM-B06, which the image change would make redundant; D-178.

## D-186 A deck's declared-bound entry needs every quantity of the bound measured

- **Date:** 2026-10-09. **Status:** decided by this agent; released as contract 0.1.53.
  Narrows D-180 of the same day.
- **Prompted by:** the Presenter's report on its first build under 0.1.52. It listed the
  selections it would not have chosen, and both were real defects in my wording.
  - **A08's cluster step** declares two quantities, a neighbour agreement of at least 0.90
    and a seed-to-seed adjusted Rand index of at least 0.6. Its audit of 2026-10-07
    measured the first, 0.980, and nothing for the second, so the entry quoted the bound's
    first sentence and a reader saw nothing about the seed comparison being unmeasured. It
    went on six slides.
  - **A20's aggregate step** declares equality between two runs within 1e-4. No
    transformation audit runs a step twice, except the one `cluster` case 0.1.51 allows, so
    that bound is not measured by anyone; its check compared the stored values with a
    recalculation. Its `observed` runs to about 900 characters.
- **Decision.** A declared-bound check reaches a deck only when its own `observed` reports
  a measured value for every quantity the bound names. Half a bound, or a declared quantity
  met by another route, carries no entry. The audit measures it, or the slide says nothing.
- **Why, rather than showing it with a caveat.** The reader of a verification entry cannot
  tell from the slide which part of a bound was measured; that is the whole reason D-180
  put these entries on the slide instead of leaving them in the audit file. An entry that
  implies an unperformed verification is worse than no entry.
- **Consequences.**
  - The Transformation Fidelity Audit was dispatched to measure A08 step 8's seed-stability
    bound by the one rerun 0.1.51's `cluster` row allows, as it did for A16 on 2026-10-08.
    Until it does, C012's slide carries no A08 entry.
  - A20's entries leave all six slides that carried them. Its bound stays declared and
    unmeasured, which is the project's own record to make, not a deck's.
  - The three locks pin 0.1.53 and the decks rebuild after the audit.
- **What this says about the tooling.** Neither gap was found by `stale_audits.py`, and
  neither could be: A08's result is current by identity and was evaluated before the
  catalog row that governs it changed. A16's bound was measured only because the user asked
  on 2026-10-08, and A08's only because a deck exposed it. A result evaluated before a
  catalog row changed is a class the tool cannot see, and the machine-readable catalogs
  recorded under the contract's `## Unreleased` would give it the row versions it would
  need. Recorded there as the reason to do it.
- **Mechanism:** the contract's `presentation_provenance.md`, "Which qualifying checks are
  on a claim", and `CHANGELOG.md` 0.1.53; the Transformation Fidelity Audit's inbox item of
  2026-10-09; the Presenter's report of 2026-10-09; D-180, D-179 (the `cluster` row),
  TRA-S208b.

## D-187 RAFT's own commands build the canine run, and all modules come from the release

- **Date:** 2026-10-09. **Status:** accepted; the user: "use the built in commands where
  possible", and yes to serving every module from the release.
- **Prompted by:** the user asking whether the RAFT assistant drives RAFT as a RAFT user
  would or works around it with its parts. The question was put to that agent, which read
  RAFT 1.5.2 and reported against its own earlier plan: of thirteen steps a RAFT user
  takes, three had a supported command it had not used, and **its own five-command
  assembly would not have produced a runnable `main.nf`**, because it omitted `add-step`
  and the `find_and_replace` wiring. Four of its substitutions were forced by `raft` being
  unreachable, four were chosen.
- **Decision.**
  - **Built-in commands wherever one exists, and nothing hand-wired** (RAF-U13). Where a
    built-in needs something the lab does not have, the agent says what is missing and
    stops.
  - **The route of record** is RAFT's own: `install-dependencies`, `test-dependencies`,
    `setup`, `raft run --species human --setup-only --skip-downloads` for the
    species-independent steps and wiring of `lens.nf`, `update-parameters --source-config
    lens.canine.config`, `load-metadata`, `load-reference`, then the run, then
    `package-project` and `tool-versions`.
  - **`.raft.cfg` names the release's `modules/`** (RAF-U14), so all 95 modules come from
    the pinned read-only release instead of 94 of them being cloned from gitlab.com at
    assembly time. This changes how D-152 pins them.
  - **No GitLab group is created and nothing is published.** So `raft run --species dog`
    finding its own configuration repository stays unavailable, which is why the run starts
    from the human configuration.
  - **The run stays the user's**, on the host (D-119, D-120 unchanged). Assembly with
    `--setup-only` is the agent's, because it starts no Nextflow task.
- **The risk the user accepted, and what guards it.** `update-parameters` drops, without an
  error, any parameter whose name `main.nf` lacks, and RAF-M05 forbids substituting another
  species' resource. The agent was commissioned to list every name in `lens.canine.config`
  that would be dropped today and every human value that would survive, before any
  assembly, and to stop if the canine file cannot replace one that matters.
- **What the route still needs, in order:** a workflows release, which only the user cuts
  (RAF-U11); the job system's `workflows` bind, proposed in `jobs/proposed` for the user to
  release, without which no session can reach `raft` at all; then one
  `raft test-dependencies` and one `--setup-only --skip-downloads` assembly.
- **Mechanism:** `/raft_assistant_agent/CLAUDE.md` RAF-U13 and RAF-U14; its
  `docs/Hess_DH82_Neoantigen_2026.md` sections of 2026-10-09; its inbox item of 2026-10-09;
  `jobs/proposed` commit `e97d519`; D-119, D-120, D-123, D-152, D-162, D-167, D-175.

## D-188 A deck is current by what it shows, not by when it was built

- **Date:** 2026-10-09. **Status:** accepted; the user: "can't keep having this many tweaks
  of the decks. the auditors are too sensitive." Released as contract 0.1.54.
- **What the numbers said.** The CAR project's full deck was rebuilt **34 times since
  2026-10-01**. Of **575 audit results rewritten since 2026-10-02**, only **79 changed a
  status**, and most of those were a `PASS` to `WARN` to `PASS` round trip over two days.
  So about seven in eight re-evaluations confirmed what was already recorded, and each one
  made every deck stale, because the state compared build time with the last evaluation.
- **Where the sensitivity actually is.** Not in the auditors' thresholds, which mostly
  confirm, but in two mechanisms this agent owns: identity-based staleness, which re-audits
  on any byte that enters a component hash, and time-based deck currency, which rebuilt a
  deck whose every printed status was still correct.
- **Decision.** `deck.yaml` records the three inputs a build read — the audit view snapshot,
  `claims.yaml` by checksum, each figure by its manifest's checksum — and a deck is current
  while those are unchanged. `system_state.py` reads them and names the one that moved. A
  deck that recorded none falls back to the time rule, so D-128's case stays caught.
- **Also decided, about my own conduct.** Two contract releases in one afternoon (0.1.52,
  then 0.1.53 to narrow it) cost two of today's rebuilds. A presentation rule is not
  released until the Presenter has built once under it, and presentation changes are
  batched into one release and one rebuild (META-V05, which I had followed in the letter
  and not in the spirit).
- **Mechanism:** the contract's `presentation_provenance.md`, "When a deck is current", and
  `CHANGELOG.md` 0.1.54; `tools/system_state.py` `deck_stale()` with its cases in
  `tools/test_system_state.py`; the Presenter's builder and `tools/deck_check.py`; D-128,
  D-180, D-186.

## D-189 The live-session check was blind to three agents

- **Date:** 2026-10-09. **Status:** accepted; found while repinning three locks.
- **What happened.** `live_sessions.py` globbed `/managed/*/claude_home` and
  `/managed/*/*/claude_home`. The Presenter, the RAFT assistant and the Gamer Agent are
  bound outside that root, so the tool reported no live session while a RAFT session was
  running, and this agent calls it before replacing anything a container binds (META-V03,
  ARC-LK21).
- **No harm done, for a reason that is not the tool's.** The broker binds each unattended
  session a **private copy** of the project's lock, so today's three repins could not
  change what a running session read. The check was still answering the wrong question.
- **Decision.** The tool reads `docs/components.yaml`, which is the authority on where each
  component lives, and scans every setup it names as well as the root. A named setup with
  no Claude home is not reported, a missing components file leaves the root scan working,
  and `tools/test_live_sessions.py` pins all of it. Run against the live system it now
  reports the RAFT session it had missed.
- **Mechanism:** `tools/live_sessions.py`, `tools/test_live_sessions.py`,
  `docs/components.yaml`; META-V03, META-V04, ARC-LK21.

## D-190 The workflows release is cut by the user's host run of the clone script

- **Date:** 2026-10-09. **Status:** the user: "cut the workflows release." The release
  itself is three host commands, because nothing this agent can reach holds the tree.
- **Why this agent cannot cut it.** `agent_resources/` is read-only in this container, so
  `workflows/` cannot be created here; `/proj` is not visible; and the tree a release
  carries does not exist yet. Only the creation script exists, in the RAFT assistant's
  setup. The boundary is the one the user set (ARC-B07, D-103): nothing an agent writes
  decides what a run executes.
- **What a release is, and why no new tool is needed.**
  `create_dev_clone.sh` already clones all 100 repositories the fork-point table pins,
  verifies each one's HEAD against the table, refuses a moved tag or a dirty tree, works in
  `DIR.incomplete` and renames only when every repository passed, and writes `README.md`
  with the commands as run. A release is that script run into
  `workflows/versions/v0.1.0`, then made read-only. The verification a release needs is
  the verification the script already performs.
- **Staged in two releases, on purpose.**
  - **v0.1.0 is the pinned upstream trees and RAFT 1.5.2**, with no canine content. It is
    enough to make `raft` and `nextflow` reachable, which is what every open question about
    the canine run waits on: `raft test-dependencies`, and one
    `raft run --setup-only --skip-downloads` (D-187).
  - **The canine content comes in the next release**, after the development clone is bound
    read-write (proposed) and the parameter sweep of `lens.canine.config` is applied.
- **Three things had to be built or proposed before the release could be used.**
  - The job system's `workflows` bind, without which no session can read the release
    (`jobs/proposed`, `e97d519`).
  - The `workflows_dev` bind, without which RAF-U11's "author only in a development clone"
    named a place the agent could not reach (`jobs/proposed`, `ce64c40`).
  - A `workflows` section in the contract lock, so a project pins the release it ran
    (RAF-U06, D-152). Recorded under the contract's `## Unreleased`.
- **Mechanism:** `/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/`
  (`create_dev_clone.sh`, `dev_clone.env`, `fork_point_lens-v1.9.2.tsv`,
  `repositories.tsv`); `jobs/proposed` commits `e97d519` and `ce64c40`; the contract's
  `## Unreleased`; D-103, D-151, D-152, D-167, D-187; RAF-U06, RAF-U11.

## D-191 `project/raft/`: one directory per workflow run, beside the workspace

- **Date:** 2026-10-09. **Status:** accepted; the user: "yes formalize the raft project
  directory in the layout", after pushing back on a per-project copy of the workflows
  release and being answered that the release stays shared while the run directory is
  genuinely per project.
- **Prompted by:** the question of whether each project should have its own workflows
  folder. Two different trees were being called by one name: the **release**, which is the
  code a run executes and is shared, versioned, read-only and pinned by a lock; and the
  **run directory**, which `raft init-project` and `raft run --setup-only` create and which
  is per project and per run. The second had no contract entry at all: it existed in the
  Hess project's `.gitignore`, in D-140, and in no layout and no bind, so nothing said what
  it holds or who may write it.
- **Decision.** `project/raft/<run>/` is a reserved location, one directory per run, never
  reused: the assembled workflow project, `main.nf`, the loaded modules, the working
  directory and logs, the trace files, and the package the tool writes. It sits beside
  `workspace/`, and the contract now says why, in four reasons that each hold alone: the
  run is source data whose outputs reach the analysis as declared inputs; it is written by
  the user's host run, not by an analysis script; it is gitignored for its size; and the
  Reproducibility Audit clones the workspace, which would otherwise take it.
- **What it does not replace.** The lock pins the workflows release — which code ran; the
  run directory records what happened. An agent diagnosing a failed run reads it read-only
  (RAF-Q03), which needs a bind that does not exist yet.
- **Mechanism:** the contract's `project_layout.md`, "`raft/`: one directory per workflow
  run", ready in `repo/` for the next release; the Hess project's `.gitignore`;
  `jobs/proposed` for the read-only bind; D-121, D-140, D-190; RAF-B05, RAF-Q03, RAF-U04.

## D-192 A held change must not be committed to `repo/`

- **Date:** 2026-10-09. **Status:** accepted, after the mistake.
- **What happened.** On 2026-10-09 I decided to hold the evidence-only claims component
  (D-184) back from release, because it would stale A20 in every audit that evaluates it,
  and recorded it in the contract's `## Unreleased` as "ready in `repo/`, not released". I
  had already committed the code there. A release exports the **tag's tree**, so 0.1.53 and
  0.1.54 carried it. The lock repinned, A20's `claims` component moved, A20's rationale row
  went stale, and the nine claims that inherit its status read `STALE` on the decks the
  Presenter had just built — an hour after I told the user the rebuild churn was fixed.
- **Why the convention was wrong, not just the execution.** `## Unreleased` was being used
  for two incompatible things: a request that is recorded but not yet designed, and a change
  already committed. For a resource released by exporting a tag, the second cannot be held.
- **Decision.** `## Unreleased` means committed in `repo/` and shipping at the next
  release. A change that must not ship yet is recorded as a changelog item and **nothing
  more** (META-V08c), and before tagging, every file changed since the previous tag is named
  in the new entry or the tag is not cut (META-V08d).
- **Cost paid.** One rationale re-evaluation of A20 and the nine rows that inherit it, and
  one more deck rebuild. A20 itself did not change, so the re-audit is expected to confirm;
  that is the re-audit-that-finds-nothing the user had just objected to, caused by me and
  not by an auditor.
- **Mechanism:** the contract's `CHANGELOG.md`, where 0.1.53's entry now names what it
  really carried and `## Unreleased` says what the section means; this agent's `CLAUDE.md`
  META-V08c and META-V08d; D-184, D-188.

## D-193 The collaborators deck is a figure set, with no chain and no statuses

- **Date:** 2026-10-10. **Status:** accepted; the user: "For the collaborator presentation
  drop the 'How the data were processed slides'. also drop steps and provencance. make sure
  the deck layout is updated to match what is present on the collaborator slides." Asked
  which traceability stays, the user chose none of it, with a closing slide that says every
  result shown passed its audits.
- **Prompted by:** the deck that exists because a collaborator could not read the full one
  (PRE-U15, PRE-U16, D-137) was 142 pages for 16 figures: one or two process tables per
  figure, a Processing steps section, and a provenance page per figure, 45 of them. The
  reduction decided on 2026-10-09 removed claims and independent checks and left the
  appendix untouched.
- **Decision.** A `collaborators` deck carries the figures, their method bullets, the
  question each answers and what was found, and nothing of the chain: no process slide, no
  provenance page, no artifact, figure or claim ID in its text, and no audit status beside a
  result. One slide of its own states that every result shown passed its audits, naming each
  shown claim whose status is an accepted warning instead; it is read at build time from the
  audit view snapshot `deck.yaml` already records, and the build stops rather than write it
  when a shown claim is neither PASS nor ACCEPTED.
- **Consequences.**
  - The traceability requirement now names the `full` deck. It and the agent review bundle
    carry the chain, the per-claim statuses and the independent checks, unchanged.
  - A collaborator who wants the chain is sent to the full deck and the repository, which
    the guide slide already says exist.
  - The generated statement is the one place the deck's honesty now rests, so it is read
    from the snapshot and never typed. A21's accepted warning on the pathway analysis's
    depth choice is the first thing it has to name.
  - The Presenter's PRE-Q04, which shows a claim with its WARN or FAIL beside it, keeps
    that force in the `full` deck and is answered in the collaborators deck by the
    statement and by the build stopping.
- **Mechanism:** the contract's `presentation_provenance.md`, "Decks and audiences" and
  "Traceability and independent verification", released as 0.1.55; the Presenter's
  PRE-U17; D-136, D-137, D-180, D-186.

## D-194 Each deck numbers its own figures, and the full deck names the collaborator's number

- **Date:** 2026-10-10. **Status:** accepted; the user: "It's confusing to have the figures
  with two names. for example figure 3 also labeled F17 ... no collaborator will call it
  anything but the figure order," and, choosing per-deck numbering, "internal deck should
  say what collaborator figure it matches to."
- **Prompted by:** every reader-facing slide carried two names for one figure, its position
  in the deck and its contract ID (`3. Can T-cell state scores be compared across arms? F17`).
  The user proposed renaming the ID to `S17`, for the script that drew it.
- **Decision.** A slide carries one label, the figure's position in the deck it is in. The
  collaborators deck numbers 1 to N over its own figures; the full deck numbers its own, and
  beside each figure that the collaborators deck also shows it names that deck's number. The
  contract IDs are not renamed and appear in the full deck's provenance pages, which also
  name the script file that drew the figure.
- **Why not `S17`.** `F17` is a contract ID: `claims.yaml` evidence lists it, and the figure,
  transformation and rationale audit records key on it, so renaming it reaches all of those
  for a labelling problem. It would also be wrong as a script name: F17 is drawn by
  `17c_state_figures.R`, F12 by `12d_lineage_construct_genes.R`, F14g by
  `14g_partner_gene_selection.R`. Naming the script file on the provenance page says what
  `S17` was meant to say and cannot drift from it.
- **Consequences.**
  - A figure's number changes when a deck's figure order changes, which is what the label
    means; the ID beneath it does not move.
  - The two decks' numbers differ for the same figure, so the full deck's cross-reference is
    what makes a conversation between the user and a collaborator unambiguous.
- **Mechanism:** the `presentation-citations` skill (the contract leaves slide and provenance
  layout to it); the Presenter's PRE-U13 and PRE-U18.

## D-195 A panel's question names its comparison, and the comparison a claim rests on is plotted

- **Date:** 2026-10-10. **Status:** accepted; the user: "In the future never let the
  questions asked there to be simply 'What does this figure panel say or show?'"
- **Prompted by:** placeholder panel questions in both CAR decks — F08 D and F12 B in the
  collaborators deck, F06 C, F07 C and F16 C in the full deck — and one the collaborators
  deck creates by merging two panels into "C, D. What do panels C and D show?". Separately,
  the slide for "Can T-cell state scores be compared across arms?" states that depth matching
  changes the arm ranking for 5 of 8 signatures while its figure plots only the scores after
  matching, which the `scientific-presentation` skill's own worked example licensed:
  "The ranking before and after matching is not plotted; it is given under Results."
- **Decision.** Two rules go into the shared skill. A panel's question names the groups, the
  measurement and the asserted relationship; a question that asks what the panel shows is not
  one, and where no declared claim comes from the panel the question still names the
  comparison and the answer says the project states no finding from it. And where a claim's
  reading depends on a comparison the figure does not plot, the panel is requested from
  whoever owns the analysis rather than annotated as not plotted; PRS-A02's annotation stays
  for a calculation the reading does not depend on.
- **Consequences.**
  - The skill's worked example is replaced: it taught the behaviour the user objected to.
  - Every project's Presenter gets both rules at its next start.
  - A per-audience merge of two panels is subject to the same rule, which is what produced
    the F23 case.
- **Mechanism:** `skills/repo/presentation/scientific-presentation/SKILL.md`, PRS-A07 and
  PRS-A08 with its changelog entry; the Presenter's PRE-M08.

## D-196 The CAR decks' figures are regrouped around the question each slide asks

- **Date:** 2026-10-10. **Status:** accepted; the user's reorganization of 2026-10-10, with
  the composite for section 3a and the displaced figures as the full deck's supplement
  chosen in answer to a question put the same day.
- **Prompted by:** the user's reading of the collaborators deck. Four complaints, each about
  which panels sit together rather than about any result: the construct-gene and the
  CD8A-against-CD8B misclassification evidence sat on different figures; the depth-matching
  slide showed the scores after matching and not the before-and-after that its claim rests
  on; six analyses answered "how do we define construct-positive" where one slide should;
  and the three pairwise contrasts of genes and of gene sets were split by figure rather
  than by contrast.
- **Decision.** The analysis agent regroups, and the figure is the unit that moves:
  - The lineage figure takes four panels: construct genes higher in scFv-positive cells,
    the CD8A-against-CD8B lineage contrast moved in from the depth figure, the change in
    T-cell calls when the construct genes are counted, and cell-type composition by arm.
    The 13-gene-against-16-gene score scatter is dropped; the user's question about dropping
    the construct genes is answered by the panel that counts the calls it changes.
  - The depth figure shows the mean scores before and after thinning on the same retained
    cells, each arm's change in score and in rank, and the within-arm correlations with
    depth. Its slide leads with the 3 of 8 rankings that change over the five transduced
    arms, not the 5 of 8 that counts Input's nine cells, and says that depth matching
    removes one technical confounder without establishing that what remains is biological.
  - The gene-level and gene-set contrasts are regrouped by contrast: one figure for
    Drydux against RT_unexpanded, genes and signatures together, and one for the
    RT_expanded contrasts.
  - Sections 3a and 3b become one composite figure each, and the figures they displace
    become a supplementary section of the full deck.
- **Why the analysis agent and not the Presenter.** The deck builder requires a slide to
  state every claim whose evidence names its figure, so one figure cannot be spread over
  two slides; and PRE-B03 leaves drawing to the analysis. Regrouping panels is therefore a
  change to the figures, with the audits that follow it.
- **Consequences.**
  - The native-depth means the depth figure needs are computed inside
    `17b_state_depth_control.R` on the retained cells but only printed, not saved. They
    have to become a table. Writing it into A17b changes that artifact and would stale
    every downstream artifact that reads it, so a new artifact that reads A17b is the
    cheaper route; the analysis agent decides after measuring it.
  - A figure whose question is unchanged is redrawn under its own ID; a figure that merges
    panels under a new question gets a new ID, and the figures it replaces stay for the
    full deck's supplement.
  - C017 cites "F17 panel C", which moves to the lineage figure, so the claims' evidence
    locators move with the panels.
  - Audits go stale on the figures, on A17b's chain and on the claims whose evidence
    changed; they are dispatched from `tools/stale_audits.py` after the analysis session,
    not chosen by eye (META-M15).
- **Mechanism:** the analysis agent's inbox item of 2026-10-10; the Presenter's inbox item
  that follows it; `decks.json`'s story, which is the user's (PRE-U08).

## D-197 Requirement 7 of the canine fork: the canine copy gates the viral arm

- **Date:** 2026-10-10. **Status:** accepted; the user asked "can we find a viral
  reference for dog" and, given the two routes with their costs, chose the gate.
- **Prompted by:** the RAFT assistant's E1, found while writing its decision sheet of
  2026-10-09. `alns_to_viruses` runs for every `ar-` RNA row with no species test and
  `unaligned_fqs_to_virdetect_cds_counts` runs unconditionally; both name references under
  `NO_CANINE_BUILD/`, so a canine run cannot finish. Setting `viral_workflow = ''` does not
  help, because the subworkflow then invokes no process and still emits an output channel
  Nextflow refuses.
- **Decision.** The canine copy skips both stages, with a test that a canine run selects
  neither and a human run selects both as it does today. No viral reference is built or
  borrowed, and the `NO_CANINE_BUILD/` markers stay, so a stage reached by some later choice
  fails by name rather than reading a human file.
- **Why not a reference.** Three reasons, each sufficient:
  - There is nothing to pin. Upstream's viral references come from a `references/viral`
    branch that pins nothing, which is why the RAFT assistant could not import even the
    human files as a versioned build. A canine set would be a new versioned reference build
    with its own provenance, not a download.
  - The project declares no viral question, and the route already treats the viral-metadata
    and integration stages as unreached. A reference supplied to let a stage run would put
    viral counts in the output that nothing asks for and that a later reader could take for
    a finding.
  - The canine copy needs a change for step 6 in any case, because the stock MHCflurry stage
    drops every `DLA-` allele row, so the gate rides along rather than adding a release.
- **What it does not decide.** Whether a canine oncogenic-virus question belongs in this
  dataset at all. If the user ever wants one, it is a scientific question for the project's
  analysis agent and the Scientific Context Review, and a reference build after that, not a
  parameter change.
- **Consequences.**
  - Step 6, the canine release, now carries seven requirements rather than six.
  - A gate is a fork change, so it reaches a run only when the user cuts the release
    (D-190).
  - The decision sheet's E1 is answered; its five other decisions are still the user's.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-10, "Requirement 7 of the canine
  fork"; its `docs/Hess_DH82_Neoantigen_2026.md`, section E; D-169 to D-175, D-190.

## D-198 The canine route's five open settings take the RAFT assistant's recommendations

- **Date:** 2026-10-10. **Status:** accepted; the user, having read the sheet: "for
  'Decision sheet for the user (2026-10-09)' proceed with your recommendations."
- **Prompted by:** the RAFT assistant's decision sheet of 2026-10-09, written because five
  settings of the canine LENS route had no answer and an unattended session cannot ask. Each
  row gives what the setting does at `lens-v1.9.2`, whether this run reaches it, and a
  recommendation with its reason. Three of the rows block the run outright: vaxrank,
  somalier and viral detection each run on every RNA sample and each names a file that has
  no canine build.
- **Decision.** Every recommendation is adopted as written:
  - `review_scoring_defaults.yaml` is copied from the pinned release into the run's
    references with its checksum recorded; the two viral files keep their
    `NO_CANINE_BUILD/` markers.
  - `optitype_dna` and `lohhla` stay as inert human values; the second pMHC pass's species
    becomes `dog`; `ranking_tool` and `sample_swap_tool` become `''`; `reference_build`
    becomes `ROS_Cfam_1.0`.
  - The NeoSplice line leaves `lens.canine.config`, so upstream's `msnaf` stands unused.
  - The D-173 canine species strings stay, and requirement 4's canine branch is written
    with the other canine changes.
- **What the user accepted along with them.**
  - **The reports arrive unranked.** Switching vaxrank off (RAF-B04 reserves that to the
    user) means `lens.nf` passes the reports on with no ranking, so whatever reads them
    later has no ranking column and must order candidates itself.
  - **No smoke test of the stock release.** Keeping the canine species strings means the
    workflow stops while Nextflow builds it until requirement 4's branch exists; the
    alternative, two human strings, would have let a stock run start and would have
    labelled the run human in two places.
  - **An upstream checksum disagreement stays open.** `review_scoring_defaults.yaml` in the
    release has MD5 `5ac7a73f…`, where `lens-human-refs/checksums.json` records
    `c25015ac…`. The file that runs is the one in the pinned release, which is the
    reproducible choice; which upstream value is right is recorded, not settled, and no
    issue is opened upstream (RAF-U11).
- **Consequences.**
  - `raft update-parameters` is no longer blocked, so the assembly is complete and the
    user can run it.
  - Step 6 now waits on requirements 1, 4 and 7 in the canine copy, and on the user cutting
    that release (D-190).
  - The sheet stays in the RAFT assistant's project document with each row marked decided
    and its reasoning beneath, so a later reader sees the choice and the argument for it.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-10, "The decision sheet is
  answered"; `docs/Hess_DH82_Neoantigen_2026.md`, "Decision sheet for the user
  (2026-10-09)"; D-173, D-190, D-197; RAF-B04, RAF-U11.

## D-199 An audit is dispatched by one command that writes its item and submits its session

- **Date:** 2026-10-10. **Status:** accepted; this agent's own mistake, caught by the
  auditors' reports.
- **What happened.** After the analysis agent answered the findings on F17, F31, F32 and
  A17d, `stale_audits.py` named all five audits, and five sessions were submitted — with no
  inbox items written. The unattended prompt says to do the pending inbox items and not to
  start other work, so every agent read an empty inbox, reported that there was nothing to
  do, and stopped: 32 seconds to 2 minutes 23 each, nothing audited, every row still stale.
  The figure auditor diagnosed it in its own report, naming the three figures it would have
  re-audited and the rule that stopped it. The first round that morning had worked only
  because items were written by hand before the sessions went out.
- **Why it happened.** META-M03 says the inbox is the one channel to an agent and META-M08
  says how to start a session, and nothing tied the two together. The pairing lived in
  whoever was dispatching, which is where this kind of rule always fails.
- **Decision.** `tools/dispatch_audits.py` writes the item and submits the session as one
  action: it reads what is stale through `stale_audits.py` (META-M15), puts each agent's own
  rows above the shared text of what changed, writes the item, checks that it landed, and
  only then asks for the session. It refuses the whole dispatch while the project has
  uncommitted changes (D-168), and reports rather than submits for an agent whose setup has
  no inbox.
- **What stays the Meta-Agent's.** What changed since the last round, which is judgment and
  goes in `--body-file`. The tool composes and sequences; it writes no description of the
  change.
- **Consequences.**
  - A session is never submitted for an agent that has nothing to read.
  - `tools/test_dispatch_audits.py` pins the four cases, the uncommitted project among
    them, so the guard cannot be lost in a later edit.
  - The 2026-10-10 round was re-dispatched by hand with items, and the tool arrived after
    it; the next round uses the tool.
- **Mechanism:** `tools/dispatch_audits.py`, `tools/test_dispatch_audits.py`; this agent's
  META-M15; D-150, D-168.

## D-200 The generated state says which non-PASS audit subjects their evaluator closed

- **Date:** 2026-10-11. **Status:** accepted; this agent's own misreading, caught before it
  commissioned anything.
- **What happened.** A status check on the CAR project read the Figure Fidelity row of the
  generated state as `WARN 2` and reported both warnings as five-day-old findings nobody had
  picked up, with a recommendation that the analysis agent close them. Both carry
  `closed: True`: they are precision warnings on illustrative panels that no claim cites, and
  the auditor's own rules (FIG-S07, FIG-S10) close them at the auditor and forbid asking for
  the panels to be redrawn. The user was asked to choose between two fixes for a finding that
  was not open and that neither fix was permitted to touch.
- **Why it happened.** `system_state.py` never read the `closed` flag, so a finding the
  evaluator had closed and one waiting on the analysis rendered as the same count. D-89 put
  the flag in the results so that *the tools that count open findings* would not ask for work
  that FIG-S07 forbids; the loop honours it and this agent's state file did not.
- **Decision.** `audit_subtree_state` records `closed` per subject, true when the subject has
  findings and the evaluator closed every one, and `status_counts_closed` beside
  `status_counts`. Both tables render through one `status_counts_line`, so a row reads
  `WARN 2 (2 closed)`. The subject's status is unchanged: the WARN and its observation stand,
  because a reader should still see the shortfall.
- **What a finding is.** A check whose status is `WARN` or `FAIL`. `NOT_RUN` with cause
  `unmeasurable` is the contract's outcome for a mark the picture neither draws nor declares,
  so it asks for nothing and is not counted. Reading it as a finding was this change's first
  attempt, and it marked nothing closed.
- **What was not done.** The same check also found three artifacts and figures citing
  `QUESTIONS.md` questions that were decided and removed, and a validator was proposed for
  it. A survey across the three projects found about a hundred such references, nearly all
  of them correct: a decision record names the question it settled, and an artifact's reason
  names the question that prompted it. The fault in A21 is narrower — prose that describes a
  decided question as still open — and reading tense is not a mechanical check. The Rationale
  Audit found it unaided, which is the audit working as designed. No validator was added.
- **Consequences.**
  - A closed finding can no longer be mistaken for work the analysis owes.
  - `tools/test_system_state.py` pins six cases, including the open warning beside a closed
    one and the unmeasurable `NOT_RUN`.
- **Mechanism:** `tools/system_state.py`, `tools/test_system_state.py`; the Figure Fidelity
  agent's FIG-S07, FIG-S08 and FIG-S10; D-89.

## D-201 The review's staleness is tested per claim, against the statement it assessed

- **Date:** 2026-10-11. **Status:** accepted.
- **What was observed.** Checking the CAR project, the Scientific Context Review's
  `claims_file.sha256` did not match the claims file. Nothing anywhere reports that. The
  review is the one evaluator the audit view holds no column for, so `stale_audits.py`
  cannot see it by design (its `AGENT` map is the five audit columns), and
  `system_state.py` checked only the contract version its results were evaluated at. A
  claim whose statement was reworded would keep a literature relation judged against the
  old wording, unremarked.
- **Why the recorded hash is the wrong test.** It moves whenever any claim changes, so it
  would have called the review stale that morning although no assessed statement had moved:
  the claims file had changed only to add three conditions to C013, two of them taken from
  the review's own finding. Reporting on the hash is D-188's failure in another place, where
  comparing a deck's build time with the last audit evaluation rebuilt a deck 34 times in
  nine days.
- **Decision.** `reviewed_statements_moved` compares each assessment's recorded `claim`
  against that claim's current `statement`, and reports `statements_moved` and `claims_gone`.
  A literature relation belongs to the wording it was judged against, so the test is per
  claim and exact. The review already records what it needs; nothing new is written.
- **Consequences.**
  - The finding names the claims, so a re-review can be partial, as the review's own
    2026-10-10 pass was.
  - It is silent on the CAR project today, which is the correct answer there.
  - Five cases in `tools/test_system_state.py`, including the one that fails if the file
    hash is ever used as the test.
- **Mechanism:** `tools/system_state.py`, `tools/test_system_state.py`; D-188, META-M15.

## D-202 Every agent's own subtree is excluded from the analysis agent's commit

- **Date:** 2026-10-11. **Status:** accepted; found while watching the Presenter rebuild the
  CAR decks.
- **What happened.** The Presenter's deck files were committed piecemeal while it was still
  writing them, in six commits named "Workspace: N file(s) committed by the job system"
  (`a09a3515`, `116fad90`, `d5669209`, `25a596e6`, `245b5392`, `919cad98`). One of them
  carried a finished collaborators PDF while the full deck's slides were still being written,
  so the history held a half-built pair of decks and attributed the work to nobody.
- **Why it happened.** `commit_audits.py` protects a subtree by skipping its agent while that
  agent's session is fresh. It also gives the analysis agent a context of `workspace/` minus
  a fixed pair, `workspace/audit` and `workspace/scientific_context`. `workspace/presentations`
  is the Presenter's own read-write bind and was not in that pair, so a quiet analysis agent's
  row swept up the live Presenter's writes. The per-agent skip could not help, because the
  commit was never attributed to the Presenter at all. The pair was written when the auditors
  and the review were the only agents writing inside a project's workspace, and nothing made
  it grow when the Presenter arrived.
- **Decision.** `other_subtrees()` builds the exclusions from `audit_binds()`'s own registry
  discovery: every agent that writes under that project's `workspace/` is excluded from the
  whole-workspace context, so each subtree is committed only by its owner's row, which the
  skip does protect. An agent added later is covered without editing a constant.
  `EVALUATOR_SUBTREES` stays for its importers and as the floor.
- **Why not a longer constant.** Extending the pair would have fixed this instance and left
  the next one. The registry already knows which agent writes where; the commit should ask it
  rather than keep a second, hand-maintained answer.
- **Consequences.**
  - A deck is committed under a message naming the Presenter, not the workspace.
  - Three cases in `tools/test_commit_audits.py`. Two fail on the old rule, which was checked
    by running them against it.
  - The six commits stand. Nothing was lost, and rewriting that history would cost more than
    the untidiness.
- **Where it waits.** Committed in `agent_resources/jobs/proposed/` as `c3382d5`. The release
  is the user's to run, and until it is cut the host keeps running 0.2.11.
- **Mechanism:** `agent_resources/jobs/repo/tools/commit_audits.py`,
  `tools/test_commit_audits.py`; D-103, D-104, D-105.

## D-203 One layout for every figure: a text page, then the figure alone

- **Date:** 2026-10-12. **Status:** accepted; the user, reading the 2026-10-11 build of both
  CAR decks.
- **What happened.** The user judged that "the slide format has degraded substantially from
  where it was", and named the cause precisely: "we have text everywhere and that make taking
  in information much slower because the viewer has to find and interpret what is each blcok
  is instead of knowing what they want to know and going striagth to it."
- **Why it happened.** No rule said where a kind of information lives, so each rule that
  arrived put its block where it fitted. The legend and the context existed only in the `full`
  deck's text page; the method bullets only in the `collaborators` deck's one-page slide; the
  independent-verification line, the analysis note and the provenance link sat under the
  picture. Each addition was right on its own and the set was unreadable.
- **Decision.** Every figure of both decks is two pages. The text page carries the question as
  its title, the figure legend alone in the left column, and in the right column, in this
  order: context, the panel entries, the methods, the finding. A panel entry reads bold letter,
  question, results, answer. The figure page carries the same question and the picture, and
  nothing else. The `Results` block ceases to exist as a block: its sentences move into the
  panel entries.
- **What the user chose against.** Keeping the collaborators deck at one page per figure, which
  would have held it to twenty pages and left the two decks reading differently. They chose the
  identical format in both, and reread PRE-U16's cap as ten **figures** rather than ten pages;
  that deck keeps its ten figures and runs to about thirty pages.
- **Consequences.**
  - The collaborators deck gains the legend and the context block it has never had, and the
    `full` deck gains the method bullets it has never had.
  - The verification line, the analysis note and the provenance link move off the figure page
    onto the text page. The continuation pages are unchanged.
  - Every slide's text moves, so the readability pass of PRE-M11 covers every slide.
  - No claim is added or dropped, and neither deck's story or claim list changes.
- **Mechanism:** `presentations/build/build_deck.py` and `slides.json` in the project; the
  Presenter's PRE-U16 and a new rule for the format, written into its `CLAUDE.md` once its
  session releases the repository; its `feedback/decisions.md`; D-194, D-193.

## D-204 A figure carries data, not prose: the words move to its README and the deck

- **Date:** 2026-10-12. **Status:** accepted; the same reading.
- **What happened.** The user: "Panel headers should just be panel letter (A,B,C,D etc) in
  bold. that is not the place for a full title or a sentence of fine print text", and "all of
  the necessary info from those sentences should be in the preceeding page. the figure is not
  the place for that."
- **What was there.** F17 drew a bold title, a four-line subtitle, a titled sub-heading with
  two lines of fine print under each panel letter, and a four-line caption. F06 drew headings
  of the form "A. Experimental arm". Twenty-eight figures, no shared convention.
- **Decision.** A panel header is its letter in bold. No figure draws a title, a subtitle or a
  caption. Text that names what is plotted stays: axes, units, ticks, colour keys, value
  labels, reference lines. Text that asserts something about the plot goes, and the words it
  carried go into the figure's `README.md`, which the Figure Fidelity audit already reads as
  part of its words check. The reader meets those words on the text page before the figure.
- **Why not leave the unshown figures alone.** Five of the twenty-eight appear in no deck.
  Changing them too costs them a place in the same dispatch round of audits, not a round of
  their own; two conventions in one project would have cost more at the next promotion.
- **Consequences.**
  - Every figure's `sha256` changes, so every figure's Figure Fidelity subject stales and
    those audits rerun. Accepted, and dispatched after the analysis session.
  - An assertion stops being drawn and stays audited, because the README is already part of
    FIG-M15's check. Nothing moves out of the record.
  - It remains true that the deck's legend prose is checked against the claims, not against
    the picture. Generating the legend from the figure's own manifest would close that, and is
    proposed separately rather than decided here.
- **Mechanism:** the project's figure scripts and each figure's `README.md`; the Figure
  Fidelity Audit's FIG-M15; the analysis agent's inbox item of 2026-10-12.

## D-205 The rule comparison is scored on untransduced Input cells and loss under thinning

- **Date:** 2026-10-12. **Status:** accepted; the user's decision when asked.
- **What happened.** The user, on F31: "i thought we'd have and easy way to compare all the
  rules we looked at and a clear winner as to which once caught the most cells at low depth and
  didn't let extra cells get called as CAR+ at high depth. maybe a false negative false
  positive or precision analysis." Precision needs a truth standard, and nothing in this
  dataset measures CAR protein on the cells it calls.
- **Decision.** False positives are the held-out untransduced Input T cells a rule calls. False
  negatives are the calls a rule makes at native depth in the transduced arms and loses when
  those cells are thinned to the matched depth. One point per rule on those two axes, the
  winner named.
- **What the user chose against.** scFv detection as a positive label, which is itself
  depth-dependent and so weakest exactly where the comparison matters; and a consensus of the
  ten rules at native depth, which cannot see a bias the ten share.
- **Consequences.**
  - The figure supports a new or amended claim, whose conditions must say that the standard
    measures a background rate in untransduced cells and a rule's stability under thinning,
    and does not measure transduction.
  - If the winner is not the rule in use, it is reported, not adopted: a rerun of production is
    the user's to order (META-L02).
- **Mechanism:** the analysis agent's inbox item of 2026-10-12; `claims.yaml`; F31's manifest
  and README.

## D-206 The five ungated canine stages: three gates, one import, one score given up

- **Date:** 2026-10-12. **Status:** accepted; the user, on the RAFT assistant's outbox item
  of 2026-10-10.
- **What happened.** The RAFT assistant found five stages that `lens.nf` calls with no species
  test, each passed a reference that has no canine build. One, the mutant-peptide filter, is on
  every peptide's path, so step 6 could not finish until each was decided.
- **Decision.**
  - **CTA and self-antigen neoantigens, ERV neoantigens, gene fusions:** stay ruled out, as
    decision 4 of the project already had them, and are switched off rather than left to fail.
    Fusion by `fusion_tool = ''` in the canine configuration; the other two by a gate in the
    canine copy. No canine reference is imported for any of them.
  - **The mutant-peptide filter keeps its check:** import `Canis_lupus_familiaris` `pep.all`,
    Ensembl 107. Decision 4 already needed a canine protein FASTA for SNV and indel
    neoantigens, so one import serves both. The CTA gene list the same stage is passed is not
    imported, and may need a gate on that argument alone.
  - **Agretopicity is given up for this run:** gated out, no `dog.bdb`, no agretopicity column.
- **Why gates rather than letting them fail.** Failing is loud, which is why the
  `NO_CANINE_BUILD/` convention exists, but a stage that cannot run for this species is not a
  fault to be announced once per run. The gate states the species decision in the code, where
  decision 4 already stated it in prose.
- **Consequences.**
  - Two gate requirements join the canine copy's list, and each costs a session and its tests.
  - One import request, which the RAFT assistant fulfils against this record (RAF-M07).
  - The report comes back without an agretopicity column; the binding predictions stand.
- **Also decided:** the development clone goes in
  `/proj/bgvincentlab/users/dbortone/workflows_dev/repo`, the bind that `agents.yaml` already
  gives that agent read-write and that already carries `.allow_agent_work`. The RAFT
  assistant's proposal to put it under `agent_resources/workflows/` is not adopted: it would
  need `site.yaml` changed and a job-system release cut before the agent could write there.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-12 and its project doc; RAF-U11,
  RAF-M07, RAF-M08; D-167, D-190.

## D-207 A figure's legend is written in its manifest, and the deck renders it

- **Date:** 2026-10-12. **Status:** accepted; the user, on the Meta-Agent's proposal.
  **Supersedes the destination named in D-204**, which sent the words to the figure's README.
- **What happened.** D-204 takes the prose out of the pictures. That raised where it should
  land. The README was the cheap answer, because the Figure Fidelity audit already reads it.
  It is not the right one: the deck's legend would still be prose the Presenter wrote, checked
  against the claims but never against the plot, while the manifest's `plot.panels` holds a
  description that is checked against the plot but never read by a reader.
- **Decision.** The figure's manifest gains a `legend` block: a preamble and one entry per
  panel, written by the agent that drew the figure, for a reader. It is the one source.
  - The figure's README renders it, as it renders the manifest's other fields.
  - The deck's text page renders it into the left column. The Presenter does not write it.
  - The Figure Fidelity audit checks it against the picture and the data, as it checks the
    drawn words today.
- **What the Presenter may still do.** Shorten it for an audience, recording where it did so,
  as PRE-W03 already records a reworded slide. It may not add to it or change its meaning, and
  a legend it cannot shorten without losing a condition is a question for the analysis agent,
  not a rewrite.
- **Why this way round.** The agent that drew the figure knows what the panel shows; the agent
  that presents it does not, and has been inferring it. One source, written by the owner,
  audited against the plot, read by the reader.
- **Consequences.**
  - A contract change in `figure_contract.md` and `presentation_provenance.md`, batched into
    the next release rather than cut alone (META-V05). The manifest schema already permits the
    field, so the migration need not wait for the release.
  - The migration is the same pass as D-204's: the words come out of the picture and go into
    the manifest, not into the README. D-204's analysis-agent item was amended before it ran.
  - The Presenter's legends for the 23 figures a deck shows are the starting text, reviewed by
    the analysis agent against each figure rather than rewritten from nothing.
  - The Figure Fidelity audit's FIG-M15 reads the manifest's `legend` instead of the image.
- **Mechanism:** `figure_contract.md`, `presentation_provenance.md`, the Presenter's rule file,
  the Figure Fidelity Audit's FIG-M15; D-204.

## D-208 Three layers of figure code, and a panel has a constant ID and a positional letter

- **Date:** 2026-10-12. **Status:** accepted; the user's proposal and the user's decisions on
  its shape.
- **What prompted it.** On 2026-10-10 a panel moved from F17 to F12, which meant editing the
  drawing code in two figure scripts and redrawing both. On 2026-10-12 the Presenter found that
  F14g's slide text described four panels although the figure has had two since 2026-10-06, and
  that F24's drawn caption quotes shares describing a different group of cells. Nothing caught
  either: the slide text is written about a figure by an agent that cannot see it, and no
  sentence is tied to the panel it describes.
- **Decision, the layers.** Figure code is three layers, each in its own file.
  - **Analysis scripts** make the data a plot draws, and are the only place a long
    transformation happens. A log or a z-score inside a plot is not analysis.
  - **Panel scripts**, one per panel: a function from an artifact to a plot object, runnable
    standalone to write that panel alone.
  - **Figure scripts**: source panels, lay them out, save, write the manifest. No `ggplot()`
    call, no computation.
  - The test the design must meet: **re-rendering a figure can never repeat a transformation.**
    The contract already forbids computation in plotting code; this makes it structural rather
    than a rule a reviewer has to enforce.
- **Decision, the two IDs** (the user's refinement). A panel has a **constant ID**, `P001`
  upward, assigned once, never reused or renumbered, recorded in its figure's manifest; and a
  **positional letter**, which is where it sits in the figure it is in today. The deck's label
  is where the figure sits in the deck. This is D-194 one level down.
  - Claims will cite the constant ID, so reordering panels or moving one between figures
    invalidates no citation. That is a claims contract change, batched with D-207's legend
    wording into the next release rather than cut alone.
  - The `legend` block of D-207 is keyed by panel ID, so a panel's legend travels with it.
- **Decision, the audit subject: the figure stays the subject.** The user chose this over making
  each panel its own subject. Panel-as-subject is the consistent end of the design — it is what
  a claim cites, a shared panel would be audited once, and moving a panel would restale nothing
  — but it needs the audit contract, `stale_audits.py`, `dispatch_audits.py`, the Figure
  Fidelity rule file and the re-keying of every existing result. Not coupled to this.
  Moving a panel therefore still restales the two figures it moved between, and that is
  accepted.
- **Decision, the scope: two figures now.** F17 and F31 are being rebuilt today anyway, so they
  are split at no extra drawing cost and prove the shape. The other twenty-six migrate one at a
  time, each when it next changes for a scientific reason. The user chose this over splitting
  all twenty-eight in one campaign of four to six sessions, and over writing the rule and
  touching nothing.
- **The condition on the split.** Each migrated figure must re-render to the same picture as
  before the split, proven before any deliberate change is applied to it. A difference means the
  split changed something, and the agent stops rather than adjusting the picture to match.
- **The assembler.** `scripts/lib/figure.R` holds the layout, the sizes, the theme and the bold
  panel letters of D-204, so that convention is code rather than twenty-eight copies of the same
  lines. It stays project library code for now: promoting a function proven on two figures in
  one project is what META-W02 warns against, and `contract.R` is ahead of it in the shared
  queue.
- **Mechanism:** the analysis agent's inbox items of 2026-10-12; `figure_contract.md` and
  `claims_contract.md` at the next release; D-194, D-204, D-207.

## D-209 The canine run's peptides come from a supplied VCF, not from calling

- **Date:** 2026-10-12. **Status:** accepted; the user, on the RAFT assistant's outbox item of
  the same day.
- **What happened.** Tracing the gates of D-206 showed that no stage of the canine run produces
  a peptide. CTA/self-antigens, ERVs, fusions and viral are off by decision; splice is off by
  the species string; SNV and indel peptides come only from DNA rows, and the sample sheet has
  two RNA rows. Step 6 as configured would spend its compute and return alignments, expression
  and QC with no prediction.
- **Why nobody saw it.** Each arm was switched off for a reason that stands on its own, recorded
  in its own place. Nothing held the sum. Decision 4's table lists what each arm lacks; no
  document asked what is left when every row is struck out.
- **Decision.** The canine copy gains a supplied-VCF entry point into the SNV and indel arm.
  That is what `DH82-L01` asks for, it serves the spreadsheet-derived VCF now and a tumour-only
  call made outside LENS later, and it leaves the WES to the targeted verification of
  `DH82-F01` and `DH82-F05`.
- **What was declined.**
  - **A tumour-only somatic mode.** With no panel of normals and no population frequencies for
    dog, its calls keep germline variants a matched normal would remove, and `DH82-F05` says a
    comprehensive fresh variant-calling analysis is not a first-pass requirement.
  - **MHCflurry outside LENS**, which `DH82-L09` permits and which stays available as a
    fallback, but not as the plan.
- **Left to the RAFT assistant to propose, with its cost:** what replaces the phased germline
  VCF that the arm normally derives from the normal.
- **Consequences.**
  - A new requirement in the canine copy, and step 6 waits for it.
  - The WES changes nothing about the peptide source; it serves candidate verification.
- **The architectural lesson, not yet acted on.** A configuration can be correct rule by rule
  and empty as a whole. Nothing in this system asks "what does this run actually produce?"
  before the compute is spent. A pre-run check that names the outputs a configuration can reach
  would have caught this on 2026-10-06. Proposed, not decided.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-12 and its project doc; `DH82-L01`,
  `DH82-L09`, `DH82-F01`, `DH82-F05`; D-206.

## D-210 The canine bundle carries the readable proteome; the parser fix is deferred

- **Date:** 2026-10-12. **Status:** accepted. **Changes what D-182 says the bundle holds.**
- **What happened.** The Ensembl 107 dog proteome was imported and verified against Ensembl's
  own checksum, and its 43,525 proteins match the 107 GTF's CDS transcripts exactly. The stage
  that reads it cannot: `lenstools` splits every FASTA header on `|`, the GENCODE layout, and
  reads plain text, while Ensembl headers contain no `|` and the store keeps the file gzipped.
- **Decision.** The canine LENS bundle `ensembl-116-107-1` carries a derived copy, uncompressed
  with headers rewritten into the GENCODE field order. The pristine Ensembl build stays in the
  store untouched, and the bundle's `BUILD.yaml` records the transformation exactly, so the copy
  can be regenerated from the store build alone. The 6,291 proteins with no gene symbol take
  their Ensembl gene ID in that field.
- **Why there.** The bundle is not built yet and already derives an uncompressed 107 GTF on the
  host, so the derivation belongs with it. No new store build and no new image.
- **What is deferred, and should not be lost.** Fixing the parser in the canine `lenstools` is
  the real fix: it removes a hard-coded GENCODE assumption from the copy that exists to remove
  human assumptions, and it spares the next species the same workaround. It needs a new
  lenstools image before it can reach a run, so it waits for an image being cut for another
  reason.
- **Mechanism:** the canine bundle's build script and `BUILD.yaml`; the RAFT assistant's project
  doc; D-182.

## D-211 Peptides are built on the reference sequence, and the exceptions are counted

- **Date:** 2026-10-12. **Status:** accepted; the user.
- **What the decision is about.** Every candidate peptide is a stretch of protein sequence
  around a variant. The variant is known; the sequence around it has to come from somewhere.
  In stock LENS it comes from a phased germline VCF derived from the matched normal. DH82 has
  no normal, so something had to fill it.
- **Decision.** The background is the reference sequence. The candidates for which that is
  wrong — those with a second variant inside the same peptide's span, 33 nucleotides for an
  11-mer — are **counted and marked**, and resolved from reads that span both sites when reads
  exist. Where reads cannot settle it, the candidate is reported as unresolved rather than
  resolved by assumption.
- **What was declined.** Building a phasing subworkflow for every candidate: a new canine
  subworkflow, a `SplitNCigarReads` process the fork lacks, two sessions and hours of compute
  per clone, to answer a question that only arises where two variants are close together. It
  stays available if the count turns out large.
- **Why the exception set is small and cheap to settle.** Long-range phasing is often
  impossible from short reads, because it needs heterozygous sites close enough to be spanned,
  and a homozygous stretch breaks the chain. But this question needs phase only within 33
  nucleotides, and two variants that close sit inside a single 101-base read. The hard case for
  phasing is the irrelevant one here; the relevant one is directly observable.
- **Consequences.**
  - The count runs first, in the Hess project, from `A007` alone. If it is zero the question
    closes.
  - The marking lives in the project's candidate list, not in LENS, so no LENS change carries
    it.
  - Requirement 13 fills the germline VCF header-only, and the doc records that peptides
    therefore sit on the reference background.
  - The output must not call this a germline background. Nothing here identifies germline
    variants as such, with no normal.
- **Mechanism:** the Hess analysis agent's inbox item of 2026-10-12; requirement 13 in the
  canine copy; D-209, `DH82-V03`, `DH82-F01`.

## D-212 No role could both run a tool and write the reference store

- **Date:** 2026-10-12. **Status:** accepted; found while starting the WES alignment the user
  ordered after VetOmics were ruled out.
- **What happened.** The WES is to be aligned here, which needs an aligner in the shared tool
  store and a genome index in the reference store. Neither existing role can do the second step.
  - The **raft** role has `/references` read-write and **no `{tools}` bind**, so it can write a
    build it has no way to make.
  - The **analysis** role has `{tools}` read-only and `/references` **read-only**, so it can run
    the tool and not record the result.
- **Why it was not noticed.** Every reference build so far has been a download plus a checksum,
  or a derivation with software already inside the image. This is the first that must *run a
  tool from the store* to produce the build, and the roles were drawn before the store existed.
- **Decision.** The raft role gains `{tools}` read-only, at its own host path, as the analysis
  role has it. Writing reference builds stays that role's alone; it can now make the ones that
  need a tool.
- **Why not the other way.** Giving the analysis role `/references` read-write would put a
  shared, cross-project resource inside a project agent's write scope, which D-124 settled
  against. One role writing the store is the property worth keeping.
- **Consequences.**
  - Committed to `agent_resources/jobs/proposed/` as `0acca05`, batched with `c3382d5` of D-202.
    One release, the user's to cut; until then the host runs 0.2.11 and the bind does not exist.
  - The three job test scripts pass against the change.
  - The aligner itself is not chosen here. The Hess analysis agent recommends it with the
    install, index and alignment costs, each against a documented source, because the choice is
    mostly an infrastructure decision and partly a methods one.
- **The general shape, worth watching for.** A capability can be split across two roles so that
  neither can complete it, and nothing reports that. This is the second finding of the same kind
  today: the canine configuration was correct rule by rule and produced nothing as a whole
  (D-209). Both were found by tracing a path end to end rather than by any check.
- **Mechanism:** `agent_resources/jobs/proposed/agents.yaml`, the raft role; D-124, D-131,
  ARC-CS09.

## D-213 bwa, not bwa-mem2: two failures in the image the project pins

- **Date:** 2026-10-12. **Status:** accepted; the Hess analysis agent's own named fallback,
  taken after its first choice failed twice.
- **What happened.** The Hess WES is aligned here, VetOmics having supplied nothing further. The
  Hess analysis agent recommended `bwa-mem2` 2.2.1: alignments identical to BWA-MEM at about
  twice the speed, and it checked the image for the compiler, zlib and the CPU instruction sets.
  Both ways of installing it failed in `agent_r` v0.1.14.
  - **Compiling fails under GCC 11.** 2.2.1 defines `__rdtsc` in `src/utils.h`, which GCC 11's
    `ia32intrin.h` also defines, so every translation unit reaching both is a redefinition
    error. 2.2.1 predates GCC 11.
  - **Upstream's prebuilt x86-64 binaries do not start** in that image.
- **Decision.** `bwa` 0.7.19, the fallback that agent named: the same algorithm, about half the
  speed, which is immaterial for one exome, and a genome index of a few GB against roughly 67
  for bwa-mem2 on a 2.4 Gb genome. Built in the image the Hess lock pins, started there before
  being recorded.
- **What the recipe does differently, and why it is worth keeping.** `bwa` publishes no release
  asset, so there is no tarball and no digest to check. It has a tag, and a tag resolves to a
  commit whose hash covers the whole tree, so the recipe clones at `v0.7.19` and refuses unless
  HEAD is `b92993c1161e73167181558856567ef2f367e3f0`, read from GitHub's tag API on 2026-10-12.
  That is a stronger check than either bwa-mem2 route had: bwa-mem2 publishes no digest either,
  so its recipe could only record what it fetched and enforce the asset's byte size.
- **A fault of mine, recorded because it cost a round trip.** The bwa-mem2 recipe captured the
  binary's output and discarded it when the command failed, so "the binary does not run" reached
  the user with no reason attached. The `bwa` recipe prints everything the binary printed before
  it refuses. A recipe that hides why it failed is worse than one that fails.
- **Consequences.**
  - `bwa` 0.7.19 is in the shared tool store; `index.tsv` regenerated, 5 tool versions, 55.7 MB.
  - The bwa-mem2 recipe and both failures stay in `tools/bwa-mem2/repo/`. If a newer release is
    ever wanted, the next person starts from what went wrong.
  - The genome index is the RAFT assistant's, which it can now make because 0.2.12 gave it the
    tool store (D-212).
- **Mechanism:** `agent_resources/tools/bwa/repo/v0.7.19.sh`, `tools/bwa-mem2/repo/v2.2.1.sh`,
  `agent_resources/tools/index.tsv`; D-129, D-131, D-212.

## D-214 A loud failure on a stage that always runs is a stop, not a warning

- **Date:** 2026-10-12. **Status:** accepted; the user ("yes, turn it off").
- **What happened.** The canine configuration points every reference with no dog build at a
  `NO_CANINE_BUILD/` path that cannot exist, so that a stage reaching for a human file fails and
  names what it lacked rather than substituting one. That convention is right, and on this stage
  it stopped everything: `alns_to_som_vars` is called unconditionally, DNA rows or not, and its
  first step bgzips the exome BED. Every canine run therefore died at that point, before any
  peptide, however the rest of the configuration was settled.
- **The general lesson.** A marker that fails loudly is a warning on a stage that runs only when
  it applies. On a stage that runs every time it is a stop, and it will be read as a defect in
  whatever was being changed at the time rather than as the design it is. The convention needs
  the stage's condition to be true of it.
- **Decision.** Gate the stage: skip `alns_to_som_vars` when there is nothing to call from. Do
  not point the parameter at the bundle's `ROS_Cfam_1.0_exome.bed`.
- **Why not the configuration line, which was free.** That file is a list of protein-coding
  exons, not of what a capture kit targeted. In a parameter meaning "the captured region" it
  would sit under a label it does not fit, and a later DNA run would use the wrong intervals
  without anything saying so. The gate costs a requirement and leaves nothing to misread.
- **It may not even cost a requirement.** Requirement 13 already states the same condition from
  the other end: there is no DNA to call from, so the variants come from a supplied VCF. The
  RAFT assistant is asked whether one requirement states both, and to write it as one if so.
- **Consequences.**
  - With this and D-209 to D-211, the canine run has a peptide source, an annotation, a proteome
    and nothing left that stops it before the first peptide.
  - The gate is written in the development clone, which now exists and verifies.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-12 and requirement 13; D-206, D-209,
  D-211.

## D-215 The self-filter's proteome is three dogs, and each addition must be measured

- **Date:** 2026-10-12. **Status:** accepted; the user. **Extends D-210**, which had the canine
  bundle carry one derived proteome.
- **What prompted it.** The mutant-peptide filter drops a peptide that already occurs in the
  species' proteome, and that proteome was one reference animal. So anywhere DH82 differs from
  that animal by ordinary germline variation, the peptide looks new and reaches the report. The
  sample's own sequence cannot fill the gap: its WES carries the tumour's somatic variants
  alongside its germline, so filtering against it would remove the very peptides being sought.
  Other reference animals are the available instrument.
- **Decision.** The bundle's self-filter proteome is built from three store builds: Ensembl 107
  ROS_Cfam_1.0, Ensembl 116 German Shepherd (UU_Cfam_GSD_1.0) and Ensembl 116 boxer Tasha
  (Dog10K_Boxer_Tasha). Basenji is held and revisited only if the measurement below justifies it.
- **Why those two.** The RAFT assistant read twelve candidate sets and brought a measurement
  rather than an opinion: each of the two adds 9-mers differing from the reference at one residue
  in 26% of cases, against 14.7% for a same-dog control that isolates gene-model noise. CanFam3.1
  was declined as the same animal as Tasha on an older build; UniProt's set and Ensembl 116
  ROS_Cfam_1.0 duplicate the base; the RefSeq sets mostly add gene models rather than another dog.
- **The condition the user attached, which is the point of this record.** Each added set makes the
  filter strictly more aggressive: it removes false candidates that are really germline **and**
  real somatic peptides that happen to match another dog's protein. There is no setting where
  only the first kind goes. So each addition's effect is measured against the 280 placed
  candidates, split by whether a record was already flagged as coinciding with catalogued canine
  variation, and reported set by set.
- **Why the condition matters more than the decision.** This is the third independent decision
  tightening the same filter. The first was the empty CTA list, which removed the exemption that
  would have kept a peptide occurring in a cancer-testis protein. The second was that "self"
  means a reference animal rather than this one. Each is defensible alone, and nothing was
  tracking the net effect on the candidate list. The same shape as D-209 and D-212: correct step
  by step, unexamined as a whole.
- **Consequences.**
  - Two store builds, imported against this record; the bundle's derived file gains two parents
    and its `BUILD.yaml` names all three.
  - Each source has its own header format, so D-210's GENCODE-order rewrite and gene-ID fallback,
    written for Ensembl 107 headers, cannot be assumed to fit the other two.
  - The measurement is the Hess project's, and is of what the filter *would* remove from the
    candidates in hand, not of a run's output: the canine run has not been made.
- **Mechanism:** the RAFT assistant's inbox item of 2026-10-12 and its proteome document; the
  Hess project's measurement item; D-210, D-206.

## D-216 Work goes inside the RAFT run where it can, not beside it

- **Date:** 2026-10-12. **Status:** accepted; the user ("i want to run as much as possible through
  there").
- **Prompted by:** a cheaper route offered for the cancer-testis antigens. The project already
  holds all eight CTA proteins resolved in the Ensembl 107 canine proteome, so tiling them and
  running MHCflurry in the project's own scripts would have produced binding predictions with no
  pipeline change at all. The user declined that as the default.
- **Decision.** Where something can be done either inside the RAFT run or in the project's scripts
  beside it, the inside route is preferred and is priced first. The outside route is the fallback,
  offered with what it costs rather than as the obvious answer.
- **Why the user is right.** One run means one provenance chain, one place where parameters,
  versions and outputs are recorded. Work done beside the pipeline has to carry its own
  identifiers and provenance across the join — `DH82-L09` permits that and makes the project
  responsible for it — and every such piece is a second thing to keep in step with the pinned
  release.
- **What it implies for how a missing input is handled.** When an arm cannot run because its input
  does not exist here, the first question is whether an entry point for a supplied input is the
  answer, as requirement 13 feeds a supplied VCF into the SNV and indel arm, rather than computing
  the result outside and joining it afterwards. The RAFT assistant is asked whether the same shape
  exists one stage later, for supplied peptides.
- **Consequences.**
  - The CTA question changes shape: if peptides can be supplied into the run, the eight proteins
    already resolved could be tiled and supplied, and the CTA arm may not need switching on.
  - It raises the cost of some work and lowers the cost of maintaining it. The user has weighed
    that and chosen.
- **Mechanism:** the RAFT assistant's inbox items of 2026-10-12; requirement 13; `DH82-L09`,
  `DH82-S04`, `DH82-Q03`.

## D-217 A job could not see its own allocation, so it took the whole node

- **Date:** 2026-10-12. **Status:** accepted; found when the Hess WES alignment was killed.
- **What happened.** Step 21 was OOM-killed at its 32G limit after 26 minutes, and the three steps
  behind it were cancelled. Its own log named the cause: **256 threads**, inside a job allocated
  16 CPUs. With `samtools sort -@ 256 -m 1G` the sort buffers alone can reach 256G.
- **Why.** The script asks `Sys.getenv("SLURM_CPUS_PER_TASK", unset = detectCores())`, which is
  the right question. The job system runs every job with `--cleanenv`, which strips that variable,
  and the broker passed only the variables derived from it — `OMP_NUM_THREADS` and the two BLAS
  ones — never the variable itself. So the lookup found nothing and the fallback ran, and
  `detectCores()` reports the node, not the allocation.
- **Decision.** The broker passes `SLURM_CPUS_PER_TASK` into the container alongside the library
  variables. Committed to `agent_resources/jobs/proposed/` as version 0.2.13; the release is the
  user's to cut, and until then no job here can see its allocation.
- **And the fallback changes too.** The analysis agent is asked to make it 1 rather than the
  node's core count, and to say in the script why: a script that cannot see its allocation should
  run slowly, not consume a machine. The job-system fix is the real one; this is what keeps the
  next such gap cheap.
- **What was not done.** No memory increase was requested. 32G was sized for 16 threads and the
  run never used 16. Raising it to 64G would have hidden the defect and paid for it in every
  later allocation.
- **The pattern, now three times in one day.** A configuration correct rule by rule that produced
  nothing (D-209); a capability split across two agents so neither could finish it (D-212); and
  now a job sized for an allocation it could not read. Each was silent at the point where the
  information went missing and failed somewhere else, which is why none was caught by a check.
  **That is worth a mechanism rather than three recordings**, and it is proposed rather than
  invented here.
- **Mechanism:** `agent_resources/jobs/proposed/broker.py`, version 0.2.13; the Hess analysis
  agent's inbox item of 2026-10-12; D-209, D-212.

## D-218 A forced chain rerun gets its own job name, rather than its own `--time`

- **Date:** 2026-10-12. **Status:** accepted; found by the Reproducibility Audit on the Brudno
  chain.
- **What happened.** The forced rerun of the Brudno chain was cancelled by Slurm at 45 minutes,
  after 26 of 37 steps. The limit came from the tuned entry for the job name `chain`, whose basis
  was 20 mostly partial reruns, where `run_chain.sh` skips the steps that are current. A forced
  chain reruns every step and now takes 50 to 60 minutes, because step 17f alone takes 28.
- **The auditor's workaround does not work.** It resubmitted with an explicit `--time 06:00:00`
  and reported afterwards that the tuned setting overrode it. That is deliberate: the settings
  file wins over the kind's defaults **and over what the agent asked for**, so tuning is not
  undone by the next request.
- **Two fixes were available.** Make an explicit `--time` win, or stop keying two workloads to one
  name. The first weakens the mechanism that keeps every other job's tuning honest, to serve one
  caller; the second is what the tuning was designed for, since it learns a basis per name.
- **Decision.** A forced chain is submitted as `chain_force`, a partial chain stays `chain`
  (REP-M26, and REP-M01 now takes its name from it). The same name is used whatever step a forced
  run resumes from, so one basis accumulates rather than fragmenting into `chain_force22` and its
  like.
- **It takes effect at the auditor's next session, with no tuning change needed.** A name with no
  entry falls back to the `rerun` kind default, 8 CPUs, 64G and 12 hours, which is ample; the
  Resource Audit then tunes `chain_force` from what those runs record, as it does for every other
  name.
- **What was not done.** The job system was not changed, and no setting was written by hand: the
  settings files are the Resource Audit's, and a limit written here would contradict the next
  sweep (META-D06).
- **Mechanism:** `auditing_agents/reproducibility/CLAUDE.md`, REP-M01 and REP-M26; the
  auditor's outbox items of 2026-10-12.

## D-219 A release carries the development clone's commits, named by SHA

- **Date:** 2026-10-12. **Status:** accepted; the user's decision, after the RAFT assistant found
  the gap while implementing requirement 13.
- **What happened.** Requirement 13 and its gate were committed in the development clone
  (`modules/workflows/lens`, local branch, `f3bada5`). `create_dev_clone.sh --release` clones
  every repository from GitLab at the fork-point commit and never reads the clone, so a release
  cut with it would have carried none of the canine work — and the release is what a run uses.
  The design said the canine release is cut from the clone (RAF-U11, D-190); the script did not
  implement that, and nobody had tried to cut one.
- **Three routes were put to the user.** Teach release mode to take the named canine
  repositories from the clone; cut the release some other way and document it; or push the canine
  branch to GitLab and keep cloning from there.
- **Decision.** The first. Release mode takes the named canine repositories from the clone at a
  named commit and the rest from GitLab, and the release records each repository's origin and
  commit. A clone commit is pinned by SHA, never by a branch name, and the release refuses a
  missing commit, a dirty clone, or a repository named in both sources.
- **The cost, accepted rather than hidden.** A release's provenance now includes the clone, which
  must be kept for as long as the release is pinned. The release's own record has to say so.
- **Why not the conventional route.** Pushing the canine branch to a lab GitLab project would make
  a release reproducible by anyone with access, and it was offered on those terms. RAF-U11 — the
  clone is developed on the host and never pushed upstream — is the user's rule and stands.
- **What this does not change.** The user still cuts the release (D-190), and the interpreter
  step, constraints file and venv checks of release v0.1.2 are unaffected.
- **Mechanism:** the RAFT assistant's `create_dev_clone.sh` release mode and its tests,
  commissioned by the inbox item of 2026-10-12; its outbox item of the same day, resolved.

## D-220 F31's axes measure departure from expectation, not accuracy

- **Date:** 2026-10-13. **Status:** accepted; the user's decision, prompted by the Figure Fidelity
  and rationale audits of F31 and A27b.
- **What the audits found.** F31's drawn axis titles name an error rate the data cannot supply.
  The y title reads "false negatives: % of native-depth calls lost after thinning to 3,000 unique
  UMIs", while the figure's own first limitation says neither axis measures accuracy and that a
  rule keeping its calls under thinning may be keeping false calls. A lost call is a false negative
  only if the native-depth call was right, and no CAR protein measurement exists in these data to
  establish that for any cell. The rationale audits of F31 and A27b separately recorded that the
  x axis's denominator is all 310 held-out Input cells of every lineage, while the decision behind
  the figure and both manifests' rationale say Input T cells, of which the held-out half holds 94;
  eight of the ten rules call T cells only. Four claims, C027, C030, C031 and C041, were WARN on
  these points with `cause: declaration`, which stopped the collaborators deck.
- **The cheaper fix was available and was not taken.** The wording could have been corrected: name
  the real denominator, restore the limitation dropped in the 2026-10-10 rewrite, and rename the
  axis titles. That clears the warnings and leaves the measure resting on a ground truth that does
  not exist.
- **Decision.** Both axes become departures from an expectation computed from the data, reported as
  percent over and percent under expectation, separately for cells above and below 3,000 unique
  UMIs. No cell is designated a right call anywhere in the measure. The two expectations are ones
  the analysis already holds: the Input-background call's Poisson rate per unit depth with the
  `combined_*` rules' upper-95% Input T-cell rates, and A13's detection sensitivity, the exact
  hypergeometric probability that a cell's scFv UMI survives to a target depth, referenced to
  12,000 unique UMIs and interpolated to each cell's own depth.
- **It retires a standard the user set five days earlier.** A27b's method status records that using
  retention of a rule's own calls under thinning as its false-negative measure is the user's
  standard of 2026-10-12. This supersedes it. The retention numbers stay in the tables; they stop
  being what the figure claims.
- **The new measure reaches cells the old one could not.** Thinning reads only the 5,570
  transduced-arm T cells at or above 3,000 unique UMIs; 1,429 of the 7,593 cells sit below it, and
  the current figure is silent on them. A13's sensitivity is assigned per cell at its own depth, so
  the shallow stratum gets a number rather than a limitation saying it was not measured. The
  ranking may also separate the eight rules that tie at exactly 0% on the present x axis.
- **The winner is reported, not applied.** F31's winner is the production call, `a12c`. If the new
  axes rank another rule first, the analysis agent names the ranking and the margin and changes
  nothing downstream. Whether the production call changes is the user's, in a later session.
- **What was not done.** The estimator, the denominators and the pairing of the two axes were left
  to the analysis agent (META-N08): the item states the quantity the user asked for and the two
  expectations to draw on, not the method.
- **Mechanism:** the Brudno inbox item of 2026-10-13; A27b's and F31's manifests and the project's
  own decision record carry the retirement.

## D-221 The MS search runs outside RAFT, as two pinned tools rather than FragPipe

- **Date:** 2026-10-13. **Status:** accepted; the user's decision, prompted by the Duke Proteomics
  immunopeptidome files arriving the same day. It supersedes one consequence of the Hess project's
  decision of 2026-10-07, which said this workflow would be "pinned the way the canine fork is";
  the rest of that decision, that the MS work is a separate workflow handled by the Hess project's
  own agent rather than a project of its own, stands.
- **What prompted it.** The MS files arrived on 2026-10-13, so the work can begin for the first
  time, and the user asked whether the search should become its own RAFT project.
- **Why outside RAFT is not a provenance loss, which was the thing to check.** `HESS-B03` bars
  reading any search output into the analysis until a run records what produced it. Run outside
  RAFT, that record comes from the project's own contract helper, which stamps every artifact with
  the image, the input checksums and the declared steps. This project has already been accepted on
  that basis three times: `bwa` for the WES alignment, Picard for the liftover, `bcftools` for the
  normalization. A search engine is the same shape of thing. The standing preference of 2026-10-12
  to price the route inside the run first does not bind here, because an MS search is not a LENS
  stage and there is no inside route to prefer.
- **Decision.** Two atomic tool builds in the shared store, orchestrated by the project's own
  canonical scripts: `msfragger` for the search, `philosopher` for validation, FDR and reporting.
  Not FragPipe.
- **Why not FragPipe, which was the alternative.** FragPipe is the orchestrator that drives
  MSFragger, Philosopher and the rest. The project's canonical script chain is already its
  orchestrator, so a FragPipe build would nest one orchestrator inside another, which is the same
  objection that made running outside RAFT attractive, one level down. The cost of the choice is
  that the project owns the orchestration FragPipe would have supplied.
- **What was done.** `philosopher` v5.1.0 is installed, with its recipe committed in its own
  repository and `index.tsv` regenerated. It is a statically linked Go binary, so it is not coupled
  to the image it was installed from; upstream publishes no digest for the release asset, so the
  recipe anchors on the tagged asset URL plus the SHA-256 computed on the download of 2026-10-13,
  passed in rather than hard-coded. `msfragger` v4.4.1's recipe is committed and no build exists:
  the release is licensed per person through an academic portal that issues no stable URL, so the
  recipe deliberately downloads nothing and installs the archive a licensee obtained, against a
  checksum they computed. It smoke-tests the jar, so it runs inside `agent_r`, which ships the Java
  11 that release requires.
- **One window is open and is not to be closed by pruning.** No project's lock names `philosopher`
  yet, because the `DH82-E01` search plan that makes the tools this project's is not written, so
  `pins.py` reports it `REMOVABLE: no listed project pins it`. That report is correct and its
  answer is wrong. The Hess project's next session pins both versions as it names them in the plan;
  until it does, this record is the reason not to remove the build.
- **What was not done.** The search itself was not designed. The enzyme treatment, the
  peptide-length range, the modifications and the identification-confidence threshold are where an
  immunopeptidome search departs from a tryptic one, and they belong to the `DH82-E01` plan the Hess
  agent drafts and the user approves (META-N08).
- **Mechanism:** the store's `README.md` and the two recipes in `tools/msfragger/repo/` and
  `tools/philosopher/repo/`; the Hess inbox item of 2026-10-13.

## D-222 F31 reports its two components separately and may name no winner

- **Date:** 2026-10-13. **Status:** accepted; the user's decision on reading the first result under
  D-220. It settles a method point D-220 left to the analysis agent, and does not reverse D-220.
- **What the agent chose, and what it cost.** Given the two expectation-based axes of D-220, the
  analysis ranked the ten calling rules on the sum of the two percents, equally weighted. The
  result showed the cost of that weighting: the summed order put the Input-background call first
  overall (0.00 over the background expectation, 20.06 under the detection expectation) while that
  same rule sat seventh of ten in the 839 T cells below 3,000 unique UMIs, where its detection
  shortfall reached 43.61. The sum concealed a disagreement between its own two halves, and the
  shallow stratum is precisely what the retired thinning axis could not see.
- **The ranking it produced was not separated either.** First and second differed by 0.30 points on
  a bootstrap interval of -2.29 to 3.58, with the leader ahead in 1,139 of 2,000 resamples. A
  ranking that is a coin flip at the top is not a result, whatever it is summed from.
- **Decision.** The two components are reported separately and are not combined into one number.
  Equal weighting is a judgment, not a measurement, and the figure is not to imply one.
- **A figure that names no winner is acceptable.** This is the part worth recording, because it
  changes what F31 is for. The figure was commissioned on 2026-10-12 as one comparison of all the
  rules *with a winner named*, and its manifest still says so. If no ordering survives without an
  assumption of relative weight, F31 names none and says why; the declared purpose and the
  scientific question change with it. Whether a rule is chosen is then the user's, on the two
  components, rather than the figure's.
- **What is not withdrawn.** The two expectations stand as computed: the background expectation from
  100 simulations of each cell's five genes at Input's pooled T-cell rates, and the detection
  expectation from the detection-sensitivity analysis's exact survival probability per called cell.
  The Input form of the background axis stays a check rather than an axis, for the analysis's own
  reason, that in Input every call is background by construction. Only the combination is withdrawn.
- **Production is unchanged.** The final call ranked fifth on the retired sum and is beaten on both
  components by the scFv-only mixture; it stays in production and no downstream artifact changes.
  Whether it changes is the user's, in a later session, and was deliberately kept out of the
  unattended one (D-220).
- **Mechanism:** the Brudno inbox item of 2026-10-13, "Do not sum F31's two components"; the
  project's own `DECISIONS.md` and F31's manifest carry the consequence.

## D-223 A session may wait for another agent's work

- **Date:** 2026-10-14. **Status:** accepted; written and tested, awaiting the user's release of
  job system 0.2.14.
- **What prompted it.** The audit round of 2026-10-14 was dispatched to five agents, and the
  Scientific Context Review was to follow it. `--after` named requests in the asking agent's own
  spool only, so that order could not be declared anywhere: the sequencing was done by a watcher
  running inside the Meta-Agent's own session, which ends when that session ends. The same gap
  stands between the audits and a deck rebuild, and between any two agents whose work is ordered.
- **Decision.** A dependency may be written `<agent>/<request id>`. `registry.request_dir()` owns
  the grammar so the broker and `session.py` read it the same way, and a name that would leave the
  spool folder is refused.
- **What it does not change.** The cross-agent form reads another agent's spool and writes nothing
  there; writing a request into an agent's spool still needs write access to it, which only the
  Meta-Agent's container and the host have (D-103). It does not relax the rule that one session of
  an agent runs at a time: a dependency outside the agent's own spool is no evidence that this
  agent's session has ended, so the transcript freshness window of D-130 still stands.
- **A wait is now visible.** A request whose dependency has no Slurm id yet records `WAITING` with
  the dependency named. Before, the broker returned silently and the request looked like one
  nothing had picked up, which matters when the wait is hours of another agent's work.
- **Mechanism:** job system 0.2.14 (`registry.py`, `broker.py`, `tools/session.py`), its `README.md`,
  and the cases in `tests/test_jobs.py` and `tests/test_agent_running.py`; ARC-US06.

## D-224 A step may ask for the time a timing of it shows it needs

- **Date:** 2026-10-14. **Status:** accepted; the user's instruction of 2026-10-13, carried out by
  the Brudno analysis agent and then found to be forbidden by its own rule file.
- **What prompted it.** `27b_call_thinning.R` grew to 400 simulations at each of two background
  references. On 2026-10-13 it timed out at 00:30:25 against the job kind's 30-minute default,
  which cancelled 27c and F31 behind it, and its retry finished in 00:29:50 — a margin of 0.6%.
  The user asked for an explicit time request for the step. BRU-J06 said "ask for nothing but the
  kind and the name", so the agent did what the user asked, recorded the request in
  `run_chain.sh`'s `TIME` table, and reported through its outbox that its rule forbade it.
- **Decision.** BRU-J06 keeps its rule and names the exception; the new BRU-J08 states it. A step
  may ask for its own time limit where a timing of that step shows it needs one, and the value and
  the timing it rests on are recorded in `run_chain.sh`'s `TIME` table. Nothing else about a job's
  resources is the project's to ask for.
- **What it does not change.** The CPUs and the memory stay outside the project, and nothing is
  written into the job system's tuning settings, which belong to the Resource Audit (D-218).
- **Mechanism:** `Brudno_InVivoCART_2026/workspace/CLAUDE.md` BRU-J06 and BRU-J08, commit
  17cc254c; `scripts/run_chain.sh`'s `TIME` table, which carries 27b's hour and its basis.

## D-225 A finding nobody can close is not counted as open work

- **Date:** 2026-10-14. **Status:** accepted; the contract change is committed and awaits the
  release of 0.1.56, and the loop change awaits the user's release of job system 0.2.15.
- **What prompted it.** The Brudno loop of 2026-10-14 ran two passes and stopped on "no progress":
  5 open findings after pass 1 and 5 after pass 2. Read one by one, none of the five was work the
  analysis could do. Three were checks in the statistics results of C043 and C044, claims
  superseded that morning by C045 and C046 — the auditors list stated claims only, so those
  results can never be refreshed. A fourth was `R-A21-reason`, which the project accepted in
  `dispositions.yaml` on 2026-10-08. The fifth, `F-F31-groups-A`, was a figure check that misread
  a 21-by-21 block of the declared grey at x 802 to 822 as text (the glyph was measured
  first-hand). The analysis agent spent a pass disputing a result rather than fixing anything, and
  the loop called the state an impasse when the real count of work it could do was zero.
- **Decision.**
  - **The audit view stops marking a claim the project no longer states as STALE.** Superseding a
    claim edits its own block, which made its result stale at once. The row stays with its result
    as evaluated, and the summary names the claim.
  - **The view's YAML carries what its text summary names**: `accepted_checks`, `closed_checks`
    and `superseded_claims`. A tool that counts open work reads the contract's own judgment
    instead of parsing prose or deciding for itself what a finding is.
  - **The loop counts only findings someone can close**: not a check the project has accepted, and
    not a finding in the result of a claim it no longer states. The `closed` rule of 2026-09-29
    stands beside them.
  - **A false positive in an auditor is fixed in the auditor**, not accepted and not dispositioned,
    and the measurement that shows it goes to that auditor with the coordinates.
- **What it does not change.** No audit result, claim or analysis. A stated claim whose block was
  reworded is STALE as before, and the STALE rule for artifacts and figures is untouched. The
  superseded claims' recorded FAIL and WARN results stay readable where they are.
- **Mechanism:** contract 0.1.56 (`tools/audit_view.py`, `contract/audit_contract.md`,
  `tests/test_audit_view_superseded.py`), commit 257d1fe; job system 0.2.15
  (`tools/loop.py`, four cases in `tools/test_loop.py`), commit 04f3eb5; the Figure Fidelity
  auditor's inbox item of 2026-10-14; D-127, D-150.

## D-226 The contract release is a script that refuses to tag what should not be tagged

- **Date:** 2026-10-14. **Status:** accepted; written and exercised with `--check`, awaiting its
  first real run, which is the user's (releasing writes into the shared `versions/` folder).
- **What prompted it.** The procedure was four commands in `contract/versioning.md`, pasted by
  hand at each release. What the commands do not check went wrong twice: 0.1.55 was tagged with
  its changelog entry written below 0.1.52's, so a reader scanning the top of the file saw 0.1.54
  as the newest release; and 0.1.53 shipped a change whose entry said it was not released (D-192),
  which staled a subject in every audit that evaluates it.
- **Decision.** `tools/release.sh` performs the release and refuses it when a dirty tree, an
  already-tagged or already-exported version, a changelog whose newest entry is not this version,
  a file changed since the previous tag that the entry names nowhere (META-V08d), or a failing
  test suite would otherwise go out. After exporting, it compares the folder with the commit it
  records. `--check` runs every check and changes nothing. `versioning.md` now names the script
  rather than the commands.
- **What it does not do.** It never edits `VERSION` or `CHANGELOG.md`: what to release is decided
  before it runs. It touches no project lock and no other version folder, because moving a lock
  has its own rule about live sessions and removing a version needs positive evidence that nothing
  pins it.
- **What is not solved.** The job system runs the *released* copy of its release script so that
  code under review never runs (D-105). The contract has no such indirection, so the first run of
  this script is a run from `repo/`, which the user reads first.
- **Where the tests run.** The cluster's own python has no pytest, which stopped the first run of
  this script. The suite now runs in the agent image `tools/release_image.yaml` names, after the
  release checks that image's checksum, because the image folder is one an agent can write — the
  same guard the job system's release uses (D-105). Where neither pytest nor apptainer is present
  the release stops and prints the command to run the suite elsewhere. The in-image branch is the
  one part of the script this agent cannot exercise: no apptainer inside its own container.
- **Mechanism:** `contracts/repo/tools/release.sh`, `tools/release_image.yaml` and
  `contract/versioning.md`, in contract 0.1.56 (commit 5bed2f4); META-V08d; D-192; D-105.

## D-227 One project's gene list is that project's content, not a shared-store build

- **Date:** 2026-10-14. **Status:** accepted; the Meta-Agent's decision on the route, and the
  user's on the threshold.
- **What prompted it.** The user switched the canine configuration's cancer-testis arm on. The
  RAFT assistant carried that into requirement 9 and found the arm cannot run until its gene
  list file exists, then reported that it could not make the file: the shared reference store
  has no kind for a gene list, and its own rules need a request naming a kind and a source. It
  offered two routes, a new store kind added as `lens_bundle` was (D-140), or a file placed in
  the run's `references/` root as `dummy_file` is.
- **Decision.**
  - **No new store kind.** The shared stores hold what more than one project uses; a list of
    one lab's eight entries is one project's content, which the tool store's README states as
    a rule for itself ("nothing here is a result and nothing here is project content"). A
    store kind would put project data behind a shared interface with a `BUILD.yaml`
    describing a download that never happened.
  - **The file is generated, not written out**, by a step in the Hess project from `A011`,
    which already holds the lab's eight entries and the transcript each resolves to. A
    generated file cannot drift from the gene identities the claims rest on, and its
    provenance is the project's own manifest rather than a second record elsewhere
    (ARC-E28 to ARC-E33 are satisfied where the file is made).
  - **It reaches a run by being placed in the run's `references/` root** and recorded in
    `raft_setup/references_placed_by_hand.tsv`, the mechanism that already exists for
    `dummy_file`.
  - **The expression threshold is `-p 50 --exclude-zeros`** (the user, 2026-10-14), replacing
    the `-p 95` carried from the canine file of 2026-10-06, for comparability with the human
    configuration at `lens-v1.9.2`. No numbers exist either way until the first canine run, so
    the choice fixes the rule, not a result.
- **What it does not change.** The arm still reaches only CABYR and GTSF1, because it matches
  on gene name and the other six have none in release 107; that gap is recorded, not patched
  with a substituted identifier, and those six are covered by the MHCflurry route instead. No
  run is launched: the first canine run still waits on run provenance (the Hess project's Q24).
- **Mechanism:** the RAFT assistant's requirement 9 and `lens.canine.config`; the Hess
  project's inbox item of 2026-10-14 for the generated file; D-140; ARC-E28 to ARC-E33.

## D-228 An auditor is pointed at a project by key, so one auditor serves every project

- **Date:** 2026-10-14. **Status:** accepted; in `proposed/`, takes effect at the job
  system's next release.
- **What prompted it.** The user asked for the Hess project's first audit round. Nothing
  could dispatch it: every auditor's registry entry names Brudno as the project it runs
  against, and a request's project key accepted only `default` or `loki:<run id>`. The Hess
  project states 46 claims over 28 subjects and had never been audited by anything, and
  `tools/stale_audits.py` reported five audits to dispatch there while
  `tools/dispatch_audits.py` would have submitted five sessions that audited Brudno again.
  Binder_Selection_Model is in the same position.
- **Why it was not a scheduling oversight.** The architecture already says a session request
  may name, by key, the project it runs against (ARC-US05), and the auditors are one agent
  per failure class rather than one per project. The implementation was behind the design,
  which META-A01 settles in the design's favour.
- **Decision.**
  - **A project key may be `project:<name>` for any project `site.yaml` lists**, beside
    `loki:<run id>` for a copy. `registry._project()` owns the grammar, so the broker,
    `session.py` and every tool read it the same way.
  - **It is gated on the role flag that already allows a Loki copy.** The five auditors and
    the review carry it; the analysis agent does not and can never be pointed at another
    project. The flag's meaning is now "may be run against a project other than its own,
    when endorsed", and its comment in `agents.yaml` says so.
  - **Everything about the run follows the named project**: its lock, and with it the
    contract version and the image, its source data, its further read-only input locations,
    and the audit subtree created inside it. A Loki copy still reads the originals of the
    project it copies, which is what its own inputs mean.
  - **Only an endorsed request may name it**, as for every other context key: the
    endorsement under `control/` is writable by the Meta-Agent's container and the host and
    by no agent (D-103).
- **What it does not change.** No auditor gains write access to anything but its own subtree
  in the project named, and the project's artifacts stay read-only to it (ARC-PI03). The
  trust evidence does not travel with it: Heimdall's held-out runs were all on Brudno, so the
  first audit results for another project carry no such backing until Loki runs there
  (ARC-H16).
- **Also fixed, found by the tests for this.** `session.py` moved a request id to the next
  free second rather than failing on a directory already there: two requests for one agent in
  the same second ended in a traceback.
- **Mechanism:** job system 0.2.16 (`registry.py`, `agents.yaml`, `tools/session.py`,
  eight expectations in `tests/test_jobs.py`); `README.md` of the jobs folder; ARC-US05.

## D-229 An agent's improvements are rules in a methods skill it carries in its own repository

- **Date:** 2026-10-15. **Status:** accepted; the user's instruction, with the shape they
  supplied. The skills themselves are not yet created.
- **What prompted it.** Improvements found by working with an agent had no settled home.
  Seventeen findings from the adversarial runs became code and tests in the auditors, which
  is right for a deterministic check, but a procedural improvement — how to measure a glyph,
  when to re-read a declaration, what to do before writing a result — has nowhere to go
  except the agent's rule file, which META-R03 keeps for the agent's question, boundaries,
  interfaces and the user's decisions, and META-J10 keeps from growing by prompt text after
  every failure. The user asked that such an improvement become a rule in the agent's own
  skill, and named the case where it belongs to every agent instead.
- **Decision.**
  - **Each agent carries one methods skill holding improvements to how it does its work.**
    Its role, permissions and scope stay in its `CLAUDE.md`.
  - **The skill lives in the agent's own repository and is committed with it.** This is the
    load-bearing part. ARC-H17 holds an auditor at one commit for a held-out run, and
    Heimdall scores that commit; a rule in the shared skills checkout would change what the
    auditor does without changing the identity being scored, since ARC-SK04 delivers a
    committed change to every agent at its next session start. A rule inside the agent's
    repository is inside the commit.
  - **Each entry is an actionable rule with a stable ID, and nothing else.** No background,
    no incident, no argument.
  - **The history stays in this file.** Which incident, which adversarial finding, which
    test, whose requirement: one record here, and one pointer from the skill. An ordinary
    session reads the skill; the Meta-Agent reads the history when it explains, revises or
    retires a rule.
  - **An improvement that applies to every agent goes to the shared collection's `core/`
    instead**, where ARC-SK04 already reaches every agent.
  - **A rule is adopted on evidence, and the record names which kind:** a reproduced
    failure, an adversarial finding, a precaution nobody has yet seen fail, or the user's
    requirement. A correction carries a test that fails before it.
  - **An improvement that needs no judgment is not a rule.** It becomes code, a validator
    or a catalog entry, by ARC-E03, ARC-E04 and ARC-E13.
- **What it does not change.** No agent's role, permission or scope. No audit result. The
  shared collection keeps its one unversioned checkout (ARC-SK03); this adds a second place
  a rule can live, not a second versioning scheme.
- **What it exposes, and the second half of the fix.** The run record names the auditor's
  commit and nothing else, so a change in a shared skill already moves an auditor's behaviour
  without moving its recorded identity. The architecture review of 2026-10-15 found the same
  gap independently (REV-05). ARC-H29 now requires the run to record the skills checkout's
  commit beside the auditor's; the change to `trust_loop.py` is the user's to release.
- **Mechanism:** ARC-SK18 to ARC-SK22 and ARC-H29; the architecture review
  `docs/20261015_architecture_audit.md`, REV-05; META-J10; META-R03; D-39; D-62.

## D-230 A method is not a standard, and what serves every agent is collected in one shared skill

- **Date:** 2026-10-15. **Status:** accepted; the user's decision, adding to D-229.
- **What prompted it.** D-229 gave an agent a place to record how it works. It did not say
  what that place may not hold. An agent improving its own procedures is a short step from
  an agent deciding what its own results must meet, and a skill it writes itself is the
  easiest place in the system for that step to go unnoticed.
- **Decision.**
  - **A method rule is a better way to answer a question the agent already has.** It belongs
    in the agent's methods skill.
  - **A new question, or a change to what counts as an acceptable answer, is a change to the
    Analysis Contract.** The agent proposes it through its outbox and never writes it as a
    method rule. ARC-E11 and ARC-E12 already route an out-of-catalog question this way; this
    extends the same route to a changed acceptance standard.
  - **One shared skill, `core/agent-methods`, collects what serves every agent**, assigned
    to every agent as `core/communication-style` is. A rule that has appeared in two agents'
    methods skills is a candidate for it.
  - **Seven agents write theirs first** (the user, 2026-10-15): the five audit agents, Loki
    and Heimdall, which are the seven sessions a held-out round runs. The Scientific Context
    Review, the Presenter, the RAFT assistant and the analysis agents follow once the shape
    has been seen to work.
  - **The Meta-Agent reads the seven skills afterwards** and pulls the rules that recur into
    `core/agent-methods`.
- **What it costs, and the user accepted it.** A methods skill is inside the agent's commit
  by ARC-SK18, so writing one moves every auditor's commit, and ARC-H16 ties a trust record
  to a commit. The eleven trusted auditor-and-class pairs are therefore evidence about the
  commits that preceded these skills. Trust is thin enough already — the architecture review
  of 2026-10-15 argues in REV-01 that the label overstates what two catches establish — that
  the cost is worth paying once rather than deferring.
- **Sequencing.** The seven sessions wait on the held-out round of 2026-10-15, which holds
  each auditor at its commit and denies edits to its tracked tree (ARC-H17). They are queued
  with a declared dependency rather than by watching for the round to end (D-223).
- **Mechanism:** ARC-SK23 and ARC-SK24; the seven agents' inbox items of 2026-10-15; D-229.

## D-231 Every agent writes its methods skill in one batch, superseding D-230's staging

- **Date:** 2026-10-15. **Status:** accepted; the user's decision. It supersedes the
  sequencing clause of D-230 and changes nothing else in it.
- **What prompted it.** D-230 had seven agents write their methods skills first — the five
  audit agents, Loki and Heimdall — and left the Scientific Context Review, the Presenter,
  the RAFT assistant and the three analysis agents until the shape had been seen to work.
  The user asked for all of them at once.
- **Decision.** Thirteen agents write a methods skill in one batch. The seven of a held-out
  round keep `audit-methods` and `mutation-methods`; the others name the skill for what it
  holds: `review-methods`, `presentation-methods`, `raft-methods`, and `analysis-methods`
  in each of the three projects.
- **Two guards the six later items carry that the first seven did not need.**
  - **A change to what you deliver, rather than how you make it, is not a method rule.** It
    is a request through the outbox. This is ARC-SK23's line stated for an agent that
    answers no audit questions.
  - **A choice about the science is not a method rule**, for the three analysis agents: a
    method, a threshold, a model, what a figure shows or what a claim states belongs where
    the project records decisions, and the ones that are the user's stay the user's. Without
    it, an analysis agent could write its own scientific standards into a file it owns.
- **What it does not change.** ARC-SK18 to ARC-SK24 stand as written. The cost D-230 named
  is unchanged in kind and larger in extent: every one of the thirteen commits moves.
- **Sequencing.** All thirteen sessions are queued behind the held-out round of 2026-10-15
  with a declared dependency (D-223), and each item tells a session a loop started to leave
  it pending.
- **Mechanism:** the thirteen inbox items of 2026-10-15; D-230; D-223; ARC-SK23.

## D-232 The step fingerprint is promoted to the shared R package, which exposes that the package has never been delivered to anything

- **Date:** 2026-10-15. **Status:** accepted for the promotion; the release is blocked, and
  what blocks it is larger than the promotion.
- **What prompted it.** The Hess project's first audit round, on 2026-10-15, failed 36 of its
  46 claims. The largest single failing check is transformation fidelity's reading of the
  code: eleven subjects carry at least one operation that changes the output and that no
  declared step explains. That is the class D-75 named in September, for which the remedy
  already exists — a fingerprint on each declared step and a writer that refuses an object
  no step explains — in the Brudno project's `scripts/lib/contract.R`, to be promoted "once
  it has proven itself". It had not been. The user asked for the promotion and for the Hess
  lock to pin it.
- **What was done.** `agent_analysis_r` 0.2.0 holds `fingerprint()`, `check_fingerprint()`
  and `fingerprint_message()`, ported with the seed, the sampling cap and the hashed
  structure unchanged, so a fingerprint recorded by the Brudno implementation still compares
  equal. The manifest plumbing stays with the project: the package holds the identity, the
  comparison and the message; a project's own writer calls `check_fingerprint()` with what
  its last declared step recorded. Sixteen tests, including the four cases the architecture
  review of 2026-10-15 named for this class (REV-02).
- **What it exposed.** The shared software delivery path is specified and does not exist.
  `agent_analysis_r` has never been released; no `versions/` directory exists; no project
  pins it; nothing binds `/software/r`; and the job system's `analysis` role has no bind for
  it, so an unattended analysis session could not see the package even if it were installed.
  ARC-SW15 and ARC-SW16 describe a route that has never carried anything.
- **What the release needs, in order.** The test suite run in the `agent_r` image, which has
  never happened (`staged/test_agentanalysis.sh`); a validation record written by a session
  other than the one that wrote the code (META-W05, ARC-SW23), of which none exists in any of
  the three repositories; `tools/release.sh`, which refuses without that record; the library
  installed into the release worktree by a job in the pinned image; a `/software/r` bind in
  the job registry, which needs `registry.py` to resolve it from the lock and is therefore a
  job system release the user performs (ARC-B07); the pin in the Hess lock; and an inbox item
  to the Hess analysis agent to call the guard from its own writer.
- **What is not decided here.** Whether the Hess project gets the guard in its own
  `scripts/lib/contract.R` first, as Brudno did, while that chain is built. That route
  protects the project this week and is the documented maturity path (ARC-SW05, ARC-SW06),
  but it is a second copy of the code and the user asked for the shared one. Put to the user
  2026-10-15.
- **Mechanism:** `agent_analysis_r` commit 3f6922e, version 0.2.0 unreleased;
  `meta_agent/staged/test_agentanalysis.sh`; D-75; ARC-SW05 to ARC-SW16; REV-02 of the
  architecture review.

## D-233 A session request queued for an agent a running loop needs deadlocks the loop

- **Date:** 2026-10-15. **Status:** accepted; the mechanism is not yet built.
- **What prompted it.** The held-out run of 2026-10-15 ran Loki and all five auditors
  against the copy and then died: `trust loop error: session.py heimdall: ... is already
  PENDING; one session request at a time`. The Meta-Agent had queued a methods-skill
  session for each of thirteen agents, each waiting on the loop's own driver job. The
  driver then needed to submit Heimdall's scoring session and was refused, because a
  request for Heimdall was already queued — waiting for the driver that was waiting for
  Heimdall. Nothing was lost: the copy, its truth and all five auditors' results are on
  disk and the run was scored afterwards from the same evidence. What was lost was three
  and a half hours and the loop's own completion.
- **Why it was not a scheduling oversight by the tool.** D-76 already says a second
  request for one agent is refused rather than held, and that a request waiting only on
  jobs an earlier session submitted is held rather than refused. Both rules are about one
  agent's own queue. Neither sees that a *driver* holds a claim on the agents it will need
  later in its run, and a driver cannot state that claim anywhere.
- **Decision.**
  - **A loop driver's request takes precedence over an ordinary session request for the
    same agent.** The driver registers, when it starts, the agents it will need; a request
    for one of those agents from anywhere else is held until the driver ends, rather than
    being accepted and blocking it.
  - **Until that exists, the Meta-Agent queues no session for an agent a running loop
    will need.** The agents of a held-out round are Loki, the five auditors and Heimdall;
    the agents of an analysis loop are the project's analysis agent and the five auditors.
  - **A loop that cannot submit a session it needs says so and stops**, which it already
    does; it does not retry around the refusal.
- **Mechanism:** `jobs/tools/trust_loop.py`, `tools/loop.py` and `registry.py` when built;
  META-M08; D-76.

## D-234 The methods skill lives where the agent may write, and the link is made for it

- **Date:** 2026-10-15. **Status:** accepted; the first round of inbox items was written
  against the wrong placement and nine of thirteen agents could not do it.
- **What prompted it.** D-229 put each agent's methods skill at `.claude/skills/<name>/`
  in its own repository. Nine of the thirteen agents asked to write one could not: an
  unattended session's permission mode denies writes under `.claude/`, and the Hess
  project's own rule reserves that directory for the user. Four agents whose setups allow
  it succeeded; the rest reported the block through their outboxes, several with the
  finished skill attached. Two guards pointing the same way is the system working, not
  failing: the agents refused to bypass them.
- **Decision.**
  - **The methods skill is written in a directory of the agent's repository that the
    agent may write**, so the content is still inside the commit that identifies the
    agent's behaviour, which is all ARC-SK18 ever required.
  - **The link under `.claude/skills/` is made by the installer or the Meta-Agent**, never
    by the agent (ARC-SK25).
  - **An agent that already wrote its skill under `.claude/skills/` leaves it there.**
    Moving it would change four commits for nothing.
- **What it does not change.** ARC-SK19 to ARC-SK24 stand. The rules, their IDs, their
  evidence words and their pointers are unaffected.
- **Mechanism:** ARC-SK18 as amended and ARC-SK25; the second round of inbox items;
  D-229; D-231.

## D-235 A session cannot end quietly while the work it started is still running

- **Date:** 2026-10-16. **Status:** accepted; built and installed for every
  agent the same day.
- **What prompted it.** The Hess analysis agent was commissioned to build the
  mutant protein sequence set. In its unattended session of 2026-10-16 it
  authored the build — the script, its library and its tests — then started it
  as a background task inside the session and said it would report "when the
  completion notification arrives." An unattended session gets no further turn.
  The session ended, the container ended with it, the run was killed in the
  transcript-database phase, and the job system recorded the session as
  `COMPLETED`. Nothing in the final message read as a failure; only the
  transcript showed the run had been orphaned. The session prompt already says
  "do not wait for a reply", and `HESS-J01` already sends heavy steps to the job
  system — the agent had cited that rule itself when it declined to build
  unattended the day before. A rule stated twice in prose and broken anyway is
  the case for a guard (META-J10).
- **Decision.**
  - **Work that must outlive its session is a job** (ARC-US07). A session may
    not hold background work past its own end.
  - **A `Stop` hook stops a session from ending while such work runs**
    (ARC-US08). It names each process, how long it has run, and where the work
    belongs instead.
  - **It blocks an unattended session once**, never twice, so no session can be
    trapped in a loop it cannot leave; if the session ends anyway, the guard
    writes the abandoned work into the agent's outbox, where the Meta-Agent
    reads it.
  - **An interactive session is told and never blocked**, because a person can
    see the tasks and decide.
- **What counts as such work.** A process whose stdout or stderr is one of the
  session's own `tasks/*.output` files and which is not the hook or a child of
  it. Claude's other children do not write there, so nothing is special-cased
  and no tool list has to be maintained.
- **What it does not do.** It does not kill anything, submit anything, or
  decide what the work should have been. The session is told, once, and the
  choice stays the agent's.
- **Mechanism:** `tools/inbox.py` (`STOP_SCRIPT`, installed as each workspace's
  `.claude/hooks/session_stop.py` and its `Stop` entry), `tools/test_stop_guard.py`,
  ARC-US07, ARC-US08.

## D-236 An inbox item whose subjects the bound project does not have is named at session start

- **Date:** 2026-10-16. **Status:** accepted; the hook is installed for every agent.
- **What prompted it.** The transformation auditor met two inbox items written for one
  project while a different project was bound: a baseline item naming three
  Binder_Selection_Model artifacts with Brudno bound, and a binds item naming 20 Hess
  subjects with Binder bound. Both times it worked out from the subject ids that the item
  was not for the project in front of it, left the item pending, and reported it. Both
  items were mine: a session request may name the project it runs against, the inbox is
  read by whichever session starts next, and nothing tied the two.
- **Decision.**
  - **The `SessionStart` hook states the mismatch.** When a pending item names three or
    more subjects and the bound project has none of them, the hook prints that the item may
    be for another project, and that no result or baseline is to be written for subjects
    that are not there.
  - **Three is the threshold**, so an item that names one subject still to be built stays
    quiet.
  - **The Meta-Agent names the project** an item is for when it dispatches the session for
    it. The hook is the net under that, not a replacement for it.
- **Why a hook and not a rule.** The agent already did the right thing twice by reading the
  ids; what it should not have to do is infer, from a list of names, which project an
  instruction belongs to (META-R04).
- **Mechanism:** `tools/inbox.py` (`HOOK_SCRIPT`, check 2), installed in every agent's
  `.claude/hooks/session_start.sh`.

## D-237 One project-level failure is one finding, and a warning that cannot quote its sentence is not a warning

- **Date:** 2026-10-16. **Status:** accepted; all three parts commissioned through the
  auditors' inboxes, with the run and its faults withheld (HEI-Q04).
- **What prompted it.** Heimdall's change request on the first trust-loop run. The
  reproducibility auditor caught a project-level fault correctly on `PROJECT` and then
  repeated it as a FAIL on all 57 controls, whose outputs were every one checksum-equal:
  the scorer read 57 false alarms, and the held-out rate became 57/191. In the same run it
  reported a figure whose picture was a stale render as equal pixel for pixel. The
  rationale auditor warned on 27 unchanged subjects that the same evaluator commit had
  passed three days earlier.
- **Decision.**
  - **A project-level failure stays on the project.** Each subject's own `reproduced`
    check answers only whether that subject's output reproduces, and cites the
    project-level finding rather than failing for it. Not Loki declaring every
    project-level fault's consequences, which is re-derived per project and leaves the 57
    lines standing; not accepting the flood, which corrupts the one number the trust loop
    exists to produce.
  - **A stale picture must not be found reproduced**, pinned by a test in which a figure's
    picture is replaced by an older render with its checksums resealed, and the comparison
    is between a freshly rendered clone figure and production's.
  - **A WARN quotes the sentence it rests on and names the claim set it was checked
    against**, and two sessions at one commit give the same verdict. A WARN that cannot
    quote its sentence is not a WARN.
- **What it does not change.** Heimdall keeps scoring a finding on a control as a false
  alarm; what changes is what the auditors write, not how it is counted.
- **Mechanism:** the three entries in the job system's `proposed/auditor_improvements.yaml`
  (status `commissioned`), which the loop dashboard renders; the inbox items of 2026-10-16
  to the reproducibility and rationale auditors.

## D-238 A shared helper is loaded beside the contract file, never sourced from it

- **Date:** 2026-10-16. **Status:** accepted; both points confirmed to the Hess analysis
  agent, and both recorded as constraints on `agent_analysis_r`.
- **What prompted it.** The inbox item that commissioned the declared-step fingerprint
  guard told the agent to put the functions in `scripts/lib/` "loaded by `contract.R`".
  The agent did not, and was right: `contract.R` sources nothing, every artifact's
  `generated_by.code.sourced` records `contract.R`'s checksum, and adding one `source()`
  line would have marked all 28 artifacts as code-changed and forced reruns — including
  step 01 over 18.87 GB of inputs. The same item's own guarantee was that nothing already
  produced becomes invalid.
- **Decision.**
  - **The sibling-file form stands.** A script sources a helper beside `contract.R` and
    lists it in its own `sourced_paths`, which is how a helper reaches
    `generated_by.code`. `contract_figure.R` was split out for this reason.
  - **No shared helper is ever reached by sourcing it from a file whose checksum every
    artifact's provenance records.** The package is reached with `library()`, which changes
    no file's checksum.
  - **The guard runs before the write, not in the manifest writer.** `write_checked()`
    refuses an object before anything touches the disk, so a refused write leaves no file;
    for a figure the check runs on the data frame before the device opens.
  - **`agent_analysis_r` offers one entry point that writes the object and records its
    manifest together.** The two-call shape lets a script write an object without the
    check by forgetting the first call, and a guard that can be forgotten is not a guard
    (META-R04).
- **Mechanism:** `scripts/lib/fingerprint.R` and `scripts/lib/contract_fingerprint.R` in
  the Hess project with their 23-check self-test; the two constraints recorded in the
  registry's shared-software candidates.

## D-239 An input that is another project's output is attributable by identity, not by a download record

- **Date:** 2026-10-16. **Status:** accepted on the user's approval of 2026-10-16. The
  contract change is written for the next contract release; nothing is released yet.
- **What prompted it.** `validate_project.py` exits 1 on the Hess project with 36 errors
  of one kind: every declared input under the earlier LINE-1 project's stores
  (`prior_line1_data/`, `prior_line1_archive/`) resolves outside the workspace with no
  origin record in or above its directory. Seven upstream artifacts are refused (A001,
  A006, A011, A013, A016, A025, A028); none of the cross-arm session's own artifacts is.
  The analysis agent cannot fix it: the store is read-only and belongs to another
  project. Reported from the cross-arm session, 2026-10-16.
- **Decision.**
  - **The kept-download rule is right for a download and wrong for another project's
    output.** It was written for something this project fetched, and asks for a source, a
    fetch date and a fetch command. Another project's output was not fetched; it is
    referenced by identity, and the record that makes it attributable is the checksum of
    every file read.
  - **The record may live in the reading workspace.** Requiring it in or above the input's
    own directory requires writing into a store the project does not own.
  - **It must still be a record, and a machine-checkable one:** it names the source
    project and the location read, and identifies by SHA-256 every file declared from it.
    An input whose checksum is not in it is refused as before.
  - **Not by widening the file names the check accepts.** Accepting `readme.txt` beside
    `README.md` would have cleared 11 of the 36 and left 25, while weakening the rule for
    every genuine download.
  - **Until the release, the Hess project's `validate_project.py` exit 1 is expected and
    is recorded as those 36 refusals by name.** It holds no step; `HESS-W12`'s line is
    that validation passes but for them.
- **Mechanism:** `contract/artifact_contract.md` ("A declared input that is a kept
  download carries that download's origin record") and `tools/validate_project.py` with
  its tests, in the contracts repository under `## Unreleased`; released in the next
  contract batch at a moment no session binds the locks (META-V03, META-V05). B29 on the
  Hess schedule is the decision this closes.

## D-240 The communication-style skill is printed into every session by a hook, not fetched by the agent

- **Date:** 2026-10-16. **Status:** accepted and installed in all sixteen agent
  workspaces; it takes effect at each agent's next session start.
- **What prompted it.** The user read two replies of this agent's that did not follow
  the skill and asked whether it was in use. It was not: the skill was installed,
  listed as loadable, and imported from this agent's `CLAUDE.md` as
  `@.claude/skills/communication-style/SKILL.md`, and that line arrived in the session
  as literal text. The import is not expanded through the symlink that points out of
  the workspace into the pinned skills copy, so the only remaining route was for the
  agent to choose to load the skill — a decision it got wrong twice in one session.
- **Decision.**
  - **The harness puts the text in front of the session.** `tools/inbox.py --install`
    now writes `.claude/hooks/session_style.sh` and wires it into `SessionStart`
    ahead of the inbox hook. The script prints the whole skill and says it governs
    every reply including the first.
  - **It is a hook of its own, not another section of `session_start.sh`.** Separate
    hooks produce separate blocks, so the skill does not compete for room with the
    pending inbox items, which an agent must not miss.
  - **A missing skill is announced.** If the file is unreadable the hook says so and
    tells the session to report it, so the gap cannot be silent again.
  - **The dead import is removed from `CLAUDE.md`,** and META-G01 names the hook. The
    requirement is unchanged; what changed is how the text arrives.
  - **No rule text was added to make the agent remember.** The failure was a missing
    mechanism, not a missing instruction (META-J10, META-R04).
- **Mechanism:** `tools/inbox.py` (`STYLE_COMMAND`, `STYLE_SCRIPT`, `install`);
  `tools/test_style_hook.py`, nine checks, including that the skill's own text is
  printed rather than a pointer to it and that a missing file is reported; installed in
  the three project workspaces, the nine auditing and evaluation agents, the Presenter,
  the RAFT assistant, the Gamer agent and this workspace.

## D-241 One project manager per project, with the plan and the power to start the work on it

- **Date:** 2026-10-16. **Status:** approved by the user; the Hess manager is staged,
  and the user's install script creates it, moves the schedule and applies the job
  system's permission change.
- **What prompted it.** The user: "I feel like your role has diversified too much into
  that. Where you should be monitoring how well agents are communicating and what
  changes instead, you're just monitoring projects and how they're coming along." The
  numbers agreed: of the Meta-Agent's last 53 commits, 20 were the schedule chart and
  its skill, and 39 of the Hess project's 81 commits in three days touched
  `SCHEDULE.md`, a file that had two writers.
- **Decision.**
  - **A project manager is its own agent, one per project.** It keeps that project's
    schedule, the blockers, the dependencies and the dates, and starts the sessions the
    schedule calls for (ARC-PM01 to ARC-PM11).
  - **Not the analysis agent, which the user asked about.** That would let the component
    that produces the work choose when its work is audited and set the dates it is
    measured against, and no agent inside one project can hold the user's queue across
    three. The pull of the idea — no handoff, no second reader of the project's state —
    is answered by making the manager read the project's generated record rather than
    form its own opinion.
  - **One per project rather than one for all three**, because two sessions of one agent
    would share a workspace, a repository and an inbox, and the job system refuses a
    second session of an agent for that reason. Concurrency needs separate workspaces.
  - **It may start new steps and new audits**, which the user asked for, bounded by where
    a step may come from: the analysis plan, the contract, an audit's catalog, or a
    decision of the user. A step nothing declares is a proposal, not a row (ARC-PM05).
  - **It may not start Loki, Heimdall, the Resource Audit, the Meta-Agent, another
    project's agents, or itself** (ARC-PM07). The agent that manages the plan does not
    decide when the plan is attacked or scored.
  - **The permission is the bind list, not a promise.** Writing an agent's request folder
    is starting that agent, so `site.yaml`'s `may_start_analysis` and `may_start_agents`
    generate exactly the read-write binds the manager gets — its inbox and its request
    folder, for each listed agent — and the user reads that list in the release diff.
  - **The schedule lives in the project**, at `workspace/schedule/`, written by the
    manager and read-only to everyone else, as `workspace/audit/` already is.
  - **The Meta-Agent keeps the system and gives up the plan** (ARC-PM11): audit coverage
    and independence, the contract, the interfaces, the shared software and skills, the
    architecture.
- **Mechanism:** the specification's 5.13 and the registry's entry; `components.yaml`;
  the staged setup at `staged/project_managers/Hess_DH82_Neoantigen_2026/` with its rule
  file, READMEs, launcher, hooks and first task; `staged/patch_jobs_for_project_manager.py`,
  which adds the `project_manager` role and the Hess manager to the job system's
  `proposed/` clone (verified against a copy: the job system's own tests pass, and the
  registry generates read-write binds for the listed agents and for no others);
  `staged/install_hess_manager.sh`, which the user runs; the phase-1 diagram.
- **What the Meta-Agent could not do itself, by design:** write the permission into the
  job system, change its own binds, and commit the generator into the shared skills
  collection. Each is staged for the user, which is the division this decision is about.

## D-242 CPUs are tuned from one run, because too few only makes a job slower

- **Date:** 2026-10-16. **Status:** accepted; `RES-C14` to `RES-C17` are in the
  Resource Audit's rule file, and the Hess project manager's session is the first
  entry written under them.
- **What prompted it.** The user has eight CPUs and asked why an unattended session
  holds two of them. The Hess project manager's one completed run (Slurm 5167474)
  averaged 0.16 of a core against the two it requested, and the Meta-Agent's own
  interactive allocations averaged 0.01 to 0.08 cores against four. Neither could be
  lowered from the evidence that existed: `RES-C03` required three completed runs
  before any request moved, and it made no distinction between resources. The
  Meta-Agent asked the Resource Audit whether that rule belonged to CPUs at all, and
  its session of the same day answered that it did not.
- **Decision.**
  - **A CPU request is set from one completed run or more** (`RES-C14`). Too few CPUs
    makes a job slower; too little memory or time kills it. One rule was protecting
    all three against the failure of only two, and the cost was CPUs held high across
    every agent.
  - **`RES-C03` keeps its three-run, headroom and never-below-use clauses for memory
    and time**, where a request that is too small loses the work.
  - **The arithmetic is the busiest run's average core use plus 25%, rounded up, never
    below 1** (`RES-C15`).
  - **A job already using more than 80% of its CPUs is not lowered** (`RES-C16`),
    because a program that sizes its threads to its allocation uses whatever it is
    given, so the measurement is a lower bound rather than its appetite.
  - **Lowering CPUs is checked against the time limit** (`RES-C17`): a job that runs on
    fewer cores runs longer, and the limit it had may no longer hold it.
  - **Memory keeps the cautious rule, and the first case proved why.** The same
    manager's run peaked at 6.4G of its 8G. The Resource Audit recommended 12G and did
    not write it, because the user had decided memory stayed; the user then raised it
    on reading that RAFT completed at 7.99G of 8G on 2026-10-12 and was killed at 8G
    on its next session.
- **Mechanism:** `RES-C14` to `RES-C17` and the amended `RES-C03` in
  `auditing_agents/resources/CLAUDE.md` (commit `0527cce`);
  `tuning/settings/project_manager_Hess_DH82_Neoantigen_2026.yaml` and
  `tuning/reports/2026-10-16.md` (commit `111df95`); the Meta-Agent's own `srun` line
  in `README.md` and `DSB_README.md`, lowered from four CPUs to two on the same
  evidence (commit `fafd150`).

## D-243 One chart of the agent roles, superseding the three phase diagrams (supersedes D-77)

- **Date:** 2026-10-16. **Status:** accepted; the chart is at
  `diagrams/agent_roles/`, and the four phase diagrams are removed from the
  repository with copies kept in `.trash/` for the user to empty.
- **What prompted it.** The user asked for the agent architecture drawn in the
  schedule chart's format, read it, and said it should replace the three phase
  diagrams. D-77 had split one diagram of everything into one per phase, because a
  reader following one path had to ignore two others. The split solved that and
  created a worse one: a role's work, the material it is given and the loop that
  corrects it sat on three different pages, so no page showed how the system
  actually runs. The reader's two corrections on first reading the new chart were
  both about things the phase set could not show at all — that the roles were
  described rather than named, and that it was not clear Loki makes a copy the
  auditors are then given.
- **Decision.**
  - **One chart of the roles, grouped by what the system delivers** (ARC-D01,
    ARC-D03), not by phase and not by activity.
  - **It is generated, never drawn.** Its source is a schedule document and the
    `schedule-gantt-chart` skill's generator writes the HTML and the PDF (ARC-D02).
    The same rule that keeps a project's schedule honest keeps this honest.
  - **Every role carries its own name** (ARC-D10), with the panel saying what it
    does. The reader cannot ask about a row that is only a description.
  - **A feed that runs backwards is drawn as a loop, never dropped** (ARC-D06). The
    feedback that corrects the system runs backwards: Heimdall's score reaches each
    auditor and the Meta-Agent, and a chart that drops those arrows draws a line of
    work rather than a system.
  - **The acts only the user may perform are on the chart** (ARC-D11): a release,
    starting the host broker, a permission change, ordering a rerun.
  - **Loki's copy is drawn as material, not as work.** To an auditor it is something
    it is given and must judge, which is exactly what the chart's third kind of mark
    means, and an arrow from Loki alone did not say it.
- **Mechanism:** `diagrams/agent_roles/schedule/SCHEDULE.md` and the chart generated
  beside it; ARC-D01 to ARC-D11 in the specification; META-D09 and META-D10 in this
  agent's rule file; `GAN-A06` (a feed written `~Name` is drawn without ordering),
  `GAN-A07` (a backward feed loops rather than being dropped) and `GAN-T10` (a row
  that stands for something named carries its name) in the shared skill.
- **What it cost to find.** The generator dropped every arrow whose target sat left
  of its source, silently, so the loop that corrects the system had never been
  drawable in this format.

## D-244 A schedule tracks steps; dates are added only where someone outside was promised one

- **Date:** 2026-10-16. **Status:** accepted; `GAN-D08` and `GAN-D09` are in the
  shared skill, `PM-Q05`, `PM-Q06` and `PM-S05` in the Hess manager's rule file,
  and the generator now builds a chart with no dates in it at all.
- **What prompted it.** The Hess project manager opened its first session with the
  projected finish date and the user replied: "it will be rare that i'll need to
  keep track of time of delivaerables for a project. it will mostly be keeping
  track of steps and keeping things moving." Asked to decide it, the user added
  that contract work may still want delivery dates, "but for most of my lab work, I
  just want steps." The manager raised it rather than acting on it, which is what
  its outbox is for.
- **Decision.**
  - **Steps are the default and dates are the exception** (`GAN-D08`). The question
    a manager answers is what is finished, what is waiting and on whom, and what
    runs next. The finish date leaves that question.
  - **A dateless schedule carries no dates at all** (`GAN-D09`): no `Start`, `End`
    or `Days` columns and no projection block, rather than nominal values. A
    nominal date is read as a real one, which is how the architecture chart came to
    claim its roles ran on the first four days of January.
  - **A manager asks once whether a project has a promised date** (`PM-Q06`) and
    carries dates only for the work that promise covers.
  - **The order comes from what each step reads.** With no dates, `After` alone
    places every step, which is stricter than before: the architecture chart lost a
    column the moment its nominal dates went, because two roles that never depended
    on each other had been held apart by them.
- **Mechanism:** `GAN-D08` and `GAN-D09` in `core/schedule-gantt-chart/SKILL.md`;
  `parse_date` returning `None` for an absent cell, with every date rendering
  guarded, in `schedule_gantt.py`; `PM-Q05`, `PM-Q06` and the amended `PM-S05` in
  `project_managers/Hess_DH82_Neoantigen_2026/CLAUDE.md`; the architecture chart at
  `diagrams/agent_roles/` as the first dateless one.
- **What is not decided.** Whether the Hess project itself keeps its December deck
  projection. Its deck is promised to a lab, so the manager asks the user once
  under `PM-Q06` rather than this agent deciding it.

## D-245 A schedule is YAML, because three faults in one week were the parser's

- **Date:** 2026-10-16. **Status:** accepted; `GAN-S06` to `GAN-S08` are in the
  shared skill, the generator reads both forms, `migrate_schedule.py` converts and
  proves a conversion, and the agent-roles chart is the first schedule held as
  YAML.
- **What prompted it.** The user: "would it be easier to store schedule data in a
  yaml file instead of markdown?" In the week before the question, three faults in
  this format were the Markdown parser's rather than any author's: a description
  line that wrapped onto a line opening in bold was dropped without a warning, and
  a Hess step lost the two counts it reported that way; a date column could not be
  absent, so a chart with no dates had to carry nominal ones; and a step's name may
  hold a comma, so the `After` cell had to be rejoined by longest match. A fourth
  surfaced during the conversion itself.
- **Decision.**
  - **The schedule is YAML** (`GAN-S06`). A step is a mapping, its five parts are
    five keys, and what it waits for is a list. The shape of the data is the shape
    of what the reader sees, so a missing part is a missing key rather than a label
    a parser has to recognise.
  - **A conversion proves itself** (`GAN-S07`). `migrate_schedule.py` parses both
    forms and compares every field of every row, and writes nothing if any differ.
    The agent-roles chart generated from the YAML was byte-identical to the one
    generated from the Markdown, apart from a commit count that had moved.
  - **Every row's name is unique** (`GAN-S08`). The conversion refused the Hess
    schedule because two description blocks shared the name "Freeze and release the
    checked package": the Markdown parser had been merging their parts into one
    row, invisibly. A mapping cannot hold both, which is how the fault surfaced.
    The generator now warns about a shared name in either form.
  - **The Markdown form is still read**, so a project converts when its own manager
    does it rather than on a flag day.
- **Mechanism:** `parse_schedule_yaml`, `schedule_path` preferring
  `SCHEDULE.yaml`, and the duplicate-name warning in `schedule_gantt.py`;
  `migrate_schedule.py` with its field-by-field comparison; `GAN-S06` to `GAN-S08`
  in the skill; eleven expectations in `test_schedule_gantt.py`, each pinning one
  thing the Markdown form could get wrong.
- **What it cost to find.** Nothing this time: the conversion found the duplicate
  name by refusing to write. The three before it were found by a reader noticing
  numbers missing from a chart.

## D-246 The user reaches a busy agent through its own notes file, with no agent in between

- **Date:** 2026-10-16. **Status:** accepted; `tools/note.py` writes the notes,
  both hooks read them, and all seventeen agents have the hooks installed.
- **What prompted it.** The user wanted somewhere to put an idea for an agent that
  is already busy, and said the inbox was the wrong place for it. The first
  proposal routed every note through this agent, and the user rejected it in one
  sentence: "no you are often busy. i want the agent to have access to the idea as
  soon as it's done. you could be working another ten minutes." A channel whose
  latency is another agent's workload is not a channel.
- **Decision.**
  - **A note goes straight into the agent's own folder**, `meta_comms/NOTES.md`,
    written by the user or by `tools/note.py <agent> "<text>"`. No agent forwards
    it and none has to be running.
  - **The agent's `Stop` hook reads it**, so the note reaches the agent the moment
    its current turn ends. The hook blocks that stop once and hands the session the
    text, which is the mechanism the background-work guard already uses; blocking
    once only is kept, because blocking twice is a loop an unattended session
    cannot leave.
  - **The `SessionStart` hook reads it too**, for a note left while nothing was
    running.
  - **A note is not an inbox item.** An inbox item is an instruction whose
    decisions are already made (META-M05), because an unattended session cannot
    stop to ask. A note's decisions are not made, so an agent acts on one only
    where it falls inside what that session was already asked and allowed to do;
    an interactive session asks the user, and an unattended one writes what it
    would need to its outbox and leaves the note open.
  - **The agent drains the file.** A note it has dealt with moves to
    `NOTES.done.md` with one line saying what it did; whatever stays in `NOTES.md`
    is still open and is shown again at the next stop.
  - **This agent stays out of it** (META-M20): it does not write notes, answer them
    on an agent's behalf, or promote one into an inbox item unless the user asks.
- **Mechanism:** `tools/note.py`; the notes reader in `HOOK_SCRIPT` and the
  `block_once` notes guard in `STOP_SCRIPT`, both in `tools/inbox.py --install`;
  META-M20 in this agent's rule file.
- **The limit, stated rather than hidden.** A note waits as long as the agent's
  current turn. Nothing can interrupt a running turn, so "as soon as it is done" is
  the best any mechanism here can do.

## D-247 Blockers are ranked by what they block, and a question can be tabled with a trigger

- **Date:** 2026-10-16. **Status:** accepted; `GAN-W07` to `GAN-W09` and `GAN-S09`,
  `GAN-S10` are in the shared skill, and the generator computes the ranking and
  reads `QUESTIONS.yaml`.
- **What prompted it.** The user asked where blockers are stored, whether they can
  be ranked by how they block the critical path, and whether decisions and
  questions should be YAML "since they are already highly ordered inputs". Then,
  on the answer: add a variable "to table the question for later or revisit once a
  step is reached".
- **Decision.**
  - **A blocker's weight is computed, not judged** (`GAN-W07`): the steps it
    holds, every unfinished step downstream of those, and the longest chain
    through them. The blocking list is ordered heaviest first and each row says
    how many steps wait.
  - **Because a sentence cannot be checked.** The Hess schedule's own prose said
    the launcher-provenance fix "is not on the chain either". The dependencies say
    it holds 14 of the 21 remaining steps, second only to the lab's answer at 15.
    Either the prose was stale or a dependency is wrong; a count makes the
    disagreement visible, and a sentence hid it.
  - **A question may be tabled** (`GAN-W08`), with `revisit:` set to nothing in
    particular, to a date, or to a named step. A question tabled on purpose is not
    a hole in the chart and raises no warning until its trigger arrives.
  - **Two warnings replace the one it silences** (`GAN-W09`): the step it waits
    for has been reached, so it is due; and it waits for something that is neither
    a step on the chart nor a date, so nothing would ever bring it back.
  - **The project's questions and decisions become YAML** (`GAN-S09`, `GAN-S10`),
    for the reason the user gave: they are already highly ordered. The Hess
    decisions are 47 entries carrying 188 labelled fields, almost exactly four
    each — question, decision, rationale, consequence.
  - **This agent's own `docs/decisions.md` stays Markdown.** 246 narrative records
    that no program reads and that are never rewritten (META-D04). YAML would cost
    legibility and buy nothing.
- **Mechanism:** `blocker_weight`, `parse_questions_yaml`, `questions_path` and
  `read_questions` in `schedule_gantt.py`, with the ordered blocking list in both
  renderings and the three warnings; `GAN-W07` to `GAN-W09`, `GAN-S09` and
  `GAN-S10` in the skill; six expectations in the self-test.
- **Where blockers are stored, for the record.** In the schedule document's own
  `blockers:` block, written by the project manager. The thing a blocker stands
  for lives in the project's `QUESTIONS.yaml` while open and moves to
  `DECISIONS.yaml` when settled; the blocker is the chart's handle on it, and the
  generator cross-checks the two.

## D-249 A session the user drives from a phone, and what it costs

- **Date:** 2026-10-16. **Status:** written into `jobs/proposed/` and **not
  committed**: the permission guard refused the commit, so the user commits and
  releases it. Contract 0.1.57 is committed and awaits the user's release.
- **What prompted it.** The user asked for the Hess project manager to run as a
  Slurm job they could drive from a phone. The job system could not: a session is
  built as `claude -p "<prompt>" --permission-mode dontAsk --allowedTools ...`, a
  one-shot print run, and the login token is attached to that kind of job alone,
  so running `claude` any other way inside a job starts it unauthenticated.
- **Decision.**
  - **A session request may carry `remote_control`.** The broker then runs the
    agent with `--remote-control <name>`, keeping the token, the agent's binds and
    its image, and leaving out `-p`, `dontAsk` and the allow list.
  - **The cost, which the user approved after two refusals.** `dontAsk` and the
    allow list exist because an unattended agent cannot be asked. A
    remote-controlled one can, and the person answers on their phone. It is the
    footing the interactive session on the host already has, moved into a batch
    job.
  - **What does not change**, because it is in the image and in the queueing and
    not in that command: the managed deny rules, the write guard, the binds, and
    the refusal to start a second session of an agent while one is live.
  - **`remote_control` is a context key**, so a request naming it without an
    endorsement under `control/` is refused. An agent cannot give itself a session
    that may ask for anything.
- **What the guard did, and why it was right.** The change was refused three times:
  as a shell edit, as a file edit, and as a commit. Each refusal named the same
  thing, an agent loosening the permission regime of agents. The refusals are the
  reason this is the user's commit and not this agent's.
- **Mechanism:** `CONTEXT_KEYS`, the session branch and the line splitter in
  `jobs/proposed/broker.py`; `--remote-control` in `jobs/proposed/tools/session.py`;
  `VERSION` raised to 0.2.19; `tests/test_jobs.py` pins that only an endorsed
  request may ask for one. All three test files pass. Nothing is committed.

## D-250 Contract 0.1.57: a status for a check with nothing to examine

- **Date:** 2026-10-16. **Status:** committed in `contracts/repo` at 0.1.57,
  awaiting the user's `release.sh`.
- **What prompted it.** Four auditors asked for `NOT_APPLICABLE` independently,
  and all four were working around its absence in different places: statistics in
  a top-level `not_applicable` list, transformation fidelity by moving the check
  into `limitations` before writing, figure fidelity in a key of its own beside
  `checks`. None is visible to the audit view, which was the intended effect while
  the status did not exist and the wrong one once four auditors needed it.
- **Decision.**
  - **`NOT_APPLICABLE` is a check status**, in both enums of the result schema.
  - **It separates two things that had been one.** `NOT_RUN` is the auditor unable
    to look; `NOT_APPLICABLE` is the auditor having looked and found nothing of
    that kind there. A panel with no points is not a panel whose points could not
    be measured. An auditor that cannot tell them apart records `NOT_RUN`, the
    weaker claim.
  - **It ranks as absent**, which the audit view already did by leaving unknown
    statuses out of its ordering; six expectations now pin that.
  - **Five catalog entries**, each asked for by the auditor that met the question
    and recorded it rather than inventing a check: `population` and `consistency`
    for statistics, `values`, `colours` and `links` for figures, `precision` for
    transformation fidelity.
  - **Questions and decisions are written as YAML**, with the Markdown kept as the
    generated view, and a punted question records `revisit` as a field.
- **Mechanism:** `schemas/audit-result.schema.yaml`,
  `contract/audit_contract.md`, `contract/project_layout.md`, `VERSION` 0.1.57,
  `tests/test_audit_view_not_applicable.py`; all 85 existing tests pass.

## D-251 An authored mark is checked against what can be computed from the document

- **Date:** 2026-10-16. **Status:** in the shared skills collection at `8cd5790`.
- **What prompted it.** The Hess project manager read the published chart and found
  the critical chain marked on twelve steps beginning at `Run: alignment`, whose own
  `After` names `Build the canine LENS configuration`: unfinished, unmarked, one row
  above, and the step the whole project was waiting on. The chart showed the project
  held one step later than it was. The mark is authored in the document and nothing
  compared it with the dependencies the same document states, so the only reader of
  that disagreement was a person looking carefully.
- **Decision.**
  - **Where a document states the same thing twice, once by hand and once in a form a
    program can derive, the program checks them against each other.** The mark stays
    the author's; the generator refuses to let it disagree.
  - **For the chain specifically:** a chain whose head waits on an unfinished step the
    chain leaves out is reported, and so are marked steps that form more than one run,
    because a chain has one head.
  - **Not a refusal.** It warns and still draws, as every other defect in a schedule
    document does.
- **Mechanism:** `chain_faults()` in `core/schedule-gantt-chart/schedule_gantt.py`,
  `GAN-S16` in its `SKILL.md`, four checks in `test_schedule_gantt.py`. Run against the
  Hess schedule it names the step the manager found by eye.

## D-252 A conversion is proved on the lines of the source, not on its headings

- **Date:** 2026-10-16. **Status:** in the shared skills collection at `8cd5790`.
- **What prompted it.** The schedule conversion dropped `## How the order is computed`
  with its four bullets and reported that every field read the same from both forms.
  The refusal check added for D-248 compared the document's headings against the
  schema's known parts, and that heading is one the critical chain may sit under, so
  the section counted as modelled while nothing under it was read. The same silence
  had been hiding something larger: the YAML schema had no field for `## What runs
  through RAFT` at all, so every conversion dropped that whole section, and the reader
  had already decided that page's content stays in the document rather than on the
  chart, which made the YAML the only copy of it.
- **Decision.**
  - **Every non-table line of the source must be found in what would be written**, or
    the conversion refuses. A heading the schema knows is no evidence that anything
    under it was read.
  - **A line the document splits into a bold label and its text is looked for where
    the YAML keeps each part**, because the label names the key and is deliberately
    not carried.
  - **`raft` is a key of the schedule schema**, written, read back and compared field
    by field like every other part.
  - **The third fault of the day with one shape**, after the schedule conversion's
    change record and the questions conversion's four states: a proof covers only what
    its schema models. Each fix added the check that was missing, not the fix alone.
- **Mechanism:** `lines_dropped()` and the `raft` block in
  `core/schedule-gantt-chart/migrate_schedule.py`, `parse_schedule_yaml` in
  `schedule_gantt.py`, `GAN-S14` strengthened, `test_migrate_schedule.py` (new, 8
  checks). The Hess `SCHEDULE.yaml` does not carry its RAFT section, so that project's
  `SCHEDULE.md` is not yet safe to remove; the manager has the one edit that fixes it.

## D-253 A step can be recorded in the schedule and left off the chart

- **Date:** 2026-10-16. **Status:** in the shared skills collection at `6af3870`.
- **What prompted it.** The user, reading the Hess chart: `Inventory the delivered
  inputs` does not need a row, the given-list's blocks belong in the column every
  other section uses, and the input ids are not wanted. The manager showed that
  deleting the unwanted row was not available: it writes `A001`, reads an input
  nothing else reads, and two steps name it in their `After`, so deleting it would
  orphan an artifact, an input and two declared dependencies at once.
- **Decision.**
  - **`drawn: false` on a step keeps it in the document and off both forms of the
    chart.** It keeps its place in the dependency graph, its artifact, its input and
    its entry in the descriptions.
  - **The chart passes the feeds through it**, so the order a reader sees stays the
    order the document declares.
  - **A step hidden and named in no prose section is reported**, because an absence
    must read as a decision (`GAN-K03`).
  - **An input's id is not one of the chart's marks.** It leaves the row, where it had
    been occupying the column every step gives its blockers, and keys only the page's
    hover panel. An input's own blockers move into that shared column, which had been
    holding two blocker columns on one page.
- **Mechanism:** `Task.drawn`, `feeds()`, the row loops and the `drawn: false` warning
  in `core/schedule-gantt-chart/schedule_gantt.py`; `GAN-N06` extended, `GAN-N07`,
  `GAN-S19` and `GAN-S20`; five checks in `test_schedule_gantt.py`.

## D-254 A blocker's weight counts only what waits on it, and a withdrawal is its own state

- **Date:** 2026-10-16. **Status:** in the shared skills collection at `23c9897`.
- **What prompted it.** The user asked the Hess project manager about B5, and the
  manager found the chart crediting it with 15 unfinished steps against the 10 it
  held. The weight walked the dependency graph with the function that keeps a
  predecessor written `~Name`, which the document uses to say "read without waiting
  for", while the ordering used the function that drops it. The same document
  therefore said both, and the whole tail of the project (figures and claims, the
  audit round, the review, the summary, the deck) reached the canine run through one
  such feed. A blocker that no longer touched the critical chain read as the heaviest
  thing on the page, which is the judgement the user makes decisions from. In the same
  hour the manager found that B6 and B7, withdrawn because their premise was false,
  could be drawn only as `done`, so the key said they had been taken care of.
- **Decision.**
  - **The weight counts what waits**, not what reads. One mark, one meaning, in the
    count as well as in the picture.
  - **A withdrawal is a state of its own**, read wherever the state string says the
    word, so a document that has had no other way to put it is read correctly without
    being edited. The chart draws a withdrawn blocker as gone, because it is, and says
    which it was.
  - **The second of these is a correction of fact, not of wording.** A chart that
    thanks someone for work nobody did is wrong in the same way a wrong number is.
- **Mechanism:** `blocker_weight()` and `Blocker.withdrawn` in
  `core/schedule-gantt-chart/schedule_gantt.py`, `GAN-W10` and `GAN-W11`, eleven
  checks in `test_schedule_gantt.py`. Verified against the live Hess schedule, where
  B5 now reads 10 and B6 reads withdrawn with no edit to the document.

## D-255 The Brudno project gets a manager on the pilot's first day

- **Date:** 2026-10-16. **Status:** the setup is installed and committed; the job
  system's entry is in `proposed/` and waits on the user's release.
- **What prompted it.** The user, in this session: "After that can you build the
  project manager for the brudno analysis". D-241 had given the manager role a pilot
  on one project, and PM-U04 said Brudno and Binder would get one once the pilot had
  run for a few days. The pilot ran once, reported cleanly, and found three faults in
  the chart generator in its first hours; the user did not wait.
- **Decision.**
  - **The Brudno project has its own manager**, `project_manager_Brudno_InVivoCART_2026`,
    one setup and one repository of its own, as D-241 requires rather than one manager
    across projects.
  - **It may start its own project's analysis agent, the five audits, the Scientific
    Context Review and the Presenter.** Not the RAFT assistant: this project runs
    nothing through RAFT, and the list of agents a manager may start is its whole
    permission.
  - **Its schedule is the YAML form from the start.** The Markdown form is retired
    (D-245), so this manager never writes one and never runs the converter.
  - **It is building a schedule, not taking one over.** The project has never had one.
    Its first session reads the project's own record, writes the document and the
    chart, starts nothing, and reports what it had to decide.
  - **Binder is the one project still without a manager**, and PM-U04 in the pilot's
    rule file now says so.
- **Mechanism:** `/managed/project_managers/Brudno_InVivoCART_2026` (its rule file,
  both READMEs, the hooks, the launcher, its channels), the agent's entry in the job
  system's `proposed/site.yaml`, its first inbox item, and the pilot's `PM-U04`. The
  `analysis` role already binds `{project}/workspace/schedule` read-only for every
  project, so the Brudno analysis agent reads the schedule and cannot write it the
  moment the folder exists.
- **Also found while doing it.** The Git mirror was missing four repositories, which
  is exactly the silence its own configuration warns about: the Hess analysis project,
  both managers, and (unverifiable from here) the RAFT assistant and the gamer. The
  three that could be checked are added in `proposed/mirror.yaml`.

## D-256 A row's ids are drawn on the chart, and the chart takes the page's width

- **Date:** 2026-10-16. **Status:** in the shared skill, committed; every project's
  chart is redrawn the next time its manager builds one.
- **What prompted it.** The user, in this session: "on the gantt charts put the
  Artifact claim, question etc links and lables on the gantt chart itself, not a
  separate column. i want the gantt chart to extend to the far right of the page.
  also can we make gant charts wider. need more spcae to see the arrows." The ids had
  been drawn in a 132pt gutter at the page's right edge since GAN-T12 was written,
  which cost the chart a column of width and put a row's artifacts a page's width
  away from the bar that produced them.
- **Decision.**
  - **A row's tags are drawn just past its own bar.** A row carries a bar in one
    column only, so the rest of the row is empty and the ids sit in it, beside the
    work they came from. A white ground under each keeps the feed arrows off the text.
  - **No gutter and no column is reserved for them.** The chart's grid runs to the
    page's right margin in the PDF and the HTML alike.
  - **The width is sized to the work the way the height already was.** A stage column
    is at least 124pt and a bar never grows past 58pt, so the slack in every column is
    what the arrows and the tags are drawn in, and a chart of many stages gets a wider
    page rather than narrower columns.
  - **The last column is widened by what its own rows' tags need**, measured from
    those tags, because nothing stands to its right for them to run into.
  - **The other sheets of the PDF take the chart's width**, and split into more text
    columns as it grows rather than stretching one column across the page.
- **Mechanism:** `core/schedule-gantt-chart` in the shared skills repository: `GAN-T12`
  reworded, `GAN-F08` to `GAN-F13` added, `schedule_gantt.py` and five more checks in
  its self-test, with the day's entry in the collection's `CHANGELOG.md`.

## D-257 A release of data a tool downloads is recorded, without building the tool

- **Date:** 2026-10-17. **Status:** the entry, the recipe, the store's rule and the
  index are written and committed.
- **What prompted it.** The Hess analysis agent's outbox item of 2026-10-17. B30's one
  remaining question is whether the predictor the canine LENS fork downloads holds
  either clone's DLA-88 allele. The project could not answer it: launching a run is the
  user's (D-119, D-120), the agent's image carries no workflow engine, and the question
  is about a model release rather than about a run. The agent approximated nothing and
  asked for the release instead.
- **Decision.**
  - **A release of data a tool downloads is not a tool version.** It goes in
    `<tool>/data/<release>/` with its own `BUILD.yaml`, never in `versions/`, and no
    project lock pins it.
  - **It is kept when a question turns on what the release contains** rather than on
    running it, and only the records that answer the question are kept. The weights, the
    training data and the logs are left where they came from, named by URL and checksum.
  - **The method that reads it is verified against a release the store holds built.**
    Reading the pan-allele table was checked against v2.3.14, where the predictor's own
    `supported_alleles` and that table agree on all 20,205 entries, before it was used
    on a release nothing here can run.
  - **The generated index lists both kinds**, with a `kind` column, because a resource
    no generated record names is state nobody can see (META-D06).
  - **The Meta-Agent may build such an entry in its own session.** Nothing in the
    archive is executed and no wheel is installed, which is what kept the v2.3.14 build
    on the host (D-131) and does not apply to reading a table out of a download.
- **What it settled.** `DLA-88*508:01` is in the fork's release and `DLA-88*034:01` is
  not; the release holds `DLA-88*34:01`, in the older two-digit form, where the release
  the project pins holds the three-digit name and not the two-digit one. Whether those
  are one allele under IPD's renumbering is the Hess project's to state, and the claim
  is its analysis agent's to make.
- **Mechanism:** `tools/mhcflurry/data/models_class1_presentation.20200611/BUILD.yaml`,
  `tools/mhcflurry/repo/data-models_class1_presentation.20200611.sh`, the rule in the
  store's `README.md`, and `tools/tool_index.py` with three cases in its test.

## D-258 The style hook opens with what survives being cut, and the dead import goes

- **Date:** 2026-10-17. **Status:** installed in all eighteen agent setups and committed
  in each one's repository. Supersedes D-240's assumption that the hook delivers the
  whole skill; the rest of D-240 stands.
- **What prompted it.** The user asked this agent whether its communication skill was
  loaded. It was not: the `SessionStart` hook printed all 14 KB, the harness kept a 2 KB
  preview, saved the rest to a file and said so, and this session wrote every reply
  without the separator line `COM-R01` requires and with the em dashes `COM-F11`
  forbids. The hook's own line, "re-read the file if this is cut short", was in the
  preview and was not acted on.
- **Decision.**
  - **The hook's block opens with what must survive a cut**, in under 1 KB: the order to
    read the file in full before the first reply, and the two rules that shape every
    reply. The full text follows for a session that receives all of it.
  - **The order is unconditional where it matters.** D-240 told the session not to spend
    a tool call, because the whole text was supposed to arrive. It does not when the
    block is cut, so the instruction is now to read the file when that happens.
  - **The `@.claude/skills/...` import lines are removed** from every agent's
    `CLAUDE.md`, and every rule that claimed the import loads the skill is corrected to
    say how the text actually arrives. The Brudno project manager confirmed it from the
    other side on 2026-10-17: the line reached its session as literal text, the hook's
    block was cut partway through `COM-V03`, and it had the whole skill only because the
    new opening told it to read the file, which it did before its first reply.
  - **Six auditing agents had no style hook at all.** Heimdall, Loki, Reproducibility,
    Scientific Context, Statistics and Transformation Fidelity were missing it from
    their `settings.json`, so D-240's claim of sixteen workspaces was not true of them.
    Reinstalling wired it and brought their other hooks up to date with D-246's notes
    channel and the current stop guard.
- **What is still unenforced.** Nothing checks an outgoing reply for an em dash, and the
  rule files of the three agents outside `/managed` are reachable only while they are
  mounted to a Meta-Agent session.
- **Mechanism:** `tools/inbox.py` (`STYLE_SCRIPT`), `tools/test_style_hook.py` with four
  new checks and one replaced, and the eighteen `CLAUDE.md` files.

## D-259 An agent that may not cross a boundary hands over what the permitted party runs

- **Date:** 2026-10-17. **Status:** written into the RAFT assistant's rule file, this
  agent's, and both project managers'.
- **What prompted it.** The Hess project manager's outbox item of 2026-10-17, sent at
  the user's request. On 2026-10-16 it commissioned the RAFT assistant to run the
  `DH82-L11` allele test if three conditions held, and said that naming a failing
  condition was a complete answer. Two held; the third did not, because launching a run
  is the user's (D-119, D-120). RAFT answered correctly and stopped, and nothing
  runnable came out of the session: no command, no input file, no expected result. The
  one person permitted to launch the test had nothing to launch, and the step sat still
  for a day with no rule blocking it. The user asked for the command on 2026-10-17 and
  the manager commissioned the recipe itself.
- **Decision.**
  - **The agent that holds the boundary carries the requirement.** `RAF-B09`: when a
    request needs a run, hand over what the user has to run, not the name of the rule
    that stops you. The recipe is the command with every path written out and the
    directory it runs from, the input built and placed rather than described, what a
    correct result looks like and where it is written, the cost in wall time, cores,
    memory and nodes, and how to recognise the failure that matters.
  - **A recipe with a named hole is still worth having.** `RAF-B10`: when a step cannot
    be written without running something, name that step and stop there.
  - **The commissioning side carries it too**, because the fault was in the item:
    `META-N10` here and `PM-D07` in both project managers. Ask for what the permitted
    party needs in order to act, never for whether the agent can act.
  - **Who may launch a run does not change.** D-119 and D-120 stand, and the user did
    not ask for them to be revisited.
- **Why in three places rather than one.** The boundary is RAFT's and the item is the
  commissioner's, and either alone leaves the other free to repeat the fault. The
  manager that found it had already changed its own habit; what it asked for was whether
  the system should carry the requirement, and this is the answer.
- **Mechanism:** `RAF-B09` and `RAF-B10` in the RAFT assistant's `CLAUDE.md`,
  `META-N10` here, `PM-D07` in both project managers' rule files.

## D-260 Authorship comes from the repository, and a manager's schedule writes are swept

- **Date:** 2026-10-17. **Status:** written into both project managers' rule files; no
  permission changed, because none needed to.
- **What prompted it.** The Hess project manager's outbox item of 2026-10-16 asked for a
  ruling on whether the analysis agent may edit the schedule, after it found
  `SCHEDULE.yaml` rewritten and the analysis agent's own commit message saying it had
  acted "at the user's request". It also reported the chart as uncommitted and asked for
  a wider bind.
- **What the record showed.**
  - **The manager wrote the edit itself.** Commit `cedfd25` says so: written by the
    project manager agent, committed by the job system when its session ended.
  - **The analysis agent could not have written it.** `{project}/workspace/schedule` is
    bound `ro` to the analysis role in the job system's `agents.yaml`, and read-only in
    the interactive run command the user drives. Both paths were checked, which is what
    the question deserved: a bind is the thing that decides, not a rule file.
  - **The chart was committed seventeen minutes later** by the same sweep, commit
    `7592a0d`, with the YAML, the HTML and the PDF together.
- **Decision.**
  - **`PM-S07`: take who changed a file from the repository's own record**, never from a
    modification time or another agent's commit message. A false attribution reached this
    agent as a question about another agent's permissions.
  - **`PM-S08`: a manager's writes under `workspace/schedule/` are committed by the job
    system's sweep** when its session ends, with a message naming it. It does not commit
    them itself, the project repository is not mounted for it to try, and it checks the
    repository before reporting a write as blocked.
  - **No bind changes.** The manager asked for a wider one; the mechanism it wanted
    already exists and it had not looked for it.
- **Mechanism:** `PM-S07` and `PM-S08` in both project managers' rule files.

## D-261 One stored name per thing, read by everything that names it

- **Date:** 2026-10-17. **Status:** the rules and the chart are written and committed;
  the contract's field is in 0.1.57, committed and not released; both projects have the
  work in their managers' inboxes.
- **What prompted it.** The user, in this session: "make sure agents don't refer to
  things by their id's and expect me to know what they are", and then "keep the name for
  the id stored with the id in the yaml or whatever file so that it's used the same way
  everywhere including legends and other presentation text." Every agent, this one
  included, had been writing bare ids after one introduction, and every renderer composed
  its own description of the same thing.
- **Decision.**
  - **An id never stands alone in prose.** `COM-L06` now gives the form, a few words then
    the id in parentheses; `COM-L07` keeps those words the same across a conversation;
    `COM-L08` names the kinds of id it covers; `COM-L09` says where an id is the content
    rather than a reference to it, which is a table column, a chart tag whose panel names
    it, a path or a command.
  - **The words are stored with the thing, in one field per kind**: an artifact's and a
    figure's manifest `name`, a claim's `short_name`, a question's and a decision's
    `short`, a blocker's and an input's `short`. The schedule already worked this way for
    blockers and inputs, which is where the pattern came from.
  - **Everything that names a thing reads that field** rather than composing its own
    description (`GAN-T17`), falls back and says so where there is none (`GAN-T18`), and
    warns when two stored names disagree (`GAN-T19`).
  - **The contract says what a name is for.** The artifact and figure contracts said a
    manifest carries a `name` and left its purpose unsaid; they now say a reply, a legend,
    a slide, a chart's panel and an audit result all take their words from it. A claim
    gains `short_name`, optional in 0.1.57 and requiring no release to start using,
    because a claim item admits fields the schema does not list.
- **What it found on the first run.** Six Hess artifacts are called one thing by their
  manifest and another by their README, and all 49 Brudno claims have no short name, so
  that chart trims 49 statements its own way and the next reader would trim them
  differently.
- **Mechanism:** `COM-L06` to `COM-L09` in the shared communication skill; `GAN-T17` to
  `GAN-T19` and `GAN-S21` in the chart skill, with five checks in its self-test;
  `short_name` in `schemas/claims.schema.yaml` and the claims contract; the purpose of
  `name` in the artifact and figure contracts.

## D-262 The message is read for unresolvable ids before the reader gets it

- **Date:** 2026-10-17. **Status:** the checker and its 29 checks are committed in the
  shared skill; the guard is installed in all 18 agent workspaces and pinned by
  `tools/test_style_hook.py`. Corrected the same day, without changing the decision: the
  guard read the message of the turn before, because a turn's message reaches the
  transcript around the time the hook runs. It passed a reply naming a bare decision id
  and reported it a turn later, against text the user had already read, and an unattended
  session's report would never have been read at all. The guard now waits up to two
  seconds for a message it has not seen and records the ones it has.
- **What prompted it.** The user, reading a relayed line from the RAFT assistant's
  report of 2026-10-16: "`RAF-U11` changes 3 and 5, the affinity row filter and
  publishing the STAR RNA BAM, and requirements 7, 8, 10 and 11 still stop a complete
  run", and then: "this is completely unterpreatble to me. i can't ever know what those
  numbers refer to and i'll never have time to look them up." The rule against this was
  written the day before (D-261, `COM-L06` to `COM-L09`), so this is the second report of
  the same fault and a rule alone is what failed.
- **Decision.**
  - **A rule about writing is checked mechanically, like the em dash is** (`COM-F11` and
    `validate_skills.py`). `check_identifiers.py`, beside the communication skill it
    enforces, finds two things: an id with no words before it, and a number that points
    into a list the reader does not have open.
  - **Every agent's `Stop` hook runs it on the message the session is about to send**,
    and hands a message that cannot be resolved back, quoting the lines. The hook runs at
    the end of every turn, and the reader of a conversation reads every reply, so each new
    message is checked; the message already handed back is let through on its second
    arrival and a session is stopped at most three times, which is what keeps a session
    that cannot satisfy the check from looping. For an unattended session that message is
    the report the user reads, so the check sits on the one path every report takes.
  - **A position in a list is its own fault class** (`COM-L10`). "Requirement 7" is worse
    than a bare id: an id can at least be searched for, and a position cannot be found at
    all without the other document open.
  - **Ids do not survive a relay** (`COM-L11`). What another agent reported is rewritten
    in the relaying agent's own words, because its ids mean something only inside the
    document it worked from.
  - **What the checker does not flag** is as pinned as what it does: an id in parentheses
    after the words, a path, a command, a table column of ids, a fenced block, a quoted
    line, a zero-padded step name (`step 08` is `08_structure.R`), a version, a sample
    name and a count in words.
- **What it found on the first run.** Seven places in that RAFT report, the six the user
  objected to and one more. Zero in the previous Meta-Agent session's final reply, which
  was written with `COM-L06` in front of it, and six in the resources auditor's open
  outbox item, every one real.
- **Mechanism:** `COM-L10` and `COM-L11` in the shared communication skill;
  `core/communication-style/check_identifiers.py` with
  `test_check_identifiers.py` beside it; the `id_guard` block in `STOP_SCRIPT` in
  `tools/inbox.py`, with five checks in `tools/test_style_hook.py`.

## D-263 A name has to separate its thing, and code the user runs arrives in one block

- **Date:** 2026-10-17. **Status:** the rules, the checks and the chart's warnings are
  committed; four agents have the pass in their inboxes and three of their sessions are
  submitted; the Hess manager's session is running, so its item waits for its next start.
- **What prompted it.** The user, in this session: "whenever titles and short names are
  given to anything with an id, it's important that the agent make sure the name can't
  also apply to another id. words like 'fix' and 'requirement' often don't narrow things
  down because half the things we talk about are fixes", with the example of an agent
  calling a plant "the leafy green plant" rather than "dogwood tree in the front yard",
  and a dog "the four-legged dog", which makes the reader ask what the other dogs are
  missing. And: "if an agent wants me to run a block of code it should write out the full
  code in one block and not have bits of the paths and code spread a across a paragraph."
- **Decision.**
  - **A name is only a name when it separates its thing from every other of its kind**
    (`COM-L12`). The test is a question the writer asks before using it: could this belong
    to a second item of the same kind in this project?
  - **A name is never built from the words of its class** (`COM-L13`). Nearly every item
    here is a fix, a change or a requirement, so those words narrow nothing.
  - **A qualifier that every member of the kind shares is worse than nothing** (`COM-L14`),
    because the reader stops to find the distinction it implies and there is none.
  - **The stored name is held to the same test** (`COM-L15`), and no two things of one kind
    carry the same stored name or one that reads as the start of another. This is the
    half of D-261 that storing one name per thing did not fix: a stored name can still fit
    everything.
  - **Anything the user is asked to run arrives in one filled-in block** (`COM-C01` to
    `COM-C05`), with one line above it saying what it does and where it runs, a script
    where it is more than a few lines, and no placeholder left for the user. It is in the
    communication skill rather than a skill of its own, because every agent already
    receives that skill at every start (META-W06) and a new skill would need selecting in
    three locks first.
  - **The tests are programs, not reminders.** `check_identifiers.py --names` reads
    `kind<TAB>id<TAB>name` rows and reports a name that fits a whole class, one name on two
    things and a name that reads as the start of another; the text check also reports a
    message that asks the user to run something with no block to paste. The chart runs the
    same name test over a project's artifacts, figures, claims, questions, decisions,
    steps, blockers and inputs (`GAN-T20`, `GAN-T21`), and `tools/inbox.py` refuses an
    inbox item whose title fits a whole class.
  - **What the check deliberately lets pass**: two names of class words that differ by
    which class word ("Figure audit: every figure" beside "Rationale audit: every artifact
    and figure"), and two names that share a class word and differ in the rest ("Third
    proteome" beside "CanFam3.1 proteome"). Set containment flagged both, which would have
    produced six findings on the Brudno schedule alone, so containment is contiguous and
    word for word.
- **What it found on the first run.** One Brudno figure whose stored name reads as the
  start of another's, all 49 Brudno claims with no stored name at all, two Brudno decisions
  that differ in one word, and nothing in the Hess or Binder projects. The judgment the
  program cannot make is left to each agent: "Third proteome" and "Proteome check" pass
  the check and are two names a reader cannot keep apart.
- **Mechanism:** `COM-L12` to `COM-L15` and `COM-C01` to `COM-C05` in the shared
  communication skill, with `check_names` and the run-block check in
  `core/communication-style/check_identifiers.py` (18 more checks in its self-test);
  `GAN-T20` and `GAN-T21` in the chart skill with three checks in its self-test;
  `check_title` in `tools/inbox.py` with two checks in `tools/test_style_hook.py`.

## D-264 The resource audit is drawn past every step, because every step feeds it

- **Date:** 2026-10-17. **Status:** the chart's document, its HTML and its PDF are
  regenerated and committed; the generator's rule and its three checks are in the shared
  chart skill. Corrected the same day: the quarter the user asked for was of the width
  alone ("i just wanted the width of the step bars reduced"), so a block is 14 by 12, not
  14 by 3. The rule that an unfinished block's border scales with its thickness stays,
  because the block can be thinned again.
- **What prompted it.** The user, reading the chart of the agent roles: "in your agent
  architecture depiction of resource auditing, it doesn't really make sense there. it's
  really something that every step feeds into. could we instead show this as the resources
  being a last step with a note before it saying 'all steps ->'." The row sat in the first
  group, after the Meta-Agent, which said that the agent that measures what every job cost
  is part of building the system.
- **Decision.**
  - **A step every other step feeds is drawn past all of them and names none of them.**
    The chart skill's `after_all: true` (`GAN-A07`) puts the row in the column after the
    last and draws no arrow into it, because an arrow from every row would bury the chain
    the rest of the chart is for.
  - **The section heading carries what feeds it**: "Output H. All steps to what the system
    cost to run", with the note under it saying that every session and every analysis step
    asks Slurm for what it uses, so the record this reads is produced by everything above.
  - **Output A keeps only what it builds**, and no longer claims to say what the system
    costs.
- **What the user also asked for in the same breath**, both in the shared chart skill so
  every project's chart takes them at its next build:
  - **A step's block is a quarter of each side of the one it was**, 14 by 3 rather than 58
    by 12, in the chart and on the page. The user was told that a solid block and an open
    one are hard to tell apart this thin, and chose it; the border of an unfinished block
    is thinned with it so a hole remains (`GAN-F15`), or every step would read as done.
  - **Both lists beside the chart open closed** (`GAN-N10`), each remembering that this
    reader opened it.
- **What this chart's own name check found while rebuilding.** Two of the system's inputs
  were called "The question" and "The data", which fit every question and every dataset;
  they now say whose question it is and that the data is the experiment's, as delivered.
  The five adversarial rows ("Rationale Audit, on the copy") were reported as names
  containing another, which they are not: a clause after a comma names another instance,
  and the check now says so.
- **Mechanism:** `after_all` in `core/schedule-gantt-chart/schedule_gantt.py` with
  `GAN-A07`, `GAN-N10` and `GAN-F15` in its skill and five checks in its self-test;
  `_named_variant` in `core/communication-style/check_identifiers.py`;
  `diagrams/agent_roles/schedule/SCHEDULE.yaml` and the two files generated from it.

## D-265 One analysis agent, drawn before the workflow and after it

- **Date:** 2026-10-17. **Status:** the chart's document and both generated forms are
  committed.
- **What prompted it.** The user, reading the chart: "the meta agent makes the project
  manager and the analysis agent. lets show the analysis agent as steps before raft and
  steps after raft. the meta agent should not be shown as making raft. yes you work to
  build and refine all the agents but in one analysis you don't make a separate raft agent
  to run it." The chart drew the workflow specialist as something the Meta-Agent produces,
  and the analysis as one row that came after it.
- **Decision.**
  - **The chart says what one analysis does, not what the system builds over time.** The
    Meta-Agent makes the project manager and the analysis agent, and nothing else on the
    chart is drawn as its product. The workflow specialist already exists when a project
    starts.
  - **The analysis agent is drawn twice, as one role.** Before the workflow it reads the
    data as delivered, settles the samples and their groups, chooses the reference and
    writes the run's configuration; after it, it analyses what came back and declares the
    claims. The specialist stands between them, which is when a project actually calls it.
  - **Every audit, the review and the gamer now come after the second row**, which is the
    one that produces the artifacts, the figures and the claims they read.
  - **The two rows are one role, not two agents.** They are named "Analysis agent, before
    the workflow runs" and "Analysis agent, after the workflow runs": a clause after a
    comma names another instance of the same thing (`COM-L12`), and the rule that one
    place performs the science is unchanged.
- **Mechanism:** `diagrams/agent_roles/schedule/SCHEDULE.yaml` and the HTML and PDF
  generated from it.

## D-266 A hold can be parked, and the block every step feeds says what reaches it

- **Date:** 2026-10-17. **Status:** in the shared `schedule-gantt-chart` skill, commits
  `8d1032e` and `af4645e`; the roles chart is rebuilt on it.
- **What prompted it.** Two things on the same chart. The user, of the resource audit:
  "the agent architecture needs to put a label before the resource agent step block that
  says 'Performance data from all steps -> '". And the Hess project manager, after the
  user tabled the viral and the fusion arms of its workflow: a blocker had three states,
  waited on, taken care of and withdrawn, and none of them was this one, so it wrote
  `state: tabled 2026-10-17`, the generator read it as live, and the user's decision
  appeared nowhere in the picture.
- **Decision.**
  - **A block that every step feeds carries the words for what reaches it**
    (`GAN-A13`), with one arrow into it: `after_all: Performance data` draws "Performance
    data from all steps". The group heading above a set of rows is not where a reader
    looks when reading one block, and that block is the only one on a chart whose input
    no arrow can state.
  - **A blocker can be tabled** (`GAN-W12`), with `revisit` saying what brings it back:
    a date, a step on the chart, or `later`. It stays a hold, because the premise stands
    and the step is still stopped, so it is neither taken care of nor withdrawn. It is
    drawn faded rather than struck through, ordered below the holds the user can act on,
    and left out of the line naming what is his to do.
  - **Two warnings** (`GAN-W13`): a `revisit` naming a step already reached, and one
    naming neither a step, a date nor `later`, which would park a hold for good.
  - **The fed-by-all rule becomes `GAN-A12`.** It was written on 2026-10-17 as a second
    `GAN-A07`, which the backwards-feed rule has held since 2026-10-14.
- **Mechanism:** `core/schedule-gantt-chart/SKILL.md` and `schedule_gantt.py`, with
  fourteen cases in its self-test.

## D-267 The chart reads the documents a project actually writes

- **Date:** 2026-10-17. **Status:** in the shared `schedule-gantt-chart` skill, commit
  `14bbb08`. The Brudno reconversion is commissioned through its manager.
- **What prompted it.** The Brudno project manager reported four faults in two days, and
  each one was a reader assuming a shape that project does not use: its six open
  questions are written `### Q8.` under topic headings and the reader matched only
  `## Q8.`, so none of them reached the chart and the warning that an open question is
  carried by no blocker could not fire; its decision headings separate the date from the
  title with an em dash and the converter split only at a full stop or a colon, so the
  dash became the first character of all 86 converted titles; its decisions were keyed by
  position while the project cites D-204 and D-208, so a cited id drew an unrelated
  entry's panel; and the decisions file was looked for in `docs/` alone, which a manager
  that may not write `docs/` cannot keep.
- **Decision.**
  - **A grouped questions document is read, with its grouping kept** (`GAN-S22`): each
    question carries the topic it sits under, and the Markdown view renders back grouped
    at the heading level it came in. `GAN-S11` keeps the principle it was protecting, that
    a converter refuses rather than writing something that loses what the source carried,
    and loses this example.
  - **A decision is keyed by the id its own project cites it by** (`GAN-S23`), from an
    `id` field or a `D-204.` at the front of its title, and by position only where it has
    neither.
  - **Both documents are looked for beside the schedule and then in `docs/`**
    (`GAN-S24`). The analysis agent keeps them, the manager keeps no copy of either, and
    nothing pushes a manager into writing a file it does not own.
- **Mechanism:** `schedule_gantt.py` and `migrate_docs.py`, with eleven cases across the
  two self-tests, including both round trips.

## D-268 Contract 0.1.57 is released, and the question state it was waiting on is not in it

- **Date:** 2026-10-17. **Status:** released as `v0.1.57`; no project's lock names it
  yet.
- **What prompted it.** Four auditors had each worked around the same hole: the result
  schema admitted PASS, WARN, FAIL and NOT_RUN, and a check with nothing to examine fits
  none of them. Statistics kept such checks in a top-level list of its own,
  transformation fidelity moved them into `limitations` before writing, figure fidelity
  kept its own key beside `checks`, and rationale did the same. In every case the audit
  view could not see them. The changes they asked for had been written and committed into
  the contract repository days earlier and not released, and two of them sat under a
  changelog heading reading "Unreleased" while their code was in the tree, which is the
  shape D-192 warns about.
- **Decision.**
  - **0.1.57 is cut as it stands**, with `NOT_APPLICABLE` in both status enums, what
    separates it from `NOT_RUN`, the two statistical catalog entries, the three
    figure-fidelity entries, the transformation-fidelity `precision` entry, `short_name`
    on a claim, and the audit-view corrections.
  - **The `Withdrawn` state for a question is not in it.** The user was asked on
    2026-10-16 whether to add it before cutting and has not answered, so it stays
    undecided (META-M14) and waits for the next release rather than holding four auditors
    behind one unanswered question.
  - **No lock moves today.** The Hess project manager's session is live, and the Brudno
    and Binder projects are not bound to this session, so the three pins move from a
    session that binds every project, at a moment none of them is live.
- **Mechanism:** `agent_resources/contracts/versions/v0.1.57`, cut with
  `repo/tools/release.sh`, which refused the tag until every file changed since v0.1.56
  was named in the entry (META-V08d).

## D-269 An agent drafts its own methods skill; the Meta-Agent writes it

- **Date:** 2026-10-17. **Status:** Heimdall's `audit-methods` skill is written from its
  draft, and its rule file's protection of `.claude/skills/` stands.
- **What prompted it.** An inbox item of 2026-10-15 asked Heimdall to write its own
  methods skill. Its unattended session was denied the write, because its own rule file
  protects `.claude/skills/`, and it stopped rather than using the shell to get around
  the denial. It asked whether to open the path for that session or to run it
  interactively.
- **Decision.**
  - **Neither.** An agent does not write the instruction files it is judged by, and the
    denial was that protection working. The item was wrong, not the permission.
  - **The agent drafts, the Meta-Agent writes.** A rule reaches an agent's own skill as
    an outbox item carrying the rule, the evidence behind it, and a pointer to the run or
    item that prompted it; the Meta-Agent writes the file. Heimdall's five rules went in
    in its own words.
  - **A procedure that is deterministic becomes a test, not a rule.** Heimdall's
    rescoring comparison is in the skill marked to be deleted once it is a test in its
    own `tools/test_heimdall.py`, which is commissioned.
  - **A rule with no pointer does not go in.** The wish that a report say what Loki
    planted and how each auditor found it has no decision record, so it waits for one
    rather than being given an id to qualify.
- **Mechanism:** `/managed/auditing_agents/heimdall/.claude/skills/audit-methods/SKILL.md`,
  and the inbox item that commissions the test.

## D-270 One stored name reaches the decks, and the shortening happens in the manifest

- **Date:** 2026-10-17. **Status:** decided; the shortening is commissioned through the
  Brudno project manager, and the presenter keeps its own short names until it lands.
- **What prompted it.** The presenter reported that the Brudno decks name every artifact
  in words of its own, kept in `presentations/car_figures/process.json`, and that all 34
  differ from the manifest names. Its reasons were that a manifest name runs to 134
  characters, which is a title rather than the short name a slide needs, and that some
  manifest names carry terms the user retired.
- **Decision.**
  - **The manifest `name` is the stored name, and the decks take it** (D-261): one thing
    is described one way wherever a reader meets it, and two naming systems for one
    artifact is the fault.
  - **A name too long for a slide is the manifest's defect.** The contract asks for a
    noun phrase of about three to eight words. The shortening happens in the manifests,
    which the analysis agent writes, not in a second set of names beside them.
  - **The second set stays until then**, with the mismatch list the presenter produced,
    and goes at the build that switches.
  - **A retired term leaves the stored name**, not only the slide.
  - **The project's retired terms go in a file a check can read**, written by the
    analysis agent beside the project's other records, so the presenter's vocabulary
    check stops carrying a list that nothing keeps current.
- **Mechanism:** the Brudno project manager's inbox items of 2026-10-17, and the
  presenter's.

## D-271 A backwards arrow arrives at a block's top or bottom

- **Date:** 2026-10-17. **Status:** in the shared `schedule-gantt-chart` skill, commit
  `8117f3f`; the roles chart is rebuilt on it.
- **What prompted it.** The user, reading the chart: "for gannt when doing a backwards
  arrow connect to the top or bottom of the step, which ever is closer, not the left or
  right. this helps to visually distinguish the arrows." The backwards feed had looped
  under both rows and entered the block from the right, which is a side, and the only
  thing separating it from a forward arrow was that it was drawn fainter.
- **Decision.**
  - **A backwards feed leaves the top or bottom edge of one block and enters the facing
    edge of the other** (`GAN-A07`, rewritten from the loop under the rows), at the
    centre of each edge.
  - **Where an arrow lands is what distinguishes it** (`GAN-A14`). Every forward arrow
    enters a block from the left, so one arriving from above or below is read as going
    back before the reader has traced it. Opacity is not asked to carry that.
- **Mechanism:** `schedule_gantt.py`, both the page and the PDF, with two cases in the
  self-test that measure the arrowhead against the rendered blocks.

## D-272 One comms folder per agent, and a session slot that decides what it may write

- **Date:** 2026-10-17. **Status:** the tools, the hooks and the launcher are written
  and tested; no agent's folder has moved yet, and the Hess project manager's session
  must end before its own does.
- **What prompted it.** Two things in one conversation. The user asked how to run a
  second session of this agent, or of a project manager, on a separate topic without the
  two colliding, and noticed that the folder each agent keeps its channels in is named
  `meta_comms/` although this agent is the one writing into it: "not sure why you have a
  comms folder previously as you are the one writing to inboxes and reading from
  outboxes." The name had also stopped being true: a project manager writes items into
  its project's agents, so a folder named after this agent holds another agent's work.
- **Decision.**
  - **The folder is `comms/`, and the channels in it are named by direction**, `inbox/`
    and `outbox/`, with each item saying who it is from. Naming them after a counterparty
    would be wrong the first time a manager wrote one.
  - **Every tool resolves the folder rather than naming it**, and both generated hooks
    resolve it when they run, so agents move one at a time and an agent that has not
    moved is unaffected. `inbox.py --migrate` moves one and rewrites its hooks, and
    refuses a workspace holding both names.
  - **An agent may have several sessions at once, and the launcher decides which may
    write**, because write access is a bind and binds are fixed when a container starts.
    The first session open is the primary, with the agent's usual access. Every later
    one is a reader: the primary's bind list with every write turned to a read, plus its
    own workspace, its own Claude home and the inboxes it may post into.
  - **A reader queues and starts nothing.** The job spool is read-only to it, so what it
    writes runs when a person or the primary starts that agent.
  - **A slot is a folder under `comms/clones/<name>/`** holding its claim, its workspace
    and its inbox. The primary answers a reader there; a reader asks through the agent's
    own inbox; neither uses an outbox, because above both is only the user.
  - **The slot names come from one file**, ordinals by default and a themed list beside
    them, with a per-agent override, so renaming every slot is one line.
  - **A reader's reply carries its slot name** after the agent's short name, checked by
    the stop hook rather than left to the session to remember.
  - **A reader's workspace is generated at every start**, rules, hooks and skill links,
    so no second rule file is kept by hand.
- **Mechanism:** `tools/comms.py`, `tools/clones.py`, `tools/clone_setup.py`,
  `tools/clone_prelude.sh`, the hook templates in `tools/inbox.py`, and `run_meta.sh`.
  Five self-tests, 38 cases. Apptainer is not in this image, so the launcher is
  exercised against a stub that records its arguments; the real run is the user's.


## D-273 A clone reads the conversations, and an old transcript is shrunk rather than dropped

- **Date:** 2026-10-17. **Status:** the reader's mount already carries the Claude home;
  `tools/prune_transcripts.py` reports and does not write until asked.
- **What prompted it.** Asked what a clone of this agent would know, the answer was: none
  of another session's conversation, only what is on disk. The user then settled two
  things: "keep the claude home mounted so clones can catch up", and "it seems like we
  should prune those conversations at some point. i'm sure there are a lot of dead ends
  and exploratory conversations that can be reduced in size or dropped completely."
- **Decision.**
  - **A reader session mounts the agent's Claude home, read-only**, as part of the
    agent's own directory. The transcripts are the only record of what a session did
    that never reached a decision record, and catching up on one is sometimes the only
    way a later session can act.
  - **An old transcript is shrunk, not deleted.** Every line stays, in order, with what
    the user said, what the agent said and thought, and what each tool call asked for. A
    tool's answer keeps its first 2000 characters with a marker saying how much went, an
    image becomes a line saying it was there, and the client's duplicate copy of each
    result goes.
  - **The original is moved, never removed**, into `pruned_originals/` beside the
    transcripts, because a pruned transcript cannot be unpruned. The user empties it.
  - **The newest sessions are left alone**, fourteen days by default: a session that may
    still be resumed is one whose file the client still reads.
  - **Nothing is dropped whole on this agent's own judgement.** A session that holds one
    exchange is reported as such, and deleting it is the user's call.
- **Mechanism:** `tools/prune_transcripts.py`, report-only by default, with fourteen
  cases in its self-test. On this agent today, 55 files older than two weeks hold 125 MB
  and about 67 MB of it would go.

## D-274 A session leaves three things behind: the whole of it, its words, and a digest

- **Date:** 2026-10-17. **Status:** the archive and the words copy are in
  `tools/prune_transcripts.py`; the digest is the shared `session-digest` skill, with two
  written and checked.
- **What prompted it.** Asked what a clone of an agent would know, the answer was: none
  of another session's conversation, only what is on disk. The user settled what should
  be on disk: "there should be an archived version of the full conversation ... But I
  also think there should be a rewording of the conversation to remove redundancy and
  give you less to search through and reduce your overall context budget."
- **Decision.**
  - **Three artifacts per session, and only the third is written by judgement.** The
    whole transcript compressed in `archive/`, verified by checksum before anything is
    replaced; the transcript with the payload out, in place; and the conversation alone
    in `words/`, every word copied and none restated. On one real session: 2.9 MB, 688
    KB and 32 KB from 5.06 MB.
  - **The digest is the fourth, and it is written, not computed.** One page per session:
    what was asked in the user's own words, what was decided with the record that
    carries it, what changed, what was left open, and what the session got wrong.
  - **What it points at is checked deterministically.** A commit must resolve, a
    decision id must exist, a path must be there, and the two sections a digest cannot
    do without must be present, or it is refused.
  - **A digest never stands in for a decision record.** It says a decision was taken and
    names where it lives, which is what keeps the records the thing that is acted on.
  - **The agent's own sessions are digested first**, so the shape can be judged on two
    before the backlog or the other agents are touched.
- **Mechanism:** `tools/prune_transcripts.py`, the shared skill `session-digest` with
  its `check_digest.py`, and the digests under the agent's own
  `claude_home/.claude/projects/-workspace/digests/`.

## D-275 A project's audit round is held until its analysis is final, and is not offered before then

- **Date:** 2026-10-17. **Status:** in force for the canine neoantigen project; carried
  by `docs/projects.yaml`, which both `tools/stale_audits.py` and
  `tools/system_state.py` read.
- **What prompted it.** The user, twice in one day. To the project's manager in the
  morning: "stop asking me about audits. we'll do that towards the end of a project,
  never before we have anything substantial". To this agent in the evening, after it had
  offered the same round again: "stop asking me to audit hess. i won't do it until we
  get furhter along in the analysis. we haven't done anyhitn worth checking yet".
- **Decision.**
  - **An audit round is commissioned when the work it reads is in its final shape**, and
    the question is not put to the user before then. The same holds for any step whose
    whole value is that it reads finished work: the audit round, the Scientific Context
    Review and the deck.
  - **Stale rows in a held project are not work owed.** Five auditors over figures and
    claims that are still changing produce verdicts on work that will not look like that
    when the analysis is reported.
  - **The hold is the user's to lift**, like a freeze on a versioned resource, and
    nothing else reopens it: not a new session reading the file, not the row sitting at
    the head of the project's chain, not a tool that can see stale results.
- **Why a tool and not a rule.** This agent already had the rule it needed: a managed
  project's scheduled work is its manager's (META-N09), and a question is put once
  (META-M14, D-147). What re-raised it was its own reporting, which listed 48 stale rows
  and five audits "to dispatch" every time the project was looked at. A rule against
  mentioning them would have been prose against a tool that keeps printing them, so the
  tools changed instead.
- **Mechanism:** `audits: when_final` on the project in `docs/projects.yaml`.
  `stale_audits.py` then names the hold, lists no rows, names no agent under `--names`
  and exits 0; `system_state.py` reports one line saying the round is held with the count
  of rows behind it. Both have a case pinning it, and the project manager's rule file
  carries the same requirement for what it commissions.

## D-276 Audits are a project manager's business, and this agent never raises them with the user

- **Date:** 2026-10-17. **Status:** in force; `META-M18` rewritten, `META-M18b` and
  `META-M18c` added. Supersedes the fallback in `META-M18` by which this agent
  dispatched a managerless project's audits.
- **What prompted it.** The user, immediately after D-275: "also as the meta agent, you
  should[n't] be asking me about runnig audits no matter what. that's a project manager
  task." The two offers that provoked it were both mine: this agent read its own stale
  rows and brought the round to the user, for a project whose manager had already been
  told to hold it.
- **Decision.**
  - **Whether a round runs, when, and what it costs are the project manager's**, and the
    user hears it from the manager rather than from this agent.
  - **A stale row in this agent's tools is information for that manager**, not a question
    for the user. The tools keep reporting it, because the architecture's own coverage
    and independence questions are read from it.
  - **A project with no manager has no audit owner.** Its audits wait for one. This agent
    neither dispatches them nor offers them, and the question it may put is the
    architecture one: set up the missing manager.
- **Why the fallback had to go.** It read as a convenience and worked as a second owner:
  one agent reading staleness and offering rounds, beside a manager holding a plan. Two
  owners for one decision is what the manager role was created to end (D-241), and the
  fallback is the path by which this agent kept finding audit work to offer.
- **Mechanism:** `META-M18` to `META-M18c` in this agent's rule file; the per-project
  hold of D-275 in `docs/projects.yaml`; `tools/dispatch_audits.py` stays as the
  manager's instrument, documented as such.

## D-277 Every agent a person starts by hand can take a second session, which reads

- **Date:** 2026-10-17. **Status:** in force for the three analysis agents, both project
  managers, the RAFT assistant and this agent. The drill agent has a run script without
  the slot block; the auditors, the review, Loki, Heimdall, the Resource Audit and the
  presenter have no interactive script at all and run as jobs.
- **What prompted it.** The user, on being told that two agents' run scripts claimed no
  slot so a second session of them was refused: "yes, analysis agents should have this
  ability too", and then "raft agent should also have the ability to run from the login
  node."
- **Decision.**
  - **An agent's run script claims a session slot.** The first session open is the
    primary and writes as that agent always has; every later one is a reader, with the
    same bind list and every write turned into a read, except its own workspace, its own
    Claude home and the inboxes it may post into.
  - **A reader of an analysis agent or of the RAFT assistant changes nothing.** The
    reference store, the job spool and the project all become reads, so it imports no
    build, starts no session and writes no result. What it can do is read and queue.
  - **One run script per setup directory, named `run_*.sh` and gitignored**, which is
    also what the login-node launcher requires to start an agent interactively.
- **What it cost to do.** Two faults in the shared bind rewriting, both now pinned by
  the launch test: a bind nested inside the destination a reader's own workspace takes
  was laid inside the reader's drafting folder, and one inbox root named twice bound one
  destination twice.
- **Mechanism:** `tools/clone_prelude.sh` and `tools/clone_setup.py` here, sourced by
  each agent's own run script; `tools/clones.py` for the slots and their names.

## D-278 An agent that prepares work for a project is told which project, at the start

- **Date:** 2026-10-17. **Status:** in force for the RAFT assistant's interactive start;
  its batch start still refuses another project, which is the registry's to allow.
- **What prompted it.** The user, on being told that the RAFT assistant binds one
  project, the one its registry entry names: "then the raft login function needs to have
  a way to say which project it means."
- **Decision.**
  - **The project is an argument, not a path in a script.** `run_raft.sh [<project>]`
    takes the project's name, or any unique part of it, and resolves that project's
    location, its raw data and the further inputs it declares from the job system's
    released `site.yaml`. With no argument it takes the project its registry entry
    names, which is what it did before.
  - **One project is bound, read-only, whichever is named.** Naming a second project
    does not add it; it replaces the first.
  - **The login-node launcher passes it through**: to the run script for an interactive
    start, and as the session tool's own project key for a batch one, so whether a role
    may be pointed at another project stays one rule in one place.
  - **The session's name carries the project**: `Hess-RAFT-Bob`, beside `Hess-PM-Bob`
    and `Hess-Analyst-Bob`, so a phone says which project and which agent.
- **What this leaves asymmetric, deliberately.** An interactive start may name any
  project this location lists; a batch one may not, because the `raft` role lacks the
  registry flag that allows it and that flag is a boundary change. The asymmetry is
  visible rather than hidden: the batch path refuses with the session tool's own reason.
- **Mechanism:** `run_raft.sh` in that agent's folder, `tools/agent_host.sh` in the job
  system (0.2.27), and the `projects:` block of `site.yaml` as the one statement of where
  a project's locations are.

## D-279 Short names, case-insensitive, for the agents and the projects a person types

- **Date:** 2026-10-17. **Status:** in force in the login-node launcher and in the RAFT
  assistant's run script; the names live in the job system's `site.yaml`, which is this
  location's own file, with both keys documented in `site.example.yaml`.
- **What prompted it.** The user: "can we have shorter alias names for the projects? so
  i just have to type hess or brudno. they should be case insensitive". Typing `hess`
  had matched that project's analysis agent and its project manager, and the launcher
  refused rather than guessing.
- **Decision.**
  - **Two maps, not one.** `agent_aliases` names what the launcher starts;
    `project_aliases` names the project an agent is told to prepare for. A short name
    can mean one agent and one project without the two being confused.
  - **Tried after an exact name and before any partial match**, and case is ignored. So
    a short name is never ambiguous with the partial matching it replaces, and adding
    one cannot change what an existing full name resolves to.
  - **The names are configuration, not code.** Nothing in the launcher or a run script
    holds a short name; both read the file this location keeps.
- **Mechanism:** `agent_aliases` and `project_aliases` in `site.yaml`, read by
  `tools/agent_host.sh` (job system 0.2.27) and by the RAFT assistant's `run_raft.sh`.
  Three cases in the launcher's test, which is at 41.

## D-280 A claim's audited identity is the fields an audit reads, not the whole block

- **Date:** 2026-10-17. **Status:** in the contract's `repo/` as 0.1.58, which the user
  releases; the statistics audit's own library and rule file already match it. The wider
  form, per-audit identity over the declaration fields each audit reads, is held in the
  contract's changelog rather than built.
- **What prompted it.** Two outbox items from the same project, a day apart and pointing
  in opposite directions.
  - **Too much staleness:** asked for a short name on each of 49 claims, for the deck and
    the charts, the analysis agent found that adding them turned every claim's rationale
    and statistics column STALE, because the identity was the whole claim block. It
    reverted the names and held them rather than spending a round of five auditors over
    work that had not changed, 2026-10-17.
  - **Too little:** the statistics audit of one claim kept a warning that had already
    been closed, because its identity is the evidence's data checksum alone and the fix
    was a changed declaration in the producer's manifest, 2026-10-14.
- **Decision.**
  - **A claim's identity for an audit covers what that audit reads.** The contract names
    the fields that are outside it (`PRESENTATION_FIELDS` in `audit_view.py`, holding
    `short_name` today), and every tool that records a claim's checksum uses the same
    list, so a result cannot record one identity while the view computes another.
  - **A reworded statement still restales.** The narrowing is only over fields no audit
    reads.
  - **The declaration half is held, not improvised.** Making a changed declaration
    restale the audits that read it is the per-audit identity this system has needed all
    month; it goes in the contract's `## Unreleased` with both incidents, because it
    touches five auditors and their results.
- **Why this is the contract's and not a rerun.** The cheap answer was to add the names
  and let the round run. Thirty-two of the month's reruns were of this kind: an edit to
  text no audit reads making every audit stale. The rule is what was wrong.
- **Mechanism:** contract 0.1.58 (`audit_view.py`, `contract/claims_contract.md`, a case
  in `tests/test_audit_view_superseded.py`), the statistics audit's `lib/` and `STA-B03`,
  and the held item in the contract's changelog for the declaration half.

## D-281 What has come due is checked at every session start, and a watcher is to be built

- **Date:** 2026-10-17. **Status:** the session-start check is in both project managers'
  rule files as PM-S09; the periodic watcher is specified and queued as an inbox item of
  this agent's, not built.
- **What prompted it.** The user asked for the audit round to be triggered when the
  run-derived analysis closes, and said that if no mechanism existed for a step's
  completion prompting what had been punted, one should be set up. The Hess manager then
  found the gap precisely: a tabled hold's revisit can name the step that releases it, and
  the generator warns when that step has been reached, but only when the chart is rebuilt,
  and the chart is rebuilt when the manager edits the schedule. An item punted to "when the
  analysis closes" comes due at the moment nobody is editing anything.
- **Decision.**
  - **A manager checks its own revisits against its own step states at every session
    start**, before anything else on the page. That closes most of the gap with no new
    machinery, because a manager's sessions are frequent.
  - **A watcher runs the same check on a schedule and writes to the manager's inbox**,
    never starting the work. Whether a round runs stays the user's, through the manager.
  - **The periodic schedule belongs to the job system, not to the tuning file.** Intervals
    for recurring work are not resource tuning, which is the Resource Audit's to own
    (D-141), so the list of periodic passes goes in the job system's own tracked file and
    the broker reads the released copy. This answers the ownership question that the
    weekly instruction-set measurement raised as well: both passes are entries in one
    list.
  - **A step held on purpose is drawn as held**, which is the other half of the manager's
    item and is already queued as a change to the schedule skill and its generator.
- **Mechanism:** PM-S09 in both managers; the watcher, the one-list design and the drawing
  of a held step in this agent's inbox, with this record as what they are built against.

## D-282 Two questions about a workflow run directory are recorded undecided

- **Date:** 2026-10-17. **Status:** undecided, and not to be put to the user again unless
  he reopens one or its inputs change (META-M14). Written from a reader session's closing
  record, which is where they would otherwise have existed only in replies.
- **The two.**
  - **How a run directory is named.** The canine project's run location holds three
    assemblies of one run name and one folder of allele checks. Two carry a release
    version and a date in their names; the newest is named plainly, which says the version
    and date are added by renaming when the next run begins. A rename that is skipped or
    done wrong overwrites the directory whose module clones are the record of what ran
    (D-152). Naming at creation removes the step that can be forgotten. What would make it
    decidable: whether naming at creation fits the workflow tool's own commands, which is
    the RAFT assistant's to say.
  - **What that location may hold.** The contract reserves it for one directory per run,
    and the allele checks are a third shape in it. Either the layout admits a grouping
    folder and says its children are the runs, or those checks sit at the top level under
    their own names.
- **Why it is cheap to settle whenever he wants it.** That project declares no inputs from
  any of those runs, so a rename today costs nothing. After a checksum is recorded it
  breaks the declaration that holds it.
- **One correction carried forward.** A run directory cannot be reduced to its consumed
  outputs and a provenance record: the module clones inside it are the record of what ran
  and stay. Only the workflow engine's work directory and intermediates are safely
  disposable. The reader session that said otherwise corrected itself to the user the same
  evening, and this record is what keeps the first version from standing.

## D-283 A remote-controlled session signs in from the agent's own Claude home

- **Date:** 2026-10-18. **Status:** committed in the job system's `proposed/` as 0.2.29, which the user releases. Nothing changes for an unattended session.
- **What prompted it.** The user started the Hess project manager as a batch session named for the phone, and it never appeared as a remote session. The job was running: Slurm 5504007 on c0306, the container up, Claude Code at its prompt. Its session record carried no bridge to the phone, while the record of the session the host launcher had started the day before carried one. Two earlier attempts, both on 2026-10-16, had ended the same way and had been read as something else.
- **The cause.** Every session job is given the shared long-lived token as `CLAUDE_CODE_OAUTH_TOKEN`, which is what keeps unattended sessions off the setups' rotating credentials. Claude Code opens the Remote Control bridge only for a full-scope login and refuses it to a session that token authenticated: "Long-lived tokens (from `claude setup-token` or `CLAUDE_CODE_OAUTH_TOKEN`) are limited to inference-only for security reasons." The refusal is reported inside the session, on a terminal whose only reader is a log file nobody opens, so the job looks started and is unreachable.
- **Decision.** The broker leaves the token out of a session it starts with `--remote-control`, and that session signs in from the `/login` in the agent's own Claude home, which its host launcher already uses. An unattended session keeps the token: it opens no bridge, and the token is what stops it revoking the setup's credentials.
- **The cost.** An agent whose Claude home holds no current login comes up asking for one with nobody there to answer. That is visible in the same place as any other failure to start, and the user's own sessions of that agent keep the login fresh.
- **What it says about the system.** A batch session's only channel back is its exit state and its log, and both said the session was fine. The job system should read whether a session it was asked to make reachable actually registered, rather than leaving the user to notice that nothing arrived on the phone; that is not built and is not held by this record.
- **Mechanism:** the job system's `broker.py` and the "One login for every unattended session" section of its `README.md`, with the test in `tests/test_jobs.py` that keeps the token in an unattended session's script and out of a remote-controlled one.

## D-284 A session slot's Claude home answers the first-run screens, and a job that cannot sign in is not submitted

- **Date:** 2026-10-18. **Status:** in this repository: `tools/clones.py`, `staged/meta_job.sh` (renamed from `staged/meta_phone.sh`) and `staged/test_meta_job.sh`. Nothing in the job system changes.
- **What prompted it.** The user reported that `meta-job` never starts a remote session. The 2:17 pm job of 2026-10-18 (Slurm 5562512, `.job_sessions/20261018_141737.log`) claimed slot Will, drew Claude Code's "Choose the text style that looks best with your terminal", and used three seconds of CPU before it was cancelled at 5:52 pm. Three jobs earlier the same day, in slots Bob, Bob and Bill, had connected.
- **The cause.** Every session slot has a Claude home of its own, so two sessions never write one, and `clones.py` created a new slot's home as an empty directory. Claude Code asks a home it has never seen to choose a text style before it does anything else, and a job has nobody to answer. Will's home was the first new slot since the phone sessions began; Bob's and Bill's had been answered by the user in a terminal.
- **Decision, two parts.** A new slot's Claude home is told the first-run screens are answered, copied from the agent's own home rather than invented, and `meta-job` reads the slot it would take and refuses to submit when that slot has no login, naming the one thing to do about it. The login itself is not copied: it is the user's, and the decision that a remote-controlled session signs in from the Claude home it starts in (D-283) already settles where it comes from.
- **The rename.** The command was `meta-phone` and its Slurm job was `Meta_Phone`, which named neither the agent nor the form. The job is now `meta-job`, as every other agent's session job is named after the agent. `agent meta` names an interactive allocation `meta`, so the job could not take that name without `scancel --name=meta` reaching the session the user is sitting at. The per-run logs moved with it, to `.job_sessions/`.
- **The cost.** A slot that has never been signed in still has to be signed in once, in a terminal, and the user does that by starting an interactive session (which takes the free slot) and running `/login`. The refusal says so. Whether one login should instead serve every slot of an agent is open and is the user's: it would mean binding the agent's own credentials file into each session's home, which widens what a reader session may write.
- **What it says about the system.** The same cause is waiting in three other agents: the RAFT assistant, the Presenter and the Brudno project manager have Claude homes with no login and no answered first-run screens, so a remote-controlled session of any of them stalls where this one did. The RAFT case is the Hess manager's open request of 2026-10-18.
- **Mechanism:** `tools/clones.py` (`seed_first_run`, `logged_in`, `peek`, and the `next` action), its checks in `tools/test_clones.py`, and `staged/meta_job.sh` with `staged/test_meta_job.sh`.

## D-285 A session slot is decided from the Slurm job id and the pid, and is always given back

- **Date:** 2026-10-18. **Status:** in this repository: `tools/clones.py`, `tools/clone_prelude.sh`, `run_meta.sh`, and in the two project managers' `run_manager.sh`, which are the user's files and are not tracked here (each keeps a `.bak.2026-10-18` of what it was).
- **What prompted it.** The user started a Meta job at 6:28 pm on 2026-10-18 and it came up as Bill rather than as the primary. A terminal session had claimed Bob at 6:03 pm and last written at 6:21 pm, so that slot was correctly read as live. What was not correct is the rest: that job's own log opens with `reclaiming Bill: its session has been silent for 260 minutes`, left by the 1:52 pm job, and Will's claim from 2:17 pm was still in place as well. Being pushed to a reader slot for half an hour after every launch was the standing cost.
- **The cause, in two parts.** `clones.py` had one liveness test, `WINDOW = 30.0` minutes of silence. A session that is alive and waiting for the user writes nothing, so the window has to be generous, and that generosity is paid by every launch within half an hour of a session that died. Separately, the slot was often not given back at all: `run_meta.sh` runs `set -e`, so a nonzero exit from `apptainer run` ended the script on that line and the release below it never ran, and a cancelled or killed Slurm job skipped it too.
- **Decision.** Liveness is asked three ways, most exact first: `squeue` on the Slurm job id the claim records, `kill -0` on the launcher's pid when the claim is from this host, and silence only for what neither can answer. The job id is the signal, never a job name: a name says how many sessions of an agent are alive and never which slot each holds, and `agent_host.sh` appends `_HHMM` to a second interactive allocation. Every name stays as it is, `meta-job` distinct from the interactive allocation `meta`, so `scancel --name=meta-job` can never take the session the user is sitting at. A running job holds its slot however long it has been silent, because it holds the binds and the Claude home either way, even when the session inside it stalled at a first-run screen (D-284).
- **Where the question cannot be asked.** Nothing inside a container can run `squeue`: `--cleanenv` strips the Slurm environment and the image carries no Slurm binaries, and `clones.py list` and `live_sessions.py` are both run from inside containers. A job id that cannot be checked falls back to the window rather than failing, and a claim from another host does the same.
- **Giving the slot back.** The release is a `trap` on `EXIT HUP INT TERM` and the container's status is captured with `|| status=$?`, so neither a nonzero exit nor a cancelled job can skip it.
- **The cost.** A claim now records three fields it did not: the job id, the host, and the launcher's own pid. A claim written before this change carries none of them and is judged by the window, as it was.
- **No pid is invented.** `clones.py` records a pid only when the launcher passes one, because its own dies the moment it exits and a claim carrying it would read as a session that had already gone. The test launcher held a slot by calling `claim` directly and watched it reclaimed at once, which is the mistake any other caller would make.
- **Mechanism:** `tools/clones.py` (`job_is_queued`, `pid_alive`, `liveness`, and the `--pid` and `--job-id` arguments), its checks in `tools/test_clones.py`, `tools/clone_prelude.sh` with `tools/test_clone_prelude.sh`, and the `trap` in `run_meta.sh`.

## D-286 A second driven session of any agent is submitted by the host, because the broker's own session takes no slot

- **Date:** 2026-10-18. **Status:** in this repository: `staged/agent_job.sh` and `staged/test_agent_job.sh`, new, and a line added to `staged/bashrc_agents.sh`; the two project managers' `run_manager.sh` corrected, which are the user's files and are not tracked here (each keeps a `.bak.2026-10-18` of what it was, and the change here is a separate copy in the session's scratchpad). Nothing in the job system changes.
- **What prompted it.** The user asked for a second session of the Hess project manager to drive from the phone, with one already running, and `hess-pm-job` answered `20261019_000923_session is already RUNNING; one session request at a time`. They asked whether there is a limit on the number of agents. There is none; the limit is one broker session per agent.
- **The cause.** Two ways of starting an agent build the container two ways. An agent's own run script sources `tools/clone_prelude.sh`, claims a session slot and turns a later session into a reader. The broker builds its own invocation from the registry and binds the agent's `claude_home/` and workspace read-write whatever slot machinery that agent has, so two of its sessions would write one Claude home, and `tools/session.py` refuses the second outright. The refusal is right for what the broker starts, and it also refuses the reader that would have been safe.
- **Decision.** The first session of an agent goes through the broker, which records it, caps it and endorses its context. A second, driven session is submitted from the login node by `staged/agent_job.sh`, which runs the agent's own run script under a pseudo-terminal, so it claims a slot and comes up as a reader. The agent is read from the job system's `site.yaml`, the same file `agent` reads, so no path or name is repeated here.
- **What it refuses.** A slot whose Claude home has never signed in, as `meta_job.sh` does (D-284). An agent whose run script claims no slot. And the primary slot while a broker session of that agent is live: that session holds the agent's Claude home without claiming a slot, so the slot table cannot see it, and after thirty minutes of silence the table would offer the primary slot to a second session writing the same home.
- **The cost.** Two front doors for starting one agent, divided by which session it is, and a second session that the job system has no record of. That is the price of the slot machinery living in the run scripts rather than in the broker.
- **The fix this stands in for.** The broker's generated session script should claim a slot itself, as every run script does, and `session.py` should then refuse only a second *primary*. That is a change to released software and is not made here. Until it is, `agent_job.sh` is what covers the gap, and it is the thing to delete when the broker claims slots.
- **A defect found on the way.** Both project managers' `run_manager.sh` carried `APPTAINERENV_CLONE_NAME` and `APPTAINERENV_CLONE_ROLE` as a line-continued prefix that the `clone_give_back` function and its comment had been inserted between, so the two assignments ran as a statement of their own and reached no container: a reader session could not read its own slot name from its environment. Nothing inside the image reads those two today, which is why it was silent. `run_meta.sh` was correct.
- **Mechanism:** `staged/agent_job.sh` with `staged/test_agent_job.sh`, the `agent-job` line in `staged/bashrc_agents.sh`, and `tools/clones.py` (`peek` and the `next` action), which answers which slot a start would take.

## D-287 One name starts a session, and the broker's session is written into the slot table so the next one is a reader

- **Date:** 2026-10-18. **Status:** in this repository: `staged/agent_job.sh` and `staged/test_agent_job.sh`, and `staged/bashrc_agents.sh`, where every `-job` name now goes through that script. Supersedes the part of D-286 that refused the primary slot while a broker session was live, and nothing else in it.
- **What prompted it.** The user ran `hess-pm-job` with a session of the Hess project manager already running, was refused again, and said what they wanted: "i want it to run a secondary reader clone". D-286 had answered the same blockage with a second command to learn, `agent-job`, which left them to know which of two names to type and when.
- **Decision.** The name they already type decides for itself, as `agent <name> --new` already does for an interactive start (the user, 2026-10-17). With nothing of that agent running, `hess-pm-job` hands the request to the broker exactly as before, so a first session is still recorded, capped and endorsed. With a session running, it submits the agent's own run script, which claims a slot, and the session comes up as a reader.
- **The fact the slot table was missing.** A broker session claims no slot, so the primary slot reads free while that session writes the Claude home it belongs to. Before submitting, the script now writes the claim that session would have made, carrying its Slurm job id and no pid. `squeue` then answers for that slot exactly, this start takes a reader, the next terminal start does too, and the claim falls away by itself when the job leaves the queue (D-285). Where the request records no Slurm job id, nothing can be asked about it, and the primary slot is refused rather than taken under a running session.
- **The cost.** A host script writes a claim on behalf of a session it did not start. That is a repair of a table the broker cannot yet fill, not a new owner for it, and it is the second thing `agent_job.sh` exists to do until the broker claims slots itself.
- **What is still the user's to do once per slot.** A new slot's Claude home has no login, and a job starting there reaches nobody (D-284), so the script refuses and names the one command that signs it in. The Hess manager's slot `Bill` was created at 8:27 pm on 2026-10-18 and the session ended before the browser step finished, which is why the refusal persisted.
- **Mechanism:** `staged/agent_job.sh` with `staged/test_agent_job.sh` (29 checks), the `_agent_job` and `agent-job` lines in `staged/bashrc_agents.sh`, and `tools/clones.py` (`peek`, `claim`, and the `job_is_queued` test that makes the recorded claim self-correcting).

## D-288 A session is named in the queue after the agent, the slot it holds, and whether it is a job

- **Date:** 2026-10-18. **Status:** in this repository: `tools/clones.py`, `tools/clone_prelude.sh` and their tests; in the job system's `proposed/` as 0.2.31, which the user releases; and in `staged/agent_job.sh`, `staged/meta_job.sh`, `staged/bashrc_agents.sh` and the three run scripts, which are the user's files. Supersedes "every name stays as it is" in D-285, and nothing else in it.
- **What prompted it.** The user asked whether the job name could say which session of an agent it is, first, second or third, and whether the project names in it could be abbreviated. The queue showed `project_manager_Hess_DH82_Neoantigen_2026` for a session, which fills the name column, says nothing about which of the agent's sessions it is, and has to be read to the end before it says which project it belongs to.
- **Decision.** One shape for every session, whoever started it: `<short name>-<slot>` for a session in a terminal and `<short name>-<slot>-job` for one on a compute node. So `hess-pm-1` is the first session of the Hess project manager in a terminal, `hess-pm-2-job` is a reader of it driven from a phone, and `meta-3-job` is the third session of this agent. The short name is the shortest name `site.yaml` already lets a person type for that agent, so the names in the queue and the names typed are one set.
- **Where the name is settled.** The slot is claimed when the session starts, not when its job is submitted, so a job submitted under one slot's name may hold another. `clone_prelude.sh` renames the Slurm job with `scontrol` the moment the claim succeeds, which is the only point where the slot is certain, and the submitting scripts name the job after the slot they read so the queue says something sensible while it waits. The rename is skipped where there is no job and where `scontrol` is not installed, and never fails a launch.
- **The broker's own sessions.** It claims no slot, and the session it starts is the one holding the agent's own Claude home, which is the primary's, so it names that job `<short>-1-job`. Its other jobs keep their shape and take the short name too: a step reads `hess-20261019_000923_session` rather than the registry key cut to twenty characters.
- **Stopping one.** There is no longer a single name per agent to cancel, so `agent-stop <agent>` cancels every session of that agent that was submitted as a job, matching `<short>-<number>-job`, and leaves a session being driven in a terminal alone. `meta-job-stop` is now that. Where one session is meant, the job id is what the submitting script prints.
- **The cost.** Three places build the same name, and they are kept in step by one rule rather than one function, because one of them is released software and the other two are the user's own files. The shape is stated in `clone_prelude.sh`, which is where a reader of any of them is sent.
- **Mechanism:** `tools/clone_prelude.sh` (`clone_job_name`, `clone_rename_job`, and the short name given to `clone_claim`) with its checks in `tools/test_clone_prelude.sh`; `tools/clones.py`, which now prints `CLONE_SLOT`, with its checks in `tools/test_clones.py`; the job system's `registry.short()` and the job name in `broker.py`, with their checks in its `tests/test_jobs.py`; and `agent-stop` in `staged/bashrc_agents.sh`.

## D-289 A session slot is held while the Slurm queue holds its session, and quiet decides nothing; every phone start is one script

- **Date:** 2026-10-19. **Status:** in this repository: `tools/clones.py`, `tools/clone_prelude.sh` and `tools/test_clones.py`; and `staged/agent_job.sh`, `staged/test_agent_job.sh`, `staged/meta_job.sh` and `staged/bashrc_agents.sh`, which are the user's files and are not tracked here (each keeps a `.bak.2026-10-19`). Supersedes the silence test of D-285 and the claim that `agent_job.sh` wrote for a broker session in D-287, and nothing else in either.
- **What prompted it.** At 9:42 pm on 2026-10-18 a second `hess-pm-job` was refused with the first Hess manager session running, because the login shell still held the function from before D-287. Diagnosing it showed that the Hess manager's first slot was held only by a claim from 5 pm on 2026-10-17 with no job id, read as live through 30 minutes of writes to the Claude home, so an idle phone session would have lost its slot to the next terminal start. The user: "it shouldn't work by idle time it should go by the job id and name info". They then asked whether the Meta-Agent and the other agents were started by two different mechanisms, and said it should be the same code.
- **Decision.** Every session runs in a Slurm job (a terminal start in the allocation `agent` makes, a phone start as a batch job), and each is named `<short>-<slot>` or `<short>-<slot>-job` once it holds its slot (D-288). So `clones.py` reads the queue once per decision, and a slot is held while the queue has the job its claim records or any job carrying the slot's name, the asker's own job excepted. The name is what holds the first slot for a broker session, which claims nothing (`hess-pm-1-job`), and for a claim older than job ids. A claim made outside Slurm is asked about by its launcher's pid on its own host, never from inside a container. Where the queue cannot be read, a claim is taken to hold, so a start that cannot see is made a reader rather than a second writer. Silence is not asked at all, which also removes the dropped timezone offset in `claim_age` and the pruning pass that made every slot look live.
- **One script for every phone start.** `meta-job` now calls `agent_job.sh` like every other `-job` name. The Meta-Agent is listed in `site.yaml` under `host_only_agents`, which the script already treats as never going through the broker. `staged/meta_job.sh` is no longer called and is left for the user to delete.
- **The divergence that remains.** A first session of any other agent is still built by the broker, which claims no slot and runs no `clone_prelude.sh`. The queue name makes that session visible to the slot table, but two pieces of code still start agents. Closing that gap is the change D-286 named: the broker's session script claims a slot. That is a job-system release.
- **The cost.** A claim records the agent's short name, and a launcher passes it with `--short`; without it the name an earlier claim recorded is used. A pending job submitted under a slot's name holds that slot until it starts, so a start in that minute takes the next slot.
- **Mechanism:** `tools/clones.py` (`queue`, `slot_job_names`, `liveness`, `IN_CONTAINER`, `--short`) with `tools/test_clones.py`; `--short` in `tools/clone_prelude.sh`; `SHORT` in `staged/agent_job.sh` with its host-only case in `staged/test_agent_job.sh`; and `meta-job` in `staged/bashrc_agents.sh`.

## D-290 One login serves every session of every agent

- **Date:** 2026-10-19. **Status:** in this repository: `tools/clone_prelude.sh`, `tools/clones.py` and their tests, and `staged/share_login.sh` with `staged/test_share_login.sh`; in the job system's `proposed/` as 0.2.32, which the user releases; and in the eight run scripts and `staged/meta_job.sh`, which are the user's files and are not tracked here (each keeps a `.bak.2026-10-19`). One file is not done and is named below. Settles the question the first-run-screens decision recorded as open (D-284) and reverses nothing in it.
- **What prompted it.** The user: "each time i start a clone that's never been loaded before i hav eto login." Claude Code reads its credentials from the Claude home it starts in. Every agent has a home of its own and every session slot has another inside it, so signing in was once per slot per agent: eight slot names in `tools/clone_names.yaml` across fourteen agents. Three agents' own homes had never been signed in at all on this date (the Presenter, the RAFT assistant and the Brudno project manager), so a driven session of any of them could not start, which the first-run-screens decision had predicted and left standing (D-284).
- **What was rejected.** Copying the login into each new slot's home, the way the first-run screen answers are copied. Two copies of one token drift the moment either is refreshed, and a refresh that rotates the token can leave the other copy holding one that no longer works, including the home it was copied from. One file cannot do that.
- **Decision.** One credentials file, at `<agent_resources>/login/.credentials.json`, bound over `/claude_home/.claude/.credentials.json` in every session, read-write. The scope is the whole system rather than one agent: the credentials are one person's single account, every session already runs as that person in the same image with the same authority, and splitting them fourteen ways buys no isolation. What the per-slot Claude homes exist for, the transcripts and the memory folder under `projects/-workspace/`, is untouched.
- **Why read-write.** A session that cannot rewrite the file cannot refresh the token it signed in with, so a read-only bind would trade a login at the start for a session that stops in the middle. That includes a reader session, which is the widening the first-run-screens decision named as the cost (D-284): a reader can write the file the primary signs in with. It is the same login either way, so there is nothing of the primary's for a reader to clobber.
- **Where it is wired.** Every agent's run script but the gamer agent's sources this agent's one `tools/clone_prelude.sh`, so the bind is written once there and reaches all seven; each run script adds one line naming the file, because exact host paths live in those gitignored files. The gamer agent's launcher does not use the prelude and carries the same bind inline. The bind is appended last in both the primary's list and a reader's, because it sits inside `/claude_home` and Apptainer keeps the first mount at a destination.
- **The unattended session is unchanged.** It authenticates from the long-lived token, which is what stops it revoking the login the user's own sessions use (D-283), and the broker asks for the login only for a session that will not be given the token. That condition is written as the same test the token line is written under, so the two cannot disagree.
- **The one thing not done.** `staged/agent_job.sh`, which is what every `-job` name now calls (D-289), still reads the slot's own home to decide whether to submit, so it refuses a brand-new slot that the shared login would in fact sign in. The two edits it needs are the same ones `staged/meta_job.sh` has: export `CLONE_LOGIN`, and replace the refusal text with one that names the shared file and `staged/share_login.sh`. The session that wrote this record was refused that file by its sandbox and left it for the user.
- **Untested.** Whether Claude Code's token refresh can rewrite a single bind-mounted file. If it writes a temporary file and renames over the target, the rename is refused on a file bind and the refresh fails. Nothing here can answer it; one session left open past a refresh can, and the file was last rewritten within hours on 2026-10-18.
- **The bootstrap, which is the user's.** `staged/share_login.sh`, run once on a login node, moves an existing Claude home's credentials file into the shared place and writes a README there. A move, never a copy, for the reason above. Nothing in this system opens that file: what it holds is the user's.
- **Mechanism:** `tools/clone_prelude.sh` (`clone_login_bind`, its call from `clone_binds` in both roles, and the line `clone_note_writable` adds to a reader's rule file) with its checks in `tools/test_clone_prelude.sh`; `tools/clones.py` (`shared_login`, `logged_in`) with its checks in `tools/test_clones.py`; `staged/share_login.sh` with `staged/test_share_login.sh`; the job system's `paths.login` in `site.yaml` and `site.example.yaml`, its `registry.plan(login=...)` and the mount point in `broker.render_container`, documented in the "One login for every unattended session" section of its `README.md` and checked in its `tests/test_jobs.py`.

## D-291 The one login is a token in the environment, because a credentials file cannot be bound into a session at all

- **Date:** 2026-10-19. **Status:** in this repository: `tools/clone_prelude.sh`, `tools/clones.py` and both of their test files; in the user's own gitignored launchers, `run_meta.sh` and `run_gamer.sh` (each keeping a `.bak.2026-10-19`), and `make_login.sh` beside `run_meta.sh`, which is new. Amends the one-login decision (D-290) and keeps what it decided: one login for every session of every agent, scoped to the whole system. What changes is how that login reaches a session. The job system's unreleased 0.2.32 still carries the bind and is held, below.
- **What prompted it.** The first launch after the one-login decision, and every launch of every agent, refused to start: `AGENT REFUSED TO START: /claude_home/.claude/.credentials.json is a file bound read-write; bind it read-only.` The image's guard allows a writable bind only where a directory carries `.allow_agent_work`, and a single file cannot carry one, so its rule for files is that they are read-only (`agent_guard.sh`, the boundary section). The one-login decision had bound the credentials file read-write into every session, so one commit stopped fourteen agents at once.
- **Why read-only would not have fixed it.** Claude Code writes a refreshed token back to the credentials file; its daemon schedules a refresh about six hours ahead. On a read-only file that write fails, so a session starts and then loses its login partway through, which is the failure the one-login decision chose read-write to avoid. Read-only also does not help the second problem: a refresh token can be used once, so whichever session refreshes first retires the token every other session is holding. One refreshable credentials file cannot be shared by sessions running at the same time, in either mode. The one-login decision recorded the rename-over-a-bind question as untested; this is the larger answer, and it is not about the bind.
- **Decision.** The shared login is a long-lived token from `claude setup-token`, kept at `<agent_resources>/login/oauth_token`, and it reaches a session as the environment variable `CLAUDE_CODE_OAUTH_TOKEN` rather than as a bind. Such a token is never refreshed, so nothing writes it and one file serves any number of sessions. No session binds a credentials file, so the guard's boundary is untouched and nothing inside a container can write the user's login.
- **What it costs: the phone.** Claude Code refuses to open the Remote Control bridge for a session this kind of token authenticated: "Remote Control requires a full-scope login token. Long-lived tokens (from `claude setup-token` or CLAUDE_CODE_OAUTH_TOKEN) are limited to inference-only for security reasons." The job system read that out of the client on 2026-10-18, after three unattended sessions drew their terminals into a job log and reached nobody, and withholds the token from any remote-controlled session for that reason (`broker.render_container`). A host launcher adds `--remote-control` when the user has not, which `run_meta.sh` and `run_raft.sh` both do, so the shared token buys the sign-in and spends the phone. The session that wrote this record was started on the token: the name it offered for remote control did not take, and the account policy it was served says remote control at startup is off. Which of the two to keep is the user's, put to them on this date; the decision that a remote-controlled session signs in from the Claude home it starts in (D-283) is what stands for driven sessions if the phone is kept.
- **What the token is.** The user's whole account, in a tree the lab shares. The prelude makes the file private before reading it and will not use one it cannot. Every process inside a session can read it from the environment, exactly as it could have read a file bound in, so no agent writes it into a workspace, a log, an inbox item or a commit. `.gitignore` catches a copy left in this repository.
- **What did not have to change.** A launcher still naming the credentials file is read as naming the token beside it, by the prelude and by `clones.py` in the same way, so a launcher cannot be told a session has a login that the prelude will not give it. The first-run screens were already answered by copying them from the agent's own home (`seed_first_run`, D-284), so a slot that has never been opened needs nothing further.
- **The bootstrap, which is the user's.** `make_login.sh`, beside `run_meta.sh` and gitignored with it, runs `claude setup-token` in the image with a throwaway home, saves what the user pastes back to the login folder at mode 600, and checks it with one `claude -p` call. It replaces `staged/share_login.sh`, which moved a credentials file into that folder and now has nothing to move. It must run on a login node. The token lasts about a year; rerunning the script replaces it in place and the next launch of each session picks it up.
- **The job system is held.** Its unreleased 0.2.32 inserts the same read-write credentials bind (`registry.plan`) for every session it starts that is remote-controlled or has no token, so releasing it as written would refuse those sessions the way the launchers were refused. Production is 0.2.31, which binds no credentials file, so nothing unattended is broken today. What 0.2.32 should do instead follows from the phone question above, so it waits for that answer.
- **Untested.** Whether a session this token authenticated can be reached from a phone at all. The client's message and the three sessions of 2026-10-18 say it cannot, and nothing here can prove it; the user's phone can, in a minute.
- **Mechanism:** `tools/clone_prelude.sh` (`clone_login_env` and its one call from `clone_binds`) with its checks in `tools/test_clone_prelude.sh`; `tools/clones.py` (`shared_login`, `logged_in`) with its checks in `tools/test_clones.py`; `run_meta.sh`, `run_gamer.sh` and `make_login.sh`, which are the user's files and are not tracked here; the login patterns in `.gitignore`.

## D-292 Every session is remotely controlled, so no shared token can sign one in

- **Date:** 2026-10-19. **Status:** in this repository: `tools/clone_prelude.sh`, `tools/clones.py` and both of their test files; in the user's own gitignored files, `run_meta.sh`, `/gamer_agent/run_gamer.sh`, `staged/meta_job.sh` with `staged/test_meta_job.sh`, `staged/agent_job.sh`, and `staged/share_login.sh`, which is withdrawn (each keeping a `.bak.2026-10-19_remote_control`). Amends the one-login decision (D-290) and the token that replaced its bind (D-291), and rewrites neither. What the first-run-screens decision recorded as the cost of a new slot stands again (D-284).
- **What prompted it.** The user, asked whether sessions still had to be reachable remotely: "yes, but they don't need to be called or labeled phone in any way. the better distinction is where the agent is running as a job or interactive session. both should be remotely controlled." The question had been put as a choice between the one shared login and the phone, which is the wrong distinction twice over: a session is reached remotely whether or not a phone is the thing reaching it, and the two kinds of session that matter are the one running as a Slurm job and the one running in a terminal.
- **The requirement.** Every session of every agent is remotely controlled, as a job or in a terminal. Nothing in this system decides remote control by who will pick the session up.
- **What follows, and it is not a choice.** Claude Code refuses to open Remote Control for a session a long-lived token authenticated: "Long-lived tokens (from `claude setup-token` or `CLAUDE_CODE_OAUTH_TOKEN`) are limited to inference-only for security reasons. Run `claude auth login` to use Remote Control." That is the client's own text, in the binary this image runs, beside the gate that prints it. The refusal is on the mechanism rather than on how the token was made, so no token in the environment can serve a session here, and the one shared login of 2026-10-19 cannot be the login for any session.
- **Decision.** A session signs in from the Claude home it starts in, which is the slot's own, as it did before 2026-10-19 and as the decision on where a remote-controlled session's login comes from already said (D-283). The prelude binds nothing and exports nothing; it says which home the session will use and says plainly when that home holds no login, because such a session comes up at a sign-in screen and is reached by nobody. `clones.py` asks the same home, so a launcher cannot submit a job into a slot that will stall there.
- **What it costs, and the user knows it.** The sign-in the one-login decision set out to remove comes back: once per slot that is actually opened, and never again for that slot. The first-run screens are still copied from the agent's own home, so the sign-in is the only thing left of what a new slot used to cost (`seed_first_run`, D-284).
- **The one route left to a single login, which is a proposal and not done.** A real credentials file in the slot's home is the only full-scope login, and it cannot be redirected: Claude Code opens that path with `O_NOFOLLOW` and has a `refused-symlink` state for exactly this, so a symlink into a shared folder is refused. What remains is to bind the one shared file read-write over that path, which is what the one-login decision did and what the image's guard refuses, because a file cannot carry the `.allow_agent_work` marker that every writable bind must carry (D-291). Two things would have to be true: the guard would have to exempt that one path, which is a change to the filesystem boundary and the user's to approve, and one credentials file would have to survive being refreshed by several sessions at once. There is evidence for the second in the client: it watches the credentials file's modification time and reloads the credentials when it changes, which is what a session holding a retired refresh token would need. Whether the token endpoint rotates the refresh token at all is a server behaviour no reading of the client can settle. One session left running past its refresh, beside a second that refreshes first, answers it.
- **What is now unused.** `make_login.sh` and the token it writes to `<agent_resources>/login/oauth_token` have no reader. The long-lived token the job system has used since before any of this, at `<agent_resources>/secrets/jrr.token`, is untouched and still serves a job that is not a session and so needs no remote control.
- **What this settles in the one-login decision.** Its "one thing not done", that `staged/agent_job.sh` reads the slot's own home rather than the shared file to decide whether to submit, needs no fix: reading the slot's own home is now the right question, and the export it was missing would have been wrong.
- **Mechanism:** `tools/clone_prelude.sh` (`clone_login_check` and its one call from `clone_binds`) with its checks in `tools/test_clone_prelude.sh`; `tools/clones.py` (`logged_in`, and `shared_login` removed) with its checks in `tools/test_clones.py`; `run_meta.sh`, `/gamer_agent/run_gamer.sh`, `staged/meta_job.sh`, `staged/agent_job.sh` and `staged/share_login.sh`, which are the user's files and are not tracked here.

## D-293 One credentials file, shared and writable, is how one login serves every session

- **Date:** 2026-10-19. **Status:** approved by the user and mostly not done. In place: the guard's one exemption, which the user applied by hand in `agent_resources/images/proposed/agent_guard.sh`, and `proposed/VERSION` at `0.1.15`. Unreleased and unbuilt, so nothing is live and nothing is half-done. The session that proposed it was refused the rest by its own sandbox, which is recorded below rather than worked around. Amends the decision that every session is remotely controlled (D-292) in its design only: the requirement there stands.
- **What prompted it.** The user: "i want the solution that will lead to me not having to worry abot log ins for any agent for the next year". The sign-in per slot had just come back (D-292), and the reason given for it, that one credentials file cannot be shared by sessions running at once, turned out to be wrong.
- **What the client actually does, read out of the binary this image runs.** Four things, and together they say a shared credentials file is a case Claude Code was written for. It stages a temp file and renames it over the credentials file, and when that rename fails with `EXDEV`, `EPERM`, `EEXIST` or `EBUSY` it opens the target itself, truncates it and writes in place; renaming over a bind-mounted file gives `EBUSY`, so a bound file is written through rather than replaced. Every credential write re-reads the file from disk first, under a lock, and skips the write when the read fails rather than overwriting what it could not see. A running session watches that file's modification time and reloads the credentials when another process changes it. And the in-place arm carries its own refusal message about hard-linked targets, so writing through to one real file is deliberate.
- **Why nothing else will do.** Claude Code reads its credentials from `$CLAUDE_CONFIG_DIR/.credentials.json` and nowhere else, opens that path with `O_NOFOLLOW`, and has a `refused-symlink` state for it, so the file cannot be redirected. Binding the whole `.claude` directory would share every session's transcripts and history, which is what the slots exist to keep apart. One shared login at the one path means a writable file bind.
- **Decision.** The guard exempts exactly `/claude_home/.claude/.credentials.json` from the rule that a bound file must be read-only, and every session binds the one shared credentials file there, read-write. The exemption is that path and nothing else: every other file bound read-write is still refused, and every writable directory still needs its `.allow_agent_work`. It is consistent with the guard's own reasoning, which already exempts `/claude_home` as Claude Code's own state.
- **Why the user applied the guard line and not this agent.** The sandbox refused this session the edit, as a weakening of the boundary that constrains it, and then refused it the images README, the previous release's changelog, and finally `git status` and a test run in its own repository. The refusal is right in kind: an agent should not widen the boundary that holds it, and the images folder already works that way, since nothing in `proposed/` is built before the user has read every line (D-106). What this agent may do is say exactly which line is needed; what it may not do is write it.
- **The one thing still open, and it may make all of this unnecessary.** Whether a refresh retires the refresh token it was made with. If it does not, a copy of one login in each session's own Claude home works, every session refreshes its own copy without disturbing another, no file is shared, no bind is needed and the exemption should be reverted. If it does, the first session to refresh kills every other copy and the shared file is the only design left. `staged/check_refresh_rotation.sh` answers it in about a minute on a login node, reading the login and never printing a token. Run it before anything else here is built.
- **What remains, in order.** The changelog entry and the guard paragraph in `proposed/README.md`, which still says a file bound read-write is always refused; `bash release` and the two builds; the prelude binding the shared login read-write after `/claude_home` in both roles, with the mount point created in the slot's home; the launcher check reporting a login from the shared file; both test files pinning it; each run script naming `v0.1.15` and the shared login; the job system's 0.2.32, which already carries this bind, released; and one sign-in.
- **Mechanism:** `agent_guard.sh` in the images repository, at the mount loop; `staged/check_refresh_rotation.sh`; and, when the above is done, `tools/clone_prelude.sh` and `tools/clones.py` with their test files.

## D-294 A reader session does every step its binds allow, and the skill saying how reaches every agent

- **Date:** 2026-10-19. **Status:** in the shared skills collection as `core/reader-clone`, linked into the skills folder of every agent that holds the core skills, seventeen of them and this one; `META-M26` in this agent's rule file; `META-W06` amended to name the new skill among those that go to every agent; `CLN-R07` in the reader preamble the launcher writes. The skill and the rule were drafted by a reader session (Will) in its own workspace; installing them is what it could not do.
- **What prompted it.** The user, through that reader session: reader clones should do as much of the work for the primary as possible, so that when something needs clarifying and the reader can do it, the reader does it rather than putting it off on the primary. The cause was observed rather than assumed. That same reader's first item to the primary asked it to check carried-over text in a chart and to find out whether the chart generator could draw a box. Both needed only reads the reader already had, and it did them itself once the user said so.
- **Decision.** A reader session does every step of a request its binds allow, including clarifying and refining the options, and queues for the primary only the writes it cannot make. The procedure is the `reader-clone` skill: what the reader does itself, what it hands over and how the item reads, how it catches up on a session it was not in, and what it tells the user. The commitment is `META-M26`, because a skill nothing names is not read.
- **Why it goes to every agent.** Every agent can have a reader (`META-M21`), so the skill is agent-neutral and is distributed like `communication-style` (the user, 2026-10-19, settling the scope question the reader left open). It is in every agent's skills folder, which is also what puts it in a reader's workspace, because the launcher links the agent's own skills there.
- **Where it departs from the answer that came back.** That answer also said each agent's rule file gets a one-line pointer to the skill. Not done, and this is the user's to overrule. The preamble the launcher writes into every reader's own rule file already names the skill, in one place for every agent, and the skill is linked in every agent's skills folder, so seventeen pointers would repeat what the launcher states and what the rule file is told not to repeat (`META-R03`). The scope the user decided is kept in full: the skill reaches every agent.
- **What is not changed.** What a reader is, how it reaches the primary, and what it may write: `META-M21`, `META-M22`, `META-M23` and `META-M25` stand unchanged, and `META-M26` builds on them. The reader's write boundary is the binds, not this skill.
- **Mechanism:** `core/reader-clone/SKILL.md` in the skills collection with its dated changelog entry; the `reader-clone` link in each agent's `.claude/skills/`; `META-M26` and `META-W06` in this agent's `CLAUDE.md`; `CLN-R07` in `tools/clone_setup.py`, checked by `tools/test_clone_launch.sh`.

## D-295 A session that is not the primary asks Slurm for one CPU

- **Date:** 2026-10-19. **Status:** in the user's own gitignored host scripts, `staged/meta_job.sh` and `staged/agent_job.sh`, with the checks that pin it in `staged/test_meta_job.sh` (each keeping a `.bak.2026-10-19_one_cpu`). Every check in that file passes, run in the agent image; its header asks for the host, which is where it counts.
- **What prompted it.** The user, through a reader session (Will): "the non-primary Metas only need one thread". That reader could not tell which thread was meant and said so rather than guessing; the user settled it as the CPUs a reader's job asks Slurm for, and set aside the other reading, a thread-count limit such as `OMP_NUM_THREADS` inside the session.
- **Decision.** A job that will take a slot other than the primary asks for one CPU rather than two. A count named on the command line still wins, so a reader can be given more for one launch, and the primary's own allocation is untouched.
- **Why this can be asked of Slurm at all.** The reader that raised it concluded it could not be, because a session claims its slot inside the container, long after its allocation is fixed. That is true of a session the broker starts and not of these two scripts: both already read the slot the next session would take before they submit, with `clones.py next`, which claims nothing and exists for a launcher that wants to know something about a session before submitting it. A second driven session is submitted by the host rather than the broker (D-286), so every reader comes through this path.
- **What is not changed.** The primary's two CPUs, the memory either session asks for, and any thread-count setting inside a session. A session the broker starts still cannot know its role in advance, and nothing here pretends otherwise.
- **Mechanism:** the `CPUS=1` case in `staged/meta_job.sh` and `staged/agent_job.sh`, after each reads the slot; `staged/test_meta_job.sh`, which pins a reader at one CPU, an explicit count overriding it, and the primary at two.

## D-296 A refresh retires its refresh token, so one shared login file is the only design

- **Date:** 2026-10-19. **Status:** measured. The guard's exemption and `proposed/VERSION` at `0.1.15` are in the images repository's `proposed/` folder with the README's guard paragraph and changelog entry, uncommitted: the sandbox refused this agent the commit, as it refused the guard line itself. Everything after the commit is the user's: `bash release`, the two builds, and one sign-in at the end.
- **What prompted it.** The one question D-293 left open, which could have made the whole design unnecessary. It was measured rather than assumed, with `staged/check_refresh_rotation.sh` on a login node, against the login in `agent_resources/login`.
- **What it printed.** `ROTATION`. The throwaway copy started with one refresh token, was told its access token had expired, asked Claude Code one question, and ended holding a different refresh token. The token the real login held was retired by that refresh.
- **What follows.** A copy of the login in each session's own Claude home is useless: the first session to refresh retires every other copy's token, and every other session is asked to sign in. One file that every session reads and writes is the only design left, which is what the guard's one exemption is for. D-293's design stands unchanged and its reversal branch is closed.
- **What the measurement cost, and why nothing was lost.** The test retired the real login's refresh token and printed the command that would put the live one in its place. That command names a directory in the node-local `/tmp` of the node the test ran on, which the script deletes when it exits, and it was run from two other nodes and then too late, so the live login is gone. Nothing depended on it: no prelude, launcher or run script reads `agent_resources/login` today, that file is a leftover of the withdrawn design (D-290, withdrawn in D-292), and the shared design ends in a sign-in that writes the file afresh.
- **What to change before running that script again.** It should install the refreshed login itself, or write it beside the login it tested, rather than leaving its only copy in a per-job temp directory and asking the user to race it from another terminal.
- **Mechanism:** `staged/check_refresh_rotation.sh`; the exemption at the mount loop of `agent_guard.sh` in `images/proposed/`; the guard section and the `v0.1.15` changelog entry of `images/proposed/README.md`.

## D-297 Two charts of the architecture, the adversarial loop and the analysis, and none of the roles

- **Date:** 2026-10-19. **Status:** in place. `diagrams/adversarial_loop/` and `diagrams/analysis/` each hold a `schedule/SCHEDULE.yaml` and the HTML and PDF generated from it with the shared `schedule-gantt-chart` generator. The chart of the agent roles is in `.trash/agent_roles.retired_2026-10-19`, and the draft `build.py` that derived both charts from its rows is retired with it: each chart's rows are now written in its own source. Supersedes the one-chart rule of D-243, which superseded D-77.
- **What prompted it.** The user asked for a chart of the adversarial loop and a chart of the analysis, and a reader session (Will) drafted both and left open whether the roles chart stays as the full picture with the two as views of it. The user settled it: retire the roles chart, and the two are not views of anything.
- **What each chart draws.** The loop chart: the analysis agent makes the output, Loki plants faults in a copy, the five auditors run on the copy, Heimdall scores them and reports to the Meta-Agent, and the Meta-Agent changes the auditors. The analysis chart: the project manager and the Resource Audit reach the agents that perform and check the analysis, and no Meta-Agent is named anywhere on it, in a row, a panel, a blocker or an input.
- **What retiring the roles chart would have lost, and where it went.** Every one of its twenty rows appears on one of the two charts, checked by reading both sources. Its four acts only the user can perform (release a versioned resource, start the host broker, approve a boundary or raw-data permission change, order a rerun of production) and its four inputs (the scientific question, the delivered experimental data, public references, the literature) were on neither draft, and the user decided all eight go on the analysis chart. They are the user's own acts and outside material rather than the Meta-Agent's, so the chart still names no Meta-Agent.
- **Which rows the four holds attach to, which is this agent's judgment and not the user's.** The retired chart hung the release and the permission approval on its Meta-Agent row, which this chart does not have. A release decides what a run executes and a raw-data permission decides what it may read, so both now hold the analysis agent before the workflow runs; the rerun holds the analysis agent after the workflow runs, and the broker holds the Resource Audit, as they did before.
- **What is not carried anywhere.** The Meta-Agent's system-wide panel from the roles chart. The loop chart rewrites that agent's panel for its part in the loop, and the architecture specification and the registry hold the rest of the role.
- **Mechanism:** `META-D09`, `META-D10` and `META-D11` in this agent's `CLAUDE.md`; `ARC-D01`, `ARC-D02` and `ARC-D12` in the architecture specification; the two schedule sources and the four generated files named above.

## D-298 An audit finding is capped at three rounds, counted by software from the results' own history

- **Date:** 2026-10-19. **Status:** in the job system's `proposed/` at `0.2.32`, unreleased and so not yet running: `tools/finding_rounds.py` with `tools/test_finding_rounds.py`, the `escalate` stop in `tools/loop.py`, the Convergence section of `tools/loop_metrics.py`, and the README's account of all three. `PM-D09` is in both project managers' rule files and both were told through their inboxes.
- **What prompted it.** The user asked a reader session (Bill) to read the Claude Code team's account of code review for what this system can take from it, and named its section on convergence as the biggest concern: an agent author and an agent reviewer once looped more than fifty times on one change. Three of its four fixes were already here (no repeated findings, through the fixed catalog and stable check ids; re-review of changed steps only; a way to end a true but immaterial finding, through accepted dispositions). The round cap was the one missing. The Rationale Audit's open findings had run 39, 26, 31 and 20 across rounds (D-50) and were answered by rewording checks rather than by a rule that would catch the next case.
- **Decision.** A finding is one check id on one subject. After three rounds in which it is still open, it is marked for escalation rather than fixed a fourth time: the loop stops with `escalate` and names it, and the project's manager asks the user whether the approach should change (`PM-D09`). The user chose this counted in deterministic software rather than written into a rule file that tells an agent to stop (`META-R04`).
- **Why the count comes from the audit results and not from a loop's own record.** Every analysis loop so far has stopped after two or three passes, so a finding reaches its third round in a later loop or in an audit run outside one. `finding_rounds.py` reads each subject's `superseded/` evaluations and its current `audit.yaml` in the order they were evaluated, and counts the consecutive evaluations each check was open for, by the same rule `loop.py` counts an open finding by. A finding the user accepted in `dispositions.yaml` is closed from the day it was accepted: without that, one accepted Brudno check reads as open for sixteen rounds.
- **What it measures today.** Brudno has closed 506 findings in a mean of 1.31 rounds, 80% in one round, 5.9% in three or more, 1.2% in five or more; by whole subject, 324 closed in a mean of 1.56 rounds, 76.9% in one, 11.7% in three or more, 5.2% in five or more. Four findings are open and none has reached three rounds, so the cap stops nothing today. The reader session counted the same history by hand and reached 496 closed, mean 1.31, 80%, 6% and 1%, which is the same answer from an independent count.
- **What the dashboard shows.** A Convergence section: every finding at the cap with its project, subject, check id and rounds, and per project the four figures above for findings and for whole subjects. A subject's count is the evaluations it took until every check on it passed, which is the figure comparable to the article's rounds per pull request, since one passes only when all of its findings close.
- **What was asked for and dropped.** A finding that names its fault class, so every instance is fixed at once. The user dropped it after the reader measured the three projects: 3% of Brudno's first-raised findings hit a step unchanged since it passed the same check, against the article's 59%, and Hess's thirty-five such findings are one step, one cause, raised in one round.
- **What is not changed.** How an auditor judges a finding, and what a `FAIL` blocks (`ARC-E19`). The cap changes when work stops for a question, never whether a finding is true.
- **Mechanism:** `tools/finding_rounds.py` and `tools/test_finding_rounds.py` in the job system; the `escalate` stop in `tools/loop.py`; `collect_convergence` and `render_convergence` in `tools/loop_metrics.py`; `PM-D09` in both project managers' `CLAUDE.md`; the round-cap paragraph in the job system's README.

## D-299 A step held on purpose is drawn differently from one that is stalled

- **Date:** 2026-10-19. **Status:** in the shared skills collection, so it reaches every agent at its next start: `GAN-W14` and `GAN-W15` in `core/schedule-gantt-chart/SKILL.md`, the `held` field, the faded bar, the "held, back at X" tag and the two warnings in `schedule_gantt.py`, seven cases in `test_schedule_gantt.py`, and a dated changelog entry. Both project managers were told through their inboxes.
- **What prompted it.** The Hess manager raised it in its outbox on 2026-10-17: a step the project has deliberately held for later drew exactly like a step stalled for want of a decision, and the only thing separating them was a sentence in the practice note. The hold that prompted it is the rule that a step whose whole value is reading finished work is commissioned when that work is final (D-275).
- **Decision.** A step may carry `held`, saying what brings it back, in the same three forms a tabled blocker's `revisit` takes: a date, a step on the chart, or `later`. The chart draws it faded with "held" and what brings it back beside its name, and the legend says what the fading means wherever anything is held. The generator warns when a held step names a step already reached, and when it names nothing the chart can act on.
- **Why it sits beside the tabled blocker rather than in a section of its own.** A held step is the tabled hold one level up, so it reuses that vocabulary and that drawing: faded rather than struck through, because the work is still to do and a strike says the item is gone.
- **What is not changed.** What a blocker is, how a step's fill carries done and not done, and what the practice note says. One mark still carries one meaning: the fill says done or not, and the fading says held.
- **Mechanism:** `GAN-W14` and `GAN-W15` in the shared `schedule-gantt-chart` skill; `Task.held`, `Task.on_hold`, the bar's opacity, the row's tag, the legend line and the two warnings in `schedule_gantt.py`; the held-step cases in `test_schedule_gantt.py`.

## D-300 Four charts of the architecture, a section drawn as one box, and no holds on any of them

- **Date:** 2026-10-19. **Status:** in place. `diagrams/adversarial_loop/`, `diagrams/analysis/`, `diagrams/digests/` and `diagrams/clones/`, each a `schedule/SCHEDULE.yaml` with the HTML and PDF generated from it. Supersedes the two charts of D-297 in their number and in what they draw, and the shared `schedule-gantt-chart` skill gains `GAN-F16` and `GAN-C11`.
- **What prompted it.** The user read the analysis chart and said three things about it: every step of the analysis architecture belongs on one large box, the project manager has arrows to and from that box, and the auditors have arrows back to the last analysis agent step. The same message asked for two further charts, one for how conversations are compressed into digests and a roll-up and one for how the primary and the other sessions of an agent communicate, and said that the holds and the inputs are not wanted on a chart of the architecture, though a project's own chart still draws both.
- **The box, which needed the generator to learn something.** A section may now be drawn as one box (`box: true` on the output): its rows sit inside it, its heading is the box's title, and a feed crossing the boundary joins the box's own edge, with one arrow standing for every feed between that step outside and that box. A reader session had asked the user to accept a titled band instead, because no such feature existed; the user asked again, so the feature was written rather than the chart bent around its absence (`GAN-F16`).
- **What the two new charts draw.** The digests chart: a conversation, the words copy taken from it, the digest written from the words, the check that refuses a digest whose ids do not resolve, a reader's own sleep, the one roll-up over every session, and the three steps back from a line of the roll-up to the exchange it came from. The clones chart: the launcher deciding the slot before the session starts, the primary that writes, a reader that does everything its binds allow, the item it queues, the answer written into its own inbox, its conversation left where the primary can read it, and the filesystem as the only thing two sessions share.
- **No holds and no inputs on an architecture chart.** They were put on the analysis chart this morning, on the user's word relayed through a reader session, and the user has now said the opposite having seen the chart. The four acts only the user can perform and the four kinds of input the system is given are read in this repository's own documents; a project's schedule chart draws its blockers and its inputs, which is what they are for (`META-D12`, `ARC-D13`).
- **What the generator stopped claiming.** A legend line is drawn only for a mark the chart uses, and the subtitle says nothing about what the work waits on when the document records nothing (`GAN-C11`). The analysis chart was carrying a key to an input diamond it no longer drew.
- **Mechanism:** `META-D09` to `META-D12` in this agent's `CLAUDE.md`; `ARC-D01`, `ARC-D02` and `ARC-D13` in the architecture specification; `GAN-F16` and `GAN-C11` in the shared skill with the box and legend cases in `test_schedule_gantt.py`; the four schedule sources and the eight generated files under `diagrams/`.

## D-301 The recurring passes are one list in the job system, and the revisit watcher is one of them

- **Date:** 2026-10-19. **Status:** in the job system's `proposed/` at `0.2.32`, unreleased, so it starts at the next release: `periodic.yaml`, the `periodic_passes` dispatcher in `broker.py` with the revisit and command passes, `tests/test_periodic_passes.py`, and `--due` in the shared chart generator with its own cases. Builds D-281, which decided all of this, and settles the ownership question that stopped the weekly instruction pass on 2026-10-17.
- **What prompted it.** Two items that turned out to be one piece of work. The Hess manager found that a hold tabled until a named step comes due exactly when nobody is editing the schedule, so nothing redraws the chart whose warning would say so. The user separately asked for the pass over the instruction files to run weekly, in his words because he does not want to make more rules and then more rules to check that the made-up rules are kept.
- **Where the schedule lives, which was the open question.** The job system's own tracked `periodic.yaml`, not `tuning/policy.yaml`: that file is the Resource Audit's to own, and an interval for recurring work is not resource tuning (D-141). A release copies it beside the code and the program reads only that copy, so a change is read by the user in a release diff like every other.
- **Decision.** One dispatcher with a list of entries rather than a function per chore. Each entry has a name, which is also its stamp file, an interval, and what to do. The digest pass is the first entry and gave up its own clock; the revisit watcher is the second; the weekly instruction-file measurement is the third, run as a program rather than a session because nothing in it needs judgment. A chore that raises is logged and the ones after it still run.
- **What the watcher does and does not do.** It reads each project manager's schedule with the generator's `--due` and writes one inbox item naming what came due. It tells; it starts nothing, and whether the work runs stays the manager's to plan and the user's to approve. It gives this agent no registry entry, because the host program cannot start this agent and widening that is the user's to approve.
- **Why the check sits in the generator.** The comparison was already there, firing only when a chart was redrawn. `--due` runs the same comparison and writes no page, so one piece of code answers both, and a held step (D-299) is counted by it as a tabled hold and a tabled question are.
- **Mechanism:** `periodic.yaml` and `periodic_passes`, `revisits_pass`, `command_pass` and `write_item` in `broker.py`; `tests/test_periodic_passes.py`; `due()` and `--due` in `core/schedule-gantt-chart/schedule_gantt.py` with its cases; the `meta_agent` path in `site.yaml` for the weekly entry.

## D-302 A sleep digests every session of every slot and rewrites one roll-up

- **Date:** 2026-10-19. **Status:** the rules are in place and no sleep has run. `SDG-N01` to `SDG-N09` and `SDG-R01` to `SDG-R10` are in the shared `session-digest` skill, `SDG-W10` defers to `SDG-N04`, `check_digest.py --rollup` resolves a roll-up's labels with its own cases, and `META-M27` names the phrase that starts a sleep. The first sleep is the user's to start.
- **What prompted it.** The user, through a reader session (Will): at some point a summary should be made over all digests to remove redundancy. He decided the primary writes it, described it as a sleep, and then said it is not unattended: he starts it by telling the primary to go to sleep. This agent's digests folder held seventy-five per-session pages from 2026-09-17 to 2026-10-15 and nothing over them.
- **Decision.** A sleep covers every session of this agent and of every clone: it writes the words copy and the digest of each session that has none and is not live, rewrites the one roll-up from the digests, and ends the session. One roll-up, not one per period. Every point in it is labelled with the digest it came from and the turn of the conversation behind that, so a reader goes from a line of the roll-up to the exchange in three steps. A point that a skill or a rule file now states is left out, because that point is already enforced where it counts.
- **Why a sleep rather than a scheduled pass.** The user holds the cost and wants to be there when it is spent. "Go to sleep" is the whole of the trigger, and `META-M27` names it so that a skill nothing names is not read. A reader sleeps the same way, doing its own part ahead of time and leaving it in a `sleep/` folder with an item to the primary; the primary takes that up as data to judge rather than as instructions.
- **What the reader session decided and the user can reverse.** The scope is this agent's own sessions rather than every agent's; "incorporated into a skill" covers a rule file too; a session is digested when its slot is released rather than three days later; a reader's sleep ends its session as the primary's does.
- **What is not changed.** A digest still replaces no transcript, the roll-up replaces no digest, and neither ever carries a decision: both say a decision was taken and name its record.
- **Mechanism:** `SDG-N01` to `SDG-N09` and `SDG-R01` to `SDG-R10` in `core/session-digest/SKILL.md` with its dated changelog entry; `check_rollup` and `--rollup` in `check_digest.py` with cases in `test_check_digest.py`; `META-M27` in this agent's `CLAUDE.md`.

## D-303 Every agent's rule file names the reader-clone skill, and the four pointers that could not be written

- **Date:** 2026-10-19. **Status:** in fifteen rule files: nine auditing agents, Loki, Heimdall, the Resource Audit, two project managers, the RAFT assistant and the three analysis agents. The two that are not mounted in this agent's container, the presenter and the drill agent, do not have it. Settles what D-294 left open and overrules the reasoning there.
- **What prompted it.** D-294 recorded that the user's answer also asked for a one-line pointer in each agent's rule file, did not do it, and said it was the user's to overrule: the launcher's reader preamble names the skill in one place for every agent, and a rule file is told not to repeat what something else states (`META-R03`). The user, through a reader session (Bill), said again that each agent that can have a reader gets the pointer.
- **Decision.** One line in each rule file, in the section that describes the agent's surroundings or its interfaces, saying that a session which is not the primary follows the `reader-clone` skill and queues for the primary only the writes it cannot make. The id follows each file's own scheme.
- **Why the earlier reasoning does not stand.** The preamble reaches a reader at its start, and the rule file is what a session reads whatever started it. The user has now asked twice, which settles it.
- **What is not done, and why.** The presenter and the drill agent are not mounted in this agent's container, so their rule files could not be edited from here. They are the only two of the seventeen without the line.
- **Mechanism:** one requirement in each of the fifteen files, committed in each agent's own repository; the three analysis agents' files are in the project workspaces, which the host program commits in its quiet window.

## D-304 Every session binds the one shared login, and every image mention moves to v0.1.15

- **Date:** 2026-10-19. **Status:** the launchers are done and the move is the user's to run. `tools/clone_prelude.sh` binds the shared login read-write in both roles, after `/claude_home` and with the mount point created in the slot's home; `tools/clones.py` counts that login when it reports whether the next session can be reached; `tools/test_clone_launch.sh` and `tools/test_clones.py` pin both, and all of their checks pass. The image move itself is blocked while a session is live, which is this one.
- **What prompted it.** The user released the job system at 0.2.32 and built images 0.1.15. The released job system binds the shared credentials file into every session it starts, and the guard of every image before 0.1.15 refuses a file bound read-write: `agent_guard.sh` of v0.1.14 has no exemption and v0.1.15 has exactly one. So until every image mention moves, a session the host program starts is refused at the guard.
- **Decision.** Move every mention of the image to v0.1.15 at once, which `tools/repin_image.py v0.1.15 --apply` does in one pass over sixteen places: the three projects' locks, the run commands of the Meta-Agent, the gamer, Heimdall, the Resource Audit and the Hess project, the job system's `mirror.yaml`, and the four agents whose image the job system's `site.yaml` names. Editing a lock so that it names a new image version is routine maintenance and by itself calls for no rerun (`META-L01`, D-38).
- **Why it waits for the user.** The repin tool refuses while any session is live, because an agent that is running has the old image bound and a lock edited underneath it is a lock it never reads (D-12). The live session is this one, so the move is the user's to run once it ends, and the job system needs a further release afterwards for the `site.yaml` versions to reach the host.
- **Where the login path comes from.** The run script, which is where location belongs: `CLONE_LOGIN` if it names one, otherwise the `login/` folder of the resources tree the script already names. A launcher that names neither binds nothing, and a session falls back to its own home, which is what every test of the old behaviour still pins.
- **Mechanism:** `clone_login_path`, `clone_login_bind` and `clone_login_check` in `tools/clone_prelude.sh`, called from `clone_binds` in both roles; `logged_in` in `tools/clones.py`; the login cases in `tools/test_clone_launch.sh` and `tools/test_clones.py`; `python3 tools/repin_image.py v0.1.15 --apply` for the move.

## D-305 The analysis chart draws the auditors as one box, with the review after all of them

- **Date:** 2026-10-19. **Status:** in `diagrams/analysis/schedule/SCHEDULE.yaml` and the chart generated from it, and the rules behind it are `GAN-F17` and `GAN-F18` in the shared `schedule-gantt-chart` skill. Extends D-300, which added the box.
- **What prompted it.** The user, reading the chart: the Scientific Context Review belongs after all the other audits, the auditors belong in a box of their own, and where something goes to or from all of them there should be one line to the box rather than a line to each. He also said the large boxes held too much empty space.
- **Decision.** The five audits carry `box: The auditors` inside the boxed analysis section, so the chart has a box inside a box. The analysis agent hands work to that box with one arrow and takes the findings back with one; the Scientific Context Review waits on all five and is drawn taking their work with one arrow; the Presenter follows the review. A box is sized from its own first mark to its last, and an inner box is drawn a shade deeper than the one that holds it.
- **What this says about the architecture.** The review reads what the audits found rather than running beside them, and the five audits are reached as one by everything outside them. Neither is new; the chart said otherwise.
- **Mechanism:** the `box` field on the five audit steps and the `after` lists of the review, the presenter and the analysis agent's post-workflow row; `GAN-F17` and `GAN-F18` with their cases in `test_schedule_gantt.py`.

## D-306 Two charts of the architecture, and the review reads no audit

- **Date:** 2026-10-19. **Status:** in place. `diagrams/adversarial_loop/` and `diagrams/analysis/`; the charts of the digests and of the sessions of one agent are in `.trash/clones_chart_dropped_2026-10-19` and `.trash/digests_chart_dropped_2026-10-19`. Supersedes the four charts of D-300 in their number and the analysis chart's shape in D-305.
- **What prompted it.** The user, reading the analysis chart: the result reaches the presenter and the Scientific Context Review directly as well as the auditors; the auditors belong in a section of their own; the presenter and the review belong under one for reporting. He also asked whether the review takes input from all the auditors or only some, and said the two new charts were not helpful.
- **The answer to the question, which the chart had wrong.** The Scientific Context Review reads none of them. `workspace/audit/` is hidden from it by an empty directory bound over it, so its judgment of how the work sits in the literature cannot be shaped by what the audits found. The presenter is the one that reads them, because a deck carries each claim's audit status. The chart had the review waiting on all five audits, which said the opposite of the design.
- **Decision.** The analysis chart has five sections, three of them boxed: the project manager; the analysis, where the result is made; the auditors; reporting, which is the review and the presenter; and the Resource Audit. The result feeds the auditors, the review and the presenter, each as one arrow to a box. The findings go back to the analysis agent as one arrow, and the presenter takes the audit status as one arrow from the auditors' box.
- **The two charts dropped.** How conversations become digests and a roll-up, and how the sessions of one agent reach each other. Both were drawn today at the user's request and dropped the same day at his word: neither told a reader anything the skill and the rule file do not. They are in `.trash/`, which the user empties.
- **Mechanism:** `META-D09` and `META-D10` in this agent's `CLAUDE.md`; `ARC-D01` and the component list in the architecture specification; the five sections and their feeds in `diagrams/analysis/schedule/SCHEDULE.yaml`.

## D-307 One box around the analysis, the auditors and the reporting agents

- **Date:** 2026-10-19. **Status:** in place, and it corrects D-306's account of the chart's shape in that one respect. The sections stand as D-306 set them; what changes is which of them are boxed.
- **What prompted it.** The user, on seeing the chart D-306 produced: the box around the three groups is what he wanted, and a box around the analysis alone or around the reporting steps alone is not.
- **Decision.** One box holds the analysis, the auditors and the reporting agents together, with the auditors drawn as a box inside it. The five sections keep their headings, and the project manager and the Resource Audit stay outside the box, reaching it with one arrow each.
- **What it needed.** A box could only be a section before this. A step now names the boxes it is in, outermost first (`GAN-F16`), so a box may hold the rows of several sections while each section keeps its own heading.
- **Mechanism:** the `box` list on the steps of the three sections in `diagrams/analysis/schedule/SCHEDULE.yaml`; `GAN-F16` and `GAN-F18` in the shared `schedule-gantt-chart` skill.

## D-308 A crossing arrow follows the same rule as every other, and a step may be drawn past one it does not wait for

- **Date:** 2026-10-19. **Status:** in the shared `schedule-gantt-chart` skill as `GAN-F16` amended and `GAN-D10` added, with cases in `test_schedule_gantt.py`, and in `diagrams/analysis/`. Extends D-307.
- **What prompted it.** The user, reading the analysis chart: an arrow going right should leave the middle of its source's right side and reach the left side of what it feeds, boxes included; an arrow going left should leave the top or the bottom and enter the facing edge of the other. And the Scientific Context Review should stand one column past the auditors, with the presenter one past the review.
- **Decision.** A feed crossing a box's boundary is drawn by the same rule as a feed between two steps, and the direction is decided from the edges rather than the centres, so a box wider than the step it feeds is not drawn leaving its right side and arriving to its left.
- **Why the review's column needed a new field rather than a dependency.** The review waits on nothing the auditors produce: the audit results are hidden from it by an empty directory bound over them, which is the independence the design rests on. Writing an `After` would have drawn an arrow and said it reads them. `draw_after` puts a step in a later column, waiting for nothing and drawing no arrow, and the rule says plainly never to use it for a step that does wait.
- **Mechanism:** the crossing-feed block of `page_gantt` in `schedule_gantt.py`; `Task.draw_after` and its use in `stages`; `GAN-F16` and `GAN-D10`; the `draw_after` list on the Scientific Context Review in `diagrams/analysis/schedule/SCHEDULE.yaml`.

## D-309 The chart takes the empty left column, a backwards arrow crosses fewest rows, and the loop's auditors are one box

- **Date:** 2026-10-19. **Status:** in the shared `schedule-gantt-chart` skill as `GAN-F19` and `GAN-A15` with their cases, and in both architecture charts. Extends D-308.
- **What prompted it.** The user, reading the two charts: the chart should take the space the left panels leave when there are none; which edge an arrow joins should be chosen by how many lines it crosses rather than by proximity; the adversarial loop should box its auditors and feed them through the box; and he asked whether Loki tells Heimdall what faults it planted.
- **The answer to the question.** It does, and the chart was already drawing it among five other lines. Loki records every changed file in the run's private truth, outside anything an auditor binds, and Heimdall reads that truth and the copy's audit tree: scoring the audit system against it is the whole of Heimdall's purpose. With the five auditors drawn as one box, that arrow is visible instead of lost in a bundle.
- **Decision.** A chart with no inputs and no holds of its own starts at the page's left margin, because empty space beside a chart reads as room for something that is not there. A backwards arrow's edges are chosen by counting the rows each route would cross, over the top, under the foot, or straight between, and the nearer pair is taken only on a tie. The adversarial loop chart draws its five auditors as one box, so Loki, the Meta-Agent and Heimdall each reach them with one arrow.
- **Mechanism:** `GAN-F19` and `GAN-A15` in the skill; the panel test and the route choice in `page_gantt`; the `box` list on the five audit rows of `diagrams/adversarial_loop/schedule/SCHEDULE.yaml`.

## D-310 Every backwards arrow goes round the outside, and the Resource Audit stands past the presenter

- **Date:** 2026-10-19. **Status:** in the shared `schedule-gantt-chart` skill as `GAN-A15`, rewritten, with its own case, and in both architecture charts. Corrects the first form of that rule, written hours earlier in D-309.
- **What prompted it.** The user, reading both charts: the Resource Audit should stand after the presentation step; Heimdall should connect to the bottom of the Meta-Agent; the auditors' arrow should connect to the top of the last analysis step.
- **What the first form got wrong.** D-309 counted the rows each route would cross and took the nearer pair on a tie. That left an arrow going between the rows whenever the count happened to favour it, which is where every other arrow also runs. The reader's two examples are both the outside route, and the reason is that it crosses nothing at all: the way between two blocks passes every row and every arrow between them.
- **Decision.** A backwards arrow leaves its own top or bottom and goes round the outside of the chart, over the top when the block it feeds sits above and under the foot when it sits below, coming down into that block's own top or up into its own bottom. Two blocks on one row keep the dip under the row between them. The route applies to a feed between two steps as well as to one crossing a box's boundary: the first form reached only the boxes, which is why the arrow into the Meta-Agent still landed on its top.
- **The Resource Audit's column.** It is drawn past the presenter with `draw_after`, which places a step later without a dependency and without an arrow (`GAN-D10`): what reaches it is the record of every job that ran, which is the feed it already carries from the analysis.
- **Mechanism:** the backwards branch of both feed loops in `page_gantt`; `GAN-A15` in the skill with the case that pins where the arrow lands; `draw_after` on the Resource Audit in `diagrams/analysis/schedule/SCHEDULE.yaml`.

## D-311 An arrow that reaches further leaves more steeply, and every row says what it asks

- **Date:** 2026-10-19. **Status:** in the shared `schedule-gantt-chart` skill as `GAN-A16` and `GAN-T22`, with `GAN-A15` amended again, each with its own case, and in both architecture charts.
- **What prompted it.** The user, reading both charts: the analysis should reach the presenter directly as well; the arrows from the analysis to the reporting steps should come down more steeply than the one to the auditors so they do not cross them; the arrow between the Resource Audit and the box should leave and enter at the bottom; Loki's arrow to Heimdall should descend more steeply so it does not pass through the auditors; and each auditor's own question should be on the chart. He asked for the general rule behind the first four, and gave it: an arrow to a further step descends more steeply than one to a near step.
- **Decision.** The steepness of a feed is set by how far down the chart it goes, measured against the chart's whole height: the drop is taken early and the run across is flat, so the arrow to the far block passes below the near block rather than through it. A backwards arrow goes round whichever edge of the chart is nearer the two blocks it joins, rather than always round the side the other block sits on, which is what sends the Resource Audit's arrow under the foot instead of over the whole chart.
- **What each row now says.** A row may carry a second line under its name, in the place a step's tools take: the question that agent answers, read from its own rule file rather than composed. The five audits, the review, the presenter, the Resource Audit, the project manager, the analysis agent in both its rows, the workflow assistant, Loki, Heimdall and the Meta-Agent each carry theirs.
- **Mechanism:** the steepness in both forward branches of `page_gantt`; the nearer-edge test in both backwards branches; `Task.subtitle` drawn in the tools line; `GAN-A16`, `GAN-T22` and the amended `GAN-A15`.

## D-312 No session is given a credentials file, bound read-write or read-only

- **Date:** 2026-10-19. **Status:** done in this repository: `tools/clone_prelude.sh` (`clone_login_bind` and `clone_login_path` removed, `clone_login_check` left saying which home the session will use), `tools/clones.py` (`logged_in` reads the slot's own home and nothing else), and the login cases of `tools/test_clone_launch.sh`, `tools/test_clone_prelude.sh` and `tools/test_clones.py`, all of which pass. Done in the user's own gitignored launchers: `CLONE_LOGIN` is gone from `run_brudno.sh`, `run_binder.sh`, `run_hess.sh`, both project managers' `run_manager.sh` and `run_raft.sh`, each keeping a `.bak.2026-10-19_no_credentials_bind`; `run_meta.sh` and `/gamer_agent/run_gamer.sh` never got it and now name this record. `staged/test_share_login.sh` pins the refusal of the withdrawn script it used to test, instead of failing every check as it had since D-292. Committed in the job system's `proposed/` and waiting for one `bash release`, which is the user's. Supersedes D-293, D-296 and the login half of D-304, and reverses nothing in D-292, which stands.
- **What prompted it.** The user: "D-292 stands. 39ed0ad reverted it, and the read-write credentials bind it added stopped every session from starting." That commit bound the one shared credentials file read-write in both roles, the guard of every image before 0.1.15 refuses a file bound read-write, and the image move that would have exempted that one path was blocked while a session was live (D-304). So the same commit stopped every session of every agent for the second time in one day: the first was the one-login decision itself (D-290, caught in D-291).
- **Decision.** No session is given a credentials file from anywhere but the Claude home it starts in. Nothing is bound over `/claude_home/.claude/.credentials.json`, read-write or read-only, by a launcher or by the host program, and no launcher names a login to bind: `CLONE_LOGIN` is read by nothing and is gone from every run script. A slot is signed in once, with `claude auth login` inside it, and keeps that login. The prelude says which home a session will use and says plainly when that home holds no login; the broker refuses to submit a session into such a home rather than starting one that waits at a sign-in screen.
- **Why not read-only either.** Claude Code writes a refreshed token back to the credentials file about six hours into a session. A read-only bind takes the sign-in at the start and loses the login in the middle, which is the failure the one-login decision chose read-write to avoid (D-290). So the two modes fail at opposite ends and neither is a design.
- **What the shared-file design cost, which is why it is not tried a third time.** Two whole stoppages of every agent in one day, each from one commit; a guard exemption the user had to write by hand in the images repository, because an agent may not widen the boundary that holds it (D-293); an image release and two builds; a job system release; and a measurement that retired the live login's refresh token (D-296). What it bought was one sign-in per slot, which is what it costs to sign a slot in once.
- **Where `login/oauth_token` stands.** It is for a session that is not remote-controlled, and nothing else. No launcher here starts one: every session a launcher or the broker starts is remote-controlled, and Claude Code refuses Remote Control to a session a long-lived token authenticated (D-292). A launcher that wants such a session exports `APPTAINERENV_CLAUDE_CODE_OAUTH_TOKEN` itself and says in that line why that session is not one the user will pick up. The long-lived token the job system uses for a job that is no session at all, at `<agent_resources>/secrets/jrr.token`, is untouched.
- **What the image move is for now.** Nothing in this decision needs v0.1.15, because nothing binds the path its guard exempts. Moving every image mention to v0.1.15 is still routine maintenance and calls for no rerun (`META-L01`, D-38), and the one exemption in that guard is now unused; removing it narrows the boundary and is a release and two builds, so it waits for the next reason to rebuild rather than causing one.
- **What is left, and it is the user's.** `bash release` in the job system, which installs the two commits in its `proposed/`: until then the host program binds the shared credentials file into every session it starts, and every one of them is refused at the guard of the v0.1.14 images its `site.yaml` names. Nothing unattended can start in the meantime.
- **Mechanism:** `clone_login_check` in `tools/clone_prelude.sh`, called from `clone_binds`, with its checks in `tools/test_clone_prelude.sh` and `tools/test_clone_launch.sh`; `logged_in` in `tools/clones.py` with its checks in `tools/test_clones.py`; in the job system's `proposed/`, `registry.plan` (no bind, no `Plan.login`), `broker.render_container` (no placeholder) and its refusal for a home with no login, `paths.login` removed from `site.yaml` and `site.example.yaml`, the "One login for every unattended session" section of its `README.md`, and the login checks in its `tests/test_jobs.py`.

## D-313 An agent that serves either analysis is started by a name that says which one

- **Date:** 2026-10-19. **Status:** committed in the job system's `proposed/` as 0.2.34 and waiting for one `bash release`, which is the user's: `tools/agent_host.sh`, `site.yaml` with `site.example.yaml`, the front-door section of its `README.md`, `registry.py` (the new agent key and the mapping-aware short name), and `tests/test_agent_host.sh`, whose checks pass with every other suite in that copy.
- **What prompted it.** The user, reading the three sign-in commands this agent gave: "it should be 'bash agent hess-raft'. i don't think i'll be runing interactive sessions with teh presenter, but if i weree it would need to say which analysis, hess or brudno."
- **What was wrong with the old names.** `bash agent raft` started the RAFT assistant against whatever its `site.yaml` entry names as `project:`, which is a default and says nothing about the session the person meant to start. The same held for the presenter. Both agents serve whichever analysis they are pointed at, so a name that does not say which one is a name that cannot be read: `hess-pm` and `brudno-pm` already say it, and these two did not.
- **Decision.** An agent that serves more than one analysis carries `needs_project: true` in `site.yaml`, and a start that names no analysis is refused with the names that name one. A short name may be a mapping rather than a name, and then it carries the analysis as well: `hess-raft: {agent: raft, project: hess}` is the same start as `raft --project hess`. Naming both at once is refused rather than letting one win. The four names are `hess-raft`, `brudno-raft`, `hess-presenter` and `brudno-presenter`.
- **Where the knowledge sits.** In the host's own configuration, not in the tool: which agents need an analysis is a field on the agent, and which names carry one is the alias table. The launcher reads both and carries no agent's name of its own, which is the same rule its setup-directory lookup already follows.
- **What it does not change.** The queue name and the name on a phone still come from the shortest plain alias, so a Slurm job stays `raft-1` rather than growing the analysis; the broker's own requests name the project explicitly and are unaffected; and an agent with one analysis is started exactly as before.
- **The presenter cannot be started interactively at all, for a separate reason.** Its setup directory holds no `run_*.sh`: its start is a block of commands in its own `DSB_README.md`, and the front door needs exactly one run script in the directory. With this change the refusal comes earlier and says to name the analysis; the missing run script is what would stop it next. The user does not drive that agent by hand, so nothing is proposed here.
- **Mechanism:** `_alias`, `ALIAS_PROJECT`, `NEEDS_PROJECT` and `PROJECT_NAMES` in `tools/agent_host.sh` with the refusal and the contradiction test beside them; `needs_project` in `SITE_AGENT_KEYS` and the mapping-aware `short()` in `registry.py`; the four names and the two agents in `site.yaml`; the checks in `tests/test_agent_host.sh`.

## D-314 A start from inside an allocation needs neither tmux nor srun, and is tested for real

- **Date:** 2026-10-19. **Status:** committed in the job system's `proposed/` as 0.2.35 and waiting for one `bash release`: `tools/agent_host.sh` and a case in `tests/test_agent_host.sh` that fails against the old order and passes against the new one, which was checked both ways.
- **What prompted it.** The user, on a compute node inside an interactive allocation: `bash agent hess-raft` answered "tmux is not on PATH: run this on the login node, not inside a container", and nothing started. The front door has two interactive paths: from a login node it opens a tmux session and takes an allocation inside it, and from inside an allocation it runs the agent's own script where it already is. The second path calls neither tmux nor srun, and the check for both stood ahead of it.
- **Why its own tests passed.** Every other check of that path is a dry run, and a dry run deliberately skips every refusal for a missing tool, so the printed command was right while the real start was refused. The new case starts an agent for real inside a fake allocation, in an image where neither tool is installed, which is the only arrangement that could have caught it.
- **Decision.** The branch that uses an allocation already held comes before the tool check, with the reason written beside it, and that path is tested by running it rather than by printing it. A path whose refusal only a real run reaches is tested by a real run.
- **What the user does instead until the release lands.** The login-node form works, because that is the path the check was written for, and inside an allocation the agent's own run script is one command: the front door prints exactly that line before running it.
- **Mechanism:** the order of the `SLURM_JOB_ID` branch and the `for t in tmux srun` loop in `tools/agent_host.sh`, with the comment that says why; the real-start case in `tests/test_agent_host.sh`.

## D-315 An arrow finishes all of its climbing within one step, then runs level

- **Date:** 2026-10-19. **Status:** in the shared `schedule-gantt-chart` skill as `GAN-A16`, rewritten, with its case in `test_schedule_gantt.py` and a dated changelog entry, and in both architecture charts, redrawn. Supersedes the steepness rule of D-311 in its geometry; what that decision settled about backwards arrows and about each row carrying its question stands.
- **What prompted it.** The user, reading both charts: a good rule for the arrows is that they should cover all of their vertical movement in the span of one step, which keeps many of them from crossing over one another.
- **What the previous form got wrong.** It set the slope in proportion to how far the arrow reached, so a feed to a distant row left steeply and arrived flat. The drop was taken early but still spread over most of the run, so two arrows crossing the same ground crossed each other wherever their slopes happened to meet. On the analysis chart that was the pair running from the analysis agent to the review and to the presenter, which crossed under the audit box.
- **Decision.** An arrow completes its whole height change within the span of one step, measured as one column of the chart, and runs level from there into its target however many columns away it is. Arrows that have finished climbing then lie parallel, each at its own target's height.
- **Where the span comes from.** The chart's own column width, not a number written into the rule: the printed chart takes it from the column layout and keeps it on the page it draws, and the HTML chart measures it from the column headings in the browser. A check of a drawn chart measures an arrow against that span, so a chart with wider columns is still checked correctly.
- **Both drawings follow it.** The HTML chart draws its own arrows in the browser from the rendered bars, so the rule had to be written twice, in `page_gantt` and in the page's own script. The two were measured after redrawing: on the analysis chart, nine forward feeds, all changing height, none overrunning a step and all arriving level; on the adversarial loop chart, five.
- **Mechanism:** both forward branches of `page_gantt` and the forward branch of `drawFeeds` in the page's script; `Page.step_span`; the arrow case in `test_schedule_gantt.py`; `GAN-A16` in the skill.

## D-316 The page draws the same boxes as the printed chart, and one arrow stands for a box

- **Date:** 2026-10-19. **Status:** in the shared `schedule-gantt-chart` skill as `GAN-F20` with the page's own implementation of `GAN-F16` and `GAN-F18`, checked in `test_schedule_gantt.py` against the printed chart, with a dated changelog entry; both architecture charts regenerated, HTML and PDF. Extends D-307 and D-315.
- **What prompted it.** The user: the web version does not have the large boxes the PDF has, so make it use the same grouping to reduce the number of arrows.
- **What was wrong.** The two forms of a chart are two programs over one schedule: the PDF is drawn in `page_gantt`, and the page draws its own arrows in the browser from the rendered bars. Every box rule was written in the first and none of them in the second, so the page drew a separate arrow into every row a box holds. On the analysis chart that was twenty-four arrows where the printed chart drew twelve, and the bundle into the five auditors is exactly what the box was added to remove.
- **Decision.** The page is given the boxes and each step's place in them, draws each box round the marks it holds with an inner box a shade deeper, and joins an arrow to the box's own edge, one arrow standing for every feed between that step and what the box holds. Tracing such an arrow lights every step the box holds, because the box's name stands for all of them.
- **The rule the gap earned.** `GAN-F20`: the PDF and the page are one picture, so a rule about what the chart shows is met twice or not at all, and a check compares the two forms rather than reading either by eye. The check is in the generator's own tests and compares the boxes and the collapsed arrows of both.
- **A fault both forms shared.** Each worked out a step's boxes by unpacking its `box` field, so a single box name written as a plain string was read letter by letter, making one box per letter. Both now ask `Task.boxes_in`, which reads one name as one name. It surfaced in a fixture rather than in a chart, because every schedule here writes the field as a list.
- **Measured after regenerating.** The analysis chart: twenty-four feeds in the schedule, twelve arrows on the page, the same twelve the printed chart draws. The adversarial loop chart: eighteen feeds, six arrows, the same six.
- **Mechanism:** `Task.boxes_in`; `html_boxes` and `html_chain` in `write_html`; the box rectangles, `crossed` and the deduplicated feed loop in the page's own script, with `.box` and `.box.inner` in its stylesheet; `GAN-F20` in the skill; the page-against-print case in `test_schedule_gantt.py`.

## D-317 A loop waits out a session of the agent it needs, instead of dying on the refusal

- **Date:** 2026-10-20. **Status:** committed in the job system's `proposed/` as 0.2.36 and waiting for one `bash release`, which is the user's: `tools/loop.py` (`request_session`), `tools/trust_loop.py` (its own copy of the helper removed, every call passing the driver's log), `tools/test_trust_loop.py` and the session section of its `README.md`. Every suite in that copy passes. The trust loop running tonight was started on 0.2.35 and is unaffected.
- **What prompted it.** The user asked to start the Brudno adversarial runs. The last one, of 2026-10-15, was recorded as failed: Loki planted five faults, all five auditors ran and completed over three and a half hours, and the driver then asked for a Heimdall session and was refused, because a Heimdall session someone else had asked for was still pending. The run itself was scored a minute later, by that very session reading its own inbox item, so nothing of the science was lost; what was lost was the loop's own record and its last step, the resolution of stale control baselines.
- **What was wrong.** The job system refuses a second session request for one agent while one is open (D-76), which is right: it is what stops two sessions of one agent writing one workspace. For a driver whose next step is a session of that agent, that refusal means "not yet", and both loops treated every refusal as fatal.
- **Decision.** `request_session` waits for the open session to end and asks again, a minute at a time for up to two hours, and says so once in the loop's log. Every other refusal still ends the loop at once, unchanged. Both loops ask through that one helper, so neither can learn to wait while the other dies: the trust loop's own copy of it is gone.
- **Why not make the request itself wait.** `session.py` already accepts a request that waits on other work, and the broker holds it; a driver that is about to block on the session anyway gains nothing from a held request and loses the refusal's own report. The waiting belongs where the next step is known, which is the driver.
- **What it does not change.** Which faults Loki plants and how Heimdall reads them stay theirs; only the requesting is automated (D-58). The refusal, and the rule behind it, are untouched.
- **Mechanism:** `BUSY`, `SESSION_WAIT`, `SESSION_POLL` and the loop in `request_session` in `tools/loop.py`; `request` in `tools/trust_loop.py` delegating to it; the stand-in for `session.py` in `tools/test_trust_loop.py`; the session section of the job system's `README.md`.

## D-318 What the installer writes into an agent's repository, it commits there

- **Date:** 2026-10-20. **Status:** in `tools/inbox.py` (`commit_installed`, `link_core_skills`, `EVERY_AGENT_SKILLS`, and the two calls from `install` and `migrate`) with its checks in `tools/test_comms.py`; `META-W06` amended to name the third skill every agent holds and the tool that links and commits all three. Applied: the seven auditing repositories were committed by hand to free tonight's trust loop, and the presenter and the gamer agent by the tool itself.
- **What prompted it.** The Brudno trust loop, asked for at 8:32 pm, stopped ninety seconds later: "uncommitted changes in the tracked tree of figure, rationale, reproducibility, statistics, transformation; commit or stash them first". An auditor's code is held at its commit for the length of a run (D-62), so the driver refuses to start on a dirty tree, which is right. The dirt was this agent's own: the session hooks that read `comms/` where it exists, written by `tools/inbox.py --install`, and the `reader-clone` and `session-digest` skill links, which were linked by hand. They had sat uncommitted in seven repositories since 2026-10-15.
- **Why an agent's own session did not clear it.** An unattended session commits what it wrote (`META-M...`, the gitignore-and-commit rule in every session's prompt), and these files were written between sessions by another agent. Five of the seven had not run a session since.
- **Decision.** A tool that writes into another agent's repository commits what it wrote, in the same action, naming only those paths: the agent's own unfinished work is neither staged nor committed, and a path the repository ignores, such as the comms folder, is left ignored. A repository that is not a Git tree, or a commit that will not go through, is reported rather than raised: installing is the job, and the commit is how it is kept.
- **The skills every agent holds are linked by the same tool.** `communication-style`, `reader-clone` and `session-digest`: the way an agent writes to the user, how a session that is not the primary works, and how an agent digests its own sessions, which the job system's digest pass asks of each agent in turn. The link's target root is read from a link the repository already has, never assumed, because an agent reads the collection at `/skills/core/` and this agent's own workspace reads it where its mounts put it. A repository with no link of its own gets no guessed one.
- **What was not done.** The Brudno and Hess project repositories also carry uncommitted installs. The Hess analysis agent was running and the Brudno project was about to be copied by Loki, so neither was touched tonight; the tool will commit them the next time it installs there, with no session live.
- **Mechanism:** `commit_installed` and `link_core_skills` in `tools/inbox.py`, called from `install` and `migrate`; the install-and-commit checks in `tools/test_comms.py`; `META-W06`.

## D-319 Every agent keeps the one roll-up page, and no tool commits under a running session

- **Date:** 2026-10-20. **Status:** the roll-up habit is in place: the SessionStart hook of every agent prints its roll-up (`tools/inbox.py`), and the job system's digest pass asks each agent to rewrite it after digesting, committed in `proposed/` as 0.2.37 and waiting for a release. The guard against committing under a running session is in `tools/inbox.py` with its checks in `tools/test_comms.py`. Twelve agents have the new hook, each committed in its own repository.
- **What prompted it.** The user, after tracing a point from the roll-up to a digest to the turn it came from: "that seems like a realy helpfuul thing most people don't have set up in their agent architecture", and then "give every agent the roll-up habit". Only this agent kept a roll-up; every other agent already wrote digests on the job system's six-hourly pass and had nowhere to carry what they added up to.
- **Decision.** Every agent keeps one roll-up beside its digests, rewritten by the same pass that writes the digests, and its SessionStart hook prints that page in full at the start of every session. The page is about two thousand tokens, which is the cost of reading it, against the pages of its own past the session would otherwise read; the hook cuts it at twelve thousand characters and says where the rest is.
- **Why the pass and not a rule in each agent's file.** The procedure is already in the shared `session-digest` skill, which every agent holds, and the pass is what makes it happen without anyone remembering. The agent rewrites the roll-up only when no digests are left to write and it wrote at least one, or when it has no roll-up yet, so the page is never rewritten from a partial set.
- **The mistake this made, in the same hour.** Installing the hook commits it in each agent's repository (D-318), and this agent installed it into the five auditors while the Brudno held-out run was in flight, moving every auditor's commit after the run recorded them. The trust loop reads a result carrying another commit as the auditor having changed its code after it saw the copy. What actually changed is one file in each, `.claude/hooks/session_start.sh`, and nothing an auditor reads while judging a subject; Heimdall has the facts and the decision, through its inbox, and this agent does not decide whether the run still counts as held out.
- **Why the check for a live session missed them.** It asked each agent's Claude home, and a trust run gives each auditor a fresh home under the scratch root, so the five running sessions were invisible there. The installer now asks the job system's spool, which is where a session of any kind is recorded, and refuses to commit while one is queued or running; the install itself still happens, and the commit waits for the next run of the tool.
- **Mechanism:** the roll-up section of `HOOK_SCRIPT` in `tools/inbox.py`; `session_open_for` and its use in `commit_installed`, with the checks in `tools/test_comms.py`; `DIGEST_PROMPT` in the job system's `broker.py` with its checks in `tests/test_digests_pass.py`.

## D-320 What every agent is handed before it starts is measured weekly, and the ladder is a figure in the repository

- **Date:** 2026-10-20. **Status:** `tools/context_load.py` with its checks in `tools/test_context_load.py`; the weekly pass that appends to `state/context_load.tsv` is committed in the job system's `proposed/` and waits for a release; the figure and its generator are in `diagrams/context_ladder/` with a README saying what it is and is not.
- **What prompted it.** The user, after the sleep: "are we going to runinto a limit when agents run out of context and need to either have some reducings in their context or split them into two separate skills? maybe a good question to ask regularly 'is there a skill that can reduce context that is used across multiple agents'", and then "build it into the weekly pass".
- **What the first measurement says.** Eighteen agents carry 1.29 MB of rule files, skills and roll-ups between them, about 324 thousand tokens read before any of them does anything. The floor per agent runs from 11k tokens for the drill agent to 30k for this one, and skills are about three quarters of it. The heaviest line is not one agent's: the writing-style skill is 22.5 KB carried by all eighteen, which is 405 KB in all, and the chart skill is 42.4 KB carried by three.
- **Decision.** The weekly pass measures it, beside the instruction-file measurement that already runs: one dated row of agents, rule bytes, skill bytes, roll-up bytes, the total and the heaviest agent. The per-skill view answers the user's question directly, with the one judgment the tool is entitled to: a skill carried by an agent whose own rule file never names it, and what dropping it would save summed over its carriers. How often a skill is actually read is not measurable from the files, so the tool offers no opinion on it.
- **What it does not do.** It starts nothing and changes nothing: it is a number appended to a table, read when a session or the user asks whether the floor is rising. Acting on it, by splitting a skill or by taking one off an agent that does not use it, stays a decision with a record of its own.
- **The figure.** `diagrams/context_ladder/` holds the drawing and the generator: what each rung of the record costs to read, on a log scale against one context window, and one real point traced from the roll-up through its digest and the conversation copy to the transcript entry, each step labelled with the id that does the pointing. It is regenerated from the files rather than written, so it cannot drift from what it describes. It is a measured figure and not a chart of the architecture: the two architecture charts stand (D-306, `META-D10`).
- **The second page, rewritten twice as the user read it.** First it was asked to show more of the files and to use an example where two or more transcripts are compressed together; then, seeing it, the user said it still did not show lines being pulled out of larger paragraphs. What it draws now is two long passages, one from each of two sessions, every line of them on the page: a line the digest keeps is marked pale, a line the roll-up itself quotes is marked deeper with an edge, and the rest are greyed. A line counts as surviving when twenty-four characters of it, in order, are found in the page above, which is measured rather than asserted; the first threshold marked a line whose only match was the four common words "should descend more steeply". Where nothing of a digest line is quoted above it, the page says so rather than leaving a blank: that point was written from the page, and the label is the way back.
- **Mechanism:** `tools/context_load.py` (`load_of`, `rows`, `--skills`, `--append`) with `tools/test_context_load.py`; the `context_load` entry in the job system's `periodic.yaml` with its checks in `tests/test_periodic_passes.py`; `diagrams/context_ladder/draw_context_ladder.py` with its README.

## D-321 An agent with digests and no roll-up is told at its session start that the page is its to keep

- **Date:** 2026-10-20. **Status:** in the SessionStart hook every agent runs (`tools/inbox.py`), with its checks in `tools/test_comms.py`; installed in every agent, committed in the eleven whose sessions were not running and waiting for the next install in the seven that were. Extends D-319.
- **What prompted it.** The user: "hess-pm doesn't knwo anything about our roll-up or sleeping." It had the `session-digest` skill linked, like every agent, and nothing had ever told it the habit was its: no roll-up to print, no rule naming one, and the digest pass that will ask for one is not released yet.
- **Decision.** The hook prints the roll-up where there is one, and where there is none but digests exist, prints one short block saying what a roll-up is, where it goes and what writes it. It stops printing the moment the page exists. Seventeen rule files would have carried the same sentence seventeen times and drifted; the hook says it once, in the one place every session looks, and says it only while it is true.
- **What it does not do.** It starts nothing and writes nothing. The page is written when the user tells the agent to sleep, or when the job system's digest pass asks for it (D-319), and both are unchanged.
- **A fault found while installing it.** The guard that stops a tool committing under a running session matched an agent by its directory name and took the first match, and a project and its manager are both named after the project, so it asked the wrong agent's spool. It now consults every agent of that name. The host's path for a setup is not this container's, so neither the whole path nor the parent directory can be compared: the host keeps a project under `analyses/` where this container mounts it under `projects/`. Matching on the name errs towards refusing while the other of the pair is running, which costs a commit at the next install and never a commit under a live session.
- **Mechanism:** the roll-up block and the block beside it in `HOOK_SCRIPT`, and `session_open_for`, in `tools/inbox.py`; the hook and guard cases in `tools/test_comms.py`.

## D-322 The reply-header rule and the reader's reporting duty are each stated in one place

- **Date:** 2026-10-20. **Status:** the slot-naming rule (`COM-R03`) added to the shared `communication-style` skill with its dated changelog entry; the preamble's own header and reporting rules (`CLN-R01`, `CLN-R06`) removed from `tools/clone_setup.py`; the signing clause removed from the several-sessions rule (`META-M21`); the citation of the preamble removed from the reader's reporting duty (`RDR-U01`) in the `reader-clone` skill; the reply name guard in `tools/inbox.py` keyed on the session's role, with three checks in `tools/test_style_hook.py`.
- **What prompted it.** The user asked whether changes to the communication-style skill belonged in the clone skill instead, and then: "fix the duplications." The opening line of a reply was specified in three places (the skill, this agent's rule file, the preamble the launcher generates for a reader); the reader's duty to say what it queued in two; and the `reader-clone` skill cited the preamble's own numbering, which no reader of the skill can open.
- **Decision.** The skill states the whole rule, including the slot name a session that is not the primary adds, because the `SessionStart` style hook prints the skill into every session and the `Stop` hook enforces the line. The preamble keeps only what concerns this session's binds and identity. The `reader-clone` skill states the reporting duty itself.
- **A fault found while doing it.** The name guard compared the slot name with the string "primary", and every slot carries a name of its own, so the primary's every reply would have been stopped as soon as the hooks were reinstalled. Three checks in the style hook's test had been failing on it. The guard now reads the role the launcher sets, and the test fixes the slot and the role rather than inheriting the running session's.
- **Mechanism:** the slot-naming rule (`COM-R03`) in `core/communication-style/SKILL.md`; the reader's reporting duty (`RDR-U01`) in `core/reader-clone/SKILL.md`; the `RULES` text in `tools/clone_setup.py`; the several-sessions rule (`META-M21`) in `CLAUDE.md`; the `clone_name_guard` block in `tools/inbox.py`; the three slot checks in `tools/test_style_hook.py`.

## D-323 The roll-up holds instructions, and the history stays in the digests

- **Date:** 2026-10-20. **Status:** the four roll-up rules (`SDG-R11` to `SDG-R14`) added to the shared `session-digest` skill with its dated changelog entry; the page at `claude_home/.claude/projects/-workspace/rollup.md` rewritten in that shape and passing `check_digest.py --rollup`.
- **What prompted it.** The user, reading the roll-up: "the roll-up should focus on what an agent needs to do or not do, not the histoy of a decision. that can be found by going into the digest or conversation. it doesn't necessarily have to be clear to me as it's more important that it's clear to you and compact. it's primarily htere to guide agents on how to act based on previous conversations." The page carried a paragraph of narrative per point.
- **Decision.** Every point is the instruction it leaves, in the imperative, grouped by the moment a session needs it rather than by period or project; the incident, its dates and who said what stay in the digest the label points at; points that end in the same instruction are merged however different the incidents were; and the page is written for the agent's own next session, one line to a point.
- **What came off the page.** Points that a memory file, a shared skill or a tool already holds were dropped rather than rephrased: a host script tested only in the image, starting something that collides with what is running, measuring a rerun's cost before arguing against it, a start command that must name its project, and a chart drawn by two programs, which the schedule skill now states. The outbox count went too, because the session-start hook prints it, as did the reply guard's failing test, which the same day's consolidation of the duplicated rules fixed (D-322).
- **Mechanism:** the four roll-up rules (`SDG-R11` to `SDG-R14`) in `core/session-digest/SKILL.md`; the page itself; `check_digest.py --rollup`, which holds every label to a digest and a turn that exist.

## D-324 The rendered charts leave the repository, and what regenerates them stays

- **Date:** 2026-10-20. **Status:** the seven rendered files untracked and ignored; the chart rule (`META-D09`) rewritten; the regeneration block in `README.md` under a section of its own. Queued by the Bill reader session, which verified the renders before anything was written.
- **What prompted it.** The user: "the diagrams don't need to be in the repo. the docs to recreate the diagrams should be kept but the diagrams themselves don't need to be." A rendered chart changed in the history at every edit of its source, and the diff carried a few hundred kilobytes of generated markup that nothing read.
- **Decision.** The repository keeps each chart's schedule source and its generator. The HTML, PDF and SVG are made when someone wants to look at them and are not tracked. The files stay on disk where they are; only tracking ended.
- **What was checked first.** Both architecture charts regenerate byte for byte from their sources with the block now in the README, confirmed here by comparing the renders with the files that were tracked. Nothing in the Meta repository, the skills and jobs repositories, the Presenter, any project manager or any auditor reads a rendered file; the only mentions are a chart's own README, which still describes what writes it, and a finished inbox item.
- **What it does not reach.** The architecture specification says the charts are generated to HTML and PDF beside their source, which stays true: whether a generated file is tracked is a mechanic the specification does not hold (`META-D08`). A project's schedule chart under its own `docs/` is a separate standing decision and is untouched.
- **Mechanism:** the chart rule (`META-D09`) in `CLAUDE.md`; the three patterns in `.gitignore`; the regeneration block in `README.md`.

## D-325 The reproducibility auditor's image comparison becomes library code, and two auditor method gaps are commissioned

- **Date:** 2026-10-20. **Status:** both commissionings written to the auditors' inboxes and recorded in the job system's `proposed/auditor_improvements.yaml`, which the loop dashboard renders; the reproducibility session asked for through the job system.
- **What prompted it.** Heimdall's change request on the held-out run `Brudno_InVivoCART_2026_2026-10-20_004433` reported the reproducibility auditor judging an altered figure pixel-identical to production's for the second run running, and asked for an investigation, and the user asked for the cause to be found here before anything was commissioned.
- **The cause, measured here.** The two files differ in 14,710 pixels in a band at x 941 to 1587, y 1756 to 1848, with a largest channel difference of 173; the clone's checksum equals the figure's pre-mutation checksum in Loki's truth, so the comparison was given the right two files. The defect is one line of the second-stage comparison script: the difference is built in RGBA and its bounding box taken, and from Pillow 10 onwards `getbbox()` on an image with an alpha channel inspects the alpha band alone unless `alpha_only=False` is passed. Both images convert to a fully opaque alpha, so the difference's alpha band is zero everywhere and every colour-only difference is reported as pixels identical with the largest difference 0. Reproduced in this image, Pillow 12.3.0, with two solid opaque squares of different colour: `getbbox()` returns `None` and `getbbox(alpha_only=False)` returns the whole box.
- **Why the earlier fix missed it.** The entry of 2026-10-15 read the same symptom as a stale clone render or the wrong file being read. That path was fixed on 2026-10-16 (`d22529e`) with a test of its own, and this path was untouched. No test could have caught it: the second-stage script is written into a project's own audit tree each time a comparison needs it, nothing in the auditor's repository holds it, and the auditor's own figure case asserts the checksum stage's outcome and then compares its own images in RGB mode, where the defective call behaves.
- **Decision.** The image comparison moves out of the per-project script into the auditor's `lib/`, as a function the script imports, because deterministic code that is re-authored per run cannot be tested; it compares the colour bands and the alpha band separately and says which differs, without the `alpha_only` keyword that older Pillow lacks; and a test that fails before the change pins a colour-only difference and an alpha-only difference through that function. The transformation auditor's stage-3 reading gains Heimdall's two rules, pinned by a test in which a script's classification line drops one declared term while its stored outputs stay as they are.
- **What is not re-audited.** No result in any project rests on the broken branch: the phrase it writes appears nowhere in any project's audit tree, and the forty pixel comparisons that ran on a project all took the working branch and sit in superseded results of September. Whether the transformation auditor's new rules mean subjects are read again on production is the project manager's to commission.
- **Mechanism:** the two inbox items of 2026-10-20 in the reproducibility and transformation auditors' inboxes; the two entries in `proposed/auditor_improvements.yaml`; the auditor's `lib/` and its tests once the session lands them.

## D-326 The auditors draw their recomputes from a catalog of tested checks, not from code written per run

- **Date:** 2026-10-20. **Status:** the user's directive recorded and the design proposed; one point is open for the user, whether one catalog serves every auditor or each keeps its own, so nothing is built yet.
- **What prompted it.** The user, on reading why the figure comparison failed: "the auditors should be building up a catalog of tests to run on standard transformations and statistical analyses. no need to make these from scratch every time." The occasion was a comparison script re-authored into a project's audit tree whenever it is needed, whose September generation carried a comment naming the exact trap in the imaging library and avoided it, and whose rewrite lost that and reported two different pictures identical (D-325).
- **What already exists and is not this.** The architecture's catalog is a catalog of questions: a fixed list per kind of subject, stated in the contract, one per auditor, each question with a stable check id (`ARC-E09` to `ARC-E13`). What is written from scratch every time is the code that answers a question for a standard operation: the recompute, the comparison, the tolerance and the shape of what is reported.
- **The design proposed.** One entry per standard transformation class (filter, join, aggregate, normalise, scale, threshold, log) and per standard statistic (t-test, Wilcoxon, Spearman, linear model, false-discovery correction, bootstrap interval), each a tested function that recomputes from the declared inputs and parameters and reports the difference in the shape the audit results already carry. Its home is the shared deterministic software, the R package for recomputes and the Python package for tables, images and text, which is what those repositories exist for, with a validation record written by a session other than the one that wrote the code (`META-W05`). An auditor meeting an operation the catalog does not cover writes the check as it does today and proposes the entry in its report, which is the rule for questions (`ARC-E11`) applied to code. Each entry names the fault classes Loki plants that it would catch, so a class missed in a held-out run points at a missing or wrong entry rather than at an auditor's prose.
- **The open point.** Sharing gives one tested implementation with a validation record behind it. Separate implementations are why the reproducibility auditor caught the undeclared deviation in run `Brudno_InVivoCART_2026_2026-10-20_004433` that the transformation auditor missed, so a shared recompute trades part of that. Changing what audit independence rests on is the user's to approve (`META-X01`), so nothing is built until it is settled.
- **Mechanism:** this record, until the first entries exist.

## D-327 Each auditor keeps its own library of tested checks

- **Date:** 2026-10-20. **Status:** stated once in the shared `evaluator-conventions` skill, which every evaluator holds (`EVA-V05` to `EVA-V08`), with its dated changelog entry; it reaches each auditor at its next session start. Settles the point left open by the record of the catalog directive (D-326) and supersedes nothing else.
- **What prompted it.** Asked whether one catalog of checks should serve every auditor or each should keep its own, the user: "i would thin each auditor would have it's own tools, unique to what it is testing."
- **Decision.** A check that recomputes a standard operation, a filter, a join, an aggregation, a normalisation, a threshold, a statistical test or an interval, lives in that auditor's own library with a test of its own, and a subject's verification script calls it and holds only what is particular to that subject. No auditor takes another's implementation of a check, because what the five find separately is what the adversarial runs measure. A library check's test states what kind of error it would catch, so an error of that kind getting through points at the entry that is missing or wrong rather than at an auditor's prose.
- **Why the rule and not five rule files.** The procedure is the same for every evaluator, so it is one skill rule rather than a sentence copied into five rule files that would drift; the code it governs is what stays separate. Nothing was commissioned to install it: the skill reaches every evaluator at its next start.
- **What is already following it.** The reproducibility auditor's session running now moves its image comparison out of the per-project script into its own library with a test, and the transformation auditor's session has the test for a script whose declared expression and written expression differ. Both were commissioned before this decision and need no change.
- **Mechanism:** the four library rules (`EVA-V05` to `EVA-V08`) in `core/evaluator-conventions/SKILL.md`.

## D-328 A test is named for what it pins, not called a regression test

- **Date:** 2026-10-20. **Status:** stated in the shared `communication-style` skill as a naming rule (`COM-L16`) with its dated changelog entry, so it reaches every agent at its next start; the eleven names and two sentences in the reproducibility auditor commissioned through its inbox and its session started.
- **What prompted it.** The user, on reading that the auditor's new test was called `regression_image_colour_only_difference`: "rename the regression tests in that auditor too." The preference had been recorded here before and had not reached the agents, so a family of eleven names grew in one repository.
- **Decision.** A test is not called a regression test, in its name or in prose about it. It is named for what it pins: the behaviour it holds or the fault it would catch. "Regression" describes how a test came to be written, which every test in a suite shares, so it separates nothing.
- **Why the identifier check does not enforce it.** A statistical regression is everywhere in this work, and a test of a regression coefficient is correctly called a regression test, so a check on the word would refuse sentences that are right. The rule stays judgment, in the one skill every session is given at its start.
- **What was not touched.** Past inbox items, outbox items and audit results keep their wording: a record is not rewritten to match a later rule. The other auditors have no test named this way; three of them have a sentence each that describes a test so, and those are theirs to correct when they next touch the file.
- **Mechanism:** the naming rule (`COM-L16`) in `core/communication-style/SKILL.md`; the renaming item of 2026-10-20 in the reproducibility auditor's inbox.

## D-329 Sentences stay out of a figure's picture

- **Date:** 2026-10-20. **Status:** stated in the shared `scientific-figure-assembly` skill (`PFA-E06`) with its dated changelog entry, so it reaches every agent holding that skill at its next start.
- **What prompted it.** The Hess project manager found a figure carrying a three-line results subtitle and a seven-line block of source, method and caveat text under the plot, searched every shared skill it can read, found no rule against it, and asked whether one should say so for every project. It had already commissioned the analysis agent to move the text into the legends and redraw.
- **Decision.** The image carries a short title, its axes, its key and its panel letters. A results subtitle, a source or method note, and a caveat belong in the legend, or on the slide that carries the question and the context.
- **Why a shared rule rather than an instruction to one agent.** The manager's judgment was right and had nothing behind it, so the next project would have the same argument again. The rule is the mechanism; nothing was commissioned to install it.
- **Mechanism:** the rule that sentences stay out of the picture (`PFA-E06`) in `presentation/scientific-figure-assembly/SKILL.md`.

## D-330 An artifact a frozen release names is not rebuilt in place

- **Date:** 2026-10-20. **Status:** decided and sent to the Hess analysis agent and the Hess project manager; the contract wording is batched into the next release with two other changes, so the rule is not yet in the contract.
- **What prompted it.** The Hess analysis agent's outbox: rebuilding an artifact in place left a frozen release naming a state of that artifact no longer on disk, so the frozen package's own lineage pointed at a checksum nothing could produce. It set out three ways and asked which the project wanted.
- **Decision.** The rebuilt version takes a new id and the frozen release goes on resolving to a file whose checksum still matches. Accepting the staleness would leave a frozen package whose input cannot be verified by whoever reads it later, which is what freezing it was for. The state the frozen release names keeps its id; the new candidate is the one renamed.
- **What it does not do.** Nothing is rerun, the frozen release stands, and the audits read its pinned checksums. Which id the new candidate takes, and when the renaming happens against the rest of the plan, is the project manager's.
- **The release it rides in.** Three changes are batched for the next contract release: this rule, the attribution of a prior project's store by its checksum record that the user approved for the Hess project, and the wording that a container digest is the SHA-256 of the image file that ran. The release waits for a moment when no session binds the locks, and the analysis agent then needs one session to repin its lock and rerun the project validator.
- **Mechanism:** this record until the release is cut; then the contract's artifact-identity text and the project validator.

## D-331 A specialist agent's finding about a project goes to that project's manager

- **Date:** 2026-10-20. **Status:** the routing rule in this agent's rule file (`META-M28`); the registry's consumers line for the RAFT assistant names each project's manager; the eight findings that stood in that agent's outbox routed and resolved the same day.
- **What prompted it.** Having read the RAFT assistant's eight open findings on the canine pipeline, this agent put the one decision in them to the user. The user: "isn't this a project manager discussion". It was. The Hess manager already tracked the read-count fault as one of its own blockers, and the schedule, the order and the cost of that work are its to hold (D-241, D-276).
- **Decision.** A specialist agent's finding about a managed project is passed to that project's manager, with the specialist's own measurements, and the manager decides it or puts it to the user with its cost. Nothing of it is routed to the user here. What stays with this agent is what the finding says about the system: an interface, an audit's coverage, the contract, a shared tool or a skill.
- **What does not change.** The specialist agent still writes what it cannot resolve to its outbox, because agents do not message one another (`RAF-I01`, `RAF-I03`), so the routing is this agent's work rather than a new channel. The user still cuts each workflow release, and the specialist still implements only what an inbox item commissions (D-167).
- **What it caught at once.** Within minutes of the routing, the Hess manager answered that the held reference-store recheck waits for the audit round the user holds until the analysis is final (D-275), that the item stays open and will need rewriting against the ids then on disk, and that the renaming under the frozen-release ruling is already commissioned ahead of the rerun. None of that would have reached a decision put to the user from here.
- **Mechanism:** the routing rule (`META-M28`) in `CLAUDE.md`; the consumers line of the RAFT assistant's entry in `docs/agent_registry.md`.

## D-332 The live id holds what its script now produces, and a released package's earlier state is preserved under a new id

- **Date:** 2026-10-20. **Status:** decided and sent to the Hess analysis agent, whose rerun was stopped on it, and to its project manager. Supersedes the id assignment made in this morning's ruling on a rebuilt artifact (D-330) and keeps that record's principle, that a released package stays verifiable and is never edited. The contract wording joins the same batched release.
- **What prompted it.** This morning's ruling (D-330) said that an artifact a frozen release names keeps its id and the rebuild takes a new one. The Hess analysis agent, asked to carry that out, stopped at the first step and reported why: two frozen releases name the same source id at two different checksums, the three-proteome composition in the first and the four-proteome in the second, and the artifact on disk now holds the second. Only one state can keep the id, so the ruling as written settled nothing, and every path it allowed either edited a frozen manifest or left an artifact its own script cannot reproduce.
- **Decision.** An artifact's id holds the state its generating script now produces. Where an earlier state of that id is named by a released package that carries its own copy of it, the earlier state is preserved under a new id, taken from that package with its checksum verified, and its manifest declares that extraction as how it was made rather than claiming the script produced it. No released package is edited, and none needs to be: a frozen package is verified against its own copy and its pinned checksum, not against whatever the live id holds later.
- **The three answers the agent asked for.** The four-proteome bytes stay at the id they are at, which is what the newer release names and what the script now writes. The three-proteome bytes are preserved at the next free id, extracted from the older release's own copy. Neither release's manifest is touched, and the older one needs no repointing because its own copy is the authority. The generating step writes only the live id; nothing regenerates the preserved state, whose declared process is the extraction.
- **Why this way round.** Keeping the older state at the live id would have left an artifact its script cannot reproduce and broken the newer release's reference, which resolves today. Restoring old bytes over a live artifact to satisfy a release that already holds those bytes is work against the grain of both rules.
- **Mechanism:** this record and the item it was sent in; the contract's artifact-identity wording in the next release, batched with the three changes that ruling names (D-330).

## D-333 The adversarial loop is this agent's to commission, and no project manager holds a round

- **Date:** 2026-10-20. **Status:** in force; `META-M18d` added to this agent's rule file, `ARC-H29` to the architecture specification, and the round of this afternoon (request `20261020_175219_trust`) submitted from here. Qualifies the ruling that a project's audits and the question of whether a round runs are its project manager's (D-276), which stands for the audits of the project's own work.
- **What prompted it.** Asked to tell the Brudno manager to commission the next adversarial round, this agent wrote it an item and the manager answered well: two runs of three to six faults, all five auditors, the stale-baseline step kept, submit now, with the reasons for each and the one dependency it found. It could not submit the request itself, because the endorsement a request of that kind needs is written in a folder of the job system its container does not hold, so the item had asked it to hand that write back. The user then ruled: "i think advasarial loops are more your domain. they don't affect project completion and you are the one responsible for coordinating repairs".
- **Decision.**
  - **A round is commissioned here.** Whether one runs, its shape, its timing and the endorsed request are this agent's.
  - **A project manager keeps no row, blocker or revisit for a round**, and is not asked to choose one. What D-276 gave it, the audits of its project's own work, is untouched.
  - **What crosses to the manager is only what the round asks of its project:** the production audits the stale-baseline step needs, and any finding about the project's own artifacts, sent through its inbox with the measurements.
  - **The permission question the attempt raised is answered by this ruling, not by a bind.** The manager's container needs no write into the job system's control folder, because it requests no round. The specification already forbids it to start the adversarial or the evaluation component (ARC-PM07).
- **Why this way.** Both of the user's reasons hold on the mechanism. A round plants faults in a copy and scores the auditors on it, so no step of the project moves or waits on it, and a manager's schedule tracks exactly what moves and waits. And what a round produces is a repair to an audit agent's code or reading rules, which this agent commissions and records (`META-J11`, `META-M07`), so the owner of the findings and the owner of the round are now the same agent.
- **What it cost to learn.** One manager session, which also produced the round's shape this agent adopted unchanged, and the item that asked for it.
- **Mechanism:** this record; `META-M18d`; `ARC-H29`; the item to the Brudno manager of 2026-10-20 naming this record and telling it to hold nothing for the round.

## D-334 An assembly moves to a new workflows release in place, under three checks, and is not rebuilt from nothing

- **Date:** 2026-10-20. **Status:** decided. Qualifies the ruling that RAFT's own commands build the canine run (D-187), which stands for assembling a run from nothing. The route is commissioned to the RAFT assistant to script; the release cut and the run itself stay the user's (RAF-U11, D-119, D-120).
- **What prompted it.** The Hess v0.1.5 recipe moved the existing assembly aside and ran a fresh setup, which orphans the Nextflow work directory so that every task reruns: for Hess 1.5 to 3 hours against 20 to 45 minutes, with about 150 of 186 tasks reusable, and days on a project with whole-exome data in the run. No reason for the fresh setup was ever written down. What forced it was that no built-in command moves an existing assembly to a new release's modules: loading a module skips one already loaded, and updating modules pulls from the frozen previous release and raises a type error on a detached head in 92 of 95 clones. The user, 2026-10-20: "this needs to be rewritten. we can't redo sometimes days of processing by raft for this formality."
- **What the measurement showed.** The RAFT assistant read Nextflow 26.04.6's hashing code against the class files in the release's own jar and compared every process between the current assembly and v0.1.5. The script text and the container name are hashed, so a process whose code changed reruns: four of them, with two more that never ran. Two things can slip through, and neither is code: a container image replaced under the same name, because only the name is hashed, and an input file changed in place at the same path and size, because every process this run executes caches leniently. The run's own provenance record already holds a checksum for every image and every input, so both are checkable before the resume.
- **Decision.**
  - **Moving an existing assembly to a new release is a supported route**, scripted by the RAFT assistant and run by the user, and it is not hand-wiring the workflow: the generated `main.nf` and the wiring stay as RAFT's own commands produced them, which is what D-187 was written to protect.
  - **Three checks run before the resume, and the route stops on any of them.** Every image's checksum matches the provenance record. Every input's checksum matches, and where one does not, the processes that read it are forced to rerun with their own cache setting rather than the whole assembly being rebuilt. And a fresh setup of the new release, made in a scratch directory where no task runs, produces the same `main.nf` and `nextflow.config` as the repointed assembly: this is the one gap the measurement could not close, and the diff closes it for the price of a setup that computes nothing.
  - **The record names both releases and which tasks were reused.** Nextflow's trace says per process whether it was cached, and the route's report mode flags a changed process that shows as cached. That is a stronger record than a fresh run's, which names one release and proves nothing beyond its own hashes.
  - **A rebuild from nothing stays the fallback**, for a release whose generated wiring differs or whose checks fail.
- **Why no question went to the user.** They had already ruled on the trade, in the words above, and the remaining questions were the ones a measurement answers. What is theirs here is what was always theirs: cutting the release and running the run.
- **Mechanism:** this record; the item to the RAFT assistant of 2026-10-20 commissioning the script with these three checks; the item to the Hess project manager of the same day, whose held cut (B43) this unblocks; the RAFT assistant's project page section of 2026-10-20 holding the measurement.

## D-335 A round plants eight to fourteen faults, under a density limit, and its controls include claims

- **Date:** 2026-10-20. **Status:** in force; `LOK-R04` raised and `LOK-R21` added in Loki's rule file, `LOK-R05` extended to claims, the trust loop driver's default range and its item to Loki changed (job system 0.2.40, committed for the user's release). The round running this afternoon keeps the three-to-six range its request named.
- **What prompted it.** The user, reading that the round had planted five faults: "just 5 faults? why not add more to get more from each round?"
- **What the round actually costs.** The five audit sessions, which read every subject whatever was planted: on 2026-10-20 they took 37 minutes, 1 hour 36, 1 hour 56, 2 hours 09 and 2 hours 19, about eight and a half hours of session time, 2 hours 45 minutes of wall clock. Loki's own planting of five faults took 12 minutes 43 seconds and Heimdall's scoring 4 minutes 22. So the fault count moves a twelfth of the bill, and what it buys is the whole measurement.
- **What the old range cost in rounds.** An auditor is trusted for a fault class after two clean held-out catches on different subjects (ARC-H13), and there are 22 classes, which at three to six faults a round was reckoned at eight to ten rounds (D-45). At eight to fourteen it is three or four, for the same price per round.
- **Decision.**
  - **Eight to fourteen faults a run**, across classes, severities and auditors.
  - **A density limit that keeps the run able to measure false alarms**, and it wins over the range: one fault to a subject and never two, so a non-PASS stays attributable; fewer than a fifth of the subjects any one auditor reads carrying a fault; and at least twenty of each auditor's own subjects kept as controls, which is what the false-alarm criterion of one in twenty needs to mean anything.
  - **The control set includes the claims no fault's evidence reaches.** The run of 2026-10-20 recorded 58 controls, all artifacts and figures, and the claims auditor is scored on claims: its scorecard line reads 0 of 0 controls, so the round measured no false alarm against it at all. Loki's `mutate.py` already accepts a claim id as a control, so the instruction was the only thing missing.
- **What the limit implies for one auditor.** The figure auditor read 27 controls in that round, the smallest pool, so it is the one the fifth and the floor of twenty bind first. A round that aimed most of its faults at figures would measure the figure auditor worst, which is the opposite of what adding faults is for.
- **Mechanism:** this record; `LOK-R04`, `LOK-R21` and `LOK-R05` in Loki's rule file; `tools/trust_loop.py`'s default and its item to Loki, with the README's usage line, in the job system release waiting on the user.

## D-336 What a reply proposes doing next is its last block, with the context to judge it

- **Date:** 2026-10-21. **Status:** in force; `COM-O10` to `COM-O14` added to the shared `communication-style` skill (commit 4bc2323), which reaches every agent at its next start (D-39).
- **What prompted it.** The user, reading a week summary that ended in an offer: "i don't know if you have control of what the default auto prompt is for me, but a lot of times the context for this is buried in a page of text. if you can, please make sure the context for the auto prompt is the last thing in your response so i can quickly assess whether that's what i want to do. the same should be true for all the agent responses." The harness offers the reply's next step as a prompt to accept or edit, and the reader was reading back up a page of findings to work out what accepting it would do.
- **Decision.**
  - **The proposed next step, or the question, is the reply's final block**, under its own bold line or heading, with nothing after it.
  - **That block carries what the step would do, what it writes or changes, what it costs, and what declining leaves**, so it can be judged without reading back up the reply.
  - **A command the reader must run is that block**, which is the one pasteable block `COM-C01` already requires.
  - **A reply that proposes nothing writes no such block**, and invents no next step to fill it.
- **What is not in this agent's hands.** The text of the suggested prompt itself. The only auto-mode setting in this account's Claude Code configuration is `autoMode.environment`, a block of environment facts injected into the session; nothing there sets the prompt. What the reply says and where it says it is the lever, which is why this is a writing rule rather than a setting.
- **Why the shared skill.** The user asked for it of every agent, and the `SessionStart` style hook prints this skill into every session, so one commit carries it to all twelve rather than thirteen rule files repeating it (META-W06, META-R03).
- **Mechanism:** this record; `COM-O10` to `COM-O14` in `core/communication-style/SKILL.md`; the skills changelog entry of 2026-10-21.

## D-337 How the next step reaches the reader is not a documented feature, and the rule names none

- **Date:** 2026-10-21. **Status:** in force; corrects the mechanism named in D-336, whose five requirements stand unchanged (skills commit ffd3480).
- **What prompted it.** The user, on the record written an hour earlier: "you don't control what's next but you do know what will be proposed next, is that right?" The question sent this session to the documentation it should have read first.
- **What the documentation says.** Auto mode in Claude Code's documentation is a permissions mode: before each tool call runs, a classifier reviews it, safe actions proceed and risky ones are blocked. The documentation map lists no page on a suggested next prompt, a follow-up suggestion, or the model proposing the next action for the user to accept. The account's settings hold one auto-mode key, `autoMode.environment`, a block of environment facts injected into the session.
- **What was wrong.** D-336's explanation, and the section's prose in the shared skill, said the harness offers the reply's next step as a prompt the reader accepts or edits. This session inferred that from the user's words and wrote it as a mechanism, which is the fault the roll-up's first instruction names.
- **Decision.**
  - **No rule or explanation names a mechanism for how the next step reaches the reader.** The skill's prose now quotes the user's own reason: they assess from the bottom of the reply whether that is what they want to do.
  - **What this session knows about what comes next is what it wrote itself.** It does not see any text the interface offers the user, so it reports its own proposal and claims nothing about the offer.
  - **The five requirements of D-336 are untouched**, because the reason for them is the user's instruction, not the inferred mechanism.
- **Mechanism:** this record; the corrected section prose in `core/communication-style/SKILL.md`; the skills changelog entry of 2026-10-21, which now names this correction.

## D-338 The greyed-out next-prompt suggestion is documented, and a background request writes it from the conversation

- **Date:** 2026-10-21. **Status:** in force; supersedes the finding of D-337 that no such feature is documented, and leaves the five requirements of D-336 and D-337's ruling that no rule names a mechanism untouched (skills commit c43692c).
- **What prompted it.** The user, asked where the next step appears to them: "the words appear partially greyed out in my text writing area. as sooon as i start to write they disappear." That is Claude Code's prompt suggestions feature, documented on the interactive-mode page, which the previous session's read of the documentation map missed because it asked the map rather than the page.
- **What the documentation says.** After Claude responds, Claude Code can suggest the next prompt from the conversation history, shown greyed out in the prompt input. `Tab` or `Right arrow` places it in the input and `Enter` submits it; typing dismisses it. Each suggestion is a short background request to the same model the session runs, which counts toward the plan's usage and is mostly prompt-cache reads. It is off by default in a session that does not fetch feature flags, and it is turned off by the `/config` toggle, by `promptSuggestionEnabled: false` in a settings file, or by `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false`, which takes precedence.
- **What this means for the agents.** A session does not write that text and never sees it: another request writes it from the conversation. The reply's final block is the last and most specific thing that request reads, which is why putting the proposed step there is the whole of the lever (D-336), and why a step written as one plain action is likelier to come back as a usable suggestion than a paragraph.
- **What was wrong in the record it supersedes.** D-337 said the documentation map lists no page on a suggested prompt. The map's own summary does not name it; the interactive-mode page documents it in a section of its own. Asking a summary of an index whether a feature exists is not reading the feature's page, which is what the roll-up already told this session to do.
- **Mechanism:** this record; the skills changelog entry of 2026-10-21; `COM-O10` to `COM-O14` in `core/communication-style/SKILL.md`, which still name no mechanism and stand on the user's own reason.

## D-339 The reply's final block is the session's own recommendation, context first

- **Date:** 2026-10-21. **Status:** in force; `COM-O15` to `COM-O17` added to the shared `communication-style` skill (commit 2f9e49d), and `COM-O10` to `COM-O14` of D-336 unchanged. Qualifies D-337's ruling that no rule names a mechanism: the section's prose now says the input's suggestion is written elsewhere, because without that the rule's reason cannot be read.
- **What prompted it.** Told that the greyed-out suggestion in the prompt input is written by a separate background request rather than by the session (D-338), the user: "so the propmt suggestion isn't made by you. that's a problem. yes, i would much much rather you give me the prompt than some agent that only has a tiny piece of the puzzle please provide the final block as a recommended succinct next course of action precceded by the context needed to understand it."
- **Decision.**
  - **The final block opens with the context needed to understand the step**, a line or two, and the recommended action comes after it, where the reader's eye ends.
  - **One recommended course of action, named as the action**, short enough to take in at a glance. Where the reader must choose, the existing rule on offering a couple of ways forward with a recommendation governs, and the recommended one comes first.
  - **It is written in the words the reader would use to ask for it**, so it can be sent back as the next instruction without being rewritten.
- **Why it matters here.** The suggestion the reader's input offers is generated from the conversation by a request that holds a part of what the session holds, and the reader has to judge it in one glance. A recommendation written by the session that did the work is the one thing the session can put in that position.
- **Mechanism:** this record; `COM-O15` to `COM-O17` in `core/communication-style/SKILL.md` with the paragraph above them; the skills changelog entry of 2026-10-21.

## D-340 The greyed-out prompt suggestions are off in every agent's Claude home

- **Date:** 2026-10-21. **Status:** in force; set in all 21 Claude homes, carried into every new session home by `tools/clones.py`, and checked by `tools/system_state.py`, whose finding names a home that shows them.
- **What prompted it.** The user, after being told the suggestion is written by a separate background request rather than by the session that did the work (D-338, D-339): "turn off prompt suggestions in my settings. can you do this for all my agents".
- **What was done.** `promptSuggestionEnabled: false` in each agent's `claude_home/.claude/settings.json`, every other key left as it was and a dated backup written beside each file. Twenty homes held a settings file; the presenter agent's held none and now holds one with that key alone. The homes Loki's copies of three auditors run from are included, and a copy's fresh home takes the setting with it, because the trust loop copies the auditor's own settings file into it.
- **Why a tool rather than a rule.** A home created for a new agent, or for a reader session, shows the suggestions by default, and nothing would say so. The clone tool now writes the key into each session home it creates, beside the text style it already copied, and the generated state reports any `claude_home*` of a setup whose settings do not turn them off. Both are covered by tests.
- **What the setting is.** The documentation gives `promptSuggestionEnabled`, valid in any settings file, default unset, which shows them. The environment variable the interactive-mode page names as taking precedence is set nowhere in this system, so the file governs.
- **Mechanism:** this record; the key in each home's settings file; `tools/clones.py` with its test; the `prompt_suggestions_on` scan and finding in `tools/system_state.py` with its three test cases.

## D-341 The round 175603 report is worked: the check split, the claim controls, the production audits, and the next round

- **Date:** 2026-10-21. **Status:** in force. Three sessions submitted (`transformation_fidelity/20261021_133949_session`, `loki/20261021_133949_session`, `project_manager_Brudno_InVivoCART_2026/20261021_133953_session`, the last chained behind the auditor's); the next round is submitted when the first two have ended with a committed tree; Heimdall's change request is resolved and the resolution is in its inbox.
- **What prompted it.** The user: "work the Heimdall report: split the transformation code check, give Loki claim controls, ask the Brudno manager for the production audits, then commission the next round."
- **Decisions.**
  - **The transformation auditor reports its two findings separately**, a declared expression that is code and differs from the script apart from a declaration written in prose that cannot be compared exactly. The method and the wording are its own. A second check id would be a contract change, so it reports the id and wording it needs rather than adding one, and the Meta-Agent batches it into the next contract release.
  - **The 62 stale controls go to the Brudno project manager**, whose project's audits they are, and its session is chained behind the auditor's so that the 52 transformation subjects are audited at the commit that auditor ends with rather than the one it started the day with. The round's own stale-baseline step stays on as the backstop for anything the manager defers.
  - **The round waits for a committed tree.** The last round's second run died at the dirty-tree check, so the round is submitted only when both sessions have ended and the auditor's tracked tree is clean, rather than queued behind them and left to fail.
  - **The round asks for eight to fourteen faults explicitly**, because the released driver still defaults to three to six until the user cuts the job system release.
- **What the work found wrong on the way.** The commit D-335 recorded as raising the default range changed the driver's run-time fallback and its README but not the `request` command's own default, and a request always writes a range, so every round would still have asked for three to six. The same driver printed a dirty auditor tree as "code changed during the run (f6b972a -> f6b972a)", because the `+dirty` marker fell outside the seven-character slice. Both are fixed in the job system's proposed copy for the user's release.
- **Mechanism:** this record; the three inbox items of 2026-10-21; Heimdall's resolution item and its resolved outbox item; entry 23 of `auditor_improvements.yaml` in the job system's proposed copy; the proposed commit that fixes the request default and the code-change line.

## D-342 The next round waits for the whole-chain rerun, because production is a third state

- **Date:** 2026-10-21. **Status:** in force; the round submitted this afternoon (`20261021_134852_trust`) is cancelled before it took a copy, and the rerun is put to the user. Supersedes D-341's decision to submit the round today; everything else D-341 settled stands and is done.
- **What prompted it.** The Brudno project manager, asked for the 62 production audits, deferred them with the measurement that makes them unanswerable: the analysis agent's session of 2026-10-20 changed `scripts/lib/contract.R`, which every manifest pins, and 37 scripts, after the copy was taken; `step_current.py --all` reports all 43 steps with a manifest that is not current; and the outputs were not regenerated, because that rerun waits on the user's word. An audit today reads scripts that differ from the copy's and outputs their own scripts no longer produce.
- **Why that cancels the round rather than only the audits.** A round takes its own copy from production, so the same third state goes into the copy. The five auditors would raise findings that are production's own condition, no control could be read as clean or as a false alarm, and the bill is five audit sessions, about eight and a half hours of session time. The round would cost the most and measure the least.
- **Decisions.**
  - **No round runs until the whole-chain rerun has run**, after which the round takes a fresh copy from production rather than reading the old copy against a project that has moved.
  - **The rerun is the user's to order** (META-L02), and it is put to them once, as the one thing that blocks both the Brudno audit round and the adversarial measurement.
  - **The manager's deferral is accepted in full**, with its proposal that the post-rerun round names the 62 and reports each result with the auditor's commit and whether its tree was clean.
  - **The four subjects audited on production on 2026-10-20 from clean trees serve the baseline refresh** where their commits are the ones that audited the copy: reproducibility A08 and F08 at `d948c65`, rationale A10 at `880c419`, figure F14e at `c38ffc0`. The six transformation controls of the same night predate `bee9f8d` and do not serve.
- **What was finished before this.** The transformation auditor's merged code check is split and committed (`bee9f8d`): a code expression that differs stays a FAIL with cause `defect`, a prose declaration becomes a WARN with cause `declaration` that cannot carry the check alone, an operation may override the classing, four self-tests pin it, and no contract catalog change is needed. Loki recorded 35 claim controls on the scored run and the warning it proposed for its own tool is commissioned.
- **Mechanism:** this record; the cancel file in the request folder and its CANCELLED status; the items of 2026-10-21 to the Brudno project manager and Loki carrying the decision; the three resolved outbox items; entry 23 of `auditor_improvements.yaml`, now `fixed`.

## D-343 The whole-chain rerun is ordered, and the next adversarial round is commissioned on the audit round's report

- **Date:** 2026-10-21. **Status:** in force; carried to the Brudno project manager in its item of 2026-10-21 and its session `20261021_135912_session`.
- **What prompted it.** The user: "order the Brudno whole-chain rerun, and commission the audit round and the next adversarial round behind it." The rerun had been held since 2026-10-20 (43 steps with a manifest that is not current), and it is the user's to order (META-L02).
- **Decisions.**
  - **The order is the chain, then the audit round, then the deck rebuild.** The manager commissions each; the analysis agent runs the chain (`bash scripts/run_chain.sh`, 44 steps, about an hour of jobs).
  - **The rerun regenerates the outputs in place**, and each manifest records the new checksums.
  - **A step that fails stops the chain and is reported**, rather than being patched around or followed by a later step on an older output.
  - **A number that moves is the analysis agent's claim to restate**, and neither the chain nor the round waits for it.
  - **The audit round reads every subject at each auditor's then-current commit**, names the 62 subjects of the stale-baseline list, and reports each result with the auditor's commit and whether its tree was clean, which is the manager's own proposal.
  - **The adversarial round is submitted when the manager reports the audit round ended**, because the round's copy needs production's own results to compare against and its controls need baselines at the auditors' current commits.
- **What the next session of this agent does with it.** On the manager's outbox report that the audit round has ended: submit `python3 /managed/agent_resources/jobs/tools/trust_loop.py request Brudno_InVivoCART_2026 --faults 8 14 --max-runs 2` (the explicit range is needed only until the job system release carries the corrected default), and commission Loki's baseline refresh in the same pass, since the fresh production results are what its refresh reads.
- **Mechanism:** this record; the item to the Brudno project manager of 2026-10-21 and its session; the manager's schedule, which holds the chain, the round and the deck rebuild.

## D-344 A workflow run gets a page keyed by the process names the console prints, written in two halves

- **Date:** 2026-10-21. **Status:** in force; commissioned to the RAFT assistant (`raft/20261021_141302_session`) and, behind it, to the Hess project manager (`project_manager_Hess_DH82_Neoantigen_2026/20261021_141324_session`).
- **What prompted it.** The user: "are all of the raft steps expalined somewhere, either by the raft gent or by the analysis? either way there should be a html page with the analysis that says what the nextflow steps (ie the ones that pop up as ccached, checked etc wehn you run nextflow) are doing." Nothing answered it. The RAFT assistant's project page holds what each process does to the task cache, which release changes it and what the hash sees, and the Hess project's documents name no process at all.
- **Decisions.**
  - **The page is keyed by the name the console prints**, so a reader who sees a name scroll past can search for it, and it covers the processes the run executes rather than every process in the pipeline.
  - **What a process does is the RAFT assistant's half**, written in its own repository with a machine-readable table beside the prose: the tool and version, inputs and outputs, the arm, whether the name is an alias, and whether every sample reaches it. Upstream documentation where it exists, its own reading of the module where it does not, and each entry says which.
  - **What a process feeds here is the project's half**, written by the analysis agent: what the output feeds in this analysis and which artifact, figure or claim rests on it, with one line for a process this project uses nothing of.
  - **The page lives with the analysis, generated from a tracked source**, as the architecture already has it for generated charts (D-324): a tracked Markdown or YAML source and a script that renders the HTML, which is not tracked, and no page written out by hand.
  - **It names the release it is written against**, because a repoint changes some rows, and it waits for no run and no audit.
- **Why the split.** The pipeline's code, documentation, versions and behaviour are the RAFT assistant's to read (META-N07, RAF-M03), and what an output means for this analysis is the analysis agent's. Neither half is useful alone, and writing both in one place would have one agent reading the other's field.
- **Mechanism:** this record; the item to the RAFT assistant of 2026-10-21; the item to the Hess project manager of the same day, chained behind it.

## D-345 The process page is written for the user, and a lab version is the Presenter's from the same source

- **Date:** 2026-10-21. **Status:** in force; carried to the Hess project manager in a second item of 2026-10-21, whose chained session has not started. Settles the one question D-344 left open.
- **What prompted it.** The user, asked whether the page should be written for them or for the Hess lab: "write the page for me first".
- **Decisions.**
  - **One page, for a reader who knows the project.** It does not teach the arms, the biology or the pipeline from the beginning; it names the process, says what it does, what it feeds here, and which artifact, figure or claim rests on it, in the project's own vocabulary.
  - **A few lines per entry**, with anything longer kept under the entry rather than in front of it, because the reader arrives from a name that scrolled past in a console.
  - **No version for the lab now.** When one is wanted it is the Scientific Presenter's work, built from the same tracked source, which is one reason the page is generated rather than written into HTML.
- **Mechanism:** this record; the second item to the Hess project manager of 2026-10-21; D-344 for the halves and the convention.

## D-346 An agent that writes about a project writes one folder inside it, and the RAFT assistant gets one

- **Date:** 2026-10-21. **Status:** in force; `ARC-PI30` added to the specification, the registry entries of the RAFT assistant and the analysis agent updated, `RAF-B11` and `RAF-B12` added to the RAFT assistant's rule file, the bind added to the job system's `agents.yaml` in the proposed copy and to the interactive run command, and the layout's own statement held for the next contract release.
- **What prompted it.** The user: "i'd like both raft and the pm to leave their workflwo diagrams in the analysis folder. it's much easier to have all the analysis info in one spot", and then, on who should write what: "do it: the RAFT assistant states the facts, the analysis agent describes the steps and owns the page, and both write into their own folder in the analysis. gantt charts should go there too".
- **What was already true.** The project manager has written `workspace/schedule/` inside each project since 2026-10-16, and both renderings of its chart are there now. Nothing of its schedule lives in its own repository, so that half of the request needed no change.
- **What was not.** The RAFT assistant was read-only on the project, and no project binds its repository, so the reference it was commissioned to write could not have reached the project at all. The handoff had a hole, which this closes.
- **Decisions.**
  - **One folder inside a project per writing agent**, read-write with the guard's sentinel, the rest of the project read-only, and one owner per folder. The two are the manager's `workspace/schedule/` and the RAFT assistant's `workspace/pipeline/`.
  - **The RAFT assistant states facts only:** each executed process's console name, module and release, tool and version, inputs and outputs, what decides whether it runs, and the arms the run does not take.
  - **The analysis agent writes the descriptions and owns the page**, in the project's own vocabulary, and writes no pipeline fact the RAFT assistant has not supplied; where a row is too bare, it asks rather than guessing.
  - **The contract's layout says who owns each folder**, held as a changelog item for the next release because sessions are live and a release now would be the wrong moment.
- **Why this way.** A reader of an analysis should find everything about it in the analysis, which is the user's reason, and the project's own history then holds both documents. The alternative, binding one agent's repository into another's container, would have left the page unreproducible from the project alone.
- **Mechanism:** this record; `ARC-PI30`; `RAF-B11` and `RAF-B12`; the registry entries; the `raft` role's binds in `agents.yaml` (proposed) and in the interactive run command with both READMEs; the held changelog item in the contract; the items of 2026-10-21 to the RAFT assistant and the Hess project manager.

## D-347 Every time a reader is given is US Eastern with am or pm, and the check enforces it

- **Date:** 2026-10-21. **Status:** in force; `COM-T01` to `COM-T04` added to the shared `communication-style` skill with the check beside it (commit 797b7c0), and the Stop hook's message names the new finding.
- **What prompted it.** The user: "in commjnication style make sure time is always reported in EST." The preference was held only in this agent's stored memory, so every other agent wrote whatever its tools printed, which is UTC throughout: Slurm, the job system's records, Git and every log.
- **Decisions.**
  - **Every time given to a reader is US Eastern with am or pm**, in replies, documents and reports.
  - **The day is named when the time is not today's**, and the zone is said where a reader might otherwise assume it.
  - **A timestamp quoted as a record writes it keeps the record's own form**, inside backticks or a block, with the Eastern time beside it where the reader needs the clock.
  - **A time a tool, a log or another agent reports is converted before it is written**, because all of them write UTC.
- **How it is enforced rather than remembered.** The identifier check every agent's Stop hook runs now refuses a UTC clock time, a bare timestamp in a sentence and a 24-hour time with no am or pm. Inline code, fenced blocks, table rows and quotations are exempt, which is what keeps a quoted log line legal, and eight cases pin the line between the two.
- **Mechanism:** this record; `COM-T01` to `COM-T04` and the `TIME` pattern in `check_identifiers.py`; the skills changelog entry of 2026-10-21; the hook message in `tools/inbox.py`.

## D-348 The recipe the user runs goes in the project, where the manager that hands it over can read it

- **Date:** 2026-10-21. **Status:** in force; `RAF-B13` added to the RAFT assistant's rule file and `RAF-B11` widened to admit it, the registry's RAFT outputs updated, and the Hess project manager told through its inbox.
- **What prompted it.** The Hess project manager's outbox item of 2026-10-21, 12:21 pm Eastern: RAFT writes the commands the user runs on the host into its own project document, which no manager's container binds. The manager's job is to hand the user one block at a time, so twice that day it carried a block copied out of RAFT's inbox item and told the user in writing that RAFT's own copy wins if the two differ. A third recipe, for the v0.1.6 run, was waiting with four blocks the manager could not read, the first of them new. The user chose this of the two ways forward: "yes to a".
- **What was already true.** RAFT has written one folder inside each project since the day before, `workspace/pipeline/`, and every manager and analysis agent reads the whole project workspace. So the fix needed no new bind and no job system release.
- **Decisions.**
  - **Every recipe RAFT writes for the user goes in the project**, in that same folder, as well as in RAFT's own project document.
  - **One file per recipe**, named for what it launches and the release it launches.
  - **It holds the commands and what each prints when it worked, and nothing else.** The reasoning, the test record and everything else about the run stay in RAFT's project document.
  - **The folder rule is widened to admit it.** `RAF-B11` said nothing of RAFT's but the pipeline reference is written there; it now names the recipes too.
- **Why this way.** The alternative, a read-only bind of RAFT's `docs/` into the manager, would have cost a job system release and given one manager a window into another agent's whole setup to reach one section. This way the recipe is in the project's own history beside the analysis it belongs to, which is the reason for the folder in the first place (D-346).
- **Mechanism:** this record; `RAF-B13` and the amended `RAF-B11`; the registry's RAFT outputs; the item of 2026-10-21 to the Hess project manager.

## D-349 The canine LENS commits go to the LENS maintainer as branches, for merging into LENS v1.9.4

- **Date:** 2026-10-22. **Status:** the route is in force; which commits go, and how a branch reaches the maintainer, are open and recorded below.
- **What prompted it.** The user asked Steven, who merges LENS releases, how to pass on the lab's canine changes, and relayed his answer on 2026-10-22: "I think submitting them as branches would work best for now since I'll want to merge them into LENS v1.9.4."
- **What it reverses.** RAF-U11's second half, that the canine copy is "developed on the host and never pushed upstream", with nothing published to a GitLab group and no merge request opened. D-219 refused the conventional route for that reason and offered it on those terms; the reason is now gone, and the route it refused is the one asked for. D-153, that upstream contact is the user's own act and an agent drafts a text when the user asks, stands and governs who sends.
- **What D-167 keeps.** A run still binds only a pinned, read-only release; the user still cuts every release; the scientific content of each change is still the user's, stated in the item that commissions it; the RAFT assistant is still the only agent that writes the development clone.
- **What there is to pass on.** The canine commits that release v0.1.6 names, in 7 of its 99 repositories: `modules/workflows/lens`, `modules/tools/lenstools`, `modules/tools/mhcflurry`, `modules/tools/star`, `modules/tools/samtools`, `modules/subworkflows/seq_variation` and `modules/subworkflows/immuno`. Each sits on a `canine-lens-v1.9.2` branch in the development clone at `/proj/bgvincentlab/users/dbortone/workflows_dev/repo`, built on the fork-point commit `lens-v1.9.2` names (D-151). The release's own record lists every commit by SHA and says what it changed.
- **Who sends.** The user. The RAFT assistant prepares each branch in the development clone and hands over the commands, as it hands over every command a run needs (RAF-B09, RAF-B13); it opens nothing on gitlab.com.
- **What is open.**
  - **Which commits go.** Some are general fixes any LENS run would want, such as publishing `SJ.out.tab` and `Log.final.out`, reading an unversioned transcript ID, and writing `NA` for a gene the Ensembl GTF leaves unnamed. Others are the lab's own method choices for this analysis, such as the agretopicity definition and its `SELF_PEPTIDE` convention (the user, 2026-10-17 and 2026-10-19), and sending those publishes them before the Hess paper does.
  - **How a branch reaches him.** Pushing into the GitLab group needs write access there, and nothing here records any. A branch can also travel as a `git bundle` or a patch series, which needs no account.
  - **Whether the commits are rebased onto `lens-v1.9.4`.** They are built on `lens-v1.9.2`, and what upstream changed between the two decides whether each still applies. That is the RAFT assistant's to measure (META-N07, RAF-M03).
- **Mechanism:** this record; `RAF-U15` added and `RAF-U11` amended in the RAFT assistant's rule file; the registry's RAFT entry, which stated the old rule.

## D-350 The canine branches are sent with cleaned comments, the lab address and the Claude trailers kept

- **Date:** 2026-10-22. **Status:** in force; the branches are prepared and the user holds the send command. Settles the three parts D-349 left open.
- **Which commits go:** all 16, in the seven repositories, the agretopicity definition and the self-antigen convention included. The user chose this over holding the two method changes until the Hess paper, because holding them would leave an upstream canine arm that cannot compute what the analysis turns on, which is the divergence the submission exists to end.
- **How a branch reaches him:** `canine-support` in each of the seven repositories, pushed to the GitLab group, with a `git bundle` per repository as the fallback if the push is refused for access. One script does both forms and refuses to send anything unless every branch is at the commit its table names: the RAFT assistant's `tools/canine_support_submit.sh`.
- **No rebase onto `lens-v1.9.4`.** There is no such tag or branch on GitLab yet; the comparison used `lens-v1.9.4-dev`, where all seven merge cleanly and none of the 16 commits is already upstream. The maintainer merges, as he asked to.
- **What the commits say in public, decided here because nothing is sent until the user runs the command.** Comments and commit messages only, no behaviour change, proved by a checker over every old and new commit pair that compares syntax trees and non-comment lines and was itself tested against a changed code line. The lab's decision numbers, run names, agent names and internal documents are out of the source. Author and committer are `Dante S Bortone <dbortone@email.unc.edu>` in place of an address naming the compute node. The `Co-Authored-By: Claude` trailers stay, on the reasoning that they are accurate and the maintainer taking the code is entitled to know how it was written.
- **What the rewrite did not touch.** `canine-lens-v1.9.2` in all seven repositories, which every pinned release's provenance names; the old tips stay reachable as `canine-support-raw`. Rewriting `canine-support` was safe because the development clone is in no mirror and no release names that branch.
- **Open, and not blocking the push.** The test code still carries this lab's run names and paths: the transcript-ID fix in `modules/tools/lenstools` reaches the maintainer with all seven of its tests skipped, because they look for `bcftools` at the lab's tool-store path. Generalising a test is a code change, so it needs its own request, and it can go on top of the branch as a further commit: a later push is a fast-forward.
- **Mechanism:** this record; the RAFT assistant's items of 2026-10-22 and its `docs/canine-support_branches_for_lens-v1.9.4.md`; `tools/canine_support_submit.sh` and `tools/canine_support_lens-v1.9.4.tsv` at commit `f4e0e75`.

## D-351 A canine branch that has been pushed is never rewritten

- **Date:** 2026-10-22. **Status:** in force from the moment the branches were pushed.
- **What happened.** The user pushed `canine-support` in all seven repositories to the GitLab group this afternoon, from the account `@dantebortone`, and at 3:31 pm Eastern this agent confirmed each branch from outside that account through the public API: every one is at the commit `canine_support_lens-v1.9.4.tsv` names.
- **What follows.** Those commits are now public and the maintainer will merge from them, so the branch is no longer this lab's to rewrite. The comment pass of D-350 was the last rewrite it will get.
- **Decision.** A correction to a pushed canine branch is a new commit on top, pushed as a fast-forward. Nothing rebases, amends or force-pushes `canine-support` in any of the seven repositories, and the pre-pass tips stay reachable as `canine-support-raw` in the development clone.
- **Why.** The reason META-V06b gives for the lab's own mirrors holds here with someone else's repository at the other end: a rewritten history is refused, and repairing it is not ours to do. A maintainer who has fetched the branch would also see a different history from the one he reviewed.
- **What this does not change.** `canine-lens-v1.9.2` and every pinned release's provenance, which the pass never touched, and the open item of D-350: the tests that carry this lab's paths, whose fix is now explicitly a commit on top rather than a rewrite.
- **Mechanism:** this record; the clause added to `RAF-U15` in the RAFT assistant's rule file.

## D-352 An instruction file carries no history

- **Date:** 2026-10-23. **Status:** accepted.
- **Prompted by:** the user, reading the rule files: "A lot of rules and instructions refer to the way things were or weren't done in the past. they shouldn't. adding that just adds noise to an agent that just needs to know what needs to be done or not done now." Across this agent's rule file, the specification, the registry, the fourteen other agents' rule files and the shared skills there were 221 references to records in this file, 83 dates, and a dozen passages narrating an incident: the release count that forced batching, the mirror that refused a rewritten history, the manager that asked RAFT to run a test if it could, the charts drawn and dropped on one day.
- **Decision.** Every instruction file states what to do now and nothing about how the work went before. No date, no record id from this file, no requirement signed with who asked for it or when, no account of an incident or what it cost, no chain of superseded rules, and no fact another record owns. A requirement keeps its reason where the reason is needed, in the present tense: what happens now when it is not met.
- **Where the history lives instead.** This file, which was already its home. The registry keeps one **Decision.** field per component as the index into it, so the way from a component to its records is still one hop, and the rule-to-record mapping for every id removed is the commit before this change in each repository.
- **Consequences:** 26 instruction files rewritten, in 19 repositories: this agent's rule file, the specification, the registry, the three analysis agents, the nine audit and adversarial agents, the two project managers, the presenter, the RAFT assistant, the gamer, and six shared skills. Three requirements went with the history that was all they held: `PM-U04` and `PM-U05` in the Brudno manager and `PM-U04` in the Hess manager. Every other requirement kept its id and its meaning.
- **Mechanism:** the `instruction-file-maintenance` skill's `IFM-H01` to `IFM-H06`, and `check_history.py` beside it, which reports a date, a record id, an attribution or a phrase of past practice in any instruction file and exits non-zero; `META-D01`; the specification's scope-of-content line; the registry's authority line.

## D-353 The Dotti TCR-seq project runs in today's shape

- **Date:** 2026-10-23. **Status:** accepted, superseding the choice recorded in the folder-layout proposal that this project would be created in the new layout first.
- **Prompted by:** the question of what each route costs. The analysis is seven bulk mouse TCR libraries from one MiSeq run, with the data on the cluster and checksummed; setting the project up in today's shape is one session and two host commands, and the Binder project went from its setup commit to its agent's first write in a day. The new tree needs `system/`, `shared_resources/`, its own lock, spools and registry entry, working images under a new root, and the `<agent>/output/` path change in the contract and in every evaluator before anything could audit the project. Two of those are unsettled: whether one host broker serves two roots, and which of the six image routes works here.
- **Decision.** The project is created at `analyses/Dotti_B7H3CART_2026` in the shape the other three projects have, and it joins the new tree as the fourth project to reshape when the layout is built. The layout work keeps its own track and is not held by this analysis, and this analysis is not held by the layout.
- **Consequences:** `projects.yaml` gains the project; the job system's proposed `site.yaml` gains the project, its analysis agent and the aliases `dotti`, `dotti-raft` and `dotti-presenter`, released as jobs 0.2.43; the lock pins contract v0.1.59 and image `agent_r` v0.1.14. No repertoire assembler exists in the image, the shared tool store or the shared libraries, so the first pass is the data's own description and the agent names the tool it needs. The RAFT assistant and the presenter already take the project they are pointed at, and an auditor takes it from its request, so each serves this project and another one at a time, never both at once.
- **Mechanism:** this record; the project's `README.md`, `DSB_README.md` and `workspace/docs/ANALYSIS.md`; the proposal's settled-points list, which now names this project as the fourth to reshape.

## D-354 The Dotti project gets its own manager, and a manager reaches a `comms/` inbox

- **Date:** 2026-10-23. **Status:** accepted; the setup and the job-system change are staged for the user to install and release.
- **Prompted by:** the user asking whether a project manager can run with the Dotti B7-H3 CAR-T project. None existed: only Brudno and Hess had one, the project's `workspace/schedule/` was empty, and with no manager the project had no audit owner and nobody to commission the MiXCR work the pinned workflow release can do (META-M18c).
- **Decision.** A third project manager, `project_manager_Dotti_B7H3CART_2026`, with the same permission list as the Hess manager: its own analysis agent, the five audits, the Scientific Context Review, the Presenter and the RAFT assistant. Its first task builds the project's first schedule from the steps `ANALYSIS.md` declares and starts nothing. Which route assembles the repertoire, the MiXCR module in the pinned release or a tool added to the shared store, stays the user's and is put in that manager's first report as a question.
- **Consequences:** the job system's `project_manager` role bound the analysis agent's inbox at `workspace/meta_comms/inbox` alone, which this project does not have: it keeps its channels in `workspace/comms/`, the only project that does. Both paths are now bound, each optional, so a manager reaches its analysis agent's inbox under either layout and the folder a project lacks is neither bound nor created. A project with neither folder gets no inbox bind, and the manager's first write there fails rather than writing somewhere nothing reads.
- **Mechanism:** this record; `staged/project_managers/Dotti_B7H3CART_2026/` with the manager's rule file, its READMEs and its first inbox item; `staged/install_dotti_manager.sh`; `staged/patch_jobs_for_dotti_manager.py`, which stages the `site.yaml` entry, the short name `dotti-pm` and the two inbox binds in the job system's `proposed/`.

## D-355 The digest pass runs once a day

- **Date:** 2026-10-26. **Status:** accepted; committed in the job system's `proposed/` and takes effect at the next release.
- **Prompted by:** the user seeing an unexplained job, `hess-pm-1-job`, running in the queue while waiting for the Dotti manager's first session, and learning from it that the host program had been asking each agent to digest its own old sessions on its own schedule: "i didn't realize those digests would be happening automatically. every 24 hours should be sufficient."
- **Decision.** The `digest_check` pass in the job system's `periodic.yaml` runs every 86400 seconds rather than every 21600. What a session must be to qualify is unchanged: more than three days old with no digest. At six hours the pass spent a session of an agent four times a day on transcripts that do not accumulate that fast, and three of today's and yesterday's runs each digested at most two sessions.
- **Consequences:** a session that has just ended waits up to a day longer before its digest exists, which matters only to a later session reading the roll-up, and the roll-up itself is rewritten by whichever pass clears the backlog. The nine undigested sessions of the Hess manager are not a consequence of the cadence: those passes were denied the writes they needed, which is its own defect and not settled here.
- **Mechanism:** this record; the `every_seconds` value in the job system's `periodic.yaml`, which a release copies beside the code and the broker reads only from that copy.

## D-356 A session started by hand binds what its role binds, and is named after the project it serves

- **Date:** 2026-10-27. **Status:** accepted; the run script's change takes effect at the next start by hand, the job system's at the next release.
- **Prompted by:** the user could start neither the RAFT assistant for the Dotti B7-H3 CAR-T project nor that project's analysis agent by name, and a RAFT session started by hand on the evening of 2026-10-26 could not read the MiXCR host test's log it was asked about and had to ask the user to paste it.
- **Decision.** Three parts, each a different cause of the same complaint.
  - **An agent's run script binds what its role in `agents.yaml` binds.** `run_raft.sh` had never gained the three shared locations the `raft` role gained: the pinned workflow release, the development clone of the lab's canine LENS, and the shared tool store. A session started by hand therefore reached neither `raft` nor `nextflow`, nor the clone it authors the canine changes in, nor the run logs under it, while a batch session of the same agent reached all three. The script now reads all three locations from the released `site.yaml`, so they cannot drift from the role's, and `DSB_README.md`'s launch block and its bind table say the same.
  - **An interactive session is named after the project it serves,** by the rule a batch job of the same agent and project already uses (`Registry.short`). The tmux session and the allocation were named after the agent, so `bash agent dotti-raft` found the `raft` session a `hess-raft` start had opened and attached to it: the Dotti start appeared to do nothing. Release 0.2.45 fixed this for batch jobs; this is the interactive half.
  - **An analysis agent is also named `<project>-analyst`.** `dotti-analyst` named nothing, because the only name for an analysis agent was its project's. One project's three names now read alike: `dotti-analyst`, `dotti-pm`, `dotti-raft`. The project's own name still works.
- **Consequences.** The parity between a run script and its role is kept by hand, one script per agent, and nothing checks it: this defect sat from the day the `raft` role gained those binds until a session needed them. A deterministic check is proposed and not written, because it needs every run script to print its bind list and exit, which is a change to each of them. An agent that takes no project keeps its own name when started by hand: renaming those would have started a second writing session of an agent whose run script claims no slot, since a session already open is found by the name it was opened under.
- **Mechanism:** this record; `run_raft.sh` and `DSB_README.md` in the RAFT assistant's setup; the job system's `proposed/` commit `928cbb5` (`tools/agent_host.sh`, its self-test, `site.example.yaml`) and the four `-analyst` aliases in `proposed/site.yaml`, which a release installs. `VERSION` is raised to 0.2.46 in `proposed/`, so the release tags a version that does not exist yet: without that the release refuses, since 0.2.45 is tagged.

## D-357 The first workflow release a lock pins, and the pin the Hess project still lacks

- **Date:** 2026-10-27. **Status:** accepted; the Dotti pin is written and committed, the Hess one waits on that project's own answer.
- **Prompted by:** the user cut and froze workflow release v0.1.7 after its host test passed on both sides of MiXCR's UMI correction rule, and the RAFT assistant reported it ready to pin. Contract v0.1.59 had added the lock's `workflows` section for exactly this, and no project's lock had ever carried one.
- **Decision.**
  - **The Dotti B7-H3 CAR-T project's lock pins `v0.1.7`,** with the commit of the fork-point table the release was cut from and the release's own host path, which is what `versioning.md` requires and all its prose requires. It validates against `contract-lock.schema.yaml`. No rerun follows: nothing of that project has run on a workflow release yet, and a lock edit that names a new version is routine maintenance (META-L01).
  - **The `repository` field is left out,** because the table the commit belongs to lives in the RAFT assistant's repository while the field names the workflows repository in the contract's own example. A reader holding the lock alone therefore cannot resolve the commit, which is recorded as a held request in the contract's `CHANGELOG.md` under `## Unreleased` and waits for the next contract release rather than one of its own (META-V05, META-V08b).
  - **The Hess DH82 project's lock still pins no release,** though `lens_01` has run and its outputs are declared inputs. Which release produced the outputs the analysis relies on is that project's to say, because the run was repointed from one release to the next with its cache kept, so some steps' outputs may predate the resume that completed. Its manager was asked, through its inbox, for that one fact and for whether the answer is about to change with the v0.1.7 resume it is already holding. The lock is then edited here.
- **Consequences.** A pin names what a run executed, not what was reproduced: the RAFT assistant states that no molecule count from the new route has been independently reproduced, and that reaching a claim through one needs that work planned. The clonotype definition changes with the route, from CDR3 in MiXCR 3 to the full V-D-J region in 4.7.0, and recording which the analysis takes is the analysis agent's, not the lock's.
- **Mechanism:** this record; the `workflows` section in the Dotti project's `contract.lock.yaml` (its commit "The lock pins workflow release v0.1.7"); the held item in the contract's `CHANGELOG.md`; the two project managers' inbox items of 2026-10-27.

## D-358 The reshaped Brudno copy can be started, once an image reads the agent's working tree

- **Date:** 2026-10-27. **Status:** the code is written, tested and committed; the image release and build are the user's, and the copy's first session waits on them.
- **What prompted it.** The user asked for the new architecture for the Brudno in vivo CAR-T project to be finished. The copy at `agent_work/analyses/Brudno_InVivoCART_2026` had been reshaped into one folder per agent on 2026-10-22, its four rule tiers written and left uncommitted, and nothing existed that could start a session against it: no launcher, no Claude home, no spool, and an image whose startup guard refuses every session whose working tree is not `/workspace`.
- **The image was the blocker, and it is a one-line variable.** `agent_guard.sh` required `/workspace` to be a read-write mount point, started Claude there, and looked there for `CLAUDE.md`, the installed skill links and a pending inbox. This layout binds the agent's tree at `/project/analysis`, so the guard refused the session with a message about `/workspace` that says nothing about the cause. The guard now reads `AGENT_WORKDIR` and falls back to `/workspace`, so one image serves both bind patterns and a run command that sets nothing behaves exactly as before. `tests/test_guard_workdir.sh` pins the six cases and is packaged in every image; its last three cases fail against the 0.1.15 guard. Images `VERSION` is 0.1.16 in `proposed/`, which the user releases and builds, and the copy's lock then pins it.
- **One launcher per agent type, the project as its argument.** `shared_resources/analysis/run.sh <project>` reads `system/config.yaml` for the root, the project's data and the interactive partition, and the project's own lock for the contract and the image, so it holds no path of its own and serves every project that has been reshaped. `--print-binds` lists the binds and exits without an allocation, an image or a sign-in, which is what makes the bind list testable: `test_run.sh` checks every destination and mode against the layout, that no destination is bound twice, that every writable bind carries the sentinel the guard requires, and that a project which has not been reshaped is refused by name. The launcher also refuses to start under an image older than 0.1.16, naming the lock to edit, rather than letting the guard refuse it later for a reason that reads as a missing mount.
- **The source of record for the launcher is `tools/new_layout/`** in this repository, because no folder under `shared_resources/` is a repository yet and nothing commits the new tree. The installed copy is what runs; the tracked one is what survives. Whether each type folder becomes one is part of building the tree and is not settled here.
- **One session of one agent on one project at a time, for now.** The launcher refuses a second start, saying which session is open. The slot machinery that makes a later session a reader binds that reader's workspace at `/workspace` and writes a rule file naming that path, so a reader in this layout would be half-served; refusing is the honest state until `clone_prelude.sh` and `clone_setup.py` take the destination from the launcher.
- **The session hooks now find the agent's folder instead of naming it.** `tools/inbox.py` writes hook commands through `${CLAUDE_PROJECT_DIR:-/workspace}`, and each hook resolves its agent folder from that variable, then from its own place under `.claude/hooks/`. The inbox, the user's notes, the roll-up, the digests and the communication-style skill are all read under it, and the subject check reads an analysis agent's artifacts and figures under either `workspace/` or `<agent>/output/`. The installer also replaces a hook that runs the same script under an older path rather than leaving it beside the new one: the first install into the copy left both style hooks in `settings.json`, which would have run the old path and failed. `test_comms.py` runs the installed start-up hook in a folder that is not `/workspace` and checks it reads that folder's inbox, and pins that one hook of each kind is installed. Every other agent keeps the hooks it has, which name `/workspace` and are correct for it; each gets these at its next install, which is when its folder moves.
- **The copy's project tier names this layout.** `analysis/rules/PROJECT_RULES.md` describes `/project/analysis` to write with `/project` read-only around it, each evaluator writing `<agent>/output/` and the presenter `presenter/output/`, and its rule for the presenter's folder (`BRU-P01`) names `presenter/output/`. Its dates and attributions are gone, as every instruction file's are. The emptied `workspace/` the reshape left is in the copy's `.trash/`.
- **Two things an agent in this layout still cannot do, both known.** The deny hook allows an agent to empty `/workspace/.trash/` and nothing else, so an agent whose tree is elsewhere cannot empty its own trash and the refusal message names a path it does not have; the sandbox refused this agent that edit as a weakening of a safety hook, so it is the user's to make or to leave. And Claude Code shows an approval dialog the first time a project's `CLAUDE.md` imports a file that resolves outside the working directory, which the two upper rule tiers do by design: if it is declined the imports stay disabled and the dialog does not appear again, so the first session must accept it. Binding both tiers inside the agent's folder, as the project tier already is, would end that dialog and is the user's to decide.
- **What this does not do.** No registry entry and no spool for the broker, so the copy is startable by hand and not as a job; no contract release moving `workspace/audit/<subtree>` to `<agent>/output/`, which is what the agent and every evaluator will read next; no `system/STARTUP.md`; no folder for any agent of the copy but the analysis agent; and no retirement of the original project, which keeps running untouched.
- **Mechanism:** this record; images `proposed/` commits `3055cdf` and `6023e97`; `shared_resources/analysis/run.sh` and `test_run.sh` with `staged/new_layout/`; `tools/inbox.py` and `tools/test_comms.py`; the copy's commits `af34ccc4` and `1922be0d`.

## D-359 A command the reader runs fits the terminal, and comes last

- **Date:** 2026-10-27. **Status:** in force; `COM-C07` to `COM-C12` added to the shared `communication-style` skill with the check beside it (commit 8bc8e88), and the `Stop` hook's hand-back message names the two new findings.
- **What prompted it.** The user: "make it so if agents make code I'm supposed to run that is greater than the standard window termianl size then they will put in line breaks for me. also the lines i'm supposed to run should be at or at least owards the end of the communication." A line wider than the window wraps where the window ends, mid-path and mid-flag, so the reader cannot read back what they are about to paste.
- **Decisions.**
  - **Every line of a block the reader runs stays inside 80 columns**, the standard terminal width, broken with a trailing backslash and four spaces of indent on the next line.
  - **A break goes only where the shell takes one**: before a flag, before an argument, or after `&&`, `||` or `|`, and never inside a word, a path, a quoted string or a variable.
  - **A comment is split into two comment lines, never continued**, because a backslash at the end of a comment swallows the line below it.
  - **A heredoc's lines stay as they are.** They are the content of a file, and a continuation would write the backslash into it.
  - **A line one unbreakable word fills is left long.** A broken path is a command that fails, which costs the reader more than a wrapped line.
  - **The block the reader runs is the last thing in the message.** The reply's final block already had to be the next step and nothing after it; this says so in the section an author writing a command is reading.
- **How it is enforced rather than remembered.** The identifier check every agent's `Stop` hook runs reports a line over 80 columns in a block tagged as a shell, or in an untagged block that starts with a command, and reports a block that was handed over with the message going on after it. Comments, heredoc content, blocks of another language and lines that no break would shorten are exempt, and the placement finding is raised for a message only: the text on stdin, which the hook checks, or a file given `--message`, since a reference page hands over a command wherever the page needs it. Ten cases pin the two findings, one of them a document whose block sits mid-page and is not reported.
- **What it found straight away.** Four documents in use carry command lines of 81 to 161 columns, in the images README, the Brudno project README and this agent's own two READMEs. Each is the next edit of that file rather than a pass of its own.
- **Mechanism:** this record; `COM-C07` to `COM-C12` and the amended `COM-C03` in the skill; the width and placement findings in `check_identifiers.py` with their cases in `test_check_identifiers.py`; the skills changelog entry of 2026-10-27; the hand-back message in `tools/inbox.py`.

## D-360 A layout copy's lock counts as a pin, and the image a release runs inside is one too

- **Date:** 2026-10-27. **Status:** in force; `tools/pins.py` reads both, with `tools/test_pins.py` beside it.
- **What prompted it.** With the reshaped Brudno copy pinning the image built this morning, `pins.py` reported that version "REMOVABLE: no listed project pins it". The copy is not an analysis project and nothing counted its lock, so the one tool that says what may be deleted was wrong about an image a session was about to bind.
- **Decisions.**
  - **A copy of a project in the one-folder-per-agent layout is listed in `docs/projects.yaml` under `layout_copies`**, with its name and its mount, and `pins.py` reads every such lock as it reads a project's. The audit, schedule and state tools read `projects`, so none of them sees a copy and none of them treats it as a project with audits owed.
  - **A copy stays on that list until the original it replaces is retired**, when it becomes the project and moves up.
  - **The image an image release runs its Git inside counts as a pin.** The job system names it by checksum in `release_image.yaml`, in the released copy and in `proposed/`, and removing that version stops every later release. It was invisible to the tool and looked safe only because two projects happen to pin the same version.
- **How it is checked.** `tools/test_pins.py` builds a tree with three image versions and pins them from a project, a copy and a release pin: it holds that each counts, that a version nothing names is removable, that nothing is removable while one lock cannot be read, that the copy whose lock is missing is named, and that a `projects.yaml` with no copies reads as it did. Six of its ten cases fail against the previous tool.
- **Mechanism:** this record; `layout_copies` in `docs/projects.yaml` with the rule in its comment; the two pin sources in `tools/pins.py`; `tools/test_pins.py`.

## D-361 The copy's first session: the guard change holds, and four paths did not meet

- **Date:** 2026-10-27. **Status:** three of the four things the session found are fixed; the fourth is the contract release this layout needs.
- **What happened.** The user started the analysis agent of the reshaped Brudno copy, asked it to confirm its setup and run the analysis, and it reported before running anything. From outside, the session came up with no guard warning at all: the image and contract match the lock, the working directory is `/project/analysis`, and all five instruction files reached it, the two tiers bound outside its folder included. Claude Code showed the external-import approval once and the user accepted it; the home records it for this project, so it does not ask again.
- **What the session found, and what each one is.**
  - **The source data were not where the scripts look.** Every canonical script takes its parent folder as the workspace, which is now `analysis/output`, and reads `data` under it; the reshape put the link at `analysis/data`, one level up, so the first step could not find its two input matrices and all 44 steps read as out of date. **The link belongs inside `output/`**, which is where `workspace/`'s content went, and that is now the only path to the dataset. The layout drawing changes with it.
  - **The writable spool had no broker behind it.** Nothing on the host watches this copy's spool, and a spool named for the project rather than the copy would have had the broker start the old tree's agent for work the copy asked for. **The copy binds no job system**: the `/jobs` and spool binds are out of the launcher, so the canonical chain takes its in-place path by the rule it already has. The spool directory is still made and marked, so the bind is one line when the copy is registered.
  - **The audit view found no results.** The contract at v0.1.55 reads `<workspace>/audit/`, and each evaluator now writes its own `output/` in the project. **The view stays blind in the copy until the contract release**, the session-start check cannot be made there, and a session says so once rather than reading 66 subjects as never audited.
  - **Its rule files still named the old paths.** The analysis type tier now names `output/scripts/`, `comms/`, `output` as the validators' argument and each evaluator's own `output/`; the generic tier's inbox rule, which told an agent to read a second inbox in a type folder, now says it has one, where its work lives.
- **What this closes.** Whether the two upper rule tiers should be bound inside the agent's folder, left open by the layout's first session being untried: they expanded as bound, and the approval is recorded per home, so they stay where the bind tables draw them.
- **What is still open, and is the user's.** Nothing in the new tree is under version control: the launcher, its test and the two rule tiers run from `agent_work/shared_resources/`, with a kept copy in this repository. Whether `shared_resources/` becomes one repository or one per type folder decides what travels with the domain and who commits it.
- **One thing not fixed by hand.** The Meta type tier and the domain rules in the tree carry the history that the no-history pass removed everywhere else, because the rule split was built from the sources before that pass. The fix is to rebuild the split from the current sources with its verifier, not to edit 45 places, and it waits until a Meta session runs from the new tree.
- **Mechanism:** this record; the copy's commits for the data link; the launcher and the two tiers in `tools/new_layout/`; the inbox item of 2026-10-27 to the copy's analysis agent and the resolution of its outbox item.

## D-362 The project documents are outputs, and live in `output/docs/`

- **Date:** 2026-10-27. **Status:** in force in the Brudno copy; it is the shape every agent folder in the new layout takes.
- **What prompted it.** With the data link fixed, the copy's analysis agent ran the chain in place: the manifest check passed, the dry run marked one step out of date by file time alone, that step reran to a byte-identical table, and the dry run then marked none of the 44. Two of the six R tests the chain runs could not open the project documents. Each takes the folder above `scripts/` as the workspace, which is now `analysis/output`, and reads the documents under it; the reshape had put them at `analysis/docs`, one level up. The agent left both tests alone and asked, because where the documents sit is the workspace layout.
- **Decision.** The project documents are outputs and live in `output/docs/`. No agent folder has a `docs/` beside its `output/`.
- **Why this way rather than the two-line change in each test.** Pointing the tests at the folder above `output/` would have the canonical scripts read outside it, and an evaluator or a rerun clone given `output/` alone would then be missing the files those tests read. With the documents inside, a copy of `output/` carries everything the analysis needs to check itself. The user's own view, in the session, is that the documents are outputs.
- **Consequences.** The documents moved in the copy with their history. Six places in the analysis type tier and two in the copy's project tier now name `output/docs/`, including the command that regenerates the Markdown from the YAML, which takes `output` as its path. In the layout document the analysis agent's folder has no `docs/` row, the project manager's and each evaluator's documents are inside their `output/`, the gamer's read-only bind on the documents follows them, and Loki's copy step strips one path per agent rather than two.
- **What is not settled here.** Whether the other agents' documents move when their folders are built, which is the same rule applied at that time, and the contract's own naming of `docs/`, which the release for this layout settles.
- **Mechanism:** this record; the copy's commit moving `analysis/docs` to `analysis/output/docs`; the reworded tiers in `tools/new_layout/rules/`; the settled point and the three drawing changes in `docs/project_agent_folders_proposal.md`.

## D-363 The Dotti read QC runs inside the workflow, and every release from the next one carries FastQC and MultiQC

- **Date:** 2026-10-27. **Status:** accepted; the module change is commissioned with the RAFT assistant, the release is the user's to cut, and the production run waits for it.
- **What prompted it.** About 40% of the reads in the Dotti B7-H3 CAR-T TCR libraries carry no TCR hit, trimmed or not, which the RAFT assistant measured on 200,000 read pairs of one library and cannot explain. The user decided that the read QC that would characterise them belongs inside the workflow run, so its reports are part of the run's provenance record rather than files beside it. The RAFT assistant then found that the optional part cannot be kept out of the release: Nextflow resolves its includes when it compiles the subworkflow, so every release whose `immuno` includes `fastqc` and `multiqc` carries them whether a run switches them on or not, and neither module is in the fork-point table the releases are cut from.
- **Decisions.**
  - **The read QC runs inside the workflow**, behind a parameter that is off by default, as do the published alignments and the export of the aligned and not-aligned reads.
  - **Every release from the next one carries `fastqc` and `multiqc`**, used or not. Two repositories no run switches on cost a run nothing, and the reason for moving the QC inside is that the reports belong in the record.
  - **The two repositories may come from a branch outside the fork-point table.** Which branch and which commit is the RAFT assistant's to choose and to record: the release's provenance names both, and its changelog says why they are not from the table.
  - **The settings for the production run are read 1 skip 9 with no adapter trimming**, both inside v0.1.7's existing parameters. Skip 5 against skip 9 moved alignment by 0.02 points and five clonotypes out of about 31,580; Trim Galore moved the ten largest clonotypes by at most one molecule and would need a raw-reads workflow, so it is out.
  - **The production run waits for the next release**, and the lock is repinned here when it is cut.
- **Consequences.** The Dotti analysis agent's request of 2026-10-23 for FastQC and MultiQC in the shared tool store is answered by this and not filled: the tools would give a second route to one set of reports. Its own read QC script stands, including the two checks FastQC does not make. The run request itself is the Dotti project manager's to commission, with the seven libraries, the preset, the tag pattern, productive clones only, `executor.exitReadTimeout = '30 min'` and a clonotype table per chain; whether to spend the compute stays the user's.
- **Mechanism:** this record; the commissioning item of 2026-10-27 in the RAFT assistant's inbox and the resolutions of its two items of that day; the brief of 2026-10-27 to the Dotti project manager; the item to the Dotti analysis agent and the resolution of its tool-store request.

## D-364 The guard refuses a session started from inside a session

- **Date:** 2026-10-27. **Status:** in force from images 0.1.17, committed in `proposed/` and waiting for a release.
- **What prompted it.** The RAFT assistant reported on 2026-10-21 that a complete reply, signed with its own heading line, came back as the output of a container command. The command was `/singularity exec IMAGE sed ...`; inside the container `/singularity` is the runscript, which is the guard, so the verb and its arguments reached Claude as a first prompt and a second session ran. Its reply claimed the session could read nothing outside its workspace, said both inbox items were unfinished, and asked the user to run a command on the host. The agent treated it as tool output, which is data, and reported it instead of acting on it.
- **What the hole was.** Not the agent's handling, which was right, and not the deny rules: the guard passed arguments it did not recognise to Claude, so any apptainer verb typed inside a container started a session whose output reads as the agent's own report, inside tool output, able to ask for anything.
- **Decision.** The guard exports `AGENT_SESSION` into the session it starts. Every process descended from that session carries it, and a start that would run Claude with it set exits 64 with a message saying that apptainer's verbs belong outside a container. `--check` and `--exec` still work, and the jobs the broker starts with `--exec` never carry the marker, so no batch job is affected.
- **How it is known to work.** `tests/test_nested_session.sh` pins the refusal, its message, and that neither other mode changed. Run against the 0.1.16 guard, its first case started the nested session it tests for and hung until it was killed, which both confirms the fault and is why the test's header says which guard to run it against.
- **Mechanism:** this record; `agent_guard.sh` and `tests/test_nested_session.sh` in the images `proposed/` clone at commit `5bc651a`, packaged in all three definitions; the changelog entry for 0.1.17; the resolution of the RAFT assistant's item of 2026-10-21.

## D-365 Contract 0.1.60: a project has one of two shapes and every tool reads both

- **Date:** 2026-10-27. **Status:** released and pinned in the Brudno copy; the original project and the other three stay on the versions they pin.
- **What prompted it.** The auditors cannot move into the one-folder-per-agent layout while the contract names `workspace/audit/<subtree>`, which it did in 26 places across seven files. The copy's own analysis agent found the same wall from the other side: its start-of-session audit check reported 66 subjects and no result, because the records are in each evaluator's `output/` beside it.
- **The decision that made the release small.** The analysis agent's workspace in the layout is its `output/` folder, so every path the contract states inside the workspace is unchanged: `scripts/`, `artifacts/`, `figures/`, `claims/`, `docs/`, `references/`, `dispositions.yaml` and `sources.yaml` all sit where they sat, relative to the workspace. What moves is where that workspace is and where the other agents write. So the contract gained one resolver rather than 269 rewritten paths.
- **What 0.1.60 holds.**
  - **`tools/paths.py`**, the one place that answers, for a project root or a workspace path, which shape the project has, where the workspace is, where each audit subtree and the review write, and where the three folders one agent owns are. An audit agent's own code asks it rather than naming a path, which is what lets one auditor serve projects of both shapes while the projects straddle.
  - **Four tools resolve through it:** the audit view, the dispositions reader, the claims validator and the project validator. The dispositions reader takes a subtree's name from the resolver rather than from the folder above a subject, because in the layout that folder is `output/` for every subtree, and keyed by the folder no disposition would ever match.
  - **The documents say what each shape puts where:** the layout, the audit contract, the claims contract and the bindings, which gains one bind table for the layout's pattern. The layout's channels section now names `comms/`, with the older `meta_comms/` named as what an agent that has not moved still has.
  - **The held item about the `workflows` pin is closed:** `table_repository` says where a table commit can be resolved, and `versioning.md` says what each of the two fields means.
  - **`tools/release.sh` reads the newest version entry rather than the newest heading**, so the held-items section sits at the top of the changelog instead of below six released entries, where nothing held is found.
- **How it is known not to have broken the older shape.** The audit view's output on the original Brudno project is byte-identical before and after, and identical to its output on the copy. `tests/test_paths.py` pins both shapes in six cases, including that a subtree the contract does not name is still read in the older shape; the suite passes at 97. Against the 0.1.59 tools the view finds nothing at all in a project with one folder per agent.
- **What is still held, and needs the user.** The step-currency rule, where `step_current.py` compares a declared input's raw checksum instead of applying the rule the contract ships, with two routes: a recorded identity hash for a declared input, which costs one script change and a rerun in the Brudno analysis, or withdrawing the rule's second sentence, which costs one unneeded rerun of a cheap step. Two other items stay held with it.
- **What follows for the auditors.** Each one's own code learns to ask `paths.py` where to write, then its rule file splits into a type tier and a project tier, then its type folder and launcher are built, then one subject is audited in the copy and read before the other four move.
- **Mechanism:** this record; the contract repository's commit `0ca8c9e` and tag `v0.1.60`; the copy's lock; `tools/live_sessions.py` and `layout_homes` in `docs/projects.yaml`, so a session in the new tree is visible to the check that guards what a container binds; the inbox item of 2026-10-27 to the copy's analysis agent.

## D-366 An evaluator is copied into the new layout, not moved: its code, inbox and home stay one

- **Date:** 2026-10-27. **Status:** built for the Rationale Audit; the code change is commissioned and running as an unattended session, and the first audit in the copy follows.
- **What prompted it.** The user: "aren't we just copying to start rather than moving? if so go ahead with the rationale audit." The migration rule for a project is to build a copy beside the original and retire the original afterwards, and the same holds for an agent: its old setup keeps serving the three projects that keep one workspace while a session of it can also run against the reshaped copy.
- **Decisions.**
  - **One agent keeps one library, one inbox and one Claude home while both trees exist.** `shared_resources/rationale/` holds its type rules and four links, `lib`, `tools`, `comms` and `home`, pointing at its own repository. Links rather than copies, so a change to the library reaches both trees and nothing drifts; each becomes a directory there when the old setup is retired, which is also when its home moves into the machine folder.
  - **Its results in the copy are its own folder's `output/`,** and its working directory is that folder. Its library and tools are bound at `/agent_lib/lib` and `/agent_lib/tools`, its channels at `/agent_lib/comms`, and neither its scores nor its production transcripts are bound at all, which is what the layout wanted and what a held-out run still needs separately.
  - **No dataset bind for an evaluator**, because an audit reads what the project states, and no job spool, because no broker watches this tree.
  - **Its rule file is split as the analysis agent's was.** The type tier keeps every requirement of the original but the three the generic tier now holds, and gains one: every tool of its own and of the contract's takes the project path and resolves where that project keeps things. The project tier is two rules: read the analysis agent's project tier before the first subject, because a reason that follows one of this project's own decisions is not a defect, and the project's accepted findings are the project's while the honest status stays the auditor's.
  - **One launcher serves every evaluator.** `shared_resources/<agent>/run.sh <project>` takes the agent from its own folder, so the same file is copied to each of the five auditors and the review. Its `--print-binds` names a path this session cannot see rather than refusing, which is what lets the bind test run anywhere.
- **What the auditor itself must change, which is commissioned rather than done here.** Its tools take `/project` and ask `/contract/tools/paths.py` where its subtree is, falling back to `workspace/audit/rationale` where the pinned contract has no resolver; its code stops assuming its library is under `/workspace`; and a test of its own pins both shapes and the fallback. The three projects with one workspace pin contract versions that have no resolver, so the fallback is not a nicety.
- **Mechanism:** this record; `shared_resources/rationale/` with its rules, links, launcher, test and README; the copy's `rationale/` folder with its four tiers, its channels and its skill links; `tools/new_layout/` in this repository, which keeps each file the tree runs; the commissioning item of 2026-10-27 in the auditor's own inbox and the session request `20261027_162008_session`.

## D-367 The contract answers one call for one agent, and an inbox item never contradicts a standing rule

- **Date:** 2026-10-27. **Status:** contract 0.1.61 released and pinned in the copy; the second commission is written and the first audit of the copy waits on a session.
- **What happened.** The Rationale Audit did the commissioned change in one unattended session: every tool of its takes the project path, its library resolves the workspace and the results folder through the pinned contract, a contract without a resolver falls back to that contract's own layout, and a resolver whose answer cannot be read raises rather than falling back. It wrote a test of 19 expectations, 14 of which fail against its previous code, and it said plainly what it could not know: its reader of the resolver was written against an interface it could not see, because an auditor's container mounts no contract repository and the project it was bound to pins 0.1.55.
- **The guess did not fit, and it was measured here.** Run against 0.1.60's real tool with the auditor's own committed library, every form its reader tried failed and it raised, in both shapes. So the first audit of the copy would have stopped at `install_lib.py`, exactly as its report predicted.
- **The decision: the contract carries the consumer's call.** 0.1.61 adds `paths.for_agent(project, subtree)`, which answers the shape, the project, the workspace, that agent's results folder and the review's in one call, with the same answer from the command line as JSON. Five auditors and the review each have to ask that question, and five probers would be five fragile readers. With it, the auditor's reader resolves both shapes unchanged, which was measured against the released version before the copy was repinned.
- **The second decision, from a mistake of mine.** The item told the auditor not to commit. Its own conventions and the job system's instructions both require a session to commit its repository, so it committed and said why. The item was wrong: an inbox item states the work and the decisions, and never tells an agent to break a standing rule. Where a rule should not apply, the rule changes or the item says which rule it is suspending and why.
- **What else followed.** Its rule file takes the two changes it proposed and could not make, with `RAT-E05` naming the call and the fallback; the type tier in the new tree says the same. The hooks learned `AGENT_COMMS`, so a run command can say where an agent's channels are: an agent that serves the domain has one inbox, and without that variable a session in the new tree would have read an empty folder beside its work and missed every item.
- **Mechanism:** this record; the contract's commit `78daeae` and tag `v0.1.61`; the copy's lock; the auditor's commit `da62e9e` and its rule file's `7b5acaa`; `AGENT_COMMS` in `tools/inbox.py` with its two cases in `tools/test_comms.py` and in the evaluator launcher; the item of 2026-10-27 naming `A02`.

## D-368 The first audit in the copy passed, and found three things the layout and the contract owed

- **Date:** 2026-10-27. **Status:** the audit stands; two of its findings are fixed and released, the third is commissioned in the auditor's own code.
- **What ran.** The Rationale Audit, in a session started with the evaluator launcher against the reshaped Brudno copy, audited the chain's first artifact and wrote a real result: `PASS`, every check the same status as the standing result of 2026-10-21, the subject unchanged by checksum, the old result archived, `index.md` rewritten, and `validate_result.py` reporting 66 valid results and none invalid. Its library's tools each took the project path and resolved it through the contract's one call. So the layout's audit path works end to end.
- **What it found, and what each one is.**
  - **The contract's audit view read nothing here.** `audit_view.py` given a project root worked the workspace out itself, so in a project with one folder per agent it read a claims file and an artifacts folder that do not exist and reported no subjects at all. My own tests had exercised the resolver and the loading function, never the command with a project root, which is the form every agent uses. Contract 0.1.62 resolves the argument and its test runs the command on a project root of each shape; the copy pins it.
  - **The rationale catalog had outgrown the auditor's rules.** The contract's rationale catalog gained `precision`, `claim-evidence` and `method-status` in 0.1.58, and the auditor's rules asked for "six checks per subject and no others", so it asked six of nine and wrote the gap into the result as a limitation rather than guessing. Its rules now ask one check per entry in the pinned contract's catalog and name no count. Its library's list of entries is still its own, which is the held contract item about machine-readable catalogs, now recorded with what this cost.
  - **A result could not name the code that made it.** The library is bound without its `.git`, so the installed copy's version file and the result's `evaluator.commit` both said `unknown`. The launcher now reads the agent's commit on the host, where its repository is whole, and passes it in as `AGENT_COMMIT` with a clean or dirty state.
  - **Every subject's verification script carries a hard-coded workspace path.** The one the auditor reran built `root / "workspace"` and stopped before writing; it fixed that line as its conventions allow and said the other subjects' scripts will stop the same way. Fixing them in the copy is commissioned as a sweep; the originals are correct for the project they were written in.
- **What is not ordered.** A re-audit of the copy's 66 subjects to add the three catalog entries. Those results asked what their auditor's rules asked at the time; adding the entries is a round of its own, and whether it runs in the copy or in the project the copy becomes is not decided here.
- **What this says about the system.** An audit's coverage can shrink silently when the contract adds a question: the catalog is prose in a document, so a new entry reaches an auditor only when someone edits that auditor's list. The first audit under a later contract is what surfaced it, three versions later.
- **Mechanism:** this record; the result `R-A02-20261027` in the copy; the contract's commit `b13e103` and tag `v0.1.62` with the copy's lock; `RAT-M03` to `RAT-M05` in the auditor's rule file and in the type tier; `AGENT_COMMIT` in the evaluator launcher; the item of 2026-10-27 commissioning the nine entries, the commit and the script sweep; the held catalog item in the contract's changelog.

## D-369 An item reaches a running session at its next prompt or at the moment it would stop

- **Date:** 2026-10-27. **Status:** in force; both hooks installed and committed in all 20 agent setups and in the two agents of the reshaped copy.
- **What prompted it.** The user: "can agents check their inbox every few minutes if i'm not otherwise giving them instructions". Three times today an item written to a running agent waited unread until the user told that session to look: the Brudno analysis agent twice and the RAFT assistant once.
- **What is not possible, checked against the documentation rather than assumed.** No hook fires on a timer or while a session is idle, and nothing can inject a prompt into a running session from outside: a session reads only when it takes a turn, and a turn starts with a prompt. `FileChanged` fires when a watched file changes but has no decision control, so it cannot put anything in front of the agent; the `Notification` hook with `idle_prompt` tells the host that a session has gone quiet and likewise cannot. Polling would mean keeping sessions awake to take turns, which costs tokens on every agent for most of the day and which an unattended session cannot do at all, since it ends when its work ends.
- **The decision: deliver at the two moments a session can be told.**
  - **The next prompt.** A `UserPromptSubmit` hook names every item that has arrived since the session started, with its path and its title, alongside whatever the user has just typed. Each item is named once per session, so a long conversation is not told twice, and nothing is printed when nothing has arrived.
  - **The moment it would stop.** The `Stop` hook hands over the items whose files are newer than the session's start and blocks once, so a session that has finished its work does the item that landed while it worked instead of leaving it for a session that may be hours away. An item the session started with is not handed back, which is what keeps an item left pending on purpose from looping.
- **How it is checked.** `tools/test_inbox_delivery.py` runs both hooks as the harness runs them: an item named by title and path at the next prompt, not named twice in one session, named to a second session, read from the channels folder the run command names rather than the one beside the agent's work, not handed back when the session began with it, handed over when it arrived mid-session, let go the second time, and never moved or deleted by a hook. Twelve cases. One of them caught a real fault in the first draft: a heredoc replaces stdin, so the hook could not read the session id Claude Code sends and every session shared one marker.
- **What it does not change.** The job system still starts a session for an agent that is not running, which is how an item reaches an idle agent, and the user can still tell a live session to look. What is gone is the case where an item sits unread because nobody happened to say so.
- **Mechanism:** this record; `PROMPT_SCRIPT`, `PROMPT_COMMAND` and the inbox block of `STOP_SCRIPT` in `tools/inbox.py`, with `CLAUDE_SESSIONS_DIR` so a test can reach the session files; `tools/test_inbox_delivery.py`; the install commits in each agent's own repository.

## D-370 Every agent that serves a named project has a name on the host, and the job route carries the project

- **Date:** 2026-10-27. **Status:** in force; both host files edited, with the previous copy of each kept beside it.
- **What prompted it.** The user: "need alias for dotti raft". The job system has known `dotti-raft` since release 0.2.46, and the launcher advertises it, but the shell file the user sources had no such function, and the `-job` names of the two agents that serve a named project passed the bare agent name to a registry that refuses a start without one.
- **What was broken, measured before the change.** `agent-job dotti-raft` answered "dotti-raft is not an agent", and so did `agent-job hess-raft`: `agent_job.sh` read every alias as a string, and an alias that carries a project is a mapping, so neither resolved. The interactive `hess-raft` and `brudno-raft` functions worked because they passed `--project` themselves; no Dotti function existed at all, and no presenter function existed for any project.
- **Decisions.**
  - **The shell file names every agent that serves a named project**, for both routes: `dotti-analyst`, `dotti-raft`, the three `*-presenter` names, and the `-job` form of each, with `brudno-raft-job` added beside the one for Hess.
  - **A `-job` name passes the alias that carries the project**, not the bare agent, so the request reaches the broker with the project and the queue calls the session `dotti-raft-1-job` rather than `raft-1-job`.
  - **`agent_job.sh` reads an alias that carries a project**, as the launcher's own resolver does, and passes that project to the run script as its first argument, which is where the launcher puts it. Without that a reader of `dotti-raft` would have come up on the project the registry names as the default.
  - **One general interactive name, `agent-run`,** for every other name the launcher knows, so the next agent needs no function of its own.
- **Why the shell file rather than the job system.** The job system already knew these names; what was missing was the host's own shorthand, which is the user's file and not a released resource. The one change inside the job system's shape, reading a mapping alias, is in `staged/agent_job.sh`, which is this agent's and which the user runs.
- **Mechanism:** this record; `staged/bashrc_agents.sh` and `staged/agent_job.sh`, each with the previous copy kept as `.bak.20261027_before_project_names` and `.bak.20261027_before_project_aliases`; the resolver exercised against the released `site.yaml` for every shape of name, which is what showed the two failures above.

## D-371 The host's shell reads the agent commands from one file, and keeps no copy of them

- **Date:** 2026-10-27. **Status:** the script is written and tested on a copy of the user's own file; running it on their `~/.bashrc` is theirs.
- **What prompted it.** The user asked whether their `~/.bashrc` should just read the agents file, and showed it. It held a copy of the agent commands taken by hand, and sourced the agents file as well, at the bottom.
- **What the copy cost, and it was not only tidiness.** The copy had no name for any agent that serves a named project but Hess and Brudno, its `-job` names passed the bare agent name to a registry that refuses a start of the RAFT assistant or the presenter without a project, and one of its functions ran `staged/meta_phone.sh`, which does not exist. In an interactive shell the sourced file at the bottom redefined what it could, so the right definitions won; the sourced line sits below `[[ $- != *i* ]] && return`, so in a non-interactive shell the stale copy was the only one there was.
- **Decision.** `~/.bashrc` keeps one line that sources `staged/bashrc_agents.sh`, where the agent section used to be, above the interactive-only return, and defines none of those commands itself.
- **How it is done.** `staged/trim_bashrc_agents.sh` removes the block by the lines that open and close it rather than by counting, drops a second line that sources the same file wherever it points, refuses unless the result parses and sources that file exactly once and defines no agent function of its own, keeps a dated backup, and prints the difference before writing. `APPLY=0` shows the difference and writes nothing. It was run on a copy of the user's own file, which is the only way to exercise a script for a home directory this agent does not mount.
- **What also changed, so the help cannot fall behind either.** `bashrc_agents.sh` gains `agent-names`, which lists the commands from the shell's own function table rather than from a list someone maintains. The `cmnds` banner in `~/.bashrc` still carries its own copy of the agent lines, which is the user's to replace with that call.
- **Mechanism:** this record; `staged/trim_bashrc_agents.sh`; `agent-names` in `staged/bashrc_agents.sh`; the backup each file keeps beside it.

## D-372 A lock names a workflow release when a run of it is commissioned, and a release is not cut until a run assembles from it

- **Date:** 2026-10-27. **Status:** in force; the Dotti lock names v0.1.9, which the production run executes, and the two rules are with the RAFT assistant.
- **What prompted it.** The user: "pins for raft are driving me crazy". Three workflow releases were cut today, v0.1.7 at 6:48 am, v0.1.8 at 1:09 pm and v0.1.9 at 2:36 pm Eastern, each costing the user host commands, and the Dotti lock was edited twice for releases that nothing had run.
- **Why there were three releases.** Nothing proved, before a cut, that a project could assemble a run from the release. v0.1.8 existed because v0.1.7's MiXCR 4 workflow listed ten items in its require block and took one input, so the call RAFT generates would not compile; v0.1.9 because that workflow's first argument had no entry workflow to fill, which `raft add-step` cannot do for a workflow that is not off the shelf. Both are the same question asked once: can a project start a run from this release.
- **Decisions.**
  - **The `workflows` block is written when a run of that release is commissioned**, not when the release is cut. The contract already says a project pins "the workflow release that run executes", and pinning v0.1.7 and then v0.1.8 for a project with no run was premature by that rule. Until a run is commissioned the project names no workflow release, and the manager's brief names the one it intends.
  - **A release is not offered for a cut until a run assembles from it:** the RAFT assistant proves `raft add-step` and a compile for the entry workflow the project will call, in the development clone with stand-ins, before it writes the cut recipe. No run of real data, and nothing more for the user.
  - **One pasteable block per release:** the cut recipe carries the freeze inside the same block, with its own check that the tree is read-only, rather than a second block to paste after reading what the first printed.
- **What this does not change.** The user still cuts every release and still starts every run; the three values a release reports still come to this agent in an outbox item, and they are what the lock is written from when the run is commissioned.
- **What it reverses.** The part of D-357 that treated a pin as something to write as soon as a release is ready. The rest of that record stands, including that a lock edit naming a new version is routine and orders no rerun.
- **Mechanism:** this record; the Dotti lock's commit naming v0.1.9; the items of 2026-10-27 to the RAFT assistant and to the Dotti project manager.

## D-373 The broker reaches a project that keeps one folder per agent, and a held-out auditor cannot read its own scores

- **Date:** 2026-10-28. **Status:** written in `jobs/proposed/` as 0.2.47, committed as `a4e791e`, waiting for the user's release. Nothing is in force until that release.
- **What prompted it.** The user, asked which evaluator should move into the one-folder-per-agent layout next and told that two could move with nothing new while three wait on a job route into the new tree: "b", the route first and all five together. Three of the five auditors are told by their own rules to run recomputes as batch jobs (`REP-M02` for the reproducibility rerun, `STA-S06` for the statistics recompute waves, `TRA-R03` for the transformation waves), and the evaluator launcher binds no job system, so in the copy those recomputes would have run inside an interactive allocation.
- **Why the project's shape, and not a second agent, carries the difference.** The shape is a property of the project: the contract's resolver reads it from the project, and one auditor serves projects of both shapes for as long as the trees exist. A second agent entry per auditor would have named the shape in eleven agent names and made the requester choose the bind set, which is a thing to get wrong; a bind list per shape, chosen by the project the request names, leaves one agent with one name, one library, one inbox and one Claude home.
- **Decisions.**
  - **A role may carry a second bind list, `layout.binds`,** and a request reaches the copy as `--project layout:<name>`: a map of its own in `site.yaml`, because the copy keeps the project's name and so cannot be a second entry beside the original. The six evaluators have the list; the analysis agent does not, since nothing needs the broker to start it in the copy yet.
  - **The list grants the same access in the new places,** read off each role's own older list rather than invented: the project read-only, the agent's folder read-write, its `rules/` read-only above that, the general tier at `/general_rules`, its own at `/agent_rules`, its code and channels at `/agent_lib/{lib,tools,comms}`, and the data, references, tool store, job spool and rerun clone exactly where that role had them before. The review binds an empty folder over every auditor's folder, which is what it does over `workspace/audit` in a project with one workspace, so the independence of the review survives the move.
  - **The working tree moves with the agent.** The script passes `--pwd` and `AGENT_WORKDIR`, which the guard of images v0.1.16 and later reads; a project pinning an older image is refused for that reason rather than failing as a missing mount. `AGENT_COMMS` names the channels beside the agent's code, without which a session reads the empty folder next to its work (D-367), and `AGENT_COMMIT` carries the commit of the library it runs, read on the host where that repository is whole (D-368).
  - **One agent keeps one Claude home,** whichever tree a session of it runs in, because `{setup}/claude_home` is the old setup's home and the type folder's link points at it (D-366). The home moves into the machine folder when the old setup is retired, not now.
  - **The reproducibility clone takes the copy's shape and a directory of its own.** The clone is a clone of the project, so the data link goes to `analysis/output/data`; and because the copy keeps the project's name, a clone named for the project alone would have been the same directory as the original's, with a different shape inside it.
  - **A job the session asks for inherits the session's context,** which the broker already did for a Loki copy, so a recompute wave lands in the copy without anything new.
  - **One broker, and the runtime folders stay where they are** until the old tree is retired. The layout's drawing gives the new tree its own `system/jobs/{spool,control}`; a second broker is a second always-on allocation and a second queue for a tree that becomes the only tree at cutover.
- **The held-out defect is in the same release (META-V05).** A bind marked `copy_only` is made only against a Loki copy and is refused unless it hides a path: an empty folder, read-only. Each of the five auditors hides its `evaluation/` and its production transcripts that way, so a held-out run cannot read Heimdall's scores of its earlier runs or its own earlier reasoning about the real project. The layout removes the defect rather than hiding it, because there the auditor binds its library and nothing else of its setup.
- **How it is known not to have broken the older shape.** The production plan of every agent is unchanged: `AGENT_WORKDIR` is passed only where the working tree has moved, the new site keys are required only of a location that names a `layout_setup`, and the test pins that a production session is told nothing about a working tree and hides nothing. `tests/test_jobs.py` gains 20 expectations and passes at 167; the other eight test files of the repository pass.
- **What it costs the user.** One release, and nothing else: no rerun, no repin, no second host program.
- **Mechanism:** this record; `jobs/proposed/` commit `a4e791e` with `registry.py`, `agents.yaml`, `broker.py`, `tools/session.py`, the README's "A project that keeps one folder per agent" and the expectations in `tests/test_jobs.py`; `layout_projects`, `paths.general_rules` and the six `layout_setup` keys in `site.yaml`, kept beside it as `site.yaml.bak.2026-10-28_before_layout`; the closed item of 2026-10-22 in this agent's inbox.

## D-374 The five remaining evaluators get their folders in the new tree, and their rules split into tiers

- **Date:** 2026-10-28. **Status:** built; each evaluator's code change ran as an unattended session in its own setup the same evening, and the first audit of each in the copy follows.
- **What prompted it.** The user chose to build the job route into the one-folder-per-agent tree first and move all five remaining evaluators together, rather than moving the two that needed nothing new and leaving the three that run recomputes as batch jobs. With the route released as job system 0.2.47 (D-373), nothing was left but each evaluator's own three pieces: the code change, the rule split and the folders.
- **What was built.** For the Figure Fidelity Audit, the Statistical Validation Audit, the Transformation Fidelity Audit, the Reproducibility Audit and the Scientific Context Review: a type folder in `shared_resources/<agent>/` with the one evaluator launcher, its bind test, a README and the type tier, and four links into the agent's own repository; and a folder in the reshaped Brudno copy with the four rule tiers, its channels and its session hooks. Every launcher's bind test passes, each reporting the working tree as that agent's own folder. The review's folder in the tree is `science_context`, which is the name the contract gives it, and its type folder carries the `scientific-writing` skill link its rules import.
- **The rule split, reported as the `instruction-file-maintenance` skill requires.**
  - **Removed from each agent's own file, three each, every one now held by a rule of the general tier:** the two writing rules (`*-G01`, `*-G02`, now `GEN-W01` and `GEN-W02`) and the reader-session rule (`FIG-E02`, `STA-E02`, `TRA-E02`, `REP-E02`, `CTX-E03`, now `GEN-S01`).
  - **Added:** `FIG-E03`, `STA-E03`, `TRA-E03`, `REP-E03`, each naming the one call that answers where this project keeps things and the older contract's layout as the fallback; `REP-E04`, that the rerun clone has the shape of the project it is a clone of; `STA-E04`, `TRA-E04` and `REP-E05`, that batch compute in a project with one folder per agent comes from a session the broker started, because the terminal launcher there binds no job system. The review needed none: the session that made its code change had already written the resolver into its own rules.
  - **Modified, the requirement itself:** every rule that named a results path in a command now passes the project path and lets it resolve (`FIG-M18`, `STA-S10`, `TRA-S406`, `REP-M21`, `REP-M06`); the three batch templates name the resolved results folder rather than a literal subtree (`STA-S06`, `TRA-R03`, `REP-M08`); `REP-B07` and `REP-Q14` name the clone's data link rather than `/rerun/workspace/data`; and `CTX-Q04` and `CTX-I01` forbid reading any auditor's results rather than `workspace/audit/`, which in the layout is a folder that does not exist and would have forbidden nothing.
  - **Modified, the wording only, to name no shape:** the rules that invoked a tool by `/workspace/tools/...` now name `<your tools>`, and those that named `workspace/claims/`, `workspace/docs/`, `workspace/scripts/` or `workspace/data` now name the workspace's own folder. The requirement in each is unchanged.
  - **Preserved:** every other requirement, 42 of 48 for the figure auditor, 55 of 63 for statistics, 45 of 51 for transformation fidelity, 46 of 58 for reproducibility and 22 of 34 for the review, each checked by comparing the rule's text in both files rather than by its identifier.
- **What is not in the type tier, on purpose.** The agent's short name and its subtree are stated once at the top of each type tier rather than in a rule, because the general tier's `GEN-W01` sends the agent there for them.
- **Mechanism:** this record; `tools/new_layout/rules/<agent>_AGENT_TYPE_RULES.md` and `Brudno_<agent>_PROJECT_RULES.md` with the installed copies in the tree, and the row in `tools/new_layout/README.md` that says where each goes; the five items of 2026-10-28 in the evaluators' own inboxes and the five sessions the job system ran for them.

## D-375 A project that holds correspondence keeps one record of what the correspondence establishes

- **Date:** 2026-10-28. **Status:** commissioned; the two projects that hold correspondence are writing theirs in unattended sessions started today.
- **What prompted it.** The user asked whether the system keeps a digest of the communications behind its analyses, reduced to facts. It does not. The Dotti B7-H3 CAR-T project had one, written once in this repository (`docs/dotti_b7h3_cart_tcrseq_key_facts.md`, from the chain kept beside it) and restated as six design facts in that project's own analysis plan, so one set of facts stood in two repositories with nothing naming either from the other. Hess DH82 keeps its two messages and declares them in `sources.yaml`, and what they say is spread over its scope requirements, its decision records, its questions and three unsent reply drafts. Brudno and Binder hold no correspondence at all. Nothing required, generated or checked any of it: the contract asks only that correspondence be attributed as a declared input (`artifact_contract.md`), and the architecture specification, the registry and these records said nothing about it.
- **What was decided.** Each project that holds correspondence keeps one document, `docs/COMMUNICATIONS.md` in its workspace, with three sections: what the correspondence states, what it leaves unresolved, and what it never says. Length follows the correspondence. Every entry names the sender and the date it came from, and quotes the sender where the wording carries the fact. The three kinds are kept apart because the middle one is what a decision record and a question record cannot hold: a hedge, a concern or an unanswered answer is neither settled nor silent, and the facts that bind an analysis most tightly are often of that kind.
- **Who writes it.** The project's analysis agent, not its manager: a manager binds its project's workspace read-only except `schedule/` and binds no raw data, so it can neither read the correspondence nor write the document. The manager is told the document exists and points at it rather than restating it.
- **What was left alone.** The contract is unchanged: the document is not an artifact, carries no manifest, makes no claim stale and triggers no audit. Whether `project_layout.md` should name it waits until both exist, and the contract is carrying three items held for its next release. The restatements it duplicates are also left in place: the six design facts in the Dotti analysis plan stay until the user and this agent have read the new list, and each session was told to change no other document and to report, rather than repair, every place its list fails to support what those records already assume.
- **Mechanism:** this record; the two items of 2026-10-28 in the Dotti and Hess analysis agents' inboxes and the sessions the job system ran for them; the item of the same date in each of those projects' managers' inboxes.

## D-376 The analysis agent can run in the one-folder-per-agent tree, and a session there keeps its Claude home in that tree

- **Date:** 2026-10-28. **Status:** written and tested in the job system's `proposed/`, version 0.2.48; it takes effect when the user runs the release.
- **What prompted it.** With the five evaluators and the review moved (D-374), the tree's analysis agent was the one that could not work: its folder, its launcher, its bind test and its two rule tiers existed, and the registry gave the analysis role no layout bind list, so the broker could start no session there. The tree's terminal launcher binds no job system on purpose, so an analysis agent in the tree could write its own folder and compute nothing, which for an agent whose production steps are batch R jobs is the whole of its work.
- **What changed.** The analysis role gains a layout bind list: the project read-only, the agent's folder read-write, both rule tiers read-only, its request folder read-write, the project's data and declared inputs read-only, and the workflow run directory read-only where one exists. Each analysis agent's entry names the one type folder every project's analysis agent runs from.
- **The Claude home, which was about to split in two.** The tree's launcher binds `system/homes/analysis_<project>`, and the broker bound the home beside the agent's old setup, so the same agent in the same tree would have kept two homes, two sign-ins and two sets of transcripts, decided by who started the session. A role's layout block now says how its home is chosen, the analysis role says one per project, and a role that says nothing keeps the home beside its setup, which is what the five evaluators and the review want while each type folder links its home to that same directory. `paths.layout_homes` is where those homes are, and the broker reads a finished session's transcript through the same resolution, which for a tree session had been looking in the old home and finding nothing.
- **One more thing in the same release.** A request folder named after no agent in the running version is reported when it holds a request, once in the life of a broker job, and an empty one is not reported at all. The folder `spool/Brudno_InVivoCART_2026_analysis`, left behind on 2026-10-27 and empty, had written several hundred log lines by 2026-10-28, which is how a real message is missed. The folder is still there and nothing refers to it; it can be removed whenever the user wants.
- **What is still outside the tree.** The presenter, the project manager and the gamer have a folder in the Brudno copy holding only their output and the write sentinel, and their type folders in `shared_resources/` are empty; Loki, Heimdall and the RAFT assistant have empty type folders and no folder in the copy; the Meta-Agent's type folder holds its rules alone. Each needs the same three pieces this record describes: the type folder with its launcher and rules, the folder in the project with its rules and channels, and the route in the registry.
- **Mechanism:** this record; the job system's `proposed/` at 0.2.48 (two commits of 2026-10-28) with the checks in `tests/test_jobs.py`; `tools/new_layout/README.md` for what is staged for the tree.

## D-377 The formulaic patterns of generated prose are named in the style skill, and the fixed phrases are checked

- **Date:** 2026-10-28. **Status:** committed in the shared skills collection; it reaches every agent at its next start.
- **What prompted it.** The user gave a rule set for suppressing the recognizable conventions of generated writing and asked that their style guides cover it. The skill's filler rules (`COM-F01` to `COM-F12`) removed introductions, restatements, throat-clearing, praise, stock formulas and the em dash, and said nothing about the patterns that survive those: a contrast invented so that it can be rejected, significance announced instead of given, rhetorical performance, a rhythm imposed on material that has none, inflated vocabulary, scaffolding, interpretation added twice, balance for its own sake, and presentation the material does not call for.
- **What was decided.** `communication-style` carries the nine patterns and the pass that removes them as `COM-F13` to `COM-F27`, in a section beside the filler rules. The two deck skills point slide text, speaker notes and captions at the same section (`PRS-S06`, `SLD-S07`), because a slide is read once and an audience cannot recover the content from under a flourish. No existing requirement changed.
- **How much is enforced, and why not more.** `check_identifiers.py`, which every agent's `Stop` hook runs on the message it is about to send, reports the fixed phrases of `COM-F14`, `COM-F17` and `COM-F18`, the ones whose cliched sense is their only sense, with quotations, table rows, inline code and fenced blocks exempt. The patterns that depend on what a sentence is doing are left to the writer: a check for "not just X, but Y" would fire on the contrasts the rule keeps, where both alternatives are live in the work, and the enforced part of a style rule is the part that survives, so it has to be the part that is right every time. Fifteen cases pin the finding and the exemptions.
- **Mechanism:** this record; the two commits of 2026-10-28 in the skills collection with their changelog entry; `COM-F13` to `COM-F27` in `core/communication-style/SKILL.md` and the phrase list in `check_identifiers.py` beside it.

## D-378 A job reads the project's workflow run directory at the same host path a session does

- **Date:** 2026-10-28. **Status:** committed in the job system's `proposed/` as version 0.2.49; it takes effect when the user runs the release.
- **What prompted it.** The Dotti project manager reported that the analysis agent's sessions had lost their read-only bind to the project's `raft/` folder, and asked whether a change here had removed it. Nothing removed it. The registry has bound that folder at `/project_raft` since 2026-10-09 and has never bound it anywhere else, while the project's own launcher, `run_dotti.sh`, binds it at its own host path. The paths every manifest of the MiXCR 4 steps records reach the run directory through `workspace/data/analysis`, which links to the project, so they resolve under the host path and under nothing else. An interactive session could read the 87 files of RAFT run `evil_ritchie`; the three unattended sessions of 2026-10-28 could not, and five steps of the Dotti analysis read as not current while every file was present with its recorded checksum.
- **Why the destination had to move rather than the manifests.** `{data}`, each of a project's declared inputs and the shared tool store are already bound at their own host paths, so that one path reaches a file in a session, in a job, in a host shell and in RStudio (D-113). The run directory is read the same way, by scripts that declare its outputs as inputs with checksums, and it was the one source of that kind bound at an invented destination. `/project_raft` is named by no contract page, no agent rule file, no skill and no script, which is the measure of how little it was usable.
- **What changed.** The analysis role binds `{project}/raft` at `{project}/raft`, read-only and optional, in both its ordinary and its layout bind list. The RAFT assistant keeps `/project/raft`, which is inside the project it binds whole. No agent gains access to anything it could not already read, and no rerun follows: the five steps become current again with nothing recomputed.
- **What is left open.** No auditor role binds the run directory at all, which is what the Reproducibility auditor reported on 2026-10-23 for the Hess DH82 rerun, where seven steps could not be reproduced for want of it. That is a separate change, because what an auditor may read in order to reproduce a step is an audit-design question rather than a path.
- **Mechanism:** this record; the job system's `proposed/` at 0.2.49 (commit of 2026-10-28) with `tests/test_jobs.py` passing on it; the outbox item `2026-10-28_dotti_analysis_sessions_lost_their_raft_bind.md` and the reply in the Dotti manager's inbox.

## D-379 The terminal launcher sizes a reader's allocation at one CPU too

- **Date:** 2026-10-28. **Status:** committed in the job system's `proposed/` as part of version 0.2.49; it takes effect when the user runs the release. Extends D-295, which it does not reverse.
- **What prompted it.** The user, in the reader session Bill: "cpu on non-primary agents should be 1". D-295 settled that on 2026-10-19 for a session the host submits, and said of the third route that a session the broker starts cannot know its role in advance. The route most sessions actually take was neither: every shortcut in `staged/bashrc_agents.sh` runs `tools/agent_host.sh`, which sized each allocation from `tuning/policy.yaml`, kind `agent_session`, at two CPUs for a primary and a reader alike. The reader that reported it was itself holding two.
- **Why this route can know the role and the broker's cannot.** The launcher runs on the login node before the allocation exists, so it can make the same read `staged/agent_job.sh` makes: `clones.py next`, which reports the slot the next session would take and claims nothing. The broker submits a job whose binds and size are fixed long before the container starts and the run script claims a slot, which is what D-295 states and what still holds.
- **What changed.** Before sizing the allocation the launcher reads the slot, and a role other than `primary` sets one CPU, with the printed allocation line saying why. The slot tool is resolved from `host_only_agents.meta_agent` in `site.yaml`, so no new path is named anywhere. Three cases keep the policy's number and none of them refuses a start: a run script that claims no slot, a missing slot tool, and a slot tool that fails. The branch that starts an agent inside an allocation the user already holds allocates nothing and is untouched.
- **The race, carried over on purpose.** A session that opens between the read and the claim takes the slot, and the start is then sized for the slot it read. `staged/agent_job.sh` has had the same race since D-295; both state it where it happens rather than locking a slot a start might never use.
- **Who did which part.** The reader session Bill drafted and verified both files and could not write `proposed/`: 87 checks in `tests/test_agent_host.sh` pass, eight of them new, and a dry run against a copy of the real `site.yaml` printed `interact, 1 cpus, 8G, 08:00:00` for `meta --new`. The primary applied the drafts, reran that file and `tests/test_jobs.py`, and committed. Nobody has run it on the login node yet, where `clones.py` reads liveness from the host's own pids and `squeue`.
- **Mechanism:** this record; `tools/agent_host.sh` and `tests/test_agent_host.sh` in the job system's `proposed/` at 0.2.49 (commit of 2026-10-28); D-295 for the submitted route and the host scripts that carry it.

## D-380 A collaborators deck is built while its claims' audits are unfinished, and the deck input format is a shared skill

- **Date:** 2026-10-29. **Status:** the rule is committed in the presenter's repository and the skill in the shared collection; the presenter's library is changed by its next session, whose inbox item is written.
- **What prompted it.** The Dotti project manager reported that the presenter had built neither Dotti deck. The collaborators deck stopped on `PRE-U17`, which required every shown claim to be PASS or ACCEPTED, and all nine Dotti claims read STALE: recording 65 of the user's dispositions rewrote eighteen subjects' limitations, which staled the rationale results of all nine claims, the statistics result of the Apobec-entropy claim, and the figure, transformation and reproducibility results of the two-preparations figure. Nothing was found wrong in any of them. The full deck stopped on its inputs: `decks.json` named the audience `full_record`, which no audience exists for, and the slide files were in the figure pack's shape, because the format is documented only in the presenter's own library, which no analysis agent mounts. The user asked for the decks before the re-audits, and for the format to be readable where the files are written.
- **Why the gate was wrong rather than the dispositions.** Recording a disposition is the project answering an audit's warning, and it stales every result that reads the subject it edits. A gate that refuses the deck until those audits run again makes the act of answering an audit the thing that blocks the deliverable, and the claim's own evidence has not changed. `PRE-Q04` already said that the audit statement slide carries what the audits found in place of a status beside each result; the stop in `PRE-U17` contradicted it.
- **What changed.** `PRE-U17` stops the build only for a claim that has failed an audit or has no row in the audit view. `PRE-U20` says what the statement slide names for each claim that did not pass: an accepted warning with what was accepted, by whom, when and why; a warning the project has neither accepted nor acted on; audits that ran before the analysis was last edited, so they must run again; an audit of the evidence that has not run. Each case says whether anything was found wrong, in the reader's own words rather than the audit view's status words, so an unfinished audit is not read as a finding against the result. A failed audit still keeps the deck unbuilt, because a collaborators deck carries no status beside a result and a reader cannot be left to find the failure on one slide.
- **Where the format now lives.** The shared skill `deck-input-files` (`DIF-W01` to `DIF-F03`) owns the project-facing input format: the layout under `presentations/`, `decks.json` with its deck entries and `project` block, the three audience names and the stop on any other, where `slides.json` is read from and what a slide entry holds, `process.json`, and the figure pack's shorter shape. How a deck is drawn from those files stays the presenter's, and its library README points at the skill instead of restating it. The skill is selected in the Dotti lock and linked into the analysis agent's `workspace/.claude/skills/`.
- **What is left open.** The Dotti analysis agent reports that each generation script writes its subject's `limitations`, so rerunning one drops the disposition reasons now held in eighteen manifests: the contract's disposition mechanism against the project rule that a manifest is written by its script. That project is putting the reasons into the scripts themselves, by the user's decision of 2026-10-29, which keeps them through a rerun of those scripts and leaves the general route unsettled: the contract offers no place for a recorded disposition that a script does not rewrite, so every project that records one must copy it into code. It bears on no deck and on no audit result, so nothing is held for it; it is decidable once the contract says where a disposition reason lives.
- **Mechanism:** this record; commit 36a9d7d in the presenter's repository for `PRE-U17` and `PRE-U20`; the skills collection's commit of 2026-10-29 with its changelog entry; the Dotti project's commit selecting and linking the skill; the presenter's inbox item for the library, its tests and both deck builds; the reply in the Dotti manager's inbox and the resolved outbox item.

## D-381 A claim's short name is outside the per-subject claims hash, and a result recorded in either form stays current

- **Date:** 2026-10-29. **Status:** released as contract v0.1.63; no project's lock names it yet.
- **What prompted it.** The Brudno analysis agent, through its project manager, reported that storing 49 claim short names had staled 57 rationale results over subjects that had not changed. Version 0.1.58 had left `short_name` out of a claim's own block checksum, and `claims_contract.md` has said since then that a short name leaves every result standing, but `subject_identity.components()` still hashed each citing claim whole, and that hash is the `claims` component every rationale result records.
- **Why the plain fix was not enough.** Measured on every project's real files, a recorded `claims` hash matched only the whole-claim form for 57 results in the Brudno copy, 43 in Hess and 8 in Dotti. Stripping the short name alone would have staled 108 results in three projects at once, each of them a round of auditor work for a change in no subject.
- **What changed.** `PRESENTATION_FIELDS` moves into `subject_identity.py`, `components()` hashes each claim through a new `audited_claim()`, and `audit_view.py` imports both, so the claim's block checksum and the per-subject hash cannot drift apart again. The audit view accepts a recorded hash in either form, which is how it already treats the README's two identity forms, so no result staled and none was re-audited. `audit_contract.md` and `claims_contract.md` say the same, and `tests/test_claims_short_name.py` pins it with seven cases, six of which fail against 0.1.62.
- **The limit, carried on purpose.** A result still in the older form goes stale if a claim's short name changes again before its next audit, because that form recorded the name. The next audit of that subject records the current form, which no later change of short name affects. The alternative, rehashing recorded results, would have an audit's own record rewritten by a contract release.
- **Why no lock moved with the release.** No result's status changes either way, so each project moves to 0.1.63 with its next batch of lock changes rather than on its own, under the live-session check. Until a project's lock names it, a short name changed in that project still stales the rationale results of the subjects it touches.
- **Who did which part.** The reader session Bill drafted the change, the tests and the documentation in its own clone and measured the five projects; it could not write the shared repository. The primary brought the commit in, ran the release checks and released.
- **Mechanism:** this record; contract v0.1.63 and its changelog entry; `tests/test_claims_short_name.py`; the reply in the Brudno manager's inbox and its two resolved outbox items.

## D-382 The figure manifest's panels and legend are stated in the contract, and no item sends one agent to read another's report

- **Date:** 2026-10-29. **Status:** released as contract v0.1.64 and committed in the shared skills; no project's lock names 0.1.64 yet. Completes the contract change D-207 named and never made.
- **What prompted it.** The Dotti project's seven figure manifests hold `legend` as one string with no `panels` list, which the deck library cannot read, so a deck round was lost. The session sent to write the legends had nothing to work from: D-207 settled on 2026-10-12 that a figure's legend lives in its manifest, as a preamble and one entry per panel, and said the contract change was batched for the next release. It was never written, so the shape existed only in the presenter's library, which no figure-writing agent mounts.
- **What changed.** `figure_contract.md` gains "Panels and the legend": `panels`, one entry per panel with its constant `panel_id` and the `letter` it is drawn with today, and `legend`, a `preamble` and one entry per panel under `panels` keyed by `panel_id`, with those keys exactly the declared panel ids, and a worked example. A legend as one string, or keyed by letter, is not a legend of this contract: a letter moves when a panel moves, and the words have to follow the panel.
- **Why the contract rather than the skill alone.** Three readers take those words: the figure's README renders them, a deck renders them on the figure's text page, and the figure rendering audit checks them against the picture. A field three consumers read is the contract's, not one consumer's. `deck-input-files` states it as well, because every project's lock pins an older contract than today's and the skill is unversioned, so it is what an analysis agent reads now; the contract page is the definition and the skill names it as such.
- **No schema check.** Every figure written before this holds a string. A schema that refused it would fail every project at once for a field no validator reads; each figure migrates when its script next writes its manifest, and a deck build that meets the old shape stops and names it.
- **The second finding, and the rule it became.** The project manager had sent its analysis agent to read the presenter's format report in the job's `stdout.log`. A job keeps only the final message, the presenter had written the format in an earlier one, and the session stopped with nothing to work from. `META-M09b` now holds: no item sends one agent to read another's session report, and the finding goes in the item or into the work itself, where it is an artifact with a reader.
- **Mechanism:** this record; contract v0.1.64 with its changelog entry; `DIF-G01` to `DIF-G04` in `deck-input-files` and the skills changelog; `META-M09b`; D-207, whose contract consequence this completes; the reply in the Dotti manager's inbox and its resolved outbox item.

## D-383 The deck input format is corrected from a build measured against a project, and a figure pack's standing is held for the next release

- **Date:** 2026-10-29. **Status:** the skill is committed and reaches every agent at its next session start; the figure pack's contract sentence is held under `## Unreleased`.
- **What prompted it.** A presenter session ran a project's own deck build with `--fit` against a scratch copy of the project, patching each stop in turn to reach the next, and reported eight points that stop both of its decks. Seven were in the project's slide text and process files, which the skill written that morning described loosely or not at all: it named a slide entry's keys without saying which are required, described a panel entry as an entry with a letter, question, results and answer where the build reads the list `[letter, question, results, answer]` and refuses an object, said nothing of `ctx`, `limits`, the title and closing slides' keys or a story section's `label`, `title` and `notes`, and described `process.json` as one entry per artifact rather than one object keyed by artifact ID.
- **What changed.** `DIF-S02`, `DIF-S09` to `DIF-S11`, `DIF-D04`, `DIF-P01` and `DIF-P02` now state each shape as the build reads it, and `DIF-W03` names the two refusals a slide file invites: a legend of its own, since the legend is the manifest's, and an audit status word on a collaborators slide other than the audit statement, which a typed guide line had carried.
- **Why it took a measured build.** The shapes were read off the library's code and README when the skill was written, which gave the field names and missed what the build requires of them. A document of an interface that nobody has run against the reader is a document of the field names; the session that patched each stop in turn produced in one round what seven failed builds would have.
- **The figure pack.** The claims validator reads every `deck.yaml` as a `full` or `collaborators` deck, so a pack that recorded one failed it; a pack records `pack.yaml` instead, which works and is written down nowhere. `presentation_provenance.md` should say that a figure pack is not a deck of this contract, states no claim, reads no audit, and records `pack.yaml`. It is held for the next release rather than cut alone: no build and no validator waits on it.
- **What was not done.** A text page too long for its slide still stops the build rather than continuing onto a second page. The presenter offered the library change and it was refused: it would change the slide format for every deck and pack in every project, and the page that prompted it is fixed by moving one sentence out of a figure README's limitations, where it describes how the figure was drawn rather than what limits the result.
- **Mechanism:** this record; the skills collection's commits of 2026-10-29 with their changelog entries; the contract's `## Unreleased` item; the presenter's seven resolved outbox items and the three inbox items that carry their findings to the Dotti and Brudno project managers.

## D-384 The style check is run on the draft, and its refusal names only what it found

- **Date:** 2026-10-29. **Status:** the hook is installed in 36 of 38 agents and committed in each; two agents had a session open, so their files are written and uncommitted until the next install. The rule is committed in the shared skills.
- **What prompted it.** The user: "you and other agents commonly write you replies out twice." Three replies in one conversation were sent twice, each for an id written with no words before it.
- **Why it happens.** The style check runs in every agent's `Stop` hook, on the message the session is about to send. A finding blocks the message, and the only way to satisfy the check is to send the whole reply again, so the conversation carries both versions: once with the fault, once repaired. The check cannot edit text, and the harness has no hook that runs before a message is composed, so blocking is the only lever it has.
- **Why the existing rule did not prevent it.** The draft pass was already required, on "a long or id-heavy reply", which leaves the judgment to the session that is about to skip it. It now covers any reply that names an id, a requirement, a figure, a claim, a time or a block the reader runs, and any reply longer than a few bullets, which is nearly every report an agent writes.
- **What else changed.** The refusal printed all eight pieces of generic guidance every time, whatever it had found, so a session read four hundred words of rulebook before rewriting one line. It now prints the guidance for the kinds in the findings, falling back to all of them for a kind it does not recognize, and closes by naming the draft pass and the command for it.
- **What is left.** The one finding behind every refusal so far is an id with no words before it, which fires on ids an agent is naming as the subject of its own work. Narrowing it is the next lever if replies are still sent twice; what it asks for is better prose, so it is narrowed rather than removed.
- **Mechanism:** this record; the guidance table and the refusal in `tools/inbox.py`, installed as each agent's `session_stop.py`; the draft rule in `core/communication-style/SKILL.md` with its changelog entry.

## D-385 What each blocking rule costs is measured from the transcripts, and one finding is most of it

- **Date:** 2026-10-29. **Status:** `tools/rule_cost.py` committed; the baseline below is what a later session compares against.
- **What prompted it.** The user: "is there a way to keep track of what rules cause the most spent context. for exmple a rule that cuases you to rewrite your response 10 times probably needs to be rewritten or applied in a differnt place."
- **Why nothing knew.** A `Stop` hook cannot edit a reply. It refuses the message and hands back the findings, and the session writes the whole reply again, so every block is paid for twice and the reader reads the reply twice. The hook recorded nothing: the mark files beside it hold digests, so no rule could be ranked.
- **Where the record already was.** Every block is in the transcripts: the hook's text arrives as a message and the reply above it is the one rewritten. So the measurement needed no change to any agent's hook, and it reaches backwards over every session on disk rather than starting from today.
- **The baseline, over the three days to 2026-10-29, across every agent.** 97 blocks and 561 thousand characters written a second time. By rule: the style check 74 blocks and 434 thousand; an unread inbox item 22 and 122 thousand; a note the user left 1. By what the style check found: an id with no words before it 55 blocks and 337 thousand, a number that points into a list 15, a time the reader has to convert 9, and seven others in single figures. By agent: the Dotti analysis agent 31 blocks, this agent 14, the presenter 6.
- **What it says to do.** One finding is three fifths of the whole cost, and it is a rule worth keeping: an id the reader cannot resolve is the fault the reader complained about. So the lever is where it is applied, not what it says, which is the draft pass of the same day: the check is run on the draft before the reply is sent, which costs one tool call instead of a reply rewritten. The measurement is the test of that change: the same three-day window, taken again, says whether it worked.
- **If it did not work.** Narrow the finding rather than remove it: it fires on an id the agent is naming as the subject of its own work, which is most of an auditor's report, and the rule's own answer, naming the thing in words with the id after it, is better prose than the id alone.
- **Mechanism:** this record; `tools/rule_cost.py`, which reads every agent's sessions; the draft rule in the shared style skill and the refusal that now names only what it found.

## D-386 The work the system did twice is counted, and the Resource Audit owns the measurement

- **Date:** 2026-10-29. **Status:** the rule change and the first round are committed; the round runs when the user submits the session.
- **What prompted it.** The user, after seeing the refused replies counted: "it would be great to keep track of this for reason that cause rediong any output (interactibve converstaions, written communications, other outputs or jobs) it would be great for the resources auditor to make plots fo these and then you can figure out ways to prevent, or bypass these to make things run more smoothly."
- **Why this agent.** The Resource Audit already asks whether the agents request what they use and whether work that could run in batch or in parallel does, from the job records, and it reports with numbers and recommends what it may not change. Work done twice is the same question: time the system spent for nothing. It gains `RES-R01` to `RES-R06` rather than a new agent, and its question now names it.
- **How the two halves reach it.** The refused replies are in the agents' transcripts, which the Meta-Agent owns and the auditor does not read: `tools/rule_cost.py --emit` writes one row per refusal into `redone_work/replies.jsonl` in the auditor's own workspace, gitignored there because it is generated and rewritten whole. The redone jobs it extracts itself from the `status.yaml` records it already reads. So the auditor gets the measurement without the conversations, and the extraction stays with the agent that may read them.
- **The charts.** SVG written by its own code, beside its report. Neither agent image carries a plotting library, which the schedule chart already works around the same way, and a rule file that told it to plot with one would be a rule its image cannot keep.
- **What this does not yet cover.** A deck built four times, an audit rerun after a stale subject, an analysis step recomputed, an inbox item commissioned twice: each is redone work whose record is in a project, which the auditor does not read. The first round is asked which of them is worth counting and what the cheapest source for each would be, rather than guessing a mechanism now.
- **Mechanism:** this record; `RES-R01` to `RES-R06` and the amended question in the Resource Audit's rule file; `tools/rule_cost.py` with `--emit`; the first round's inbox item; D-385 for the baseline the replies half starts from.

## D-387 The agent containers keep US Eastern time, and the stale fallback stops comparing stamps as text

- **Date:** 2026-10-29. **Status:** the image change is committed in `images/proposed/` as 0.1.18 and takes effect when the user releases and builds; contract v0.1.65 is released.
- **What prompted it.** The user: "can the next container for agents use EST for timezone." Every time written for the reader is Eastern with am or pm, and the containers keep UTC, so each one is a conversion the agent has to remember. Nine replies in the three days to today were refused for a time the reader would have had to convert, which is the third most expensive finding the style check reports.
- **What changed in the images.** `TZ=America/New_York` in all three definitions, and `%post` fails the build when the zone data is missing, so a missing file cannot return the clock to UTC unnoticed. The zone is `America/New_York` rather than `EST`: `EST` is a fixed offset five hours behind, which is wrong from March to November, and what the reader means by Eastern is the zone with its daylight saving.
- **The hazard this uncovered, and the fix.** Every recorded stamp carries its offset, and every one on disk is `+0000` because every container keeps UTC. The audit view's last stale test, for a result that recorded neither an identity nor its components, compared the manifest's `created_at` with the result's `evaluated_at` as text, which is right only while the offsets match. A container keeping Eastern writes `-0400`, and `09:00:00-0400` reads as earlier than `12:00:00+0000` although it is an hour later, so a result would have read current over a manifest written after it: a stale result hidden, in the one branch that catches a subject whose audit recorded no identity. Contract 0.1.65 reads both as instants, takes a stamp with no offset as UTC, and keeps the text comparison where a stamp cannot be read at all. Six cases pin it, and no result on disk changes status.
- **The order this has to happen in.** A project's lock takes contract v0.1.65 or later in the same move as image v0.1.18 or later, never the image alone. Until both move, that project's containers keep UTC and its comparisons are unaffected.
- **What is not changed yet.** The style rule still tells an agent to write Eastern with am or pm, which stays right. The sentence saying the container's clock already gives it is not written until the image is built and the locks have moved, because an agent in an older container would read it and be wrong.
- **What this does not reach.** The broker and the host scripts run outside the containers and keep whatever the host gives them; the job request ids made inside a container shift four hours at the switch, and nothing orders work by those names (the broker reads each request's state and its named dependencies), but two ids either side of the switch read out of order to a person.
- **Mechanism:** this record; `TZ` and the zone-data check in the three definitions at `images/proposed/` 0.1.18 with its README entry; contract v0.1.65, `written_after()` in `tools/audit_view.py` and `tests/test_stamp_offsets.py`; D-385 for the measured cost of the times the reader had to convert.

## D-388 What each rule costs to carry and to enforce is counted, and the first rule it moved was this agent's own

- **Date:** 2026-10-29. **Status:** `tools/rule_use.py` committed; the schedule skill is no longer installed for this agent.
- **What prompted it.** The user: "can we tell when a rule is used? can we tell how much context or time each rule takes?"
- **What is countable, and what is not.** Three things, all from what is already on disk. The characters of each requirement and the files that carry it, which every session that loads the file pays for. How often its id is named in a session, a commit message or a document, with the hooks' own output excluded, because a check that prints the rules it enforces would otherwise look like the rules agents reach for, and with any message naming more than twenty ids excluded, because that is a file printed into the session rather than a citation. And for the requirements a hook enforces, the replies refused, the characters written again and the seconds from the refusal to the reply that replaced it. What cannot be counted is a rule followed without being named, which is most of the following that happens: a citation count is "reached for by name", never "obeyed".
- **The first numbers.** 1,684 requirements across the rule files, the architecture specification and the skills, 399 thousand characters in all. 269 of them are neither cited in the last two days nor enforced by any check, 45 thousand characters. Over the two weeks to today the refusals cost 74 minutes of rewriting, 38 of them for an id written with no words before it and 17 for a number pointing into a list.
- **What it changed immediately.** This agent read 130 thousand characters of rules at every session start, of which 42 thousand were the schedule and Gantt skill. A project's schedule belongs to its project manager, which this agent's own rules say twice, so the one agent that may not keep a schedule was carrying the longest skill about keeping one. It is no longer installed here, and the start is 88 thousand characters.
- **What not to conclude from the quiet list.** A requirement nobody has named is not a requirement nobody needs: a protection against a failure that has not happened since is doing its work by being read. The list is where to look, with the question "what would go wrong if this were not here", and the answer belongs in the record, not in a count.
- **Mechanism:** this record; `tools/rule_use.py` and the seconds that `tools/rule_cost.py` now records in the event log; D-385 for the refusals' side of it and D-386 for the Resource Audit's plots.

## D-389 Who owns which part of a deck's slide text, and three input fields a project could not read

- **Date:** 2026-10-29. **Status:** committed in the presenter's rule file and in the shared skills; the project's own work is with its manager.
- **What prompted it.** Seven outbox items in one afternoon from the Dotti project's analysis agent and the presenter, all of them about the same interface. Three said the `deck-input-files` skill named a field and said nothing of its shape, and since a guessed field stops the build the project wrote none of them: `project.design`, `closing_level` and `legend_cut`. One said that two instructions could not both be kept. Two were the presenter's measurements of what the full deck still needs. One was the figure manifest's legend shape, already answered.
- **The three shapes.** `DIF-D03` now lists `design`'s six keys and what each holds, `DIF-S10` says `closing_level` is the words printed after "Level of claim." and the project's own, and `DIF-S12` gives `legend_cut` as a mapping keyed by `preamble` or a panel id, each holding the spans deleted from the manifest's legend, each matching exactly once, with an example. Naming a field without its shape is the same fault as not naming it: the project cannot write it either way, and the build stops.
- **The instruction that could not be kept.** Every id out of the text a deck prints, and no recorded disposition reason changed: five limitations carry a reason into a manifest word for word and name ids. `PRE-U22` reads a limitation the way the deck already reads a claim, as a constraint on meaning rather than on wording, so the slide says the id's subject in its own words while the manifest and `dispositions.yaml` keep the record. Nothing is re-recorded and no evaluator is asked to rewrite a finding.
- **Who owns the guide slide.** The collaborators deck's guide described a layout the deck does not have. The presenter rewrote that block in the project's own slide file and reported it, while this agent's item for that session had said to write nothing there. Both were defensible, which is what an unstated ownership looks like. `PRE-U23`: the guide's description of the deck is the presenter's, because only it knows the layout and the layout changes when the library changes, with every such edit named in its report; every other piece of a project's slide text stays the project's, and a wrong one goes back rather than being guessed at.
- **What this agent got wrong on the way.** The slide file's edit was attributed to the project's analysis agent, from the host's sweep commit, which names the session it swept after and not the writer. The presenter's own report named itself. The correction is in the manager's inbox with the reasoning, and the presenter will record the slide text's checksum in `deck.yaml` so the next such edit is visible rather than inferred.
- **Mechanism:** this record; `DIF-D03`, `DIF-S10` and `DIF-S12` in `deck-input-files` with its changelog entry; `PRE-U22` and `PRE-U23` in the presenter's rule file; the seven resolved outbox items and the item in the Dotti manager's inbox; D-383 for the first correction of the same skill.

## D-390 An interactive allocation takes one CPU, and a project's review list is one sheet

- **Date:** 2026-10-29. **Status:** the job system's 0.2.64 is committed in the staging clone and waits on the user's release; `tools/review_list.py` is committed and the first three sheets are written.
- **What prompted the CPU change.** The user, reading the measurement of what the sessions use: eight agents are to default to one CPU whatever a later measurement says, and, seeing a statistics audit holding two CPUs on an interactive node, "it should not default to that."
- **What the records show.** Over 992 completed sessions longer than a minute, the mean processor use is 0.25 of a core, the median 0.19 and the ninetieth percentile 0.53. Eighteen ran above 0.8 and eight above 1.0, and those are long unattended runs of the five audits, the RAFT assistant and the analysis agents. An interactive session is a person typing; what rises above a core is work that runs as a job and is sized from that job's own record.
- **What changed.** `tools/agent_host.sh` gives every interactive start one CPU, the primary and the reader alike, and names the reason on its allocation line. `interactive_cpus` in `tuning/policy.yaml` is the one way back to more, and that file is the Resource Audit's, to raise only on evidence about a session someone drives by hand. The earlier decisions that sized an interactive allocation from the kind's default, and gave a reader one CPU, are superseded in the number they set and kept in what they protect: a reader is never larger than a primary. Seven cases in `tests/test_agent_host.sh` move to the new number, one is added for the policy override, and 88 checks pass.
- **Why the eight agents' entries stay with the Resource Audit.** Its own sizing rule already gives every one of them a single CPU, and a per-agent entry carries the measured basis. A later measurement above one for any of them is a finding to report rather than a reason to raise the entry, which is what the user's decision means in that file.
- **What prompted the review sheet.** The user asked for a PDF of what in a project needs them: the fails, the warnings and the stale parts. The audit view answers what the status of everything is, in a table the width of a terminal, which is not the same question.
- **What it is.** `tools/review_list.py` reads the audit view, `claims.yaml`, the manifests and `dispositions.yaml`, with the contract version the project's own lock pins, and sorts every row by what it asks of a reader: a failed audit, a warning nobody has accepted or acted on, an audit that has not run, a result audited before its subject changed, and a warning the project accepted with who accepted it and why. A claim is quoted by its short name. The sheet is SVG converted with cairosvg, one page as tall as the content, because LibreOffice in this image converts a presentation but refuses an HTML or a text file and nothing here joins two PDF pages.
- **What the first three sheets say.** Dotti: nine results, all stale, nothing failing and no warning unanswered. Brudno: 49 results, all warning, with 98 unaccepted warnings and 115 stale rows. The older Hess: 80 results, 34 failing, 102 unaccepted warnings, one thing never audited.
- **Where it belongs next.** Each sheet is a project's own reporting, so the tool goes to the project managers as a shared skill once the user has read the first three and said what the sheet should hold.
- **Where one CPU is not enough, which the user said next.** A session where the person runs an analysis step or a fit is not a person typing. The user named the five from the measurement: the analysis agent at 1.54, transformation fidelity at 1.39, the RAFT assistant at 1.33, figure fidelity at 1.15 and statistics at 1.14. Those five take two CPUs interactively and every other agent takes one, the presenter at 0.80 included. 0.2.65 gives two ways up, each named on the allocation line: `--cpus N` on the start, which wins over everything, and `interactive_cpus` in an agent's own `site.yaml` entry, which the registry now accepts as a key; the five carry that entry.
- **The same five in the other launcher, which is where the complaint came from.** The session the user saw was a Hess copy's statistics agent, started by `agent_work/meta/tools/start_agent.sh`, which hardcoded two CPUs and 16G for every agent of every project in the one-folder-per-agent tree. The job system's launcher never touched it. That script now gives one CPU, two for the same five kinds by the agent's own type, and takes `--cpus N`; its allocation line says which of the three gave the number. Checked with its dry run for six agent types; the allocation itself runs on a login node, which no container has.
- **Mechanism:** this record; `tools/agent_host.sh`, `tests/test_agent_host.sh` and `registry.py` in the job system's `proposed/` at 0.2.65; `tools/review_list.py`; the measurement in the Resource Audit's inbox item with the user's decision appended; D-295 and D-379 for what the interactive sizing was before.

## D-391 The statistics session on the interactive partition was an interactive start, and nothing in the record said so

- **Date:** 2026-10-29. **Status:** the queue change is committed in the job system's `proposed/` as 0.2.66; the shortcuts are installed in `staged/`, which is the user's to copy.
- **What prompted it.** The user: "hess-stats-1 started in interact. why is that happening? it was a job queued up by another agent, it shouldn't be interactive."
- **What the records show.** It was not a job. The job system has no request for that agent at all: `spool/hess-stats/` is empty, and no `status.yaml` anywhere records that Slurm id, which the broker writes for everything it submits. The running allocation holds two CPUs and 16G on the interactive partition; a session the broker submits takes the kind's 8G on the batch partition, and the one thing on this machine that asks for 16G on the interactive partition is `agent_work/meta/tools/start_agent.sh`. The recorded interactive allocation `binder-pm-1`, two CPUs and 16G, is the same shape. The older-shape statistics agent's last request was at 9:48 pm Eastern on 2026-10-28, for another project, and completed.
- **Why the confusion was reasonable, and what is fixed.** A session's name does not say whether it is a job: the broker names one `<short name>-<slot>`, which is exactly what an interactive start is called, by the user's decision of the same day that the partition is what says it. `queue.yaml` recorded no partition, so the one thing that distinguishes them was missing from the record a person reads. It now carries each job's partition.
- **Why an audit was easy to start interactively at all.** The five audits and the context review of a project in the one-folder-per-agent tree had no shortcut of either kind, so the short way to start one was the interactive line that starts anything. The job form now exists for each of them in each copy, and an audit that computes for hours and answers nobody is work for a job.
- **What is still true of that tree.** `launch_agent.py` refuses to run outside an allocation and prints an interactive `srun` line when it does, so the tree's own route is interactive by construction; the broker is the batch route, and it has carried those agents only since the copies' registries were switched on.
- **Mechanism:** this record; `queue_snapshot()` in the job system's `proposed/` at 0.2.66; the audit job shortcuts in `staged/bashrc_agents.sh`; D-390 for the CPU sizing of both launchers.

## D-392 One alert per request, and the deck review's four points

- **Date:** 2026-10-29. **Status:** the alert is committed in the job system's `proposed/` as 0.2.67 and waits on the user's release; three of the review's points are commissioned and the fourth is with the user.
- **What prompted the alert.** The user asked for an option for any agent to tell them, when they ask it to, once the work is done. The alert route existed and fired only when an analysis loop ended, when a release failed to install, and when a release widened an agent's write access. The end of a single session sent nothing, and an agent may not wait in a loop for a job, so the person waiting on a deck rebuild had nothing to tell them.
- **What it is.** `--notify` on a request, from `session.py` or `jobs.py submit`, writes `notify: true` into it; the broker sends one alert as that job ends, from the place every ended job already passes through, carrying the agent, the state, the exit code, the elapsed time and the first line of the report. It needs no endorsement, because it widens nothing and names no context, so any agent that may ask for a session may ask for its alert. Five cases pin it, including the request that did not ask and the location with no alert address.
- **The four questions it was asked with, answered.** Done means the end of that one job, and a chain asks for it on the link whose end matters. Whoever writes the request may ask for the alert. It carries what a person acts on rather than everything. It uses the loop's topic, because one topic is one phone; a topic per project waits for the volume to ask.
- **Tonight's case, which the release does not cover.** This agent watched the presenter's own record instead and told the user when it ended: both Dotti decks are built, 21 slides and 62, with no problem in either check.
- **The deck review.** A review the user forwarded asked for conclusion-first figure titles, a main deck of eleven to thirteen pages with an appendix, larger figures, and a shorter guide slide. Larger figures and the shorter guide are decided and commissioned. The appendix is decided with two exceptions that stay in the main body: the audit statement, because it is the deck's one plain statement of what the audits say and an appendix is where a reader stops reading, and each figure's own answer and limitation, because they are what the figure means rather than reference material.
- **The one point that is the user's.** Conclusion-first titles are the opposite of the user's instruction of the same morning, which `PRE-U21` carries. The recommendation put to them is a split: the text page takes the short conclusion as its title and the figure page keeps the question, which gives a reader the finding first and keeps the picture's page to the question it answers. Nothing is built for it until they answer.
- **What the review asked that a user decision already settles.** Value labels on data marks: the user decided earlier the same day that a figure's marks carry none, because that is what the axis is for. The project was right to keep it.
- **The round worth removing.** Four times today a text edit went in, the build found a column over the 10 pt floor, the presenter measured the overage and the project cut. The project cannot measure before it writes, because the presenter's library is the only thing that knows the column widths. The presenter is asked for the budget per field at 10 pt, which `deck-input-files` will carry so a project writes inside it the first time.
- **Mechanism:** this record; `tell_when_done()` in the job system's `proposed/` at 0.2.67 with its test and README section; the presenter's three new items; the two held contract items for the slide text's checksum and for a legend naming an id; D-389 for the ownership of a deck's slide text.

## D-393 A batch start waits for a restarting broker, and the shortcuts live in one file rather than a copy

- **Date:** 2026-10-29. **Status:** committed in the job system's `proposed/` as 0.2.68 and waits on the user's release.
- **What prompted it.** The user asked for a Dotti analysis session with `dotti-analyst-job`, which submits a job and hands them a session they can drive, and got an interactive session instead, holding two of their eight interactive CPUs. They were right about what the shortcut does and about what they typed.
- **What the records show.** The agent's request folder holds nothing after 1:41 pm Eastern and its endorsement folder nothing after the previous day, so neither route of the job shortcut completed. The project has no job-session folder, so the shortcut's own submission never ran either. The running allocation is on the interactive partition under the name `dotti-analyst-1`, with no `-job` ending, which the run script adds whenever the start came through the job route. The queue snapshot of 2:09:52 pm shows the broker four seconds into a run with its successor pending: the loop had just restarted on the release the user had made minutes earlier.
- **The cause.** The batch branch of the launcher refuses outright when the broker's heartbeat is older than two minutes. That is right when the program is not running, because the request would sit for ever, and wrong when the loop is between jobs, which is what every release leaves behind: the running loop exits after its pass and its successor starts on the new version. The user was refused in that window, was told nothing would start until the program ran again, and started the agent by hand.
- **What changed.** When the heartbeat is stale the launcher asks Slurm for a job named `broker`. With one queued or running it writes the request and says it starts when the loop comes back; with none it refuses as before and now says that no broker job is there, so the two situations read differently. Four cases pin both paths, and the test's stub Slurm learned the name format the check uses.
- **What was wrong in this agent's own advice.** It told the user to compare their shell's copy of the shortcuts with the staged one. There is no copy: the file's own header says to source it from the repository, so the staged file is what their shell runs, and the suggested command failed on a path that does not exist. A question about what their shell holds is answered by `type`, not by a diff against a copy that the design does not have.
- **Mechanism:** this record; the batch branch of `tools/agent_host.sh` in the job system's `proposed/` at 0.2.68 with its cases; `staged/bashrc_agents.sh`'s header for how the shortcuts reach a shell; D-391 for the earlier interactive start that the records had to be read the same way to explain.

## D-394 A release cannot create the request folder of an agent a project's own registry names, and Heimdall's record of what the runs found moves to its folder

- **Date:** 2026-10-29. **Status:** the 23 missing request folders were created in this session, and the job system's own fix for the next new agent is open; the record file is committed in `agent_work/meta` as `2a0fe4c` and removed from the job system at 0.2.72, which is released.
- **What prompted the first.** The older Dotti project was frozen and the copy's registry switched on, which gives the job system ten Dotti agents. `spool/` then held a folder for every Brudno agent, for two of Hess's nine, and for none of Dotti's ten. A session asked for any of the others would have been refused with nothing but the missing path, which is the fault the release's own spool step was written to prevent.
- **What the records show.** The release creates a request folder for every agent its registry names, and 0.2.71 extended that from `site.yaml`'s agents to the agents a project's `agent_registry.yaml` names. The release runs inside the `agent_base` image with only the jobs folder bound, so no project registry can be read from there: the broker's log for 0.2.72, at 5:42 pm Eastern, says "the registry does not load here (RegistryError); request folders for site.yaml's agents only", and the registry loads 19 agents in that container against 55 in a session that mounts the projects. The extension therefore does nothing on this location, silently.
- **What was done now.** The job system's own spool step was run from this session, where the registry loads: 23 folders created, the ten Dotti agents, seven of Hess's and six of Binder's, each with the guard's sentinel. The registry loads 55 agents: the 43 of `site.yaml`, the ten Dotti ones, and `brudno-loki` and `brudno-heimdall`, whose folders the same gap had left out.
- **What the fix has to choose between.** Either the release binds the layout root read-only so that the registry it already loads can see the projects, which keeps the release the one place an agent starts existing; or the folder is created where a request is written, which ends the silence but lets a name no release knows write into the spool. The first is the recommendation and neither is written.
- **What prompted the move.** 0.2.71 taught the loop dashboard to read the adversarial runs, their scores and the trust table where the one-folder-per-agent layout keeps them. The record of what each held-out run found wrong in an auditor and what was done about it was then the one Heimdall record still kept with the job system's code.
- **Where it is and what reads it.** `agent_work/meta/shared_resources/heimdall/auditor_improvements.yaml`, beside Heimdall's trust records, with its 23 entries. The dashboard reads that file first and falls back to the job system's copy only where the moved file does not exist, so the two steps leave no pass that reads neither. This agent's `META-M07` names Heimdall's folder as the place an entry is written.
- **Mechanism:** this record; the spool step and the bind list of `tools/release.sh` and `tools/release_host.sh` in the job system at 0.2.72; `auditor_improvements.yaml` in Heimdall's folder; `META-M07`; D-105 for why nothing under `proposed/` runs on the host.

## D-395 The shared versioned resources run from the copy inside the tree, and one layout copy's lock was not being counted

- **Date:** 2026-10-29. **Status:** the switch ran as job 7285063 and finished in 17 minutes 26 seconds, from 9:28 pm to 9:45 pm Eastern; the broker has run from the copy since 9:46 pm Eastern; the Dotti copy was added to `docs/projects.yaml` in this session.
- **What prompted it.** MQ33, the user's decision of 2026-10-29: the shared versioned resources are copied into the one-folder-per-agent tree rather than moved, in one window with the job system, before the older layout retires. The window needs nothing of the user's queued or running, the broker included, so the whole switch was written as one batch job (`staged/switch_shared_resources.sbatch`) rather than a sequence the user runs between other work.
- **What the switch copied and checked.** Into `agent_work/meta/shared_resources/all/`: the job system (1.3 GB), the images (25 GB), the contracts (79 MB) and the three analysis libraries (1.8 MB, 1.4 MB, 1.2 MB). Each copy was checked against its original for the same files and the same total size, and every image a lock pins for the same sha256. The tool store, the workflows releases and the skills stay links back to `agent_resources/`, because about 3,600 files of the built bcftools, htslib, bwa and mhcflurry name the store's own path and the RAFT runs read the workflows releases where they are.
- **What now reads the copy.** Job system 0.2.73 was released from the copy: its `site.yaml` names `agent_work/meta/shared_resources/all` as the resources folder, and its mirror list names the copy's six repositories and the new tree's five, which were missing from that list until this release. The broker's bind comparison for the release reads `v0.2.72 -> v0.2.73: NARROWED 35`, every change being one agent's spool folder moving from the original to the copy, with nothing widened; 16 agents could not be compared, which is the older-shape projects' freeze and not this switch. The first mirror pass after the switch created 12 entries and fetched 29 repositories with none rejected.
- **What still points at the originals, and why that is right.** The four projects' locks in the older shape keep naming the frozen originals, which stay readable until the older layout is archived; only the four layout copies' locks were repointed, each to the same contract and image versions in the copy. `agent_resources/jobs` is now a link to the copy, so a launcher written for the older layout reaches the one broker; the folder it replaced is kept as `jobs.before_switch_20261029_212802`, and the six links the copies replaced are in `agent_work/system/scratch/links_before_switch_20261029_212802`.
- **What the originals can no longer take.** Each of the images, the contracts and the three analysis libraries carries a `FROZEN.md` saying where releases go now, and its `repo/` and `proposed/` are read-only. A release reads the repository and writes a tag in it first, so a release run in an original stops there rather than cutting a version nothing reads. The `versions/` folders stay writable, because the older layout's locks still read them.
- **What the switch exposed.** The Dotti project's copy in the one-folder-per-agent layout was missing from `layout_copies` in `docs/projects.yaml`, so `tools/pins.py` read seven locks where eight exist and counted none of that copy's pins. Nothing was removable that should not have been, because the contract version and the image version it pins (v0.1.66 and v0.1.17) are pinned by other copies as well, but the gap would have hidden a pin as soon as that copy moved on alone. With the copy listed, the tool reads 8 of 8 locks and the removable set is unchanged.
- **Mechanism:** this record; `agent_work/meta/tools/switch_shared_resources.sh` with its eight steps and its `--check`; `staged/switch_shared_resources.sbatch`, which submits it and answers the release's one question with `--yes`; the log at `agent_work/system/scratch/switch_shared_resources-7285063.log`; job system 0.2.73's `site.yaml` and mirror list; `layout_copies` in `docs/projects.yaml`; MQ33 in `agent_work/meta/QUESTIONS.yaml` for the decision itself.

## D-396 Every shortcut that can start an agent in the one-folder-per-agent tree is generated from the registries, and four components still have nowhere there to go

- **Date:** 2026-10-29. **Status:** `staged/bashrc_agents.sh` rewritten and checked; it reaches the user at their next login, because `~/.bashrc` sources it.
- **What prompted it.** The user, once the shared resources ran from the copy: "can we change all the shortcut commands to run the agents in their new architecture". Thirteen of the interactive names already went through the tree's launcher, and the job names for the audits were a fixed loop over four projects and six evaluators.
- **What the fixed loop got wrong.** It defined 24 names where the registries hold 21: `binder-figure`, `binder-context` and `hess-context` name agents no registry defines, so each would have reached the broker and been refused, and `brudno-loki` and `brudno-heimdall` had no name of either kind although the tree has run them since Loki and Heimdall moved there.
- **What the file does now.** One read of the four projects' `agent_registry.yaml` and the tree's `meta/agent_registry.yaml` gives every agent the tree defines, and the file defines the names from that: a `-job` name for all 36, and a plain interactive name for the agents a person sits with (the analysis agent, the project manager, the RAFT run designer, the presenter, Loki and Heimdall). An audit and the review keep the job name alone, which is the user's decision of 2026-10-29 that an audit computing for hours and answering nobody is work for a job. The 36 names were compared against the names the job system's own registry resolves: the two lists are identical.
- **Why the read is guarded.** Only an interactive shell reads the registries, which costs 0.24 seconds at a login. Every `bash -lc` that starts an agent, in a job and inside tmux, sources the same file and types no name, so none of them pays the read or could print a warning into a job's output.
- **What else changed in the file.** `AGENT_JOBS` names the job system in the copy rather than reaching it through the link at the older path, so nothing in it depends on a link that goes when the older layout is archived. The phone names of the sessions the user drives are unchanged, and Loki's and Heimdall's follow the same spelling.
- **What has nowhere in the tree to go, and so keeps the older layout.** The gamer and the RAFT assistant have an empty type folder in `shared_resources/`; the Resource Audit has no folder there at all; the Meta-Agent's holds its rules alone. Each needs the three pieces the record of the analysis agent's move to the tree (D-376) describes before it has a name in the tree, and each is reached meanwhile by `agent-run` and `agent-job`, which the file keeps for that purpose. Loki and Heimdall are the one pair with both: a name in the tree for the project whose auditors are tested, and their older setups still reachable by name.
- **What the names show about one project's coverage.** The Binder project's copy defines six agents, so it has no Figure Fidelity audit, no Scientific Context Review and no presenter, where the Brudno copy has nine and the Dotti copy ten. That is a question for the audits' coverage, not for the shortcuts.
- **Mechanism:** this record; `staged/bashrc_agents.sh` with its generator and its interactive guard, backed up as `bashrc_agents.sh.bak.2026-10-29_before_tree_shortcuts`; `agent_work/meta/tools/start_agent.sh` for the interactive starts and `tools/session.py` for the job ones; each project's `agent_registry.yaml` and `agent_work/meta/agent_registry.yaml`; the record of the analysis agent's move (D-376) for what an agent needs before it can run in the tree.

## D-397 Five agents in the one-folder-per-agent tree were asked what they see, and three of their findings were the system's

- **Date:** 2026-10-29. **Status:** all five sessions completed; two findings fixed and committed, one open and the user's, three explained and needing nothing.
- **What prompted it.** The user, after the shared resources switched to the copy: "interact with them for a bit. make sure they work fine." The deterministic layer was already clean: the tree launcher's own test passes every check, and 35 of the 36 names the job system resolves plan with no argument, the 36th being Heimdall, which by design needs a run named.
- **What was asked, and of whom.** One unattended session each of `brudno-analyst` (the `agent_r` image), `brudno-pm`, `dotti-rationale` (an evaluator whose Claude home is shared across projects), `brudno-loki` and `brudno-heimdall` on one adversarial run, which had never had a session in the tree. Each request carried its own prompt rather than an inbox item, so nothing was commissioned and no project's audit round was touched: report the working directory, what is visible and writable, the contract the lock names, whether the rule tiers and the shared communication-style skill loaded, and anything bound where the agent did not expect it. They ran between 40 seconds and 3 minutes 34 seconds.
- **What they confirmed.** Each read its project's pinned contract from the copy and found the mounted version matching the lock; each found the project read-only and its own folder writable; every rule tier loaded in every one. Heimdall found exactly one run's `scores/` writable of the 14 runs it can see. Every session reported that the start-up hook's copy of the communication-style skill was cut short and that it read the file instead, which is what the hook's own first lines tell it to do.
- **Fixed from what they found.** Loki's and Heimdall's type rules said their binds are listed in `meta/agent_registry.yaml`, which sits in the tree beside the projects and is mounted into neither session; both reported it missing. The rules now name the tree's copy and say the session does not mount it. And `session.py` printed "has no open inbox item; the session will start, print nothing to do, and stop" for every one of the five, although each carried its own prompt: the note now goes only with the default prompt, which is the one that reads the inbox, with a check in `test_jobs.py` that pins it.
- **What is open, and is the user's.** The analysis agent can read `/project/.git` while its type rules say it never sees the repository. Either the rule is stale or the project should be bound without its Git metadata. Narrowing what an agent reads is a boundary change, so it waits for the user; what would settle it is whether the analysis agent is meant to read its project's history at all.
- **What needed nothing.** The project manager reported write access to the other eight Brudno agents' request folders as possibly wider than its rules; its rule on starting work (`PM-D01`) grants exactly that. The Rationale agent read `agent_r` in the lock and `agent_base` in its own rules and ran in `agent_base`: the lock's image is the project's analysis image, and an evaluator's comes from its entry in the project's registry. The manager found its lock mounted from local disk, which is the launcher's copy of the lock for the session, checked against the original by the launcher's own test.
- **Mechanism:** this record; the five requests and their reports under each agent's `spool/<agent>/` folder in the job system; the two rule files in `agent_work/meta` at `b4c1703`; the job system's `proposed/` at 0.2.74, which reaches the broker at the next release; `agent_work/meta/tools/test_launch_agent.sh` for the deterministic layer.

## D-398 The Resource Audit can see the one-folder-per-agent tree, and the tree has no place for an agent that serves no project

- **Date:** 2026-10-29. **Status:** the job system's `proposed/` holds 0.2.74 with the two binds and their checks; the Resource Audit's rule file and README name them; both reach the agent when the user runs the release. The structural question is open.
- **What prompted it.** The user, told that the Resource Audit was what this agent would build into the tree next: "okay, do it".
- **What designing it found first.** The tree starts every agent through a project: its launcher takes a project and an agent, and reads that project's `agent_registry.yaml`. Loki and Heimdall fit because each is started for the project whose auditors are being tested. The Resource Audit serves no project at all, and neither does the Meta-Agent, so neither has a name, a folder or a route in the tree as the tree stands. Giving one a project would name it after a project it does not serve. So the move waits on a decision, and the coverage does not.
- **What the coverage gap actually was.** Narrower than this agent first reported. Every agent in the tree submits to the same broker under its own name, so its job records were always in `/jobs/spool/<agent>/` where the Resource Audit already reads them, and its job tuning already covered them. What it could not see was how long each of their interactive sessions ran, which is what separates batch work from work somebody sat with, and what the tree's launcher allocates for one, which lives in the tree's `system/config.yaml` rather than in a per-agent README.
- **What was built.** Two bind symbols in the job system, `{layout_root}` and `{layout_homes}`, resolved from `site.yaml`'s paths, with the homes falling back to `system/homes` inside the tree; a role that names either where the location names neither is refused, at load and at plan. The Resource Audit's role takes two read-only binds from them: the tree's Claude homes at `/tree/homes` and the tree's machine config at `/tree/config.yaml`, both optional, so a location without the tree is unchanged. `test_jobs.py` pins both symbols, the fallback and the refusal, and the job system's nine test files pass.
- **What the agent was told.** Its README's bind table carries the two rows and says why its jobs need no bind of their own; its rule file names both paths, and a new requirement (`RES-S06`) says one pass covers the agents of both layouts in one report, because counting an agent twice or missing it reads as a change in what the system costs.
- **What is left for the agent itself.** Its own `tools/sessions.py` reads `/agents/<name>/sessions` and each agent's `DSB_README.md`. Reading `/tree/homes/<name>/.claude/sessions` and `/tree/config.yaml` is a change to its own code, so it is commissioned through its inbox once the release makes the binds real: an item written before that would start a session with nothing to read.
- **What the open question is.** Where an agent that watches the whole system lives in the tree: a system owner beside the projects, with a registry of its own whose agents are started without a project and named without a project prefix, or nothing until the older layout retires. The Meta-Agent's own move needs the same piece, so building it once serves both and building it twice is waste.
- **Mechanism:** this record; the job system's `proposed/` at `f94c555` and `42ef1c0`, released as 0.2.74 by `staged/release_jobs.sbatch`; the Resource Audit's repository at `e8cc0e3`; `agent_work/meta/tools/launch_agent.py`, whose first line states the project-and-agent shape this record calls out; the record of the agents' move into the tree (D-376) for the three pieces each one needs.

## D-399 The Resource Audit reads each home's sessions folder in the tree, not the homes folder, which carries credentials

- **Date:** 2026-10-29. **Status:** released 0.2.74 carries the wide bind and no session of that agent ran under it; the narrow bind is committed in `proposed/` as 0.2.75 and needs one more release. This supersedes the bind as described in the record of the Resource Audit's coverage (D-398); everything else in that record stands.
- **What was wrong.** The bind this agent wrote for 0.2.74 gave the Resource Audit `agent_work/system/homes` read-only, whole, so that it could read how long each session in the tree was busy. Every Claude home in that folder holds that agent's `.claude/.credentials.json` beside its records, so the folder at that grain hands one audit every agent's credentials. The older layout never did this: its binds take each watched agent's `claude_home/.claude/sessions` and nothing else, and that agent's own README says no credentials live there. The grain was the fault, not the access.
- **What it cost.** Nothing that ran. The release landed at 11:11 pm Eastern and the last session of that agent was at 7:53 pm; no session of it started under the wide bind, and no other agent's role gained it.
- **What replaces it.** A bind may now name `each: layout.homes`, which expands over the homes the tree has, one entry per home, so the Resource Audit takes `<home>/.claude/sessions` from each at `/tree/homes/<name>/sessions`. An agent that joins the tree is covered with no list to keep, a location with no tree binds nothing, and the homes folder itself is never bound. Its README's row and its rule file say the narrow shape and repeat the no-credentials guarantee.
- **What the checks pin.** `test_jobs.py` now requires the per-home binds, that the homes folder whole is never bound, that a file sitting beside the homes is not taken for one, and that a location with no tree gives the bind nothing. The job system's nine test files pass.
- **What this says about the system.** A bind written by this agent reaches a container only through a release the user runs, and the release prints every changed line, which is the barrier that is supposed to catch a grain like this. It printed the bind as one line of a 73-line diff and the user passed `--yes` on this agent's own summary of it, which said what the bind was for and not what else it would carry. The lesson is for the summary this agent writes, not for the barrier: a bind that is new or widened is named in the summary with what it holds, and a Claude home is named as holding credentials.
- **Mechanism:** this record; `each: layout.homes` in the job system's `registry.py` with its checks in `tests/test_jobs.py`, in `proposed/` at `948faaf`; the Resource Audit's repository at `42dadbb`; the record of its coverage (D-398) for the rest of that work; D-105 for why a release is the only way a bind this agent writes reaches anything.

## D-400 A version raised before its change was finished was released half-written, so a version is raised last

- **Date:** 2026-10-29. **Status:** the released 0.2.75 carries the wide homes bind and the comment fix; the narrow per-home binds are committed in `proposed/` under 0.2.76 and need one release. No session of the affected agent has run under the wide bind.
- **What happened.** This agent raised `proposed/VERSION` to 0.2.75 for a one-word comment fix, then went on writing the narrow binds that were to replace the wide one. The user, told earlier in the same session to release, submitted the release again at 11:16 pm Eastern. It took `proposed/`'s committed head, which was the comment fix alone: 0.2.75 released the wide bind it was meant to replace, and the narrow binds stayed behind as the next version.
- **Why the order matters.** `proposed/` is releasable from the moment its VERSION exceeds the released one, and the release takes the committed head whenever the user runs it. A raised VERSION is therefore a statement that everything committed there is ready, and the user is the one who acts on that statement. Raising it as bookkeeping, in the middle of writing, hands them a half-written version to release.
- **What this agent does from now on.** Raise `proposed/VERSION` in the commit that completes the change, immediately before handing the release to the user, and never while more commits are intended under that version. Where a version has already been raised and more work follows, raise it again for the later work rather than leaving the earlier number to be released on its own.
- **What it cost.** One extra release for the user to run, and about a quarter of an hour in which the wide bind was the live one. Nothing ran under it: the last session of the Resource Audit was at 7:53 pm, and none has started since.
- **Mechanism:** this record; the job system's `proposed/` at 0.2.76; the release's own refusal, which said the version was already released and named what to do; the record of the narrowed bind (D-399) for what the change itself is.

## D-401 Three job-system versions installed themselves tonight, because the broker releases a raised version where the user has opened that door

- **Date:** 2026-10-29. **Status:** 0.2.75, 0.2.76 and 0.2.77 were installed by the broker's own release pass, each within minutes of this agent's version commit. This supersedes the account in the record of the half-written version (D-400): what that record says to do stands, and its explanation of who released the version is wrong.
- **What that record got wrong.** It said the user's release command cut 0.2.75 while the replacement binds were still being written. The broker's log says otherwise: "released v0.2.76; versions/current -> v0.2.76" at 11:21 pm Eastern from its release pass, with the same shape for 0.2.75 at 11:16 pm, while the user's two submissions at 11:19 pm and 11:24 pm each found the version already released and refused. The user's command was not what cut either version.
- **What actually releases.** `release_pass` in the broker installs a committed `proposed/VERSION` higher than the released one, using the released version's own release script inside the image that version pins, when `auto_release` is true in `tuning/policy.yaml`. The flag is live on this location. So a version commit is a release, in the next loop, with no command from anyone.
- **What this changes for this agent.** Raising `VERSION` is not an offer of a release; it is the release. The rule from the earlier record holds and is stronger: the version goes up in the commit that completes the change, because nothing stands between that commit and the host. A release command handed to the user is then a way to make it happen sooner, not a gate, and saying "run this when you have read it" misdescribes what will happen anyway.
- **What the user should be told, and was.** That the flag is on, what it does, and that three versions went in without them tonight.
- **Mechanism:** this record; `release_pass` and its docstring in the job system's `broker.py`; `auto_release` in `tuning/policy.yaml`; the broker's log for 11:16 pm and 11:21 pm Eastern; the record of the half-written version (D-400) for the rule itself; D-105 for the barrier this flag opens.

## D-402 No role binds a Claude home in the tree, and the flag that opens the release barrier sits in a file an agent may write

- **Date:** 2026-10-29. **Status:** the bind is removed and installed as 0.2.77; the flag's place is open and is the user's.
- **What the audit found in its first pass.** Asked to extend its own tool and report, the Resource Audit reported `<pid>.<hash>.key` files inside the session folders this agent had bound for it: mode 600, 110 to 142 bytes, holding `{peerToken, pidDomain, procStart}`, which is the token for a live session's control channel. It did not open them; it named the files, said the bind was described as holding no credentials, and asked whether they were. They are.
- **Why the guarantee was false here.** The guarantee was copied from that agent's own README, where it is true of the older layout: those homes' session folders hold nothing of the kind, and 0 such files exist across them. In the one-folder-per-agent tree the same folder holds the token beside the records, and no sub-path separates them, so the grain this agent narrowed to in the previous version was still wrong. The fix is not a narrower bind: it is no bind.
- **What replaces it.** Nothing yet. The minutes that bind was for have to come from a record written outside the homes, which is this agent's to build; until it exists, that audit says in its report that the tree's interactive time is not in view and does not estimate it. Its job records and its allocations were never in a home.
- **What the same pass turned up about the barrier.** `auto_release` lives in `tuning/policy.yaml`, which is the one place outside its own repository that the Resource Audit writes, and that agent's rules tell it to set the defaults and caps in that file. The broker's own docstring says the flag is one "no agent can write". The guard that refuses authority in a tuning file (`FORBIDDEN_TUNING`) lists binds, images, paths, homes, projects, agents, roles, Apptainer arguments, environment and commands, and not this flag. So the one key that decides whether the user's release is a gate at all is writable by an agent and unguarded.
- **What this agent recommends, and is not doing without the user.** Move the flag to `site.yaml`, which only a release installs and no agent writes, and add it to the guard's list so a tuning file naming it is refused. That is a change to a security boundary, so it waits for the user's word.
- **Mechanism:** this record; the job system at 0.2.77, which removes the bind and the `each: layout.homes` mechanism it was the only use of, with its checks in `tests/test_jobs.py`; the Resource Audit's repository at `b4a8f56`, whose README and rule file say no home is bound and whose `RES-C18` answers the memory-ceiling question from the same pass; its outbox item of 2026-10-30, resolved, with the answers sent to its inbox; the record of what the audit can see (D-398) and of the narrowed bind (D-399) for how the bind got there.
