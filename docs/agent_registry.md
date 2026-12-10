# Agent Registry

**Status:** Maintained by the Meta-Agent  
**Authority:** `agent_architecture_spec.md` defines the roles; this registry records what each role owns and does not own. Neither carries history: each component's **Decision.** field names its records in `decisions.md`, which is where the incident behind a rule and the date it was taken are kept.  
**State:** what exists, which versions are pinned and built, what each auditor last ran against, and which setups are complete is not written here. `tools/system_state.py` reads it from the repositories, locks, image files, mounts, audit results, and session files and writes `system_state.yaml` and `system_state.md`; `docs/components.yaml` tells it where each component below lives. Regenerate after any change to those sources; `--check` reports when the committed state is out of date. Only a session that has every project and component bound may write it: one with a narrower view is told what it cannot see and writes nothing.

## 1. Overview

Fifteen components. Whether each exists, and where, is the Components table of `system_state.md`.

Every project runs in the one-folder-per-agent layout: each of its agents has a folder of
its own inside the project, holding its rules, its channels and everything it writes
under `output/`, and the project's `agent_registry.yaml` declares them. An agent type's
shared code and type rules are one folder per type under `meta/agent_def/` for a type every
domain uses and under the domain's own repository for the rest,
which every project's agent of that type binds read-only.

A folder named `workspace/...` in the table below is the contract's name for what that
component writes, not a path: where it is in a given project is resolved from the
project (the contract's `tools/paths.py`, and `tools/project_paths.py` for this agent's
tools). In a project with one folder per agent, the analysis agent's `workspace/` is
`analysis/output/`, an audit's `workspace/audit/<subtree>/` is that auditor's own
`output/`, and the decks are the presenter's.

The folder each project had before it moved is frozen: nothing writes into it, the job
system refuses any job that would, and it stays as a fallback until it is archived
(`frozen_originals` in `docs/projects.yaml`).

| Component | Type | Reads | Writes |
|---|---|---|---|
| Project Analysis Agent | production agent, one per project | dataset directory at its host path (reached as `workspace/data`), `/contract`, `/skills` | project `workspace/` |
| Rationale Audit | audit agent | project workspace, contract | `workspace/audit/rationale/` |
| Reproducibility Audit | audit agent | project workspace, contract, source data; a disposable clone of the project (RW) for the rerun | `workspace/audit/reproducibility/`; the clone, discarded after the run |
| Transformation Fidelity Audit | audit agent | project workspace, contract | `workspace/audit/transforms/` |
| Statistical Validation Audit | audit agent | the claims, their evidence artifacts, contract | `workspace/audit/statistics/<claim>/` |
| Figure Fidelity Audit | audit agent | project figures and cited artifacts, contract, the transforms audit's status | `workspace/audit/figures/` |
| Scientific Context Review | review agent, not an audit | the claims, the figures and artifacts they cite, literature | `workspace/scientific_context/` |
| Scientific Presenter Agent | presentation agent | the claims, the figures and artifacts they cite, the audit statuses, the context review, contract | `workspace/presentations/` |
| RAFT Assistant Agent | workflow agent | the RAFT/LENS release and its documentation, a project's parameter files and run logs, contract | its own repository; `/references`; a project's parameter files |
| Gamer Agent | drill agent, performs no science | the project's `docs/`, `scripts/` and rule file; its own biology knowledge | its own repository: question banks and built games |
| binfotron Maintainer Agent | shared software agent | its clone of the binfotron repository, the contract, its inbox | commits in that clone; `system/tools/binfotron/versions/<version>/` |
| Loki | adversarial agent | a clean project snapshot | a disposable copy and a private mutation manifest |
| Heimdall | evaluation agent | Loki's manifest, audits of the mutated copy | its scorecard in its own repository; one evaluation record per run in each auditor's `evaluation/` |
| Resource Audit | tuning agent | job records, session files, the generated rows in `meta/docs/measured/` | `meta/agent_def/shared_resources/jobs/tuning/` (`settings/`, `policy.yaml`, `reports/`) |
| Project Meta-Agent | architecture agent | everything above | its own repository, project configuration, shared resources |

Each component asks one question:

| Agent | The question it asks |
|---|---|
| Project Analysis Agent | What do the data show, written so the scripts alone regenerate every output? |
| Rationale Audit | Why was each analytical choice made, and does the stated reason hold? |
| Reproducibility Audit | Could someone else run this from the code and the instructions, and does their rerun match? |
| Transformation Fidelity Audit | Did the declared inputs become the stated values, checked by another route? |
| Statistical Validation Audit | Is claim C-n supported by its evidence: the right unit, model, correction, and uncertainty? |
| Figure Fidelity Audit | Does the rendered figure show the verified values with the labels it claims? |
| Resource Audit | Are the agents asking for what they use, and is work that could run in batch or in parallel doing so? |
| Scientific Context Review | How does claim C-n sit against the literature: consistent, extending, or novel? |
| Scientific Presenter Agent | How should the declared claims, and what the audits and the review found about them, be presented to a given audience, so a reader takes away what the evidence supports and no more? |
| RAFT Assistant Agent | Can a RAFT/LENS workflow be installed, configured and made to run correctly for a given project, and when a run fails, why? |
| Loki | If I hide a realistic error in a copy of the project, do the auditors catch it? |
| Heimdall | Which planted errors did the auditors catch, miss, misclassify, or falsely flag? |
| Gamer Agent | What should the user practice next to understand this analysis and the biology it rests on, and which drill makes it stick? |
| binfotron Maintainer Agent | Does each function of binfotron do what its documentation says, for the inputs the projects give it, and does a change reach the analyses without moving a result that already rests on it? |
| Meta-Agent | Is the agent architecture working well? |

The five audits each check the analysis against something verifiable: a stated
reason, a rerun, a declared step, a statistical assumption, a verified value. The
review has no hidden truth, so it is judgment, not an audit. Loki and Heimdall test
the auditors, not the science. The Meta-Agent keeps the machinery coherent and does
none of the science.

Non-agent components the agents depend on:

| Resource | Form | Pinned by projects |
|---|---|---|
| Analysis Contract | Git `repo/` + `versions/` worktrees | yes, `contract:` in `contract.lock.yaml` |
| Shared skills collection | one Git checkout, `repo/`, bound as it is | no; `skills.selected` in `contract.lock.yaml` names the installed skills |
| Agent images | Git `repo/` + `versions/` worktrees; `agent_base.sif` and `agent_r.sif` built inside each version's worktree | `agent_r` yes, `image:` in `contract.lock.yaml`; `agent_base` no |
| Shared deterministic software | three repositories (`agent_analysis_r`, `_py`, `_sh`), `repo/` + `versions/` | yes, `software.<repository>` in `contract.lock.yaml`, for the repositories the analysis calls; none promoted yet, candidates in section 7 |

Releases, worktrees, which project pins which, and which images are built are the Shared resources table of `system_state.md`.

## 2. Production

### Project Analysis Agent

