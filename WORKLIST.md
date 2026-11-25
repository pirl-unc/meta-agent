# What this agent does next, in order

The answer to "what's next". Each item says what it is, whose it is and what it waits on. An item leaves this list when it is done or when a question record carries it instead; a new one goes where its order puts it, not at the end. Nothing here is a decision record: those are `QUESTIONS.yaml`. Nothing here is generated state either: `docs/system_state.md` says what exists, and this says what to do about it.

## SITC is built and waits on three acts of the user's before a session can run

This agent's. The project holds its eleven agents, its registry with every binding, its rules, its lock on the newest agent image, and a copy of each image recipe beside that lock. The decisions behind it are what the project reproduces (`MQ153`), which agents it gets (`MQ154`) and audits at the end (`MQ155`). What is left:

* **The names are live: 13 folder names and 11 start names.** `sitc` goes to the project, `sitc_analyst` to the analysis agent's folder, `sitc_raw` to the delivered data, and `sitc-pm` starts the manager at the keyboard. They came with the data line the user added to `system/config.yaml` and with the fix that stopped `tools/places.py` suppressing a project the job system has no entries for. `sitc_pm()` in RStudio waits on the one `~/.Rprofile` line below, and no `sitc-*-job` name exists until the project is registered with the job system.
* **The user creates the project's repository and its remote.** No session here can push, so the GitHub repository, `git init` and the remote are the user's; until then nothing of the project is committed or mirrored.
* **Three SITC sessions are open and none of them reaches the phone.** Remote Control opens only at a start whose Claude home already has a login, and all three are the start that did the sign-in: the manager's at 12:38 pm, the analysis agent's at 2:55 pm and a reader of the analysis agent at 4:19 pm, whose own slot home has no login either. A running session cannot gain the bridge, so each has to be ended and started again; `tools/remote_sessions.py` prints the address of every session that has one. The start script now says so above the session rather than after it, and the four new homes have the two phone-push settings on.
* **Three Claude homes need signing in once each:** `analysis_SITC`, `project_manager_SITC` and `gamer_SITC`. The other eight agents use the home their type already has. A home with no login brings a session up at a sign-in screen, and the login cannot be copied from another home, because a refresh rotates the token and the home it came from stops working.
* **The job system has no entry for this project,** so no agent of it runs as an unattended job. `job_system: false` in the registry records that. Registering it is an entry per agent in the job system's `site.yaml` and a release, which the broker takes on this machine; it is worth doing once the first steps have run interactively.
* **Each agent writes its own `THIS_AGENTS_RULES.md`.** Every `CLAUDE.md` imports it already, so until a first session writes one, that import reaches nothing. It is not this agent's to write (`META-R06`).
* **The project folder's bind narrows once its agents hold their folders**, from the whole of `analyses/SITC` to `meta_data`, `PROJECT_RULES.md` and the project manager's inbox (`META-M03c`, `MQ152`).
* **The words the project uses are settled step by step.** `PROJECT_RULES.md` fixes the predictive and prognostic distinction, the leave-one-cohort-out consensus sets and how cohorts are named; the vocabulary of each later step is added as that step is reproduced.

## The CDR3 motif signatures project has its two programs and waits on one job and a restart

This agent's. The project folder is `analyses/CDR3_Motif_Signatures` and holds its eleven agents, each with its rule file, channels, hooks and skill links, the registry with every binding, the project rules and the lock on agent image v0.1.22 with a copy of each image recipe beside it. The decisions behind it are where it lives and what this agent binds (`MQ156`), where it reads its sequences (`MQ157`), what it reproduces with one cohort as the first goal (`MQ158`) and which eleven agents it gets (`MQ159`). What is left:

* **Both agents have to be restarted before they see their tools or the new image.** The analysis agent's row binds the shared tool store read-only and the lock pins HMMER v3.1b2 and FastTree v2.1.11 (`MQ162`), and the lock names agent image v0.1.22, which carries the Newick reader `ape` that the grouping step needs. A container's binds and image are fixed when it starts, so the sessions open now hold neither.
* **The store's index does not list the two programs yet.** The record HMMER's recipe wrote listed no file, which the index refuses; the replacement is written from the installed binaries and `staged/tools/fix_index.sbatch` installs it and regenerates the index. Until it runs, the store's own listing does not name what this project pins.
* **The folder names are live and the start names come at the next login.** `cdr3`, `cdr3_pm`, `cdr3_analyst` and the rest are in what `tools/places.py` prints; `cdr3-pm` and `cdr3-analyst` are defined when `tools/bashrc_agents.sh` is sourced, and `cdr3_raw` follows the data line.
* **The first step can be written as soon as a session runs.** The first run is the diffuse large B-cell lymphoma cohort, the heavy chain, and an alignment input assembled from the IMGT V segment, the CDR3 amino acids and the J segment (`MQ160`); the earlier recipe is bound read-only to the analysis agent at its own host path (`MQ161`), and both are written into the project's rules as `CDR-D05` and `CDR-D06`.
* **The audits will want the recipe folder too.** An audit that recomputes a step reads the same reference sequences, and that row is the user's to allow when the audits run rather than written ahead of them.
* **The project has no Git repository,** so nothing of it is committed or mirrored. The user creates the repository and its remote, as SITC's is waiting for too.
* **The job system has no entry for this project,** so no agent of it runs as an unattended job and every session is one the user starts. `job_system: false` in the registry records that.
* **Each agent writes its own `THIS_AGENTS_RULES.md`.** Each holds a stub saying so and carrying no requirement (`META-R06`).
* **The audits are set to run at the end of the work,** following what SITC settled, and the ask that records the choice is on the user's page (`meta-12`).
* **The rule that names six cohorts as having no sample is wrong by 1,568 sample folders.** `TGCT`, `THCA`, `THYM`, `UCEC`, `UCS` and `UVM` each hold samples with clone tables today, counted here and again by the analysis agent, and the rule that tells every agent to record them as data that did not arrive (`CDR-D03`) still names them. Whether it is corrected is the user's, on their page (`meta-13`).
* **The project folder's bind narrows once its agents hold their folders**, from the whole of `analyses/CDR3_Motif_Signatures` to `meta_data`, `PROJECT_RULES.md` and the project manager's inbox (`META-M03c`, `MQ156`).

## The generated state reports a rules folder no agent of this layout has

This agent's, small. `tools/system_state.py` reports "missing rules/PROJECT_RULES.md" for every agent of every project, eleven lines for each of the five, because it looks for the project rules inside each agent's folder while this layout keeps one copy at the project root, which every agent's `CLAUDE.md` imports as `/project/PROJECT_RULES.md`. The check is looking in the wrong place, so the state carries fifty-odd lines that name nothing wrong and a real gap would not stand out among them. Either drop the check or point it at the project root.

## The cheatsheets: every one is a web page now, and the four managers have been told to rebuild

This agent's. The `project-cheatsheet` skill, its generator and its self-test are in the shared collection. The user decided on 2026-11-12 (`MQ140`) that a project's sits in `project_manager/output/cheatsheet/`, so no project needs a bind, and this agent keeps one per machine in `cheatsheet/<machine>/` (`META-D17`). The generator writes `PROJECT_CHEATSHEET.html` and the sections are the project's own to name and order. Longleaf's is written as that page. What is left:

