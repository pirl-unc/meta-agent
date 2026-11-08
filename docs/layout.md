# The layout of `agent_work`: what each folder holds

What is where on a machine that runs this system, and which repository owns it. The decisions behind each point are the records in `QUESTIONS.yaml`; what exists right now is the generated state in `system_state.md`; who owns which component is `agent_registry.md`.

## The top level

```text
agent_work/
├── meta/                        the general repository, cloned on every machine
│   ├── CLAUDE.md  .claude/  comms/      this agent's rules, hooks and channels
│   ├── QUESTIONS.yaml  WORKLIST.md  docs/   the general decisions, the work, the design
│   ├── agent_registry.yaml              the agents that belong to no project, with their binds
│   ├── tools/                           the launcher, the channels, the clones, the state generator
│   └── agent_def/                       the agent types every domain uses
│       ├── shared_resources/
│       │   ├── rules/                   ALL_AGENT_RULES.md and ARCHITECTURE.md: the top rule
│       │   │                            layer and the general half of the specification
│       │   ├── jobs/                    the job system: its source at repo/, its released
│       │   │                            versions, its request folders and its runtime state
│       │   ├── images/                  the image definitions at repo/ and the built images
│       │   └── skills/                  the skills collection, one checkout at repo/
│       ├── meta/                        this agent's own type rules
│       ├── project_manager/             the general rules of each, which a domain's folder of
│       ├── communicator/                the same name refines
│       ├── loki/  heimdall/             the two that test any domain's auditors
│       └── resource_audit/              a specialist defined and working here
├── analysis_agent_def/          the analysis domain's repository, beside the general one
│   ├── shared_resources/
│   │   ├── contracts/                   the Analysis Contract: its source at repo/ and its versions
│   │   ├── agent_analysis_r/            the shared R package, installed into the agent_r image
│   │   ├── workflows/                   the RAFT workflow releases, one versions/<version>/
│   │   │                                each; a project's lock pins the one it calls
│   │   ├── diagrams/                    the two charts of the architecture, each generated
│   │   │                                from its own schedule document
│   │   └── DOMAIN_RULES.md              a layer of the unfinished rule split, not in force
│   ├── analysis/  presenter/  raft_run_designer/  science_context/      the workers
│   ├── statistics/  rationale/  reproducibility/                        the auditors
│   ├── transformation_fidelity/  figure_fidelity/                       the auditors
│   ├── gamer/                           the drill agent's code
│   ├── project_manager/  communicator/  loki/  heimdall/   what this domain adds to each
│   └── raft_assistant/                  a specialist defined and working here; its tools
│                                         are every importer and builder of the lab
│                                         reference store, which that agent writes
├── analyses/                    a plain folder, one repository per project
│   └── Brudno_InVivoCART_2026/  Dotti_B7H3CART_2026/  Hess_DH82_Neoantigen_2026/  Binder_Selection_Model/
├── adversarial_runs/            machine only: Loki's copies and Heimdall's scores
│   └── <project>_<timestamp>/
│       ├── project/                     the mutated copy, every agent's output stripped; the
│       │                                auditors' held-out results are written here
│       ├── truth.yaml  baseline.yaml  snapshot.yaml  MUTATED_COPY.md  mutations/
│       ├── homes/<agent>/               the fresh Claude home each auditor gets for this run
│       └── scores/                      Heimdall's score of each auditor on this run
└── system/                      machine only; never copied, rebuilt on a new machine
    ├── config.yaml                      root, the domain, what lies outside root, each project's
    │                                    data, and how jobs run here
    ├── homes/<agent>/                   each agent's Claude home: its sign-in and its transcripts
    ├── tools/                           the frozen one-tool-per-version store
    ├── mirrors/                         a bare clone of each repository mirror.yaml lists,
    │                                    fetched by the broker so the scripts, rules, claims
    │                                    and manifests survive a wiped folder; no container
    │                                    binds it, and a restore clones the mirror
    ├── archive/                         the git bundles of every restarted repository
    └── scratch/                         reruns and temporary trees, deletable
```

## Which repository owns what

* **`meta/` is general.** Every machine clones it, whatever that machine's domain. Nothing in it names an analysis, a project or this cluster.
* **A domain has one repository of its own.** It holds that domain's agent types whole, and for a type `meta/agent_def/` already defines, a folder of the same name holding only what the domain adds. On this machine that repository is `analysis_agent_def/`; the Mac that writes stories has `story-writer-agent-def/` beside the same clone, with that domain's projects under their own folder, one repository each. What shape they all take, and the check that reports a domain against it, is `domain_layout.md`.
* **A project is its own repository** and tracks only what a rerun cannot reproduce: its `README.md` and `PROJECT_RULES.md`, its `meta_data/` (its agent registry, its lock and a copy of each image recipe it runs), each agent's `THIS_AGENTS_RULES.md`, each agent's `digests/` and `rollup.md`, the analysis agent's scripts, documents, claims, sources and dispositions, and the manager's `SCHEDULE.yaml`. Its own `.gitignore` names them. Everything else stays on disk and out of the history: artifacts, figures, decks, audit records, written text, every agent's `CLAUDE.md`, `.claude/` and `comms/`, the generated chart, and the scratch folders.
* **A shared resource is a source folder of the definition repository that holds it,** tracked there, with its released copies beside that folder and ignored: the job system, the skills and the image definitions under `meta/agent_def/shared_resources/`, the contract, the shared R package and the RAFT workflow releases under `analysis_agent_def/shared_resources/`. The contract, the job system and the images keep a version number and a release step, which exports the one folder from the commit and tags the resource and the version together; the skills collection and the R package cut no versions, the package reaching an analysis through the `agent_r` image. The workflow releases have no source folder here: that folder holds `versions/<version>/` and nothing else, because the pipeline is developed outside `agent_work` and only its releases are kept, and a project pins the one its analysis calls in its lock.
* **`system/` and `adversarial_runs/` belong to the machine** and are in no repository. What each part of `system/` holds, which script or agent reads it, and what fails when it is missing is `setting_up_a_machine.md`, which is also the list a second machine starts from.

