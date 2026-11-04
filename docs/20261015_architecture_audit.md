# Architecture review for the Project Meta-Agent

**Verdict: retain the scientific controls, simplify routine execution, and test before expanding.** The specification has a defensible core: canonical scripts, independent verification, protected source data, explicit evidence, and deterministic tools. The largest concerns are weaknesses in what counts as successful verification, incomplete execution and recovery rules, and the cost of repeatedly re-establishing auditor trust. Adding another agent would not address these problems.

**Confidence:** high in the specific specification issues below; provisional on runtime savings and agent consolidation. This is a design review, not an implementation audit.

**Source:** `agent_architecture_spec_v2.md`, supplied for this review. References below use its existing `ARC-*` requirement IDs. The Analysis Contract, component code, decision records, generated system state, traces, and evaluation records were not supplied. A missing detail here may already be implemented elsewhere; inspect its owning document before adding a requirement. No existing requirements were changed.

**Working assumptions:** the workload consists of recurring bioinformatics analyses, expensive batch computations, figures, and scientific claims. Reproducibility, independent checks, host-side permission enforcement, and user control over scientific compromises remain requirements. Deployment maturity, project count, model usage, and operating budget are unknown.

The supplied material contains no measured performance or error-detection results. Below, **required** refers to a stated design constraint; claimed efficiency or detection benefits remain plausible but untested unless identified as a concrete logical issue.

## 1. Preserve the useful core

- Preserve canonical scripts and independent reruns without the development agent: `ARC-C14`, `ARC-E08`, `ARC-V01` to `ARC-V12`.
- Preserve read-only production access for auditors, disposable mutation/rerun copies, and the user-controlled release boundary: `ARC-PI02` to `ARC-PI10`, `ARC-B01` to `ARC-B09`.
- Preserve distinct questions about rationale, numerical transformations, statistical claims, rendered figures, and reproducibility. Distinct questions need not always require separate autonomous sessions, but consolidation needs evidence.
- Preserve the computed audit view, immutable historical findings, and user-recorded acceptance of legitimate warnings. Do not introduce an aggregator agent or let the Meta-Agent make findings disappear.
- Preserve established-package reuse and the local-to-shared software maturity path. These already limit unnecessary infrastructure: `ARC-SW05` to `ARC-SW11`.

The specification already distinguishes reusable audit roles from per-project analysis agents (`ARC-C15`). This is not a design with five newly created auditors for every project. Repository or agent counts alone do not establish waste.

## 2. What a representative task actually requires

Consider an analysis that filters samples, normalizes measurements, produces a figure, and states a group comparison.

| Step | Owner and execution | Persistent evidence and main cost |
| --- | --- | --- |
| Develop the analysis | Project Analysis Agent chooses methods and writes canonical scripts. | Scripts, rationale, claims, and manifests; model work and scientific decisions. |
| Execute | Existing host broker submits the scripts with registered binds and image. | Job request/outcome and generated artifacts; queue time, compute, and storage. |
| Verify | Reproducibility reruns in a clone; Transformation checks values independently; Rationale and Statistical Validation assess methods and claims; Figure Fidelity reads the rendering. | Separate audit records; repeated input reading, model calls, independent calculations, and a potentially expensive full rerun. |
| Decide readiness | The deterministic audit view joins evidence. The analysis agent fixes actual defects; only the user accepts legitimate warnings. | Current findings and dispositions. There is no aggregator agent and the Meta-Agent does not own the scientific result. |
| Review scientific context | Scientific Context Review assesses the claim against literature. | Its separate report; research and judgment costs. It does not certify numerical correctness. |
| Evaluate the auditors | Loki mutates a copy, auditors run again with fresh homes, Heimdall scores, and the Meta-Agent considers changes. | Mutation truth, evaluation records, regressions, and additional runs. Frequency and total budget need explicit bounds. |

**Failure path to resolve:** an audit starts reading a production artifact; the analysis agent regenerates it; the audit later reads its updated manifest. Read-only access prevents that auditor from writing, but does not freeze another process's writes. A result could describe a mixture of revisions unless the implementation snapshots or verifies the complete read set. The specification records dependencies (`ARC-E26`, `ARC-E27`) but does not establish this execution guarantee for every auditor.

## 3. Priority recommendations

`P0` means resolve before relying on the affected guarantee. `P1` means address before increasing unattended use. These priorities do not assert that the implementation already exhibits the failure.