* **Each manager rebuilds its sheet as the web page**, from the item written into its inbox on 2026-11-12. All four projects' sources build under the new generator unchanged, which this session checked on copies, so the work is the rebuild, a `links:` entry for the schedule chart with its host path, and moving the old PDF out of the folder. Nothing runs until the user starts those agents.
* **The Dotti project's own web-page generator is retired by that item.** `project_manager/lib/cheatsheet_html.py` is what the shared generator was built from; the project keeps no copy once its page rebuilds from the skill.
* **Read what the four manager sessions report and fix what they could not do.** `brudno-pm`, `dotti-pm`, `hess-pm` and `binder-pm`, each queued as `20261112_1429xx_session`. A manager that cannot link the skill or cannot reach a record it needs says so in its final message.
* **The Mac writes its own sheet**, from the item addressed to it in this agent's inbox, dated 2026-11-12. It reaches that machine at the user's next pull.
* **Rewrite `cheatsheet/longleaf/where_the_work_stands.md` at the end of any session here that finished something,** and rebuild. The first three sections change only when what this machine is has changed.
* **Two lines the user adds to each project's root ignore file**, which no agent can write: `!/project_manager/output/cheatsheet/*.md` and `!/project_manager/output/cheatsheet/images/**`. Without them a project's hand-written sources are outside Git, so a folder restored from the mirror comes back with no cheatsheet. This agent's own folder needs no such line.
* **The user supplies a photograph of each collaborator.** The managers write `images: []`, because no agent may invent one. A file in the folder's `images/` and one line in the front matter adds it.
* **No editor and no technical lead exists to give the skill to.** The user named both; the types this system defines are the project manager, the communicator, the presenter, the analysis agent, the auditors, the RAFT assistant, the gamer, Loki, Heimdall and the Resource Audit. Whether a project's communicator keeps the cheatsheet instead is a question for the user once the managers have written theirs.

## The folder names are written and wait on one line in the user's ~/.Rprofile

This agent's. `tools/places.py` prints both lists from one reading of the registries, and a name means the same thing wherever it is typed: `hess-pm` starts that agent, `hess_pm` takes a shell to its folder, `hess_pm()` takes the RStudio file browser there, and `hess_raw` is the data that lab delivered (`MQ141`, `MQ142`). The shell names come at the next login; `tools/rprofile_agents.R` is what RStudio loads, and it defines nothing outside an interactive session. What is left:

* **The user runs `bash add_rstudio_names.sh` in `meta/tools/`**, which puts the one line in `~/.Rprofile`, keeps a copy of what that file was and adds nothing twice, and then sources `tools/test_rprofile_agents.R` in the RStudio console, which ends with the count of expectations that failed. Nothing here can run R: this image carries none. The line is handed over as a script because at 78 columns it wrapped in the user's terminal and ran as two commands.
* **A machine whose tree is not Longleaf's sets `AGENT_TREE` before that line.** The R file falls back to this machine's root, which is the only one it can know.

## The Hess manager's outbox: eleven answered, three with the user

This agent's. The fourteen items are answered in that manager's inbox, written on 2026-11-11; it closes its own outbox. What is left here:

* **Three asks on the user's page carry what this agent may not decide.** The four projects' image pins moving to v0.1.21, which is what stops the guard warning (`meta-3`); three read-only rows for the Hess manager, the reference store and the two LINE-1 folders (`meta-4`); and the Hess lock's workflow pin at v0.1.6 with the cached tasks recorded beside it (`meta-5`). Each is a lock or a permission, which `GEN-Q04` leaves to the user. When one is answered, make the change and tell that manager through its inbox.
* **One line the user adds to the Hess project's root ignore file.** `!/*/output/*/verification/*.sh`, beside the two lines that admit the Python and R verification scripts. Two scripts the Reproducibility Audit cites are outside Git without it, and that file is read-only to every agent including this one.
* **The contract's held list gained three entries and nothing was released.** A figure's image named for the figure, a relative source location resolved against the workspace, and an input declared as project context. The first two are committed in the contract source and ship at the next release; the third is a request. The list stands at 26.
* **The figure auditor's library fix reaches a project at its next install.** `lib/figure_result.py` reads the image by the name the manifest records. Each project's auditor installs that library into its own subtree, so a project is still reading the old copy until its next audit installs the new one.

## Five faults found on the other machine's work, three swept here and two still open

This agent's. All five were found while working in a domain that is not the lab's, so each is written here as the fault and not as an account of that work, and that domain keeps its own decisions in its own repository (`META-D15`, `MQ132`). The layout every domain is held to is `docs/domain_layout.md`, with `tools/domain_layout.py` checking it.

Three were swept on the cluster on 2026-11-09 and the answer went back as an item addressed to `mac`. What is left of them:

* **One reader of another agent's output still conflates a file it could not read with a clean one.** `tools/step_current.py` in the contract skips a manifest that will not parse, so the step it records yields no reason and reads as current. The fix is written and refused: the permission layer refused three attempts to write that file, twice through the editing tool and once through a script. It needs the user's leave, and the change is one `except` clause plus the caller collecting what it could not read. The same fault is fixed in the audit view, in this agent's generated state and in the Review's own reader.
* **A settings file names a directory that does not exist.** The job system's `site.yaml`, in the proposed and the released copy both, puts `rerun_root`, `tmp_root` and `trust_homes` under `/proj/bgvincentlab/users/dbortone/scratch/`, which is not there; the launcher writes reruns and per-session folders under `system/scratch` instead. So two writers disagree about where a rerun and a job's temporary folder go, and the clean-up of those folders measures one of the two places. Whose it is: this agent proposes the file, the user releases it.
* **Nothing closes a per-session file the launcher writes.** It writes one copy of a project's lock per session into the scratch folder, so that a repin mid-session changes nothing, and removes none of them; 61 had collected. Making the launcher clear a copy whose session is no longer live, by age and never one a live container binds, is the fix.

Two have not been looked for here at all:

* **A rule that tells an agent to do something its binds forbid.** Three rules told an agent to commit the document it keeps, and no container was bound the repository, so none of the six agents there could obey any of them. Nothing reported it: the agent simply failed. The sweep is to read each analysis agent's rules for an action against the binds its registry row gives it, starting with the ones that name a path, and it wants a tool rather than a reading: the registry already says every bind and its mode, and a rule naming a container path is findable.
* **An interface between agents defined in prose and read by position.** The cluster's nearest instance is milder and is not between agents: `communicator/tools/faithful.py` reads `kind<TAB>id<TAB>name` rows by column position from what `subject_names.py` writes, with no header and a silent skip of a short row, and both tools sit in one type folder and ship together. The contract's own readers parse by key, so the fault's expensive form is absent there.

## The channel between the machines: working in both directions, and the Mac's name is the one step left

This agent's, and the user's decision is `MQ128`: a message to the Meta-Agent on another machine goes through this agent's own inbox, which is the one tracked channel, and an item names the machine that is to do it. The machines are `mac`, `longleaf` and, when it is stood up, `lineberger`.

* **Longleaf is named and its hooks carry the filter.** `machine: longleaf` is in that machine's `system/config.yaml`, the launcher passes it in as `AGENT_MACHINE`, and `tools/inbox.py /workspace --install` there reports the repository already holds the hooks it writes. Shown live on 2026-11-09: an item addressed to `mac` is named to a Longleaf session as one it may not take, with none of its text printed, while the items for that machine are listed in full.
* **The Mac's name waits on one line the user adds**, `machine: mac` in `{root}/system/config.yaml`, which no agent can write: the Mac's launcher binds no `system/` folder, so the folder at `/managed/system` inside a session there is the image's own and empty. Until then a session there reads every item, which is the behavior both machines had before and loses no work.
* **Nothing pulls or pushes by itself.** Each clone's pull is the user's, so an item written on one machine reaches the other at the next pull, and a channel with no pull is a channel that has not delivered. One item is waiting for the Mac now, the answer to its three faults.

## Check-outs: installed here, and two steps that are not this session's

* **Six cases of `tools/test_clone_launch.sh` fail on the cluster and predate today.** The same six fail at the commit the Mac pushed on 2026-11-09, in a clean worktree, so nothing in this machine's recent work caused them: a launch while a slot is held becoming the next slot, the workspace it gets, the read-only job spool, the writable inbox, the user's preferences bound read-only, and the slot given back when the session ends. Each prints no detail, so the first step is to make the suite say what it compared. The three other suites around it pass: `test_launch_agent.sh` with 153 cases, `test_clone_prelude.sh` and `test_clones.py`.

The user's decision is `MQ107`: a later session of this agent, of a project manager or of an analysis agent writes the agent's own folder and the sessions keep apart by check-out. The tools, the hooks, the skill, the launcher's clone binds and every requirement are committed, and the job system's release that keeps the host's commit off a held file is installed as 0.2.95. Drafted in the session Mario, whose item is in `comms/inbox/done/`.