## One project, every agent

```text
analyses/<project>/                one Git repository
├── README.md  PROJECT_RULES.md    what the project is, and the rules every agent of it follows
├── meta_data/                     agent_registry.yaml and contract.lock.yaml
│   └── image/<image>/             a copy of the recipe each image was built from, and a
│                                  link to the built image, which is not tracked
├── analysis/                      the analysis agent works here
│   ├── CLAUDE.md                  imports the rule layers and holds nothing else
│   ├── THIS_AGENTS_RULES.md       what the agent writes for itself, read-write
│   ├── output/{scripts,docs,claims,artifacts,figures}/  dispositions.yaml  sources.yaml
│   │   └── data -> <the project's dataset>             a read-only link, inside output/ because
│   │                                                   every canonical script takes the folder
│   │                                                   above scripts/ as its workspace
│   ├── comms/{inbox,outbox,clones}/   its channels
│   ├── digests/  rollup.md            what its past sessions read of themselves, written
│   │                                  at a sleep; the conversations and the transcripts
│   │                                  they point at stay in the agent's Claude home
│   └── scratch/                       deletable
├── project_manager/               THIS_AGENTS_RULES.md, output/SCHEDULE.yaml and its chart
├── rationale/ reproducibility/ transformation_fidelity/ statistics/ figure_fidelity/
│   └── output/                    one result per subject, with its findings and its run log
├── science_context/  presenter/  communicator/  gamer/  raft_run_designer/
└── <each>/                        the same shape: its rules, its channels, its own output/
```

No Claude home is in a project: every home is in `system/homes/`, and a held-out run's are in that run's folder.

## The rule layers

Four, in precedence order, and the more general governs where two disagree:

1. `ALL_AGENT_RULES.md`, in `meta/agent_def/shared_resources/rules/`, for every agent of every domain.
2. `AGENT_TYPE_RULES.md`, in the type's folder, for every agent of that type.
3. `DOMAIN_TYPE_RULES.md`, in the domain's folder of the same name, where the domain refines a type `meta/agent_def/` defines.
4. The project's own: `PROJECT_RULES.md`, which the user and this agent write, and `THIS_AGENTS_RULES.md`, which the agent writes for itself.

An agent's `CLAUDE.md` imports them in that order and holds nothing else. A type the domain defines alone has no third layer, because its `AGENT_TYPE_RULES.md` is already the domain's.

A rule goes in the widest layer where it stays true after a copy: true for every domain is layer 1, for every project of this domain layer 2 or 3, for this project alone layer 4. A statement true only of this machine is not a rule; it is a setting in `system/config.yaml`.

## The binds

Every agent follows one pattern: the project read-only, its own folder in the project read-write, its rules read-only above it, its type's shared code read-only beside it. Nothing is bound twice, so an agent sees its own code at one path with one mode, and no agent but this one binds a definition repository itself or any type folder but its own.

The rows themselves are written out per agent, in the project's own `agent_registry.yaml` for an agent of a project and in `meta/agent_registry.yaml` for an agent that belongs to none. Those two files are the authority; this page does not copy them. Each row's `from` is written with names the launcher fills: `{general}` is `meta/agent_def`, `{domain}` is the definition repository of the domain the project names, and the rest are listed in each registry's own header.

## The facts the design rests on

* The host is the only committer. No container holds a project's `.git`, so the binds are the whole write boundary, and the job system's `commit_audits.py` commits each agent's one read-write folder from the host, skipping any agent with a running job or a fresh session file.
* The reproducibility auditor clones the project and resets the clone to production's HEAD, and `git log --all` in that clone reads one branch as easily as another. So nothing is hidden by a branch, and no record of Loki's or Heimdall's is ever tracked by a project.
* A `git worktree` records the absolute path it was made at, and each container sees the same working tree at a different path, so a worktree made inside a container breaks when Git runs on it from the host.
* A record states what was read at the time and is never rewritten. Renaming a folder Git tracks reaches recorded paths, which is why a layout change is a copy or a restart rather than a rename.
* The skills collection is not versioned and no project pins it (`ARC-SK03`); every agent binds the one checkout at `skills/repo`.
* The broker runs Slurm only: it calls `sbatch`, `squeue`, `sacct` and `scancel`, and refuses to start without them.
* `agent_r.def` starts from a lab image at a host path, so on another machine the R image builds nothing until that base is at a path that machine holds.