### REV-01 · P0 · Replace the binary trust claim with scoped evidence

**Evidence:** `ARC-H13` permits trust after two nonoverlapping catches and a false-alarm rate no greater than 1/20. `ARC-H14` resets after a miss; `ARC-H16` requires new runs for code changes and new projects. `ARC-H20` excludes findings repeated on the source from false alarms.

**Problem:** two catches support a smoke test, not a general reliability claim. For illustration, under independent Bernoulli trials, 2/2 catches have a one-sided 95% exact lower detection bound of about **22%**. Even 0/20 false alarms have a one-sided 95% upper false-alarm bound of about **14%**. These are calculations, not measurements of this system. Correlated mutations make simple trial counts less informative. [NIST's exact-binomial method][S1] supplies the statistical basis.

The control baseline measures consistency. An auditor that makes the same incorrect objection on both copies remains consistently wrong, yet that error is excluded by `ARC-H20`. Conversely, a newly discovered real defect in an unchanged subject is not automatically a false positive.

**Recommended change:**

- Report catches/eligible faults, misses by severity, adjudicated false positives/clean opportunities, project coverage, and evaluator identity. Show uncertainty and the small sample sizes.
- Retain baseline consistency as a separate measurement. Use a small set of independently adjudicated clean controls to estimate false positives; judge disputed new findings against evidence.
- Replace the broad system-wide “trusted” label with evidence scoped to fault class, project characteristics, and evaluator configuration. Define operational acceptance according to the consequences of a missed error, without inventing a universal sample threshold.
- Separate maintenance of known regression tests from fresh held-out evaluation. A revealed case becomes a regression, not another held-out success.
- Check a sample of Loki's fault validity and Heimdall's semantic scoring against known answers or human judgment. Their agreement is not independent ground truth.

**Acceptance check:** a deliberately repeatable false positive is counted as incorrect even when it occurs on both source and copy. Two successful mutations are reported as two observations, without implying established high sensitivity. Make this a bounded correction to existing records and tools, not a new evaluation platform.

### REV-02 · P0 · Verify the input-to-output relationship, not just plausible output properties

**Evidence:** `ARC-W05` gives mean 0 and standard deviation 1 as the z-score verification route. `ARC-SW25` allows a validated implementation record to support a step. `ARC-SW20` and `ARC-SW22` identify validation by source-file checksum.

**Problem:** the stated z-score checks are necessary but insufficient. For input `[1, 2, 3]`, sample-standardized values are `[-1, 0, 1]`. The incorrect result `[1, 0, -1]` also has mean 0 and sample standard deviation 1. Permuting sample identities can likewise preserve these summaries.

A library validation record also cannot by itself establish that a particular artifact used the right inputs, parameters, function, and environment. An unchanged function can behave differently after a helper or dependency changes.

**Recommended change:**

- Retain independent invariant checks, then compare values linked to their input IDs using an independent formula or reference implementation. Verify the declared axis, exclusions, missing-value handling, and standard-deviation convention.
- Use full comparisons when cheap; use recorded sampling when expensive, and report the coverage limitation. Do not add another checking agent.
- Let validation records justify reuse of a tested implementation only within their recorded input domain, dependency/environment identity, and numerical tolerances.
- Continue verifying the actual invocation and artifact lineage. Validation of library code does not validate the caller's input selection or a manifest's unsupported declaration.
- Define what “every file is validated” means in `ARC-SW23`: executable behavior and relevant dependencies need evidence; comments and documentation need the appropriate checks, not artificial numerical validation records.

**Acceptance check:** sign reversal, row-ID permutation, wrong-axis normalization, and wrong-input use are detected even when marginal summaries and the library's recorded checksum look correct. A changed relevant helper invalidates the affected validation evidence.

### REV-03 · P0 · Make each audit refer to one stable subject and distinguish validity from verdict

**Evidence:** `ARC-E26` to `ARC-E27`, `ARC-Z06` to `ARC-Z10`, `ARC-B05`, and `ARC-US06`. The architecture already requires dependency tracking and staleness; the execution mechanism is the missing detail to verify.

**Recommended change:**

- Audit a completed, identified revision of the relevant inputs. Reuse existing clones or immutable output directories where practical. On a small deployment, a project-level exclusion lock can be simpler than copying large datasets.
- Bind a result to the bytes and declarations it used: data, relevant manifest fields, rationale, claims, rendering, catalog, and evaluator configuration as applicable. Verify recorded payload checksums against actual bytes rather than trusting an unchanged manifest.
- Keep raw verdict, freshness, applicability, execution completeness, and user disposition separate in the existing result/view schema. A stale `PASS`, a missing applicable check, or a failed execution must not count as a current completed check.
- Make data-consuming dependents wait for successful, validated outputs. “Ended” in `ARC-US06` is sufficient for a diagnostic follow-up, but not for ordinary downstream analysis. Preserve a distinct dependency mode for cleanup and diagnosis after failure.
- Publish results atomically after validation; preserve failed attempts for diagnosis without exposing partial files as finished artifacts.

**Acceptance check:** changing a payload without its manifest, changing a relevant README, or regenerating a subject during an audit never leaves an eligible current `PASS`. A failed prerequisite cannot silently feed an older output to the next job.

### REV-04 · P1 · Bound the analysis and trust loops using the existing broker

**Evidence:** `ARC-H11` describes an automatically driven trust loop; §8.2 describes unattended chains. No total spend, iteration, elapsed-time, or no-progress limit is specified here. `ARC-E25` defines an audit completion condition but not a resource bound.

**Recommended change:**

- Put total model-call/spend limits, elapsed-time limits, retry limits, and mutation-run limits in the existing run request or policy. Include downstream work in the same budget.
- Stop when the requested result meets its acceptance criteria, when the authorized budget expires, or when successive attempts reproduce the same unresolved failure without new evidence. Return the remaining blocker to the user or Meta-Agent according to ownership.
- Give each request a stable identity and reconcile it with Slurm after restart. A crash between submission and recording the job ID must not cause blind duplicate submission.
- Retry only work known to be safe to repeat. Use isolated attempt outputs, explicit cancellation, and a defined restart state.
- Keep the trust loop separate from the production completion condition unless a particular evaluation is explicitly required for that release. Its frequency should respond to relevant changes and evidence gaps.

**Acceptance check:** fault-injection into the existing driver demonstrates bounded retries, recovery after submission, cancellation propagation, and no duplicate publication. Test these in disposable jobs; do not create a supervisor agent or replace Slurm.

### REV-05 · P1 · Identify and freeze the evaluator configuration for each run

**Evidence:** `ARC-C03` records auditor revision; `ARC-H16` and `ARC-H17` tie evaluation to commits. Meanwhile `ARC-SK04` shares one mutable skills checkout, and `ARC-LK23` makes some evaluator revision recording conditional.

**Problem:** an auditor's Git commit alone does not identify its behavior when shared skills, model configuration, catalog, helpers, or harness change. A read-only bind does not stop the owner changing the shared checkout while another process reads it. The asserted “next session start” behavior needs an actual mechanism.

**Recommended change:**

- Record the auditor commit, selected skill content identities, catalog/contract identity, exposed model identifier and settings, and relevant runtime/tool versions in the existing run record. Record any provider version that is unavailable as unknown.
- Keep skills unpinned by projects if desired. Capture a session snapshot, or defer shared checkout changes until affected sessions finish. Recording a Git revision is not the same as imposing a release process on every skill.
- Tie held-out evidence to this effective configuration. Retain historical results when it changes, and run targeted regressions plus fresh checks for affected behavior.
- Avoid automatically discarding all evidence after documentation-only edits, while treating behavior-affecting edits as requiring reevaluation. Make the change classification reviewable.

**Acceptance check:** changing an audit skill while keeping the auditor commit fixed produces a different configuration identity. A running audit cannot see half of a shared-resource update.

### REV-06 · P1 · Treat resource neutrality as a tested property

**Evidence:** `ARC-J01` and §8.1 state that tuning changes speed and never results. `ARC-LK02` to `ARC-LK06` identify reproducibility through the software layer. `ARC-CS03` also requires execution in host RStudio.

**Problem:** changing execution resources can change results. The [R parallel documentation][S2] explicitly warns that load-balanced work with random-number streams assigned to nodes is not reproducible. Package/version records also need enough information to identify relevant native dependencies and builds. A host R session is not automatically equivalent to the pinned image.

**Recommended change:**

- Keep allocation limits separate from algorithm settings. Record effective worker/thread counts, RNG scheme and seeds, and other settings that can affect results. Freeze them for sensitive steps or demonstrate invariance across permitted tuning.
- Retain the full image digest as execution evidence. Use the software fingerprint to assess compatibility, with an explicit definition of what it includes; equality of package names and versions alone is not proof of equivalent execution.
- Keep production reruns in the pinned image. Clarify whether host RStudio is a convenience route or another supported reproducibility route. If the latter, specify and test environment compatibility. Changing this requirement needs an explicit decision.
- Key installed shared R libraries by compatible interpreter/environment identity when the same source release serves multiple image versions. Check the tension between `ARC-SW13` and `ARC-CS11` before reusing one installed `library/`.

**Acceptance check:** representative seeded steps run under two allowed allocations without unexplained output changes, or the steps are explicitly exempted from tuning. A mismatched host runtime is not reported as an equivalent production rerun.

### REV-07 · P0 · Validate releases before migration and preserve published analyses

**Evidence:** `ARC-CC04` puts project-lock updates and old-resource removal before compatibility/adversarial tests. `ARC-LK16` to `ARC-LK19` retain resources according to project locks and acknowledge that rebuilt images are not bit-identical.

**Recommended change:**

- Change the rollout order to: prepare candidate resources and documentation; validate compatibility and relevant regressions; obtain the existing required release approval; migrate one suitable project; verify; then migrate the rest.
- Retain the previous usable resources until the migration is verified and rollback is no longer needed. Run tests inside the appropriate sandbox; never execute unapproved candidate host-side code to satisfy a test.
- Count archived/published analysis releases and their retained locks as references during cleanup. The current lock alone cannot protect an older delivered result after a project upgrades.
- Retain the exact image and external built tools needed for those releases, or explicitly document that exact restoration has been relinquished. A Git tag preserves recipes, not the previously built binaries.
- Clarify `ARC-LK06`: code, input, parameter, reference, and relevant environment changes can require regeneration too. An environment change should not silently overwrite a completed historical analysis.

**Acceptance check:** a failed candidate leaves production and its previous lock usable. An earlier delivered analysis can still resolve its recorded executable resources after the active project upgrades.

### REV-08 · P1 · Verify the existing permission boundary and allow diagnosis without certification

**Evidence:** `ARC-PI24` correctly limits hooks to accident prevention and requires stronger binds/mirror boundaries. `ARC-B02` fixes job permissions outside agent control. `ARC-LK14` allows startup with most configuration problems so the agent can diagnose them.

**Recommended change:**

- Keep diagnostic startup available. Separately prevent production execution or certification when required input identities, approved binds, locks, or environments cannot be established. A warning must not become silent permission to generate an accepted result.
- Test the actual launcher and broker against their stated boundary. Inspect default mounts, writable aliases of read-only paths, inherited bind/environment settings, cross-project request authorization, and mutation-truth exposure.
- Check these through a disposable fixture with the deployed runtime. [Apptainer documents default home/CWD mounts and environment-specified binds][S3], so an explicit bind list alone is insufficient evidence of effective isolation.
- Verify restoration from the host-owned mirror. State what it preserves and what may be lost between fetches; Git does not preserve uncommitted work or untracked results automatically.

**Acceptance check:** the fixture cannot write protected production data through an alternate path, widen a submitted job's access, or read hidden mutation truth. A deliberately mismatched environment allows diagnosis but cannot produce a valid certification.

## 4. Simplify execution before consolidating roles

The smallest design that preserves the currently stated role boundaries is one project analysis agent, the five reusable audit roles invoked only when relevant, deterministic validators and rerun tools, the existing constrained broker, and bounded on-demand Meta-Agent and adversarial work. Scientific Context Review remains separate. No new coordinator, memory service, event bus, or permanent reviewer is needed.

Move predictable dispatch, applicability checks, checksums, comparisons, and status calculation into existing tools. Invoke an audit model for the judgment that remains. Reuse current results only when their recorded dependencies and evaluator identity still apply. A specialist should not need an open-ended session to report an unchanged deterministic check.

This follows the workflow/agent distinction in [Anthropic's engineering guidance][S4]. That guidance supports a simpler baseline; it is not evidence that consolidation will improve this particular system.

| Component | Purpose and evidence | Main burden | Action |
| --- | --- | --- | --- |
| Analysis Agent and canonical scripts | Required scientific development and agent-independent reruns. | Development context and computation. | **Keep.** Keep scientific decisions with this role and the user. |
| Reproducibility Audit | Required independent execution check. | Full reruns, clones, queue time. | **Simplify:** deterministic runner/comparator first; agent interprets failures and ambiguous equivalence. |
| Transformation Fidelity | Required check of numerical lineage; current example has insufficient invariants. | Independent calculation and large-data I/O. | **Keep and correct** under REV-02; cache only valid evidence. |
| Rationale and Statistical Validation | Distinct scientific questions are required; benefit of separate sessions is plausible but unmeasured here. | Repeated reading and overlapping method assessment. | **Defer/test** any session consolidation. Keep separate catalogs and findings. |
| Figure Fidelity | Required rendering check; numerical input checking already has another owner. | Image inspection and specialized pixel tooling. | **Keep, simplify scope:** deterministic measurements plus focused judgment; add renderer support only for plots actually used. |
| Audit view and claims | Required evidence-to-claim mapping and current status. | Dependency/staleness bookkeeping. | **Keep** as ordinary code; clarify eligibility under REV-03. |
| Scientific Context Review | Required separation of literature interpretation from verification. | Literature retrieval and review. | **Keep**, triggered by new/materially changed claims or an explicit literature refresh. |
| Loki and Heimdall | Controlled faults are useful in principle; actual detection gains were not supplied. | Extra audit executions, hidden truth, scoring, regressions. | **Keep the capability; bound and recalibrate** before expanding the automated loop. |
| Resource Audit | Performance improvement is plausible; automatic resource neutrality is not established. | Another model role and mutable tuning. | **Simplify/test:** ordinary usage summaries and bounded rules; judge exceptions with the Meta-Agent. |
| Host broker and release registry | Required permission separation and batch access. | Custom recovery, deployment, and security-sensitive code. | **Keep** this boundary; use existing Slurm facilities behind it. Replace only with proven equivalent controls. |
| Meta-Agent | Required cross-component maintenance. | Broad write authority and accumulating maintenance duties. | **Keep bounded.** Repair demonstrated causes before adding policies or roles. |
| Skills, shared libraries, images, tool store | Required reuse and reproducibility; distinct ownership already exists. | Releases, compatibility, installed builds, cleanup. | **Keep, simplify metadata and lifecycle.** No repository migration based on file count alone. |
| Registries, decisions, diagrams, README variants | Traceability and reproducible setup. | Repeated manual updates. | **Simplify:** generate repeated launch/configuration views from their existing owner. Keep one normative source for each rule. |

## 5. One bounded comparison to decide the main simplification

Start with execution policy, not role removal.

- **Comparison A:** current workflow versus the same auditors and catalogs with deterministic checks run first, current results reused, and model sessions limited to unresolved judgment. This isolates avoidable execution overhead while preserving independence.
- **Proposed pilot budget:** select six existing representative cases, including valid analyses and independently confirmed failures. Run two paired trials per case per variant, with a fixed total token/spend and elapsed-time ceiling chosen from recent logs before starting. If the budget is insufficient, reduce scope explicitly. This is a decision pilot, not a reliability certification.
- **Coverage:** include a numerical transformation error, an unsupported statistical claim, a rendering error, a reproducibility failure, and valid work with an acceptable limitation. Keep test cases separate from prompt tuning. Reuse existing fixtures where suitable.
- **Controls:** use the same model capability, tools, source snapshots, output criteria, and comparable tuning effort. Compare both within actual deployment limits and at matched spend if one variant consumes more model work. Record remaining differences as confounders.
- **Decision metrics:** accepted end-to-end results and severity-specific misses; adjudicated false positives and human correction time; total monetary cost per accepted result; elapsed time including queues/retries. Keep money, compute, elapsed time, and human effort separate unless a defensible conversion exists. Cost per accepted result is undefined if none succeed.
- **Adopt criterion:** the simpler variant meets the same mandatory requirements, introduces no additional material miss in the pilot, and reduces enough total cost or human work to justify migration. Report trial counts, variation, and uncertainty. Inconclusive results justify retaining the existing path, not an expansion.
- **Reverse criterion:** revert the new dispatch policy if it skips required judgment, misuses stale evidence, or produces a material miss that the existing path catches.

Only after that result, consider a second, separately bounded trial combining Rationale and Statistical Validation into one fresh independent review session with separate output categories. This would amend `ARC-C01`, `ARC-C15`, and `ARC-X03`; it is not a drop-in interpretation of the current architecture. Do not merge them unless the trial preserves their required coverage and reduces operating burden. Reconsider only if traces show substantial duplicate reading or coordination cost.

## 6. Resolve these specification tensions without a rewrite

| Requirements or wording | Local correction |
| --- | --- |
| `ARC-E11` to `ARC-E12`: new questions cannot become checks until a decision | Preserve stable catalogs, but provide a visible route for an out-of-catalog material defect to reach the release decision immediately. Keep it separate from comparable catalog scores. A finite catalog must not suppress a known error. |
| `ARC-E19`: a warning says the subject is not wrong | Distinguish “no demonstrated error” from “demonstrated correct.” A warning can reflect uncertainty or a limitation. Keep user acceptance and immutable raw findings. |
| `ARC-E25`, `ARC-Z02`, `ARC-Z07`: completion, `NOT_RUN`, and `STALE` | Define applicable/current/completed checks in one contract predicate. Legitimate warning acceptance must not accidentally excuse missing required verification. Apply it only to active claims and their required evidence. |
| §5.8 explanation: every audit question has a right answer | Qualify this claim. Some statistical and methods judgments admit several defensible answers. Score planted, unambiguous defects against truth; adjudicate disputed scientific judgments. |
| `ARC-SK03` and `ARC-CC04` step 6 | Skills are not project-version-pinned. Say whether step 6 updates the selected skill names, rather than implying a nonexistent skill version lock. |
| `ARC-LK28` versus release trees and `ARC-SW13` | Use “release export” consistently where linked Git worktrees are forbidden. Make any runtime-specific installed library explicit. |
| `ARC-CS10` versus the example in `ARC-LK01` | The lock must name external tools, but the example omits them. Align the example with the owning schema, including the software fingerprint required by `ARC-LK04`. |
| Specification's opening scope statement versus embedded paths and commands | Either allow stable interface paths in the architecture or move deployment details to their stated owners. Avoid broad editorial changes during a correctness fix. |

## 7. Instructions for the Meta-Agent's next review cycle

1. Inspect the owning contract, tools, incident decisions, and recent traces for REV-01 through REV-08. Mark each issue **confirmed**, **already addressed**, or **unresolved** with evidence. Do not create duplicate rules for implemented behavior.
2. Prepare localized changes first for trust interpretation, transformation verification, audit/result identity, and release ordering. Preserve all unrelated requirement meanings and IDs. Identify each proposed addition, modification, supersession, or removal explicitly.
3. Add only the targeted regression checks listed with each finding. Preserve permission boundaries, independent audit evidence, and user authority over warnings and material releases.
4. Record run limits and the planned comparison in existing requests and `decisions.md`. For each addition, state the failure it addresses, the simpler alternative, its operating burden, and the result that would justify retiring it.
5. Run the bounded execution-policy comparison. Keep consolidation, expanded mutation campaigns, and additional infrastructure deferred until measurements identify a concrete need.

**Highest-value direction:** correct what a `PASS` and an auditor evaluation establish, then reduce repeated work with ordinary control flow. The supplied evidence does not justify either expanding the agent group or deleting its independent scientific checks.

## Sources

The supplied specification is the primary evidence. External sources support only the specific technical points cited above, not claims about this implementation. Consulted 2026-10-15.

- [S1: NIST, Exact Binomial Confidence Limits][S1]. The two illustrative one-sided bounds were calculated as `0.05^(1/2)` and `1 - 0.05^(1/20)`.
- [S2: R parallel, Apply Operations using Clusters][S2]. Documents load balancing and node-assigned RNG limitations. This is the current R-devel manual; check the installed R version before selecting an implementation.
- [S3: Apptainer, Bind Paths and Mounts][S3]. Documents default and user-defined mounts. Verify the deployed runtime and site configuration.
- [S4: Anthropic, Building Effective Agents][S4]. Used for the distinction between predefined workflows and dynamically directed agents, not for current product choices or benchmark claims.

[S1]: https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbici.htm
[S2]: https://stat.ethz.ch/R-manual/R-devel/library/parallel/html/clusterApply.html
[S3]: https://apptainer.org/docs/user/main/bind_paths_and_mounts.html
[S4]: https://www.anthropic.com/engineering/building-effective-agents