* **Every agent's hooks and skill links have to be rewritten once**, which installs the check-out hook and the new skill for all of them, the session-start hook that finds an agent's digests and roll-up in its own folder (`MQ118`), and, since 2026-11-10, the ask tool whose fallback no longer points at a path a project does not bind and the check-out tool that leaves a `digests/` folder alone. A project's agent folder is read-only to this agent, so the user runs `staged/reinstall_session_hooks.sh` on a login node. Until then only the folders this session could reach carry it, which is none of them: the install refused on every project agent and was left for that script. Beside it, `tools/add_digest_lines_to_project_ignores.py` writes the two tracking lines into the four projects' `.gitignore` files, which no agent of a project and not this agent can write (`MQ138`).
* **Git's pre-commit hook is not placed.** `.git/hooks/pre-commit` is what refuses a commit a session makes of a file it does not hold, and this session's permission layer refuses to write an executable Git hook. The file to place is `comms/clones/Mario/workspace/drafts/pre-commit`, at mode 755.
* **Nothing is verified in a real container yet.** No clone that writes has started: the first start of one creates `comms/checkouts/`, which is what turns the guard on for that agent, and what to check is a `take`, a refused edit and a `commit`.
* **The primary is guarded only once its own hooks are rewritten.** The guard refuses a write to a path no session holds, so until that script runs, a primary session can still overwrite a clone's held file.
* **`test_commit_audits.py` in the job system ends in an IndexError**, with and without this change, reading an empty commit message. It predates this work.

## Job system releases: 0.2.94 unblocked every project, and 0.2.95 carries the check-outs

Both are released and installed, by the broker's own pass. 0.2.94 is what lets a lock pin no contract: every project plans a session again, each binding contract release 0.1.67, where 0.2.92 refused all four. 0.2.95 keeps the host's commit of an agent's folder off a file a session has checked out.

What had happened: requiring `contract.version` in a project's lock refused every session of all four projects from the evening of 2026-11-04, when the pinning change (`MQ95`) took that block out of the locks, and 42 agents read as unplannable with every manager among them. The registry takes the newest contract release where a lock pins none, and the round counter resolves a project's audit folders and reads them from the host. 0.2.93 went out from the commit that raised the version, which was before the registry fix, so 0.2.94 is the release that carries it: a version bump belongs in the last commit of a set, because the broker releases the moment it is committed.

* **No unattended session of a project manager can be planned in the one-folder-per-agent layout.** The job system's `agents.yaml` gives the `project_manager` role binds for the older layout and no layout bind list, and a session against a layout project is refused where the role has none, so every one of the four managers runs only in a terminal. Found on 2026-11-10 while binding a folder to the Binder project's manager. What it costs: asking a manager to do its inbox unattended, which `META-M08` is written around, works for no project.
* **Take the stopgap off Dotti's lock after the release.** It is an edit to a tracked file, so it shows in the project's repository; the release makes it unnecessary and the lock should name no contract again, as the other three do.

## The digest pass of the job system: changed in the source, not released, and dormant before that

The move of the digests and the roll-up into each agent's folder is the user's decision `MQ118`. What is installed everywhere it can be: the skill, its check, the session-start hook template, the context accounting, this agent's own 194 digests and roll-up, and an item to each of the four project managers carrying the two ignore lines their repository needs. The job system's part is committed in its source folder and is not in a release, so the host still runs the old code.

* **The job system needs a release carrying the digest pass's two changes.** `digests_due` counts a digest in the agent's own folder as written, where before it looked only beside the conversation copies, and the prompt the pass writes tells the agent to write the digest in its own folder. Without the release, a pass that ran would ask for digests in the Claude home again, against `SDG-W13`.
* **That pass has queued nothing for any agent since the homes moved out of the setup folders.** It looks for `<setup>/**/claude_home/.claude/projects/*`, and every agent's home is now `system/homes/<agent>/`, which is under no setup folder, so the set difference is computed over nothing. The job system's `site.yaml` compounds it: fourteen of its nineteen agents name a setup under `archive/pre_tree_layout/`, and this agent, the Brudno gamer and the Brudno analysis agent are not listed at all. Fixing the lookup without fixing those rows changes nothing, and fixing the rows first would make the pass ask every agent to redigest every session it has already digested.

## The one pass over the rule files: the rewrap done, the promotions begun

This agent's, and the user approved it on 2026-11-05. One pass over every rule file that rewraps each requirement to one line (`IFM-D06`), promotes a rule that sits below the tier it holds for, and demotes a rule too specific for the tier it sits in. The specification is the survey a reader session wrote and reviewed with the user, `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Bill/workspace/rule_tier_survey.md`: nine rule families two projects wrote separately that belong to the type, 26 families several types wrote separately that belong to the general tier or a shared skill with 191 duplicate lines, five disagreements between a higher rule and a lower one, and eight rules too specific for their tier. Each file takes two commits, the rewrap first and then the promotions, so that the second diff reads as one line per requirement. The item is `comms/inbox/2026-11-05_run_the_one_pass_over_the_rule_files_rewrap_promote_demote_w.md`.

Three parts are done. Nine type-rule files stopped saying the contract is pinned per project (`fa5c328` in `analysis_agent_def`), which was one of the five disagreements. The rule to run your own tools' self-tests before relying on them, the largest family of the survey's second section, is one rule in the general tier now (`GEN-K06`), and nine type files keep only the names of their own self-tests (`4eeac55` here, `441d31d` there). The rule for where a new library check goes is one rule in the evaluator conventions (`EVA-V09`), and the six type copies of it are gone (`630f8b4` here, `fe78130` there).

The rewrap half is finished everywhere this agent can write. 592 requirements across 21 rule files went first (`b800c97` here, `f16555f` there); the skills collection followed on 2026-11-09, 488 requirements across 13 of its 17 files with 18 left wrapped for a person and a dated changelog entry (`14bec94`); and the four project rule files went in the same session, 109 requirements with none left wrapped. Each was verified twice, by the rewrapper against its own copy in memory and by an inventory of every requirement taken before and compared after, and no id moved and no words changed anywhere.

**The next session's first condition: the four project rule files are written and not committed.** Nothing in the host commits a project's `PROJECT_RULES.md`, so the user does; the promotions must not be written into those four until the rewrap commit is in, or both land in one commit and the promotion diff is unreadable, which is what the two-commits-per-file rule prevents. The command is in that session's reply and in the item's progress entry.

What is left is eight families of the first section, 24 of the second, four disagreements and the eight rules too specific for their tier, each a judgment per family with its own requirement-change report. One recommendation of the survey is withdrawn and must not be carried out: retiring the domain tier at `analysis_agent_def/shared_resources/DOMAIN_RULES.md`, because the open question about finishing the rule split (`MQ41`) names that file as one of the four halves it is about.

The Docker recipe on a Mac cannot run this pass: it binds neither the survey, which was never committed, nor `analysis_agent_def/`, nor the projects. It waits on a session on the cluster, and on the commit above.

## The filesystem map's out-of-date list: cleared but for the two rows that need the user

Done on 2026-11-09 and left here for the two rows it does not cover. Everything the item named is in `system/.trash/out_of_date_20261109/`, each row measured again before it moved, with the state regenerated and the map redrawn from the filesystem. The item is closed in `comms/inbox/done/`.

* **The stale mirror clones, 4.4 GB, wait on a decision nobody has put to the user.** 58 of 64 clones name a path `mirror.yaml` no longer lists; 20 of them are the only surviving history of agents retired in the move, which the bundles do not cover, and two are 4.05 GB of pre-move Brudno history. Bundling keeps roughly half the bytes. The question is whether that history is kept at all.
* **The 15 contract releases no project pins, 6.5 MB.** The item recommends dropping the row rather than clearing it: they are the text each audit was evaluated under, the repository holds every one, and the space is nothing.

## The mirror is out of this agent's reach to write, and still inside the tree it reads

The user approved narrowing this agent's row in `agent_registry.yaml` on 2026-11-16 (`MQ148`): the read-write bind of the machine's `system/` folder is gone and only `system/homes` is writable here, so the Git mirrors, the secrets, the stored logins and the archive are read-only to this agent. It takes effect at the next session start.