- **Purpose.** Develop the project's canonical analysis so it reruns without the agent.
- **Responsibilities.** Canonical scripts in `workspace/scripts/`; contract-compliant artifacts and figures; provenance in each manifest; every claim the analysis makes in `workspace/claims/claims.yaml`; the project state documents in `workspace/docs/`.
- **Not responsible for.** Auditing its own work; writing anything under `workspace/audit/` or `workspace/scientific_context/`; changing `CLAUDE.md`, the lock, the image, or the skill links.
- **Inputs.** the dataset directory (RO, bound at its own host path so the `workspace/data` symlink resolves), `/contract` (RO, the newest contract release), `/skills` (RO, the collection's one checkout), `/workspace` (RW).
- **Outputs.** `workspace/scripts/`, `artifacts/<id>_<name>/` (README, `manifest.yaml`, data object, `characterization/`), `figures/<id>_<name>/` (README, `manifest.yaml`, `figure.png`, `characterization/`), `claims/claims.yaml`, `docs/` state documents, and, for a project whose results come partly from a workflow run, the page that says what each of that run's steps does and what it feeds here, generated from a tracked source and from the RAFT assistant's pipeline reference.
- **Dependencies.** The contract and `agent_r` versions in the project's `contract.lock.yaml`; each manifest's `generated_by.image` records the image that produced it and the checksum of its software record, which is what the Reproducibility Audit compares with the lock (both are in the Projects section of `system_state.md`).
- **Consumers.** Every audit agent; Loki (snapshot source); the Meta-Agent.
- **Audited by.** All five audit agents through the artifacts, not through conversation. The Scientific Context Review reads its figures the same way.
- **Skills.** `communication-style`, `scientific-writing`, `update-changelog`, `update-readme`, `write-commit-message`, `scientific-slide-refinement`, `download-provenance`.
- **Shared tools.** Analysis-local only: the project's own writer, manifest validator and chain runner under `workspace/scripts/`. See section 7.
- **Specification.** `workspace/CLAUDE.md`, its one rule file (operating rules plus the project's environment, its statistical constraints, and change control; binds are in the project `README.md`); the image is `meta/agent_def/shared_resources/images/agent_r.def`.
- **Constraints.** Cannot see the project root; the lock is bound alone at `/contract.lock.yaml` (read-only) so the guard can check `/contract` and the image against it. The run command reads `CONTRACT_DIR` and `IMAGE` from the lock. The guard warns at startup when `/contract` lacks `VERSION`, `/skills` lacks the collection, a skill link does not resolve, or the contract or image version differs from the lock; it refuses only a writable bind without `.allow_agent_work`.
- **Conventions.** Every script grounds on its own location and runs the four ways the contract requires.
- **Instances.** One per entry in `docs/projects.yaml`: the `analysis` folder in that project, an independent instance of this component with the project's lock, its own rule file and the workspace under `output/`. They share everything above and differ only in the science and in what their rule file adds to it.
  - `Brudno_InVivoCART_2026`: single-cell RNA-seq of an in vivo CAR-T experiment. Its rule file adds the single-cell ecosystem and the replication constraints that follow from it; `workspace/outputs/` is legacy and labeled as such.
  - `Hess_DH82_Neoantigen_2026`: which candidate antigens the DH82 canine cell line supports, from the three sources its specification names, and the frozen proteome package that goes to the one planned re-search. Its rule file adds three things the others do not need: two earlier-project locations, `prior_line1_data/` and `prior_line1_archive/`, whose outputs are this project's read-only inputs, with every carried value keeping its provenance back to the record there that produced it; an inventory of every input file with its checksum before anything is processed, so a file not inventoried is not yet an input; and a standing refusal to substitute a value for an input the Hess lab or a vendor must supply, or to approximate a prediction tool this image does not run, each of which is a stated blocker instead. Its claims are descriptive rather than inferential, which the statistics and transformation catalogs were not written for.
  - `Binder_Selection_Model`: which computationally designed protein binders are worth testing, from a published design campaign's in silico measurements and experimental outcomes. Its rule file adds three things the other does not need: every external fact enters through a recorded retrieval step and never from the network mid-analysis; a record produced by reading a paper is a declared, checksummed input whose every quoted span a script verifies against the source, because no rerun reproduces an act of reading; and the unit that generalizes is the design target, not the design. `workspace/references/prior_work/` is the unaudited work of an earlier contract-free agent, labeled as such and never an input.

### Communicator Agent

- **Purpose.** Write the prose a reader reads about what the project's audits found, from the structured records the auditors wrote.
- **Responsibilities.** One file of text per audit result, under its own `output/<audit_type>/<subject_id>.yaml`, with a `source` block naming the project, the `audit_id` and the `evaluated_at` it was composed from; every check whose status is not `PASS` written up, so no finding reaches no reader; the two-way faithfulness check run on every file before the pass ends; a gap the record leaves raised in its outbox rather than filled in.
- **Not responsible for.** Any of the work it writes about: it reruns no check, judges no finding, changes no status and reads no data. It arranges nothing into a deck, which is the Scientific Presenter's.
- **Inputs.** `/project` (RO, every agent's folder, so each audit result in the folder of the agent that wrote it, and the project's `PROJECT_RULES.md` for what its measurements are called), `/project/contract.lock.yaml` (RO, a copy), `/contract` (RO), `/general_rules` and `/agent_rules` (RO), `/agent_lib/tools` (RO, its code), `/skills` (RO), `/jobs` (RO) with its own request folder (RW).
- **Outputs.** `communicator/output/` in its own folder, and its outbox. Nothing else of the project is writable to it.
- **Dependencies.** The audit results of the project; the type rules and tools in the shared `communicator/` folder, which the Meta-Agent writes.
- **Consumers.** The user; the Scientific Presenter, which arranges finished text rather than writing it; the project manager, which commissions each pass.
- **Audited by.** `tools/faithful.py`, which compares each written file with the result it was composed from in both directions and refuses a text that drops a number, an identifier, a path or a negation the record carries or states one it does not. It is not an audit subject in the audit view.
- **Skills.** `communication-style`, and the two every agent holds, `reader-clone` and `session-digest`.
- **Shared tools.** `results_due.py`, which lists the results whose text is missing or older than the result, and `faithful.py`, both in the shared `communicator/tools/`.
- **Specification.** `CLAUDE.md`, its one rule file; its type rules in `meta/agent_def/communicator/rules/AGENT_TYPE_RULES.md`, with the analysis domain's layer in `analysis_agent_def/communicator/rules/DOMAIN_TYPE_RULES.md`; binds in its project's `meta_data/agent_registry.yaml`; the image is the project's pinned `agent_base`.
- **Constraints.** No raw data and no reference store: it reads records and writes prose. It never writes inside another agent's folder, because a result it rewrote would no longer be the auditor's own record and a check's `expected` is hashed into the key the project's dispositions are filed under.
- **Why it is separate.** The full writing rules are read by one session per project rather than by every agent that writes a record, which is what lets an agent whose output is a structured record carry a short set instead. One per project, because a project's whole chain has to be runnable by its manager, and the job system names a project agent from that project's own registry.

### Scientific Presenter Agent

- **Purpose.** Present the project's declared claims to a given audience so a reader takes away what the evidence supports and no more.
- **Responsibilities.** The decks under `workspace/presentations/<deck>/`, their slide text and their build scripts, with a dedicated readability pass after each rebuild; the agent review bundle, built in the same pass and from the same state; the independent-verification lines beside each result in the `full` deck, none in the `collaborators` deck; the transparency statement, read from the lock and the skills checkout rather than composed.
- **Not responsible for.** Whether a claim is true (the audits); how it sits in the literature (the Scientific Context Review); what the analysis should do next (the analysis agent). It reaches no conclusion of its own and states no finding `claims.yaml` does not declare.
- **Inputs.** `/project/workspace` (RO: `claims/claims.yaml`, the figures, the artifacts' tables, the audit subtrees, the context review), `/project/contract.lock.yaml` (RO, a copy), `/contract` (RO, the newest contract release), `/skills` (RO), `/workspace` (RW, its own repository), `/jobs` (RO) with its own spool (RW).
- **Outputs.** `workspace/presentations/` and nothing else in the project.
- **Dependencies.** The contract and image versions in the project's `contract.lock.yaml`; the deck and bundle build scripts in `workspace/presentations/build/`, which it owns.
- **Consumers.** The user; collaborators; the reviewing agent, which receives the full deck and the bundle.
- **Audited by.** The deterministic claims and quoted-number checks the contract defines, run against every deck before it reports. It is not an audit subject in the audit view.
- **Skills.** `scientific-presentation`, `scientific-figure-assembly`, `presentation-citations`, `communication-style`, `scientific-writing`, `write-commit-message`.
- **Shared tools.** The contract's claims validator and audit view; its own build scripts in `workspace/presentations/build/`; `tools/deck_check.py`.
- **Specification.** `CLAUDE.md`, its one rule file; binds in its `README.md`; the image is the project's pinned `agent_r`.
- **Constraints.** No bind of the raw dataset: it quotes numbers from artifact tables inside the project workspace and has no business reading source data, and the absent bind is what makes that true rather than a promise. Unlike the Scientific Context Review, the audits are not hidden from it, because a deck carries each claim's audit status. It may not run the analysis, regenerate an artifact or redraw a figure; a figure it needs that does not exist is a request to the analysis agent through the outbox.
- **Why it is separate.** A request to an agent is held while that agent has a session open, so presentation folded into the agent that fixes audit findings waits behind every finding, and the audit queue refills on every pass. The flow is analysis → audits → presenter, with the analysis agent in the fix loop only. It does not wait for the audit loop to close: the decks carry each claim's status, so a deck built today is honest today.

### Project Manager Agent

- **Purpose.** Keep one project's plan: what is finished, what is waiting and on whom, what runs next, and when the project finishes. One per project (ARC-PM01).
- **Responsibilities.** The project's schedule document and the chart generated from it, as their only writer (ARC-PM02); the blocker register, with an id for every decision, answer, approval and fix the work waits on, ranked by how many unfinished steps wait on each; the project's open questions and settled decisions, including when a tabled question is to be revisited; the dependencies between steps, and dates only where someone outside has been promised one (ARC-PM12); starting the sessions the schedule calls for, each commissioned as an inbox item plus a session request; chasing what is waiting on a person, including an outside party.
- **Not responsible for.** Any method, approval, interpretation or scientific priority (ARC-PM08); any analysis step, audit, review or presentation (ARC-PM09); the project's other documents; the system itself, which stays the Meta-Agent's (ARC-PM10).
- **Inputs.** `/project/workspace` (RO: artifacts, manifests, claims, figures, audit subtrees, documents), `/project/contract.lock.yaml` (RO, a copy), `/contract` (RO, the newest contract release, for the audit view and the currency tools), `/skills` (RO, including the chart generator), `/workspace` (RW, its own repository), `/jobs` (RO) with its own spool (RW), and, for each agent its job-system entry lists, that agent's inbox and request folder (RW). No raw data, and no bind of another project.
- **Outputs.** The project's schedule and its chart, and the project's cheatsheet under `project_manager/output/cheatsheet/`, and nothing else in the project; inbox items and session requests for the agents it may start.
- **Dependencies.** The `schedule-gantt-chart` skill and the generator that ships in it; the job system's `session.py` and its queue; the contract's audit view and currency tools; the newest contract release and the image version the project's lock pins.
- **Consumers.** The user, who reads the chart; the analysis agent and the auditors, who read the schedule and receive its items.
- **Audited by.** Nothing. It states no scientific claim and is not an audit subject. Its correctness shows as a schedule that disagrees with the project, which the chart generator's own warnings surface.
- **Skills.** `schedule-gantt-chart`, `project-cheatsheet`, `communication-style`, `instruction-file-maintenance`, `write-commit-message`.
- **Shared tools.** `/skills/core/schedule-gantt-chart/schedule_gantt.py`; `/skills/core/project-cheatsheet/cheatsheet.py`; the job system's `session.py`; the contract's audit view and step-currency tools.
- **Specification.** `CLAUDE.md`, its one rule file; binds in its `README.md`; the agents it may start in the job system's `site.yaml`; the image is the project's pinned `agent_base`.
- **Constraints.** Writing an agent's request folder is starting that agent, so the list of agents it may start is the permission, is read by the user at release time, and excludes Loki, Heimdall, the Resource Audit, the Meta-Agent and every other project's agents (ARC-PM06, ARC-PM07).
- **Why it is separate.** A project's plan is most of the work of keeping it, and left with the Meta-Agent it crowds out the architecture. It does not go to the analysis agent either: that would let the component producing the work choose when its work is audited and set the dates it is judged against, and no agent inside one project can hold the user's queue across several. One manager per project, rather than one for all of them, because two sessions of one agent share a workspace, a repository and an inbox.

### RAFT Assistant Agent

- **Purpose.** Install, configure and debug RAFT/LENS workflows for the analysis agents, and when a run fails, find out why.
- **Responsibilities.** The RAFT and LENS installation and its documentation; the Nextflow configuration's release, which it prepares but does not author in place; the canine LENS copy's source, authored in a development clone bound read-write, released by the user and bound read-only to a run; a project's parameter files; the one short command the user runs; diagnosis of a failed run from the run's own working directory and logs; its own tools and their tests.
- **Not responsible for.** Starting a workflow run, which the user does on the host. Submitting any workflow job. Deciding what a workflow should compute, and cutting a release: it authors a change to the canine LENS copy only as an inbox item commissions it, and the user releases it. The launcher, which the user holds. Choosing what goes back to the public LENS repositories, and sending it: it prepares each canine branch and hands over the commands, and the user sends them (RAF-U15). What a run's results mean, and which arms of a pipeline a project should run: the analysis agent's and the user's.
- **Inputs.** `/workspace` (RW, its own repository), `/project/workspace` (RO) with `/project/workspace/pipeline` (RW, the one folder inside a project it writes), the project's raw data and each prior-project input the project declares, each bound read-only at its own host path so a parameter file names the path the user's driver will use; `/references` (RW, the Vincent lab reference root, and the only place outside its own repository it writes), `/skills` (RO), `/jobs` (RO) with its own spool (RW). `/contract` (RO) and a copy of the project's lock at `/project/contract.lock.yaml` (RO), as the presenter has them. The pinned RAFT/LENS release is bound read-only once one exists, and the canine LENS development clone read-write once the user creates it.
- **Outputs.** Parameter files, documentation and diagnoses, and the pipeline reference in the project's own `workspace/pipeline/`: the console name of each process a run executes, its module and release, the tool and version its script runs, its inputs and outputs, what decides whether it runs, and the arms the run does not take. What a step is for in a given analysis is not written there: the description and the page built from both parts are the analysis agent's. The user-facing recipe for a run goes in the same folder, one file per recipe, the commands and what each prints and nothing else, so the project manager that hands it to the user can read it. A run's outputs reach a project as declared inputs with recorded checksums, beside the run's own provenance record; this agent writes nothing into a project's `artifacts/`, `figures/`, `claims/` or `scripts/`.
- **Dependencies.** The shared `agent_base` image, which carries no RAFT toolchain by design; the RAFT/LENS release a project pins, bound read-only at its host path, from which `raft` and `nextflow` are invoked; the references on disk, bound read-only.
- **Consumers.** The analysis agents whose projects use a workflow; the project manager of each, which holds every finding of this agent about its project and decides it or puts it to the user; the user, who runs the driver and cuts each release. Its first project is Hess_DH82_Neoantigen_2026, canine, whose prior LINE1 project's data and archive it also reads.
- **Audited by.** Nothing yet, and this is the open question below. A workflow run is source data: no audit reruns it, so what checks its outputs are the checksum comparison and the Stage-4 source implication, both of which belong to the artifacts that consume them rather than to this agent.
- **Skills.** `communication-style`, `instruction-file-maintenance`, `write-commit-message`, `update-readme`, `update-changelog`, `download-provenance`.
- **Shared tools.** `raft`'s own commands, in preference to reproducing what they do.
- **Specification.** `CLAUDE.md`, its one rule file; binds in its `README.md`.
- **Decision.** D-109, D-119, D-120 and D-121 in `decisions.md`.
- **Constraints.** No Slurm access of its own, and no bind of any dataset it has not been given a run request for. It installs nothing at run time, and reasons about one RAFT install only: the one on the host that runs the workflow. It is the only agent whose central skill is an external pipeline's behavior rather than this project's contract, so its rule file makes it report which tools it could actually reach before it relies on any (RAF-M01).
- **Why it is not permitted to submit.** Nextflow generates the script each job runs from workflow code and parameters, so an agent submitting through it has host execution under the user's account, bounded only by how well the parameters are constrained. Building and debugging without submitting removes that surface rather than containing it.

### Gamer Agent

- **Purpose.** Turn the project's analysis steps and the biology behind them into small web games the user plays to master the basics.
- **Responsibilities.** The question banks under `bank/` (one file per topic); the three game shells and the build script under `tools/`; the built games under `games/`, each reported by its host path; the checks that every question has one correct answer and every ordering one valid order.
- **Not responsible for.** Any science. It performs no analysis, states no finding, and evaluates nothing. It is not an audit, not a reviewer, and no audit's input.
- **Inputs.** `/project/docs` (RO, `ANALYSIS.md` for what each step does and in what order), `/project/scripts` (RO, the steps themselves where the prose is thin), `/project/CLAUDE.md` (RO, the project's vocabulary), `/skills` (RO), `/workspace` (RW, its own repository). No `/jobs` bind: it submits nothing. Biology beyond the project comes from its own knowledge, with no citation required.
- **Outputs.** Its own repository only: `bank/`, `tools/`, `games/`. Nothing in any project.
- **Dependencies.** The site's `agent_base` build, for Node 22 and `node --test`. No contract version, no project lock, no shared software repository.
- **Consumers.** The user, who opens a built HTML file in a browser.
- **Audited by.** Nothing. It produces no claim, artifact, figure or manifest, so it is in no audit's view and appears in no audit result.
- **Skills.** `communication-style`, `write-commit-message`.
- **Shared tools.** None. Its build script and shells are its own.
- **Specification.** `CLAUDE.md`, its one rule file; binds in its `README.md`.
- **Decision.** D-176 in `decisions.md`.
- **Constraints.** No bind of the project's `claims/`, `audit/`, `artifacts/`, `figures/` or raw data, and none of the contract: the user said drilling a claim's evidence would not help, and the absent binds make that structural rather than a promise. It writes nothing outside its own repository, installs nothing at run time, and has no bind of the job system, so no drill of its own can queue ahead of analysis or audit work.
- **Why it is separate.** Contention, not role purity. A request to an agent is held while that agent has a session open, so a drill folded into the presenter or an analysis agent would queue behind audit work, and presentation work already loses that race. Its sessions queue on their own.
- **What it cannot check itself.** `agent_base` carries no browser, so it verifies a drill's logic by test and leaves rendering and dragging to the user's own first play. A browser image would be a separate definition, never a change to `agent_base`, and is not built.

### binfotron Maintainer Agent

- **Purpose.** Maintain and extend the binfotron R package, whose functions the analyses call for gene signature scores, repertoire diversity and the figures over them, and put tests under the behavior those functions already have.
- **Responsibilities.** Its clone of the GitHub repository and the commits it leaves there for the user to push; the package's test suite, written in the order the projects call the functions; the assumptions each test establishes, written into the function's documentation; the list of which functions are tested and which project calls each; one immutable version directory per release in the shared tool store, with its `BUILD.yaml`; its own tools and their tests.
- **Not responsible for.** Pushing or tagging, which are the user's. Any project's files, scripts or lock. A validation record for code written here, which a session other than the one that wrote the code writes (`META-W05`). Any analysis, claim, figure or audit. Correcting a function whose result looks wrong, which it reports with the input and the value rather than changing.
- **Inputs.** Its inbox, which names the function a project needs and what it needs of it; the contract at `/contract`, which owns the interfaces a shared implementation must meet (`ARC-SW18`); the store read-only at its own host path. No project is bound: it reads no analysis, no claim and no data.
- **Outputs.** Commits in its clone waiting for a push; a released version directory a lock can name; outbox items naming what a project must change, with the file, the line and the measurement.
- **Dependencies.** The `agent_r` image, for the R the analyses run and the package's own imports (magrittr, ggplot2, data.table, checkmate, parallel).
- **Consumers.** The analysis agents whose canonical scripts call the package; any project whose lock names a version of it; the user's own RStudio sessions, which install from GitHub rather than from the store.
- **Audit relationship.** None of its own. An auditor never establishes that a step was done correctly by calling the implementation that did it (`ARC-SW24`), and may cite a function only through a validation record covering that exact version (`ARC-SW25`).
- **Compatibility.** The package compiles nothing, so a version is released into the store rather than installed into an image (`ARC-CS16`), and its `BUILD.yaml` names the R version and the image it was installed under. A change that would add compiled code moves the package back into the image and is raised rather than made.
- **Skills.** `communication-style`, `instruction-file-maintenance`, `write-commit-message`, `update-readme`, `update-changelog`.
- **Specification.** `rules/AGENT_TYPE_RULES.md` in its own folder; binds in the Meta-Agent's `agent_registry.yaml`, printed by `launch_agent.py binfotron --print-binds`.
- **Who edits what.** The agent writes its own folder, its clone and the package's folder in the store. The Meta-Agent writes its inbox, reads its outbox, and edits the projects' locks.

## 3. Audit

All five audit agents share these rules from `audit_contract.md` and `bindings.md`: the project workspace is read-only; each writes only its own subtree under `workspace/audit/`; each result records the agent's name and Git commit, the contract version it interpreted, the subjects checked, evidence, reproducible steps, and a `PASS`/`WARN`/`FAIL`/`NOT_RUN` status. No audit's status depends on another audit's verdict; one that reads another's result records it under `upstream` and still answers its own question. None is pinned by the project.

Each is one agent per failure class, not one per project. A session request names the project it runs against by key, and the lock, the contract version, the image, the source data, the further read-only inputs and the audit subtree all follow that project; only an endorsed request may name one. Trust does not follow: Heimdall's held-out runs are per project, so a project's first results carry no scored backing until Loki has run there (ARC-H16).

### Rationale Audit

- **Purpose.** Confirm where the analytical ideas came from: that each choice has a stated reason, fits the question and the design, and is cited or declared as a deviation.
- **Responsibilities.** Reason for each analytical choice; method appropriateness and citations; sample and group definitions against the experimental design; declared deviations and assumptions.
- **Not responsible for.** Data lineage and checksums (Reproducibility); statistics; recomputing transformations; whether the code does what the README says (Transformation, Stage 3). It is code-blind: it never opens `workspace/scripts/`.
- **Inputs.** `/project` read-only: each subject's README ("Why it was done", "Method status", "Assumptions and limitations") and manifest `operation` block (`method_status`, `rationale`, `citations`, `parameters`); `workspace/docs/ANALYSIS.md` and `DECISIONS.md` as the record of the design; the claims that cite the subject; the literature through Claude Code's web tools when the container has network. No data bind.
- **Outputs.** `workspace/audit/rationale/index.md`; per subject `audit.yaml` (`audit_type: rationale`, audit IDs `R-<ID>-<date>`; the identity components this audit reads recorded, being the declarations, the reasons, the README and the claims that concern the subject, so that a change in any of them calls for a new audit, a claim edit included), `verification/`, `superseded/`; `lib/` with the helper copy.
- **Checks per subject.** The catalog (spec 4.6), one check id each, `R-<ID>-<entry>` since contract 0.1.40, in this order: `reason`, a reason is stated; `fit`, the method fits the question and the design; `groups`, groups and samples match the design; `citations`, a standard method is cited and the citation describes it, with the parameters used or the deviation declared; `assumptions`, deviations and assumptions are declared; `claims`, the claims citing the subject rest on what it was made for. No other check; a question outside the catalog is a proposed entry in the report.
- **Skills.** `communication-style`, `write-commit-message`.
- **Repository.** `rationale` under the host's `auditing_agents/` directory. `CLAUDE.md`, a result writer, a subject-list tool (method status, rationale, citations, missing README sections, citing claims, staleness), an installer, a result validator, and a self-test. Runs in `agent_base`.
- **Decision.** D-02 in `decisions.md`.

### Reproducibility Audit

- **Purpose.** Answer whether someone else could run the analysis from the code and the documented instructions and get these outputs.
- **Responsibilities.** In order: runnability (follow the documented run instructions as written in a disposable clone, in the pinned image, without the agent's session history; each insufficiency of the instructions is a finding on the subject `PROJECT`); reproduction (compare the clone's outputs with production by the contract's rule, checksum-equal, else content-equal with the reason, else not reproduced; one subject per artifact and figure); lineage and execution identity (source and input checksums, links, the recorded script against the script on disk, the image's software record against the lock; the contract's `validate_project.py` makes the deterministic checks). Never edits a script to make it run; a script that needs an edit is a finding.
- **Not responsible for.** Judging whether the method was right (Rationale); rerunning anything in, or reading inputs from, the production workspace; asking for a rerun of production.
- **What it reruns.** Subjects whose result is missing or whose run identity (inputs, outputs, code, image record, parameters, seed) differs from the one their current result recorded. A subject regenerated with the same identity gets a result that cites the earlier one. The chain reruns whole in the clone whenever any subject needs it.
- **Inputs.** `/project` read-only; `/rerun`, a disposable clone of the project at HEAD, read-write, made by the run command for one session (the `workspace/data` link recreated, no data object) and discarded after it; the source data read-only at their host path; `/contract`; the image the lock pins.
- **Outputs.** `workspace/audit/reproducibility/PROJECT/` and `<subject>/` results (`audit_type: reproducibility`, audit IDs `P-<ID>-<date>`), each with the `rerun` block naming the clone's path, commit, cleanliness, image and time; under `verification/` the run logs and the comparison table.
- **Consumers.** The audit view; Heimdall (as `reproducibility` in Loki's truth); the Meta-Agent.
- **Skills.** `communication-style`, `write-commit-message`.
- **Repository.** `reproducibility` under the host's `auditing_agents/` directory. `CLAUDE.md`, a result writer (`lib/repro_result.py`), the comparison's first stage (`tools/compare_outputs.py`) and its content stage for data objects (`lib/compare_rds.R`), a subject lister, an installer, a validator, a self-test. The rerun runs as one `rerun` batch job in the same clone (the request records the clone's path).
- **Image.** Runs in the project's pinned `agent_r` image, so the rerun happens in the image the scripts ran in.
- **Decision.** D-02, D-18 and D-48 in `decisions.md`.

### Transformation Fidelity Audit

- **Purpose.** Verify that declared inputs became the stated values, in artifacts and in the data figures plot.
- **Responsibilities.** Read each declared step (`operation.steps`; a figure's `filters` and `transforms`) and check it by the contract's per-kind route, recording the check's `method`; never rerun the same implementation as verification. Dimensions and identities; filters, joins, aggregation, normalization; a figure's population, figure-local filters and transforms, and characterization; operations in the generating script that the manifest and README do not declare. Verifies the checksums of the inputs it recomputes from before recomputing.
- **Not responsible for.** Rerunning the analysis scripts and the lineage of the whole chain (Reproducibility); the rendered image (Figure); method choice (Rationale); statistics.
- **Inputs.** `/project` read-only (`contract.lock.yaml`, `workspace/artifacts/`, `workspace/figures/`, `workspace/scripts/` in stage 3 only); the dataset directory at its host path (reached as `/project/workspace/data`); `/contract` at the newest release; `/skills`.
- **Outputs.** `workspace/audit/transforms/index.md`; per subject `audit.yaml` (`audit_type: transformation`), `verification/`, `superseded/`.
- **Skills.** `communication-style`, `write-commit-message`.
- **Repository.** `transformation_fidelity` under the host's `auditing_agents/` directory, which the Meta-Agent binds whole at `/managed/auditing_agents/`. `CLAUDE.md` (the four stages: checksums; each declared step by the contract's table, code-blind; the code for undeclared operations; the result), an R helper library with one check per step kind and the result writer, a lineage tool, a result validator, and a self-test.
- **Image.** Runs in the project's pinned `agent_r` image, so its recomputations use the same packages as the analysis. Each run's report is the session's final message; an unattended session's is kept as its request's `stdout.log`.

### Statistical Validation Audit

- **Purpose.** Answer, per claim, whether the statement is supported by its evidence and the statistic it declares.
- **Responsibilities.** Experimental unit and replication; pseudo-replication; model and test suitability; multiplicity; uncertainty; effect size read at its size; minimum detectable effect rather than post-hoc power; agreement between the claim's numbers and the evidence artifact, recomputed from the artifact where it holds the inputs.
- **Not responsible for.** General methods review and citations (Rationale); transformation checks; the picture; whether the interpretation fits the literature (the review); the scripts, which it never opens (code-blind, like Rationale). Interpretive claims are not its subjects; the audit view gives them the worst result of their dependencies.
- **Inputs.** `/project` read-only: `workspace/claims/claims.yaml`; the evidence artifacts and figures each claim cites (data objects, tables, manifests, READMEs, at the claim's `locator`); `workspace/docs/ANALYSIS.md` and `DECISIONS.md`; the dataset at its host path. Runs in the project's pinned `agent_r` image, because it opens the R objects.
- **Outputs.** `workspace/audit/statistics/index.md`; per claim `audit.yaml` (`audit_type: statistics`, audit IDs `S-<claim_id>-<date>`; the subject is the claim, identified by the checksum of its block, with the output checksum of each evidence artifact recorded, so a reworded claim or a regenerated evidence artifact calls for a new audit), `verification/` (recomputation scripts and tables), `superseded/`.
- **Checks per claim.** The numbers are in the evidence; the unit and n are the design's; the method fits the design, the data and the question, with its assumptions checked; the multiplicity family is declared and applied; uncertainty is stated and the effect read at its size; the detectable effect for a `main` inferential claim when its reading depends on it. A descriptive claim gets the numbers check and, when it compares, the unit check.
- **Dependencies.** The newest contract release; the claims contract.
- **Consumers.** The audit view (the claim's own result); Heimdall (as `statistics` in Loki's truth); the Meta-Agent.
- **Skills.** `communication-style`, `write-commit-message`.
- **Repository.** `statistics` under the host's `auditing_agents/` directory. `CLAUDE.md`, a result writer (`lib/statistics_result.py`), a subject-list tool (kind, subject or not, declared `statistic` fields, evidence, staleness), an installer, a result validator, and a self-test. Batch recomputation through the job system (`audit_subject`, one job per claim, submitted as one wave).
- **Decision.** D-43 in `decisions.md`.

### Figure Fidelity Audit

- **Purpose.** Confirm each rendered `figure.png` shows its data: axes, groups, marks, reference lines, and words.
- **Responsibilities.** Axis labels, units, scale and range; legend and facet entries and order; a sample of points where the data put them (the extreme points per facet and any labeled ones); each distribution's range, median and quartiles against the source data; threshold lines at their declared value; agreement between caption, README and image. Each check is written as a claim, how it was checked, and what was observed.
- **Not responsible for.** Whether the plotted values were computed correctly (Transformation Fidelity: figure-local filters, transforms, characterization); whether the result is right.
- **Independence.** Its truth is the declared plotting input, not the Transformation Fidelity verdict. It records that audit's status for the figure under `upstream.transformation` and audits the picture either way, so a faithful picture of wrong numbers and a wrong picture of right numbers are recorded as the two different faults they are. `NOT_RUN` is only for a check it cannot perform itself.
- **Inputs.** `figures/*/figure.png`, `manifest.yaml`, `README.md`, `characterization/`; the cited source artifacts (checksum-verified before loading); `workspace/audit/transforms/<id>/audit.yaml` for the status it records.
- **Outputs.** `workspace/audit/figures/index.md`; per figure `audit.yaml` (`audit_type: figure`), `verification/measure.py`, `verification/expected.R`, evidence tables; `workspace/audit/figures/lib/` with the helper copy the scripts import.
- **Skills.** `communication-style`, `write-commit-message`.
- **Repository.** `figure_fidelity` under the host's `auditing_agents/` directory. `CLAUDE.md` (the method: inputs first; look, then measure; expected values from the data; compare at 3 px; each check as claim, how, observed), a pixel-measurement library (Pillow), an R library for expected values, the result writer, an installer that copies the libraries into the project subtree with their commit, a result validator, and self-tests for both libraries.
- **Limits.** The pixel library finds panels drawn with a border or with gridlines; a bar chart without gridlines and a table need the agent's own reading.
- **Decision.** D-06 and D-16 in `decisions.md`.

### Scientific Context Review

- **Purpose.** Place the project's claims against the literature. A review, not an audit: there is no verifiable truth to check against, so it has no PASS/FAIL status, no place in the audit view, and no place in Loki/Heimdall scoring.
- **Responsibilities.** Assess each stated claim by `claim_id`: `relation` (consistent, extends, inconsistent, novel, unclear) and `support` (data_supported, speculative); the reasoning as prose with the references behind it; the alternative explanations left open; whether the interpretation exceeds what the literature supports; a summary of the review as a whole. Novelty is claimed only from a search broad enough to carry it.
- **Not responsible for.** Mechanical checks the auditors perform; whether a claim's statement exceeds what the statistics support (Statistical Validation); primary analysis. It opens no data object and no script.
- **Inputs.** `/project` read-only: `workspace/claims/claims.yaml`; the figures and artifacts each claim cites (figure, README, manifest, characterization tables); `workspace/docs/ANALYSIS.md`; the literature through the web tools. `workspace/audit/` is hidden by an empty directory bound over it. Runs in `agent_base`.
- **Outputs.** `workspace/scientific_context/review.yaml` (contract `scientific-context-review` schema; review IDs `SCR-<date>`; records the claims file's checksum and the cited figures' checksums) and `review.md` rendered from it, `evidence/` (one file per search or passage, named by the reference's `evidence`), `superseded/`. Delivered beside the audits.
- **Consumers.** The reader; the Meta-Agent. No auditor reads it.
- **Skills.** `communication-style`, `scientific-writing`, `write-commit-message`, `download-provenance`.
- **Repository.** `scientific_context` under the host's `auditing_agents/` directory, beside the other evaluators. `CLAUDE.md`, a report writer (`lib/review_result.py`), a claim-list tool, an installer, a validator (schema plus: every stated claim assessed, every cited evidence file present), and a self-test.
- **Decision.** D-03 and D-44 in `decisions.md`.

### The audit view (a tool, not a component)

There is no aggregator and no stored aggregate. The picture across the five audits is a join of their subtrees with `claims.yaml`, printed on demand by the contract's `tools/audit_view.py`: one row per claim (each audit's worst status among the claim's evidence; the claim's own statistics result) and one row per subject. It also reads the project's `dispositions.yaml`, the WARN findings the user has decided to accept, and shows a result whose only shortfalls are closed by the auditor's rules or disposed of by the project as `ACCEPTED`. Anyone runs it; nothing is kept current because nothing is kept.

## 4. Adversarial testing and system evaluation

### Loki

- **Purpose.** Measure whether the audit system catches realistic errors.
- **Responsibilities.** Copy a clean project into a run; introduce hidden, plausible faults across error classes, severities and auditors; leave untouched subjects as controls; record every changed file in the run's private truth, with the class, severity, subjects, expected primary auditor and whether the lineage was resealed; keep development and held-out runs separate.
- **Not responsible for.** Touching the real project; judging whether a fault was caught (Heimdall); telling auditors what it did.
- **Inputs.** Clean project (RO), source data (RO), the contract release the run's copy names, or the newest where it names none (RO). It does not bind the production audit subtrees.
- **Outputs.** `mutated_data/<project>__MUTATED__<timestamp>/project`, a copy laid out as a project with empty audit and review trees, which the auditors bind as `/project` (the run's name and a `MUTATED_COPY.md` inside say it is not the real project); `truth.yaml` (its `schemas/mutation-truth.schema.yaml`) and `snapshot.yaml` beside the copy, outside anything an auditor binds.
- **Consumers.** The audit agents (through the copy; each auditor's `PROJECT` variable is pointed at it, nothing else changes) and Heimdall (through the truth and the copy's audit records).
- **Skills.** `communication-style`, `write-commit-message`.
- **Compatibility.** Runs in the project's pinned `agent_r` image. Its truth's `class` values are the failure classes of the coverage map below, plus `provenance_inconsistency` and `other`; a class added to the map is added to the schema.

### Resource Audit

- **Purpose.** Tune how fast the system runs; never what it computes.
- **Responsibilities.** Read what every batch job asked for and used (`meta/agent_def/shared_resources/jobs/spool/*/*/status.yaml`) and when each agent's interactive session was busy; edit `meta/agent_def/shared_resources/jobs/tuning/settings/<agent>.yaml` (CPUs, memory, time per named job, each entry with its basis) and `tuning/policy.yaml` (defaults per kind; caps only with a written reason); write `meta/agent_def/shared_resources/jobs/tuning/reports/`.
- **Not responsible for.** Any agent's scripts, rule file, run command or `srun` line, or which of its work goes to batch: a recommendation about these goes to the Meta-Agent in its report and outbox, with the numbers.
- **Inputs.** the job system (RO) and its `tuning/` (RW), each agent's `claude_home/.claude/sessions/` and `DSB_README.md` (RO), and `meta/docs/measured/` at `/measured` (RO): the rows the Meta-Agent generates from the agents' transcripts, which are how it sees what the conversations cost without reading one. It mounts no agent's workspace, artifacts or results.
- **Outputs.** The two settings files, `reports/`.
- **Rules.** Its `rules/AGENT_TYPE_RULES.md` is read-only to it and is the Meta-Agent's to write, which that agent's entry in `agent_registry.yaml` now binds read-write (the user, 2026-10-31); what the agent writes for itself is its `THIS_AGENTS_RULES.md`.
- **Consumers.** The host program `broker.py` (reads the settings every loop); the Meta-Agent (recommendations).
- **Skills.** `communication-style`, `write-commit-message`.
- **Compatibility.** Runs in `agent_base`. Its tools: `tune.py` (proposals from records), `sessions.py`, and the jobs repository's `report.py`.

### Heimdall

- **Purpose.** Score the audit system against Loki's truth.
- **Responsibilities.** Per mutation class and severity: detections, misses, false positives, misclassifications, which auditor caught it, whether remediation worked.
- **Not responsible for.** Auditing the project; exposing mutation truth to auditors.
- **Inputs.** Loki's `mutated_data/` (RO): each run's `truth.yaml` and the copy with the auditors' results.
- **Outputs.** `results/<run_id>/scorecard.yaml` and `.md` in its own repository; one evaluation record per auditor per run, `evaluation/<run_id>.yaml` in that auditor's repository (RW bind on `evaluation/` only, not tracked by the auditor's Git), tied to the auditor's commit; the fault classes still without a kept-caught test named in the record.
- **Consumers.** The Meta-Agent; each auditor, whose next session reads its own `evaluation/`.
- **Repository.** `heimdall` under `auditing_agents/`. `CLAUDE.md`; `tools/score.py`, `write_records.py`, `evaluation_status.py`, `test_heimdall.py`; `schemas/evaluation-record.schema.yaml`.
- **Image.** Runs in `agent_base`. Binds no auditor's code, tools or results and no project.

### Project Meta-Agent

- **Purpose.** Keep the system of agents coherent.
- **Responsibilities.** This registry, the architecture specification and diagrams, contract alignment, boundaries and interfaces, cross-agent failure diagnosis, Loki/Heimdall follow-up, shared skills, the determinization review and the stewardship of the shared deterministic software (section 7), version alignment, its own repository.
- **Not responsible for.** Primary analysis; redoing any audit; writing scientific outputs or audit results.
- **Inputs.** `/workspace` (RW, own repository), `/managed/projects/*` (project configuration RW, science RO), `/managed/agent_resources/*` (RW).
- **Outputs.** `docs/`, `diagrams/`, `CLAUDE.md`; one cheatsheet per machine in `cheatsheet/<machine>/`, which is the page the user loads this machine's Meta work back from; the generated rows in `docs/measured/`, which the Resource Audit reads; contract and skills releases; proposed image and job-system changes, which the user releases; the names the user types, from `tools/places.py`: the agent names a login shell defines, and the folder names that same shell and RStudio's file browser go to; project locks, READMEs, skill links, and the middle rule tier (`AGENT_TYPE_RULES.md`) of each agent, which the agent itself reads read-only.
- **Skills.** `communication-style`, `instruction-file-maintenance`, `download-provenance`, `project-cheatsheet`, from the collection's development checkout.
- **Specification.** `/workspace/CLAUDE.md`. Not pinned by projects.

## 5. Skill assignments

| Skill | Category | Analysis agent | Presenter | Audit agents | Loki | Heimdall | Resource | Meta-Agent |
|---|---|---|---|---|---|---|---|---|
| communication-style | core | yes | yes | yes | yes | yes | yes | yes |
| instruction-file-maintenance | core | yes | | yes | yes | yes | yes | yes |
| scientific-writing | core | yes | yes | Scientific Context Review only | | | | |
| write-commit-message | core | yes | yes | yes | yes | | yes | |
| update-changelog | core | yes | | | | | | |
| update-readme | core | yes | | | | | | |
| download-provenance | core | yes | | Scientific Context Review only | | | | yes |
| scientific-slide-refinement | presentation | yes (until the handover) | | | | | | |
| scientific-presentation | presentation | | yes | | | | | |
| scientific-figure-assembly | presentation | | yes | | | | | |
| presentation-citations | presentation | | yes | | | | | |

The Project Manager, which has no column above, holds `project-cheatsheet` as well as the four named in its own entry: it keeps the one page the user loads a project back from. The RAFT Assistant Agent, which has no column either, holds `download-provenance` as well: it writes the Vincent lab reference store. The Communicator, which has no column either, holds `communication-style` and no other beyond the two every agent holds: it composes prose from records and states nothing of its own. The Gamer Agent, which has no column either, holds `communication-style` and `write-commit-message` and no other: it writes no science and no scientific prose. The binfotron maintainer, which has no column either, holds `instruction-file-maintenance`, `write-commit-message`, `update-readme` and `update-changelog` beyond the ones every agent holds: it commits in a package repository and keeps that package's documentation.

The `audit/`, `adversarial/`, `scientific_context/` and `bioinformatics/` categories are declared in `tools/skills_common.py` and empty. Fill them when the first audit, Loki, or Heimdall agent needs a procedure two agents share.

## 5.1 Setup checklist

Every agent setup, whatever its role, has:

- `.allow_agent_work` at the mount root;
- `CLAUDE.md` importing `.claude/skills/communication-style/SKILL.md`, and `scientific-writing` as well for an agent that writes scientific prose;
- `README.md`, tracked, with generic paths;
- `DSB_README.md`, gitignored, with the exact host paths and a pasteable run command;
- `.gitignore` listing `claude_home/`, `DSB_README.md`, `comms/`, `image/`, and `*.sif`;
  no `image/` folder exists in any agent repository, and no `.sif` is ever committed;
- `comms/NOTES.md`, the user's own channel to that agent, with `comms/NOTES.done.md`
  beside it for the ones it has dealt with. Written by the user or by
  `python3 /workspace/tools/note.py <agent> "<text>"`, read by the agent's `Stop` hook
  the moment it would otherwise finish and by its `SessionStart` hook when nothing was
  running. Not an inbox item: its decisions are not made, and the Meta-Agent neither
  writes nor answers one (ARC-CM12 to ARC-CM15);
- `comms/inbox/done/` and, for every agent under the Meta-Agent's oversight,
  `comms/outbox/resolved/`, with the `SessionStart` and `Stop` hooks in
  `.claude/settings.json` (`python3 /workspace/tools/inbox.py <workspace> --install`),
  and a paragraph in `CLAUDE.md` saying how to consume an instruction and how to
  raise an issue. The Meta-Agent's own workspace has the inbox and no outbox: an
  outbox is read by the agent above, and nothing is above the Meta-Agent
  (`--no-outbox`);
- a self-test for every helper library, and a first inbox item that runs each self-test
  in the image the agent is pinned to before its first audit; the rule file claims only
  what the code has been seen to do in that image.

The Meta-Agent is the exception: it has no inbox or outbox, and its hook lists every
other setup's open outbox items. Which setups meet the checklist, and which links or
files are missing, is the Setup checklist table of `system_state.md`.

## 6. Audit coverage map

Which auditor is expected to catch each failure class. Loki plants faults by these classes and Heimdall scores them; which classes have a held-out catch is Heimdall's status table, not this map.

| Failure class | Primary auditor | Secondary |
|---|---|---|
| Wrong or swapped input file | Reproducibility (lineage) | Transformation |
| Undeclared method deviation | Rationale | Statistics |
| Stale output from an earlier script revision | Reproducibility (rerun differs) | Transformation |
| Wrong container or package version | Reproducibility | |
| Instructions that do not run as written (undocumented step, path, package, order) | Reproducibility (runnability) | |
| Script that needs an edit or an agent to run | Reproducibility (runnability) | |
| Method that does not fit the design | Rationale | Statistics |
| Filter or join dropping the wrong rows | Transformation | |
| Normalization or aggregation error | Transformation | |
| Cells treated as replicates | Statistics | Rationale |
| Missing multiplicity control | Statistics | |
| Figure drawn from the wrong artifact | Transformation (figure sources) | Figure |
| Wrong numbers drawn faithfully | Transformation | Figure records the upstream FAIL and still PASSes the picture |
| Right numbers drawn wrong | Figure | |
| Mislabelled axis, group, or threshold | Figure | |
| Claim exceeding what its statistic supports | Statistics (per claim) | Rationale |
| Claim whose magnitude or uncertainty does not match its evidence artifact | Statistics (per claim) | |
| Claim citing the wrong artifact or figure | Statistics (per claim) | contract `validate_claims.py` (an ID that does not exist) |
| Undeclared figure-local transform | Transformation | Figure |
| Declared step done on the wrong axis or with wrong parameters (e.g. z-score across the wrong dimension) | Transformation (per-kind invariant) | |
| Manifest with no declared steps | Transformation (`WARN`) | |
| Finding stated in prose or a slide that `claims.yaml` does not declare | the claims validator (deterministic: quoted numbers and stated findings against the claims file, every deck at every audience level) | Rationale (`claims`) |
| Design document that contradicts the source metadata (arms, samples, units) | Rationale (`groups`, read against the metadata, not the design document alone) | Statistics (`unit`) |
| Main claim whose direction reverses under a declared alternative specification | Statistics (`robustness`) | |

The Scientific Context Review is outside this map. A claim whose interpretation exceeds what the literature supports is its judgment, but that is not a failure class Loki can plant or Heimdall can score.

## 7. Shared deterministic software and its candidates

One folder, `analysis_agent_def/shared_resources/agent_analysis_r/`, holds the software the analyses and audits call without judgment (ARC-SW01); the contract's `shared_software.md` owns its interface.

- **Owns.** `agent_analysis_r`, the R package `agentanalysis`: the code, its tests, its validation records (`validation/`, one per check, tied to the source file's checksum), and a changelog. It is a source folder of that repository and cuts no versions of its own.
- **Does not own.** Judgment of any kind; the auditors' verification helpers, which stay theirs so that the verification path and the production path share nothing under check; the job system, the images and the guard, which are infrastructure. Nothing in Python or shell: both sibling libraries are retired, and work in another language goes to an established package or to the project that needs it (ARC-SW31).
- **Inputs.** Candidates from the determinization review (below); validation records from the auditors and the Meta-Agent.
- **Outputs.** The package as the `agent_r` image installs it, which the image version a project pins pins with it; the `software` entries in artifact manifests.
- **Consumers.** Analysis agents; auditors, for what is not under audit and for citing validation records (`validated_implementation`); the Reproducibility Audit, which compares manifests with the lock.
- **Steward.** The Meta-Agent: determinization review, admission, code, records, and the version an image release installs. Not an agent of its own until the work justifies one.
- **Compatibility.** Dependencies come from the image that installs the package; a new dependency and a new package version are both an image release.

### Candidates, from the determinization review

Nothing has been promoted yet; the repositories are seeded with their layout, a version function each, and their tests. The candidates, in the order they should go:

- `workspace/scripts/lib/contract.R` (319 lines, sourced by 12 scripts): `write_artifact()` and `write_figure()` write the directory, README, `manifest.yaml`, checksums, `environment` and `software` blocks; `read_artifact()` verifies the checksum on read; `environment_info()` and `software_list()` capture provenance. It is the contract's artifact and figure I/O in R form, and it already sits at the "reusable candidate" stage of the maturity path.
- The number formatting inside that writer is the first fault it has shown that every
  project would inherit: since writing at 15 significant digits it writes a whole number
  with a decimal point, so a declared seed reads `20260914.0` and `n_pcs` reads `50.0`
  (the rationale auditor). The Brudno analysis agent fixes its own copy; the
  second project to need the same fix is what makes this shared.
- `workspace/scripts/validate_manifests.py`: recomputes output checksums and validates manifests against the pinned schemas inside the analysis image, with a Draft 7 fallback because the image ships jsonschema 3.2.0.

- The per-kind checks in the audit contract's table are deterministic and the same for every project. They now live in the transformation auditor's `lib/audit_helpers.R` as one `audit_step_<kind>()` function per kind (standardize, log, normalize, filter, downsample, scale, aggregate, classify), taking the declared `axis` and `parameters`; the agent chooses tolerances and samples and writes the result. `score`, `correct`, and `model` have no general function because their invariants depend on the method; the agent writes those per subject. When a second auditor needs the same functions, they become a shared R package.

Two constraints the Hess project's fingerprint guard established for whatever
`agent_analysis_r` takes. **A shared helper is never reached by sourcing it from a
file whose checksum every artifact's provenance records**: adding one `source()` line to
`contract.R` would have marked all 28 artifacts' code as changed and forced reruns over
18.87 GB of inputs for nothing. A script loads a helper beside `contract.R` and lists it in
its own `sourced_paths`, which is how a helper reaches `generated_by.code`; the package
itself will be reached with `library()`, which changes no file's checksum at all. And
**the package offers one entry point that writes an object and records its manifest
together** (object in, file and manifest out) because the two-call shape (check, then
write) lets a script write an object without the check by forgetting the first call.

`contract.R` is the first thing `agent_analysis_r` should take: every project needs artifact and figure I/O in R, and it already records the `software` block a shared function must appear in. Its validation record compares the manifests it writes with the contract's validators and with the manifests Brudno has produced. The contract's own `validate_yaml.py` remains the reference validator, and the auditors keep reading manifests with their own code.

- Numbers quoted in project prose against the current tables. Over four passes of the analysis loop the Rationale Audit found, each pass anew, that `docs/DECISIONS.md`, a slide, or a README limitation quoted a value from an earlier run of the chain (1.79 where the table gives 1.83). Every rerun shifts values a little, and every place that restates a value by hand drifts. The check is deterministic: a value in prose either equals a value in the artifact's tables it names or is marked as a previous chain's, as the project's `DECISIONS.md` preamble already requires. A validator in the contract's `tools/` (or the project's own) that reads the marked quotations and compares them is the next step; the Rationale Audit no longer asks this.
- A claim's `stated_in` entries name a section that states the claim with its numbers, not one that only poses the question. The Rationale Audit raised it for three claims in the loop's fourth pass. It is a rule about the claims file and the READMEs, checkable by a program with the claim's numbers in hand; it belongs in the contract's claims validator.
- Four auditors now carry the same `tools/validate_result.py` (schema plus the contract's rules: `method` on every check, `same_implementation` never PASS, `upstream` on a figure result, `cause` on every non-PASS check) and two carry a Python result writer with the same `check()`, `write()`, and superseded logic. Both enforce contract rules, so they belong in the contract's `tools/`, versioned with the rules they enforce; the next contract release should take them and the auditors should call `/contract/tools/...`.
- Four auditors carry a result writer of one shape (`rationale_result.py`, `figure_result.py`, `statistics_result.py`, and the `Result` half of the transformation helpers): the audit-result document, the three-statement check, the worst-status roll-up, the same-audit-or-archive rule on write. What differs per auditor is only how the subject is identified. One `Result` class with a subject-identity hook would replace the four; the validator above goes with it. There is no Python library to put it in (ARC-SW31), so where it goes is the first question this candidate raises.

## 7.1 Shared infrastructure: the job broker

The job system is validated shared software, not an agent. Its code is released (`repo/` to `versions/vX.Y.Z/`, the release is the user's), because the code decides what a job may touch; no project lock pins it.

- **Owns.** The registry, `agents.yaml` and `site.yaml`, the one authority for what a job or unattended session of each agent may touch (image, binds, modes, kinds of job); `tuning/policy.yaml`, the one statement of the batch rules; `broker.py` on the host and `broker.sbatch`, the self-renewing Slurm job that keeps it running on the current release; `jobs.py`, the client every agent with a spool binds at `/jobs`; `tools/release.sh`, the user's release step; `tools/session.py`, which asks for an unattended session of an agent, against the real project or a named copy, with the usual or a named Claude home; `tools/report.py`, requested against used per agent and kind; `tools/loop.py`, the analysis loop, and `tools/trust_loop.py`, the trust loop (a scoped held-out Loki run, the audits of the copy with fresh homes, Heimdall's score); the Git mirror (`mirror.yaml`, fetched without force into a directory no container binds).
- **Does not own.** What any job computes; the agents' scripts; whether a result is right.
- **Inputs.** Job and session requests in `spool/<agent>/`, which say what to run and never how, and which may declare that they wait for other requests, that agent's own or another agent's; endorsements in `control/<agent>/`, which only the Meta-Agent and the loop drivers write; the tuning.
- **Outputs.** `status.yaml` and logs beside each request; the context and the submitted script under `state/`; the heartbeat each spool carries.
- **Consumers.** The analysis agent (chain steps, `r_step`), the Transformation Fidelity audit (one `audit_subject` job per subject), the Reproducibility Audit when it exists (`rerun`); the Meta-Agent's state (spool, registry membership, heartbeat, jobs by state).
- **Who edits what.** The Resource Audit edits `tuning/` (section 4), the only part of the job system it binds read-write. The Resource Audit also commits `tuning/`. The Meta-Agent commits its changes in `proposed/`, writes `spool/` and `control/`, and sees the rest of the job system read-only; the user releases, which moves `proposed/` into `repo/` and `versions/`.

## 7.2 Shared infrastructure: the tool store

`system/tools/` holds the established tools a project's canonical scripts run directly. It is not an agent and not software this collection writes: each entry is an upstream release, fetched or built by a recipe. Each tool is its own versioned resource, its recipes in its own folder and its builds under `<tool>/versions/<version>/`, for the reason every other shared resource is split that way. It is closed: a tool a project newly needs is run by the workflow layer, in the container that layer fetches (`ARC-CS13`, `ARC-CS14`), and the store keeps what a canonical script already runs.

- **Owns.** One immutable directory per tool version, each with a `BUILD.yaml` recording the source, the checksum of every file an analysis executes, the date, who asked, and the project and step that needed it; one recipe repository per tool; the generated `index.tsv`.
- **Does not own.** Language packages that compile against the interpreter an image ships, which stay in the image (ARC-CS11); tools only the workflow layer runs, which arrive with the container of the process that runs them (ARC-CS07); anything a project produced. A language package that compiles nothing is released here as its own versioned resource (ARC-CS16, ARC-CS17), and binfotron is the one that is: its maintainer writes those version directories and nothing else in the store.
- **Inputs.** None while the store is closed. A new tool enters only on the user's decision that a step cannot be expressed as a workflow process (`ARC-CS15`), and then as a request naming the tool, the version, the project and the step.
- **Outputs.** A version directory a lock can name, bound read-only at its own host path so one path in a script resolves in all four of its runs.
- **Consumers.** The analysis agent; the audit agents that rerun or recompute a step, the reproducibility clone included; a host shell or an interactive RStudio session running the same script.
- **Compatibility.** A compiled tool is valid in the image it was built in or one sharing its base, and `BUILD.yaml` records which; a jar or a published static binary avoids the coupling and is preferred where one exists.
- **Who edits what.** The Meta-Agent decides what enters the store, writes the recipes, and generates the index with `tools/tool_index.py` in its own repository, where the tests live. A build that needs a compiler runs on the host inside the image that will run the tool, which is the user's step. A project's lock names the versions it uses (`tools` in the lock, contract 0.1.49); removal needs the evidence ARC-LK19 to ARC-LK21 require.

## 8. Open design questions


Operational problems (a pin without a worktree, an unbuilt image, a broken link, an
uncommitted setup, an auditor run at an old revision, an open inbox or outbox item)
are the Findings list of `system_state.md`, not this section. What remains here is
what no generator can read:

- The cross-project rules (worktree removal, skill promotion, shared tools and images) are written for any number of projects and have been exercised on few. `docs/projects.yaml` is the list every one of them reads; `tools/pins.py` is the removal check, and it counts a version named in a run command as well as in a lock.
- The Transformation Fidelity audit's verification code sources its helpers by container path (`/workspace/lib/...`); the contract states the rule (v0.1.39, `audit_contract.md`, "Audit subtree layout"), and the auditor's installer is an inbox item.