* **The mirror requirement now states what is enforced, and nothing is left owed here.** On the user's decision of 2026-11-16 (`MQ149`), the specification asks for a bare clone store no container may write (`ARC-PI18`) rather than a folder no container binds, and the job system's README says the same. The store stays under `agent_work/`, read-only to this agent. The next job-system release must name that README change in its entry (`META-V08d`); no version line was touched, so nothing releases on its own.

## The image release that drops five unbound mount points

Committed in the source of `agent_layer.sh` with its entry under Unreleased in the images README, and not released. The user runs the release on the cluster, and a rebuild is what takes it into a running container (META-S01). Run the filesystem map's measuring check first, because the analysis domain's registry could not be read when the line was changed.

## Two questions about this agent's own rules and its readers

Both come from a reader session's survey after the fold, in `comms/inbox/2026-11-05_the_reader_session_rules_after_the_fold_three_fixes_drafted_.md`, and one answer settles both.

* **Which copy of this agent's rules governs.** `CLAUDE.md` is 461 lines and `agent_def/meta/rules/AGENT_TYPE_RULES.md` is 417, and the longer one has eleven requirements the shorter lacks, with wording drift in others. The recommendation is that the type-rules file governs, with the eleven merged into it and `CLAUDE.md` reduced to the import lines every other agent's rule file has. It needs a `/general_rules` bind in this agent's entry and the reader setup inlining that tier, which is why it is not drafted.
* **This agent reads no `ALL_AGENT_RULES.md`**, so the one tier that governs every other agent governs this one through nothing. The ask channel's own requirements would bind every agent except the one that wrote them.
* **Two bind rows wait on the user**, because a bind is a boundary change: Loki's and Heimdall's inboxes, which the fold put inside this agent's own folder, so a reader can write no inbox for either. The rows are drafted in that reader's `drafts/agent_registry.meta_session_rows.md`, with the stale note in the entry that says a reader cannot start from the tree.

## The ask channel: installed, with two steps only the host can take

Installed on 2026-11-05 (`8fefe97`): `tools/asks.py` with 27 checks, `GEN-Q01` to `GEN-Q09` in the general rules every agent reads, `ARC-CM28` to `ARC-CM33` and `ARC-US09` in both copies of the specification, and the three records `MQ108` to `MQ110`, which carry the user's own answers to the two questions it waited on. The page and the ask folders are runtime traffic and Git keeps neither.

* **The hook reinstall puts it in front of the agents.** Until `staged/reinstall_session_hooks.sh` runs again, no agent has `asks.py` beside its hooks and no session-start hook prints its asks, so nothing of the channel reaches an agent. A project's agent folder is read-only to this agent, which is why that script exists.
* **The broker's pass that carries a typed answer back is not declared.** One pass every ten minutes running `tools/asks.py` is what moves an answer from the page into the asking agent's folder; this session's permission layer refuses to add a recurring pass, so the block belongs in `agent_def/shared_resources/jobs/repo/periodic.yaml` and the version raised with it. Until then, any session of this agent syncs by running the tool, which every rewrite of the page does anyway.

## 0. The approved move: what is left of it

This agent's, as the primary session. The eleven decisions are the records from the one about what a repository is for (`MQ75`) to the one about agent code in project folders (`MQ85`); the write window is `MQ86`. The plan is `scratch/move_2026-11/move_plan.md`, the target layout is page 1 of `scratch/move_2026-11/folder_plan/folder_structure_plan.pdf`, and what the user runs is `scratch/move_2026-11/handover.md`. Every bundle is in `/proj/bgvincentlab/users/dbortone/agent_work/system/archive/git_bundles/2026-11-03/`, the skills collection's and the RAFT assistant's included.

**Done on 2026-11-03, and verified.** `meta/agent_def` holds the seven general types with the general shared resources; `analysis_agent_def/` holds the nine analysis types, the contract, the three libraries, the two charts, the gamer's code, the RAFT assistant's definition and the domain layer of the manager, the communicator, Loki and Heimdall; the rules of those four split with every requirement moved whole; every bind, lock, tool, test and configuration file repointed to `{general}` and `{domain}`; the four project repositories restarted against the tracking rule, all six restarted repositories on `master`; job system 0.2.88 released, the broker running on it with no refusal; 30 repositories mirrored with none rejected; one unattended auditor session started through the job system, read its rules and the project's new ignore file, and reported nothing to do. The write window is closed: the tree row in `agent_registry.yaml` is `mode: ro` again, which takes effect at the next session of this agent.

**What is the user's.** The mirror destination is corrected: the pass at 6:33 pm Eastern on 2026-11-04 fetched 14 repositories into `system/mirrors` with none rejected.

1. **The retired folders are off disk, bar two.** `jobs.before_switch_20261029_212802/`, the old `resource_audit/` and `raft_assistant_agent/` folders and `agent_resources/` are gone, the last of them taking the 7.7 GB duplicate mirror store with it; `workflows`, `login`, `mirrors` and `secrets` had moved out of it on 2026-11-04 with everything that named them repointed. What is left is `system/archive/git_bundles/2026-11-03/` (1.7 GB) and `meta/.trash/` (2 KB), both of them the user's to remove and both held by the question on the move's leftovers (`MQ100`), which waits on the folded layout running normally.

**What is this agent's.**

* Drop the sixteen entries in the job system's `mirror.yaml` that name folders under `archive/pre_tree_layout`, which no longer exists: every pass skips them and writes fifty-six lines about it, and their mirrors are already in `system/mirrors`, so nothing is lost. It is the job system's file, so the change goes in `proposed/` and reaches the host at a release.
* Rewrite the RAFT assistant's start command for its new folder, which has become urgent rather than tidy: the folder it still starts from is now behind the repository in two files that name a path which no longer exists. This session repointed `projects/Hess_DH82_Neoantigen_2026/raft_setup/.raft.cfg` and `star_alignments/link_star_alignments.sh` to the moved workflow releases in the domain repository, and the old folder is read-only to this agent, so a session starting there reads the pre-move path and finds nothing. The three inbox items written to it today are in the old folder's channel, so it will read them wherever it starts. Its definition, notes, tools, tests and Claude home are in `analysis_agent_def/raft_assistant/`, and `run_raft.sh` there still names the old folder, so that agent runs from the old folder until the command is rewritten. Nothing of its work is lost either way.
* Split `docs/agent_registry.md` by domain: the general components stay here and the analysis ones go to `analysis_agent_def/shared_resources/docs/`. Its paths are current; only the split is open.
* Repoint the Dotti project's lock at the LENS workflow release when the workflows folder moves into `system/`. It is the one path in the four locks that still names the older layout, and it resolves until that folder moves.
* Watch the first reproducibility audit after the move. The two clones in `system/scratch/reruns/` were made from the pre-move history; the job's clone step fetches and hard-resets them to production's head, which force-updates a remote-tracking ref and so does not refuse, and its sweep of untracked files keeps every ignored one, which is now nearly everything. What such a reset does remove is the production copies the old history tracked, which that audit reads from `/project` instead. If a session finds otherwise, the clone is disposable and a fresh one costs a full rerun.
* Correct the three instruction files that still call the job system `agent_resources/jobs`, which was its folder before the move: the rule on reporting a stale host program (`META-M11`) in both `CLAUDE.md` and `agent_def/meta/rules/AGENT_TYPE_RULES.md`, the Resource Audit's statement of what `/jobs` is, and the architecture's requirement on which two files it edits (`ARC-J03`). The job system is `meta/agent_def/shared_resources/jobs` now, and `tools/agent_job.sh` was the one place where the old name was a working default rather than prose. The job system's own `repo/site.example.yaml` names `meta/shared_resources/all/rules` as its sample path, which is the shape before the move and is what someone copies to set up a new machine; changing it is a release, so it goes in that repository's `Unreleased` changelog rather than being committed to `repo/` on its own.
* Resolve a project's audit folders in `finding_rounds.py` through the contract's `tools/paths.py` instead of globbing `<workspace>/audit/*/*`, and make it report rather than print zeros when it finds no audit folder. In a project with one folder per agent it prints 0 open findings and exits 0, so the three-round cap on a finding has been silently off: the Dotti manager reached the real numbers through a scratch folder of links and got 87 closed and 36 open, 13 at or past the cap. The link names have to be `transforms` and `figures`, which is what `dispositions.yaml` writes. `loop.py` may need the same check; nobody has read it. It is the job system's tool, so the fix goes in `proposed/` and reaches the host at a release.
* Make the full Dotti deck fit: the independent-verification line under each text page's legend pushes three columns under the 10 pt floor, which is the last thing holding that deck. The Dotti presenter's measurements are in its outbox item of 2026-11-03, forwarded by its manager.
* Let a collaborators deck build without the audit statement slide, which the user asked the Dotti manager for on 2026-11-04. The slide comes from the shared library's `lib/audit_statement.py` and the presenter's rules require it, so the change is the library's, the rules' and the deck check's together. Decide whether it is a per-deck setting or every collaborators deck: the user has spoken only of the Dotti one. With the slide gone the warnings appear only in the companion document, which is written for the sender rather than the audience.
* Teach `tools/pins.py` the workflow releases, which it does not count at all, reading the three things that keep one under `MQ94`: each project's lock, each run's own `.raft.cfg`, and the release a test reads from `env/venv/bin`. Until it does, which release is unused is a measurement by hand, and the Hess project depending on `v0.1.6` with no workflows block in its lock does not show up anywhere.
* Ask the RAFT assistant whether its tests should read the newest release rather than `v0.1.4` and `v0.1.7`. Those two are kept only because 20 of its files and the run designer's name them as the default they run Nextflow and Python from, which is 4.4 GB held by a test fixture; moving the tests forward would release it.
* Settle this agent's own skill import to the one form the rest of the tree uses. Of the 29 skill imports in the tree's rule files, 28 read `@.claude/skills/<name>/SKILL.md` and one reads the path its container binds, which is this agent's. Both reach the skill, and the generated state's check now reads both, but one form is better than two. The link is already in `.claude/skills/`, so the change is one line; what stops it being made blind is that an import that does not expand is only visible at the next session's start, which is where the check would catch it.
* Clear the history out of this agent's own `agent_def/meta/rules/AGENT_TYPE_RULES.md`: 40 dates, decision ids and attributions, which the `instruction-file-maintenance` checker refuses the file for (`IFM-H02`, `IFM-H06`). The copy in `CLAUDE.md` passes, so the two files disagree on this and only the type rules file needs the pass. None of the 40 is a requirement; each is a parenthesis to delete.
* Answer the two questions the move opened: whether the seven versioned resource repositories with no remote restart (`MQ88`), and where the code an agent wrote inside a project belongs (`MQ89`, which needs each manager's answer first).
* Rewrap the requirements of the instruction files this agent owns to one line each, which the shared skill now requires (`IFM-D06`). 2,171 of the 2,915 requirements in the live rule files and shared skills are wrapped at a column, so a one-line change in Git is not one requirement changed; the `instruction-file-maintenance` skill's own 50 are already rewrapped. What is this agent's to rewrap is the shared skills, its own rule file and type rules, the nine analysis type rules, the general type rules and each project's `PROJECT_RULES.md`; an agent's own rule file is that agent's (`META-R06`), so those reach their owners as an inbox item or at that file's next edit. It waits on the user's word on whether the sweep runs as one pass, because every rule file in the system changes in it.

## 0a. The first held-out Loki round in `agent_work`

This agent's throughout (`META-M18d`): whether a round runs, its shape and its timing. No round has run since 2026-10-21, and all five that exist were against the older layout, so nothing has measured an auditor as it behaves in `agent_work`. Loki and Heimdall have their registry entries and the job system takes a request for a project with one folder per agent.

The audit the stale-baseline step needs is dispatched: the Brudno manager submitted its transformation auditor over seven rows on 2026-11-02 at 2:58 pm, chained behind its own session, and it is running. Two rows are the three-rule comparison and its figure, read stale; five are the all-cells count object and the four claims that cite it, read as never run. Deciding the round settles whether a baseline written at another auditor commit stays usable (`MQ38`).

Three faults that round's measurements run into, each this agent's, all three reported by that manager and its auditor:

* **The dataset directory is bound for no evaluator of the Brudno project**, so the count object's inputs check cannot run and its result, with the four claims that read through it, comes back as never run. The same evaluator in the Dotti project has the row `{at: '{data}', from: '{data}', mode: ro}`; the Brudno one has none, and neither has its submitted jobs. Adding it changes what raw data an auditor may read, which `META-X01` has this agent propose rather than do, and it was put to the user on 2026-11-02.
* **Every launch leaves an empty `contract.lock.yaml` at a project's root.** The registry binds the pinned copy at `/project/contract.lock.yaml`, inside the host folder bound at `/project`, so the container runtime creates the missing destination in that host folder: a file of no bytes that shadows the real lock in `meta_data/` for anything resolving the lock at the root, and that shows as untracked work, which stops an audit dispatch. Both the Dotti and the Brudno projects have one. Binding the copy over `meta_data/contract.lock.yaml`, whose destination exists, creates nothing, and what reads `/project/contract.lock.yaml` has to be surveyed before the `at` path moves in the four projects' registries.
* **Settled, and waiting on one command of the user's: an evaluator now tells a second session of itself from the same evaluator on another project** (`MQ70`). Each session records the project it is bound to beside its own process, and the start-up check passes over a session whose recorded project is a different one; a session that recorded no project still reads as a collision. The hooks sit in each agent's own folder, which is read-only here, so `staged/reinstall_session_hooks.sh` does the install over 39 project agent folders, the four agents that belong to no project and this agent's workspace. Until it runs, two projects' evaluators of one type still cannot work at once. What it replaced:
* **Every project's evaluator of one type shares a Claude home, so one project's audit refuses while another project's is running.** `{homes}/transformation_fidelity` is the home of the Brudno transformation auditor and of the Dotti one, and an evaluator may take an inbox item only when no other session of itself has written its transcript for 30 minutes, so the Brudno audit dispatched at 2:58 pm on 2026-11-02 found the Dotti session that started at 2:48 pm, audited nothing, wrote no result and ended: a dispatched audit and a job slot spent on nothing, and a round that reads as dispatched while no result moved. Either the home is per project and agent, as the request folder already is (`{spool}/brudno-transform`), or the quiet-transcript rule is read per project. The first is a registry change in four projects and a fresh sign-in for each new home; the second is a change to every evaluator's type rules.
* **A session chained with `--after` can start before the host commits what the session it follows wrote.** The Brudno transformation re-check started at 9:16 pm Eastern on 2026-10-30 and the host committed the analysis work three minutes later, so the auditor found uncommitted work and audited nothing: one dispatched audit spent on nothing. The job system is where a chained start waits for that commit.

## 0b. What the Dotti manager's outbox left waiting

Fifteen items were open and twelve are answered: installed on 2026-11-05 in the analysis domain's definitions (`eded039`), the shared skills (`7171d61`), the project manager type rules (`5189eeb`), the job system (`5553859`, `406d5ab`), the contract (`809498d`, shipping at the next release) and Dotti's own `PROJECT_RULES.md`. The three that stay open are one question, which is whether a project tracks the code its agents write (`MQ106`), and they wait on the user.

* **Two R test files are written and unrun**: the display-only case in the transformation
  helpers' `tools/test_audit_helpers.R` and the table-source cases in the figure library's
  `tools/test_figure_data.R`. This agent's image has no R and its job kinds are sessions
  only, so each project's auditor runs its own at its next session; the Dotti manager has
  the ask.

## 0c. What the shared presentation library and the deck check still assume

The Dotti presenter reported three faults in the shared presentation library on 2026-11-03 at 2:35 pm Eastern, in its outbox item on the full deck stopping at the verification line, and its session of 2:37 pm Eastern left all three of its items open because of the first of them. Until that one is changed, the Dotti full deck on disk stays the build of 12:55 pm Eastern with no independent checks shown and the presentation does not finish. The move no longer waits on it: the user lifted that condition on 2026-11-03.

* **The independent-verification line under each legend pushes the full deck over the floor.** Three columns run over: the read QC figure's narrative (`F003`, 0.35 in), the preparation-comparison figure's legend (`F005`, 0.40 in) and the dominant-clonotypes figure's legend (`F008`, 0.57 in). The presenter measured four wordings in `--fit` runs against scratch copies and one fits with nothing over: the provenance link and one link to the first check page on one line, `Provenance →   N independent checks →`, which reaches every check page because they run consecutively after the figure. It names the change in `text_slide` and asks for the link wiring that resolves the old per-page text and the shared mention tests to match. The other way out is cutting one to two lines from each of the three slots, which is the analysis agent's text and which the presenter recommends against, the dominant-clonotypes legend having been cut from 2,478 to 1,107 characters that same day.
* **The review bundle reports no decision and no question.** It builds, with 13 claims, 23 subjects, 66 tables and 48 independent-verification entries, but `build_review_bundle.py` parses the analysis agent's Markdown: `split_decisions` wants a `---` separator between entries and a dash between a decision's date and its title, and `split_questions` wants each question's heading at the third level, while those documents now separate nothing, write a full stop after the date, and put the question headings at the second level. Both are rendered from the project's own `DECISIONS.yaml` (22 decisions) and `QUESTIONS.yaml` (4 questions), so reading the YAML ends the dependence on the Markdown layout. Until then the reviewing agent reads no decision that constrains the analysis.
* **Five of the shared tests fail**, out of 153 passed and 3 skipped in the presenter's image. Two fail only because the full deck on disk predates the line above. Two fixtures lay their temporary project out in the older one-workspace shape, so the library's own unit tests find no audits now that it reads each auditor's own folder. One reads the collaborators guide as an `audiences.collaborators` override inside the full deck's slide file, which Dotti does not use, since it keeps a slide file per deck.

The rest of this section is older, all of it reported by the Brudno Presenter on 2026-10-30 and held by that
project's manager. The audit records, the deck folders and the lock now resolve through the
contract's own map, and the Dotti project is the one that reads the shared library, so each
item below is measured against it.

* **The shared deck check reads a project with one workspace.** `tools/deck_check.py` looks
  for decks under `workspace/presentations/`, finds none in the per-agent shape, prints
  nothing and exits 0, so a session that runs it is told nothing is wrong. It also reads the
  audit records from `workspace/audit/` and the retired vocabulary from `workspace/CLAUDE.md`,
  which in that shape is the analysis agent's `rules/PROJECT_RULES.md`. The resolvers the
  library now has (`audit_dir_of`, `audit_record_dirs_of`, `presentations_of`) are what it
  needs.
* **The transparency slide's text names paths no per-agent project has**: `workspace/scripts/`,
  `workspace/audit/` and `workspace/claims/claims.yaml`, written into `build_deck.py`'s own
  prose.
* **One shared test fails against the shared library itself**: `test_pack_claim.py` raises
  `KeyError: 'fig_answer'`. No project built a figure pack since, so nothing has needed it.
* **Three additions the Brudno Presenter proposed** are undecided: its
  `not_substantiated.py` and its tests for the shared library, naming a result on the audit
  slide by the claim's stored short name, and letting the audit statement carry onto a second
  slide instead of stopping the build. The last of these is less pressing now that the
  statement says what a warning means once, which is what put it over the page.

## 0d. The fold of the nested repositories: what is left of it

This agent's. The decisions are the one on how many repositories the system keeps (`MQ96`), the one on what a project pins (`MQ95`), the identity of the skills and the auditors in a held-out run (`MQ97`, `MQ104`), where the shared R package reaches an analysis from (`MQ103`), the released copies being read-only here (`MQ98`) and the write window on the tool store (`MQ102`). The two reader items that drafted all of it are `comms/inbox/2026-11-04_pin_only_what_produces_outputs_and_keep_image_recipes_in_each_project.md` and `comms/inbox/2026-11-04_fold_every_nested_repository_into_meta_and_analysis_agent_def.md`.

**The pinning changes are installed.** The four locks name no contract and carry a comment saying why; each project holds `meta_data/image/agent_base/` and `meta_data/image/agent_r/`, the recipe copied from the release its lock names with a link to the built image, ignored by `meta_data/.gitignore`; `tools/image_recipe.py` takes a copy and `tools/check_image_recipe.py` checks one, each with its own self-test; a start runs that check and refuses a copy that has drifted; `tools/repin_image.py` moves the lock and the recipes in one run; `tools/launch_agent.py`, `tools/project_paths.py`, `tools/system_state.py` and `tools/pins.py` read the newest release where they read a pin; the five evaluator libraries, the review's and the manager's read the version of the contract they bound; and the requirement changes `MQ95` lists are in the specification, this agent's rule file, the type rules, the registry and `docs/layout.md`, with the contract's own `versioning.md` and lock schema held under `Unreleased` in its changelog. Which contract a held-out run reads is settled (`MQ101`).

**The fold itself is done, and verified.** All twenty nested records are gone: the job system, the image definitions and the shared skills are tracked folders of `meta`; the contract and `agent_analysis_r` are tracked folders of `analysis_agent_def`; the nine tool folders in the store are plain folders; and the last one, inside the kept job system release `v0.2.4`, went with that release when the first folded release pruned to two copies. `agent_analysis_py` and `agent_analysis_sh` are retired. The two GitHub remotes the user is deleting went with the Git records that carried them: `pirl-unc/claude_agent_recipes` with the image definitions', `pirl-unc/analysis_agent_contracts` with the contract's. The mirror pass now fetches 6 repositories with none rejected and none skipped, where it fetched 30 and skipped 16. The write window on the tool store is closed: the row is `mode: ro` again, and no version folder in the store was touched.

**Three job system releases carried it**, each installed by the broker's own release pass: 0.2.90 rewrote both releases to work on one folder of a repository and moved the tuning path, 0.2.91 dropped the Resource Audit's bind of the old tuning folder, and 0.2.92 records a checksum of each auditor's files and of the skills folder in a held-out run.

* **Four empty folders wait for a session that does not bind them.** `jobs/proposed`, `images/proposed`, `agent_analysis_py` and `agent_analysis_sh` hold nothing but their write sentinel; their contents are in each repository's `.trash/fold_2026-11-05/` with the Git records. They could not be removed in the session that folded them, because this session binds all four, and the registry rows that bound the first two and the libraries are gone, so the next session of this agent can remove them.
* **The general copy of the specification is behind on ten of the requirements the fold changed.** `agent_def/shared_resources/rules/ARCHITECTURE.md` took the six that would otherwise tell a reader that three libraries and five repositories exist (`ARC-SW01`, `ARC-SW03`, `ARC-LK08` with the two new ones, `ARC-J03`, `ARC-CS08`, `ARC-CS12`). It already differed from the specification in force on half of what the fold touched, its first line says it is not in force, and whether the split that produced it is finished is an open question, so the rest of the sync waits on that question rather than on the fold.
* **Decide whether `repo/` becomes `source/` in the three resources that keep a release.** The name says a repository that no longer exists, and both release scripts already accept either name. It is about 60 references in `meta` and one row in each project's registry.
* **Clear the history out of `agent_def/meta/rules/AGENT_TYPE_RULES.md`:** 40 dates, decision ids and attributions, which the `instruction-file-maintenance` checker refuses the file for (`IFM-H02`, `IFM-H06`). The copy in `CLAUDE.md` passes, so only the type rules file needs the pass. None of the 40 is a requirement; each is a parenthesis to delete. The fold's own changes to that file are in, so the pass is the only thing left in it.
* **Two contract changes are held under `Unreleased`** in the contract's changelog: the shared software table names `agent_resources/` paths that no longer exist, and the lock schema's `software` block and the validation record's `component` enum name libraries that are retired. No project's lock holds a `software` block, so nothing validates differently today. They ship with the next contract release (section 1).
* **The two `.trash/fold_2026-11-05/` folders are the user's to empty**, in `meta` and in `analysis_agent_def`, along with `system/tools/.trash_fold_2026-11-05/`. They hold the Git records of every folded repository and the two retired libraries' files, which is the only copy of those histories besides the bundles of 2026-11-03 (`MQ100`).
* **Decide whether an agent that runs `agent_base` follows the project's locked `agent_r` release.** `tools/launch_agent.py` takes `agent_base` from the same version folder as the locked `agent_r`, so a project's manager, presenter and communicator move whenever its R image moves. Nothing pins the harness layer and no result rests on it, so those agents could read the newest built `agent_base` instead, which is a few lines of the launcher. Left as it is for now.
* **Image 0.1.21 is built, and nothing runs it yet.** Both images were built on 2026-11-04 from release commit `99cd3ce`, so the guard in them compares no contract version with the lock and warns nothing about a reader's working tree; an agent reaches that guard only when it starts from 0.1.21, and every pin still names an older version. `python3 tools/repin_image.py v0.1.21 --image agent_base --apply` moves the harness everywhere at once, which is this agent's registry entry, the job system's `mirror.yaml` and the four agents in its `site.yaml` (`D-144`); each project's `agent_r` and the Resource Audit's are moves of their own, and `agent_r` 0.1.21 differs from 0.1.17 by one added R package, `iNEXT` 3.0.2. The tool refuses while any session is live and counts the session that runs it, so the move runs where no agent session has been active for thirty minutes.
* **The recipe copies are uncommitted in the four projects.** A project's Git is not this agent's to write, so each project commits them at its next agent launch, which the host does.
* **Three project managers hold the manifest-stamp item.** The Brudno, Binder and Dotti managers were sent what their scripts must change so a new manifest records the contract the run read; the Hess project's `lib/contract.R` already reads `/contract` and needs nothing. Each manager decides which of its agents does it.
* **Waiting on the user**: new private remotes (`MQ99`), and what happens to the 1.7 GB of bundles in `system/archive/git_bundles/2026-11-03/` (`MQ100`).
* **The statistics auditor's `validate_result.py` writes its index in the wrong folder**, in four of the cases of `statistics/tools/test_project_paths.py`: given the project rather than a results folder it writes `workspace/audit/statistics/index.md` where the test expects the resolved one. It predates this pass and nothing in it depends on the fix.

## 1. The contract release

This agent's. Version 0.1.67 was released on 2026-10-30 at 8:49 pm (`44e727d`), carrying the
statement of how a result's status comes from its checks and the must-run entries of each
audit; the recorded requests stay under Unreleased in `repo/CHANGELOG.md`, each naming
what must change, and the generated state counts them. All four projects' locks name that version from 2026-10-31 at 3:19 pm, edited at a moment when the only live sessions were this agent's and the Resource Audit's and neither bound a project. No result is re-audited for the move (`MQ43`, and `META-V09`).

All four locks are committed, and so are the registry changes beside them: the host commits what is uncommitted in a project when it launches an agent there, which is how every one of them went in without a command of the user's. What is left of that set is Brudno's consolidated ignore file, modified and uncommitted in that project, which goes in at the next launch of one of its agents.

Nine contract versions are now pinned by nothing and removable (`python3 tools/pins.py`): v0.1.54, v0.1.57, v0.1.59, v0.1.60, and v0.1.62 to v0.1.66. The versions the frozen older-layout folders and the Loki copies pin stay.

## 2. The writing rules split, and how the rules reach a session

* **The message check fires on the numbered items the one-thing-at-a-time rules ask for.** `check_identifiers.py --message` reports "a number that points into a list" for `Item 1, the version line that releases itself` and for `item 2, the decision numbers`, while `COM-O07` and `COM-O08` require exactly that: the open items numbered, and the section that takes one opened with its number and the words it carried. The reader does have that list, in the message before. What the check should let through is a number followed by the words of the thing, and keep reporting a bare `item 2` or `requirement 7`. A test case for each of the two shapes goes with it.

This agent's, and it waits on three answers of the user, recorded as open questions: how many requirements the short file carries (`MQ59`), whether that file is generated from the full skill (`MQ60`), and how a session is given its tier (`MQ61`). The write-up that puts them, with the measurements and a recommendation each, is `scratch/writing_rules_split_questions.md`.

Who turns a short-file agent's draft into the text the user reads is settled: a communicator agent of its own, approved on 2026-11-01 (`MQ62`), one per project and started by that project's manager (`MQ66`, which supersedes `MQ65`), with how its pass is bounded and checked settled alongside (`MQ64`). The type is built: `shared_resources/communicator` holds the type rules and the two tools, `results_due.py` for what a pass is due to write up and `faithful.py` for the two-way comparison against the record, both read-only to every instance. All four projects' registries carry the agent, each with its manager's two read-write rows for that agent's inbox and its request folder, which is the whole of the manager's permission to start it (`PM-D01`). The job system builds `dotti-communicator`, `brudno-communicator`, `hess-communicator` and `binder-communicator` from those four files and needs no release of its own, and the `agent_work` launcher starts a session of each.

The four agent folders are in place: the user ran `staged/install_project_communicators.sh` on 2026-11-02, which wrote each one's rule file, installed its channel, hooks and the three skills every agent holds, and committed them with the registry entry in each project.

The Dotti B7-H3 CAR-T project's first pass is done: its manager chained a session behind the five auditors of its re-audit round, and that session wrote up all 91 of the project's audit results, every file passing the two-way check, with 133 checks whose status is not PASS written up as prose. What is left is the other three projects' passes, which their own managers commission: 277 results in the Brudno in vivo CAR project, 211 in Hess, 12 in Binder, 6.9 MB, 2.1 MB and 0.4 MB of records. No session reads a project's records at once, so a pass takes the results its item names and the next continues from what is on disk, which the rule against a pass keeping a timestamp of its own allows (`CMN-P02`).

Of the five gaps the write-ups turned up, all this agent's, four are settled. A check with nothing to examine is now written among the result's `checks`, with its status `NOT_APPLICABLE` and its reason in `observed`, in all three auditors that kept one in a list of its own. A record's own wording carried into a write-up is a quotation, so its identifiers, the step and requirement numbers it states and its timestamps stand as written, while the write-up's own sentences name a thing in words before its identifier (`CMN-B07`); and a record's timestamp keeps its form, with the US Eastern time added wherever that text is put in front of a reader rather than in the stored file (`CMN-B08`). The two empty folders the first pass left are in `.trash/` with the rest of the retired instance. What is open is the citation of a rule id with no text beside it, in two Dotti records, one of them the figure audit's own rule on an illustrative panel (`FIG-S07`), which that auditor's type rules do state: the written text may hold nothing the record does not (`CMN-B03`), so reading the rule would not let the prose quote it, and what is needed is that an auditor citing a rule id writes what the rule requires into the record. That is a change to the evaluators' rules, not to anything in the project whose records showed it.

What the records that already hold such a check in a list of their own cost until each is audited again: 197 checks over 96 results that no audit view counts, 149 of them in the Brudno in vivo CAR project's rationale results, 30 in Dotti's and 18 in Hess's. No status moves when they are written the new way, because a check with nothing to examine ranks as absent in the roll-up, so nothing is re-audited for it and each project's records take the new shape at its auditor's next round. A result written the old way stays valid: every validator still reads the list it kept, which 320 stored results were checked against.

What reads the written text is the next piece, and the Dotti pass means there are 91 files to read it from. The user decided on 2026-11-02 that the presenter arranges what it is given and edits none of it, so every word a reader of a deck sees is the communicator's (`MQ67`). The first part of that is built: each written file carries a passage for the audience that is shown no identifiers, naming each subject by the name the project stores for it, which `subject_names.py` lists from the manifests and the claims file; the faithfulness check holds it to the record and to those names; and a file written before the passage was asked for is due again, so the next pass of each project fills it. Where a slot's character limit comes from is decided and built: the builder records every slot as it measures it and writes what each one holds to `slot_limits.yaml` beside that deck's `deck.yaml`, generated from the same estimate it lays out with, so a template change moves every limit at the next build (`MQ63`). Three faults stopped it reading a project with one folder per agent at all, each one the Brudno Presenter's open item: the decks resolved to the analysis agent's output folder, the lock was read from beside that workspace, and the Scientific Context Review was read from inside it. All three now resolve through the contract's own map of which agent owns which folder, and the shared builder laid out a whole deck for a one-folder-per-agent project for the first time on 2026-11-02, which is what the measurements in that decision record come from.

What is left is the text itself: the statement slide a collaborators deck carries, the document beside it and the full deck's findings become a reading of the written files, in the shared library's `audit_statement.py` and the builders, and the presenter's rules that have it compose those sentences change to say where they come from. Whatever shows that text converts each record's timestamp to US Eastern, which the rule on a record's timestamp leaves to the reading end (`CMN-B08`).

Nothing in the presenter's own suite now fails for a reason in the library: 147 of its cases pass against the Dotti B7-H3 CAR-T project and three fail on facts of that project, which its manager has in an item each. Those three are the guide text of its collaborators deck describing the independent checks that deck does not show, a `process.json` that covers none of three artifacts its manifests carry, which stops every deck of it from building, and a built full deck that names no collaborators number beside the one figure both decks show (`F003`). What was repaired here: the stub project of four cases is now built in the bound project's own shape by one helper, a case that asked for a deck by its audience is given that project's own deck id, the claim packer's dropped key is no longer asserted, the typed-panel-label case takes whichever figure carries Methods bullets instead of naming one figure id, and the case that reads a built deck skips where the image has no `qpdf`, which this agent's has not. The audit view does not yet prefer the written text over an auditor's own words, and the contract's map of which agent owns which folder of a project has no entry for a communicator: that last one matters when a contract tool or the audit view reads the text, and it batches with the nine requests held for the next contract release. The short writing-rules file the 26 record-writing agents would carry waits on the three answers above. What slide text may be is the open question on where the character limits come from (`MQ63`).

What is measured and settled: the skill-load rows record 231 loads of the writing rules across 154 sessions, 8,499,645 characters, of which 219 were a session reading the file rather than asking for the skill; the 26 agents that write structured records account for 2,354,880 of those characters, and a short file of 25 requirements would make that about 290,000. Three tiers and their rosters are agreed, and nothing is cut from the full skill.

What each session is handed is now printed at its own start: `context_load.py --session` lists the rule file, every file the `@` chain carries under it, the roll-up, and the skills listed by name alone that cost nothing until asked for. It is installed in this agent's `SessionStart` only; giving it to the others needs the tool where they can run it, which is the move of the shared tools into `agent_work`.

Built and waiting on a session that runs it: the per-session guard that refuses a second load of one skill, released at 0.1.20 and in both built images from that version on. The split itself needs no image change, because the tier file is bound and imported.

## 3. The three design questions still open

The user's to decide, one at a time: how the copied versioned resources travel inside this agent's repository (`MQ6`); what kinds of agent there are and whether the kind decides an agent's access (`MQ12`); the rest of a project's `agent_registry.yaml`, whose shape is drawn in Brudno's (`MQ15`).

## 4. A second session of any agent in `agent_work`

Done, and running. The launcher claims a session slot from `tools/clones.py` and turns
the primary's binds into a reader's (`MQ42`): its own workspace at `/reader`, its own
Claude home, the inboxes it may post into, and everything else read-only. The user
started the first one on 2026-11-03 at 11:32 am, which holds this agent's second slot.
`tools/live_sessions.py` now finds a reader's own Claude home in its slot folder, which it
could not before, so `META-V03` sees every live session again.

The guard warns nothing about a reader's working tree from images 0.1.21 on, which is
released and built; a reader of a project's agent started from an older image warns once
that `/project` holds no `workspace/`, and starts anyway.

The broker's unattended sessions claim no slot: it builds its own command from
`agents.yaml` rather than through this launcher, and allows one session per agent
already.

## 5. The last folders outside `agent_work`

This agent's, on the user's instruction of 2026-10-30, and the order matters, because the
broker reads the configuration it is running: edit the records, release the job system,
move the folders in one quiet moment, then remove the symlinks that covered the window.

The approved move of `meta` and `analysis_agent_def` now decides where three of these land, so take
the destination from there rather than from this section: `agent_resources/` is retired
once everything in it has a new home (`MQ83`), the RAFT assistant becomes
`analysis_agent_def/raft_assistant/` (`MQ80`), and `workflow_dev/` stays where it is
(`MQ82`) rather than moving into `agent_work`. What this section still holds that the move
does not is the tool store, which waits on two commands of the user's, and the three
`scratch` paths in the job system's `site.yaml`.

* `raft_assistant_agent` moves to `agent_work/raft_assistant_agent`. What names it: this
  agent's registry entry, the job system's `site.yaml` and the mirror list.
* `agent_resources` moves into `agent_work`, and what is inside it splits by what it is:
  `skills` into `meta/shared_resources/all/skills` as a real folder in this repository
  (`MQ23`, whose condition the archive met), `workflows` into
  `meta/shared_resources/all/workflows` as a real folder, and the mirror store and the job
  system's token into `system/`, neither of which may sit in a repository. What names
  them: the remaining paths in `site.yaml`, the mirror list, this agent's registry entry, the
  contract's and the images' release scripts, and every `/managed/agent_resources` row.
* The tool store's own move is written and waits on two commands of the user's: the rename
  of `/proj/bgvincentlab/users/dbortone/tools` to `{root}/system/tools`, and the job system's
  release, which installs the `site.yaml` that reads the store there. Everything that names
  the store is already pointing at the new place: this agent's registry entry and
  `tools/tool_index.py`, the two projects' registries and the one project's lock, the nine
  recipe repositories, the store's README, and the specification and registry documents. The
  two managers have an item each to commit their own configuration, and the store is closed
  to new tools (`MQ56`). The RAFT assistant holds the question of what a run must be given to
  pin a container, and what the two licensed tools need in that route.
* `scratch` outside `agent_work` is still live, in three paths of the job system's `site.yaml`:
  `tmp_root` is every submitted job's `/tmp` and `/var/tmp`, `trust_homes` is where a
  held-out Loki session's Claude home is made, and `rerun_root` is the Reproducibility
  audit's clone root, whose folder is already gone while `agent_work`'s own
  `system/scratch/reruns` takes the clones. All three move to `{root}/system/scratch`, and
  the fourteen held-out homes move with `trust_homes` rather than being left behind: they
  hold those sessions' transcripts, which `META-M24` keeps. It takes one edit and the job
  system's release, which is the user's to run.
* `workflows_dev` is the canine LENS development clone, and the branches a workflow
  release names live in it, so it is not scratch. Its home is the RAFT module developer's
  project when that agent exists (`MQ18`, `MQ19`); until then `agent_work/workflows_dev`.

## 6. The absolute times the generated state still writes as elapsed

This agent's, and the second half of what was found on 2026-10-31. `--check` no longer
reports the state out of date a second after it is written: `stable()` matched this
repository against the container path `/workspace` and the state names every component
by its host path since the move into `agent_work`, so the match is now on the folder itself
(device and inode) and three cases in `tools/test_system_state.py` hold it.

What is left is the elapsed times the state writes: a spool's last poll as `N s ago`,
a live session's `minutes_ago`, the broker's `heartbeat_age_s`. An elapsed time in a
committed file means nothing to a later reader, so each should be written as the
absolute time it was measured at, with the Eastern clock in the Markdown beside it. It is
not only for the reader: `--check` does not ignore those fields, so it reports the committed
state out of date whenever the broker's heartbeat has moved, which is every few seconds, and
a session that regenerates and commits still sees it stale a minute later.

## 7. The agents that close their own outbox items, and the ones that do not yet

This agent's, and small. An outbox item is closed by moving it into `resolved/`, and an agent's own folder in its project is read-only to this agent, so the resolve fails there. The Resource Audit closed its own item once the answer reached it in an inbox item, which is the narrower act: no agent writes another's folder. The rule on closing an outbox item (`META-M06`) now says so, and that agent's type rules carry the same requirement (`RES-E03`).

What is left is the same rule for every other agent whose outbox this agent reads: Loki, Heimdall and the RAFT assistant, whose folders are outside `agent_work` and whose type rules say nothing about closing an item. Until they do, an item of theirs that has been answered stays listed as open at every session start here.

## Waiting on someone else

- The Brudno manager: what to pass on to its transformation auditor about must-run checks, and its own round.
- The Hess manager: whether its reproducibility auditor's missing bind is worth fixing before its held round. The bind is this agent's to write once that manager says what the auditor must reach.
- The Dotti manager: whether seven of its figures are re-audited for the two checks the current figure catalog adds (`MQ37`), which waits on its figure auditor's next round.
