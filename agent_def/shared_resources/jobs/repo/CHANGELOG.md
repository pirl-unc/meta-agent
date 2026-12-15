# Changelog

One entry per released version, naming every file that changed in it, so that the reading `META-V08d` asks for before a version line is committed has something to read against. Versions before 0.2.100 are in the commits that touched this folder and in the `jobs-v*` tags; nothing is reconstructed here.

A change held back from a release goes under `## Unreleased` as a bolded item naming what must change and the decision that holds it (`META-V08b`, `META-V08c`): committing the change itself here ships it at the next release whatever this file says.

## Unreleased

Nothing held.

## 0.2.117

2026-12-15. One file changed since 0.2.116: `mirror.yaml` gains the PRAD_2026 project's repository, built today (`MQ183`), so the broker mirrors it; a repository not listed is not mirrored and nothing reports the omission.

## 0.2.116

The PRAD_2026 project's agents can run unattended once the project is built: `prad-pm`, `prad-raft` and `prad-analyst` resolve through `prad` the moment its `agent_registry.yaml` exists (the user asked for the project on 2026-12-10, `MQ183`). No tracked file of the job system changed: the release carries the machine's own lists.

- `repo/site.yaml` (untracked, this machine's): `PRAD_2026` under `layout_projects`, and `prad` naming it under `project_aliases`.
- No `mirror.yaml` entry: the project has no Git repository yet. It follows when the user creates the remote, as for SITC and CDR3_Motif_Signatures (the 0.2.115 entry).
- The project's own `meta_data/agent_registry.yaml` does not exist yet; the build session writes it with `job_system: true`, since this entry precedes it.

## 0.2.115

The broker mirrors the SITC and CDR3_Motif_Signatures repositories, which the user created on 2026-12-10 with one commit of each project as built (`MQ181`): the follow-up the 0.2.114 entry promised. No tracked file of the job system changed: the release carries the machine's own lists.

- `repo/site.yaml` (untracked, this machine's): unchanged since 0.2.114.
- `repo/mirror.yaml` (untracked, this machine's): `{root}/analyses/SITC` and `{root}/analyses/CDR3_Motif_Signatures` under `repos`.

## 0.2.114

The SITC and CDR3_Motif_Signatures projects' agents can run unattended: `sitc-pm`, `cdr3-pm` and the other agents of each project's `agent_registry.yaml` are agents of the job system (the user, 2026-12-10, `MQ181`). No tracked file of the job system changed: the release carries the machine's own lists.

- `repo/site.yaml` (untracked, this machine's): `SITC` and `CDR3_Motif_Signatures` under `layout_projects`, and `sitc` and `cdr3` naming them under `project_aliases`.
- No `mirror.yaml` entries: neither project has a Git repository yet, so the broker has nothing of them to mirror. The entries follow when the user creates the repositories, which also has to happen before unattended work there is worth running, because the host cannot commit what an unattended session writes into a folder no repository holds.
- Both projects' own `meta_data/agent_registry.yaml` files (project files, not this repository's) now say `job_system: true`.

## 0.2.113

The Quick_Look project's analysis agent can submit batch jobs, as `quick-analyst` (the user, 2026-12-09, `MQ177`). No tracked file of the job system changed: the release carries the machine's own lists.

- `repo/site.yaml` (untracked, this machine's): `Quick_Look` under `layout_projects`, and `quick` naming it under `project_aliases`.
- `repo/mirror.yaml` (untracked, this machine's): the project's repository, `analyses/Quick_Look`, so the broker mirrors it.

## 0.2.112

A session the broker starts on a batch node can look names up, so it reaches Anthropic and Remote Control. Without the site's bind paths the container's `/etc/resolv.conf` came up empty there and every lookup failed. The change was committed in 1707768 under the bootstrap change's message.

- `repo/broker.py`: the job's container binds the node's `/etc/resolv.conf` and `/etc/hosts` read-only.
- `repo/tests/test_jobs.py`: the expectation that every bind comes from the registry allows those two files.

## 0.2.111

A job that binds the shared tool store is told where it is, so a project's lock can name a pinned tool by its version alone and the contract's resolver finds it.

- `repo/registry.py`: a plan carries `tools`, the store's host path, when one of its binds is the store.
- `repo/broker.py`: the job's container is given `AGENT_TOOLS` with that path.
- `repo/tests/test_agent_registry.py`: three expectations: a plan that binds the store carries its path, the container is given `AGENT_TOOLS`, and an agent that does not bind it is given none.

## 0.2.110

A project's registry row may name the project's further inputs by the names config.yaml gives them, and a folder beside agent_work as `{root}/../name`, which the launcher already filled; site.yaml stops repeating the projects' data and the references folder.

- `repo/registry.py`: a registry row's names include its project's `inputs`, and a filled `{root}/../` path is normalized; a name neither the fixed list nor the project's inputs holds is refused as before.
- `repo/tests/test_agent_registry.py`: three expectations: an input named in a row binds at its own path, a `{root}/../` row is normalized, and an input the project does not have is refused.
- `site.yaml` (installed, not tracked): the projects' `data:` and `inputs:` and `paths.references` come from config.yaml, which 0.2.109's release container binds.

## 0.2.109

site.yaml and mirror.yaml take the work area's location from the machine's system/config.yaml, so moving agent_work is one line there rather than 66 in these two files. Neither 0.2.107 nor 0.2.108 was installed. 0.2.107's release check ran in a container that binds the meta repository alone, so no config.yaml could be read and the registry did not load; 0.2.108 was refused because `broker.py` had an uncommitted change when the broker tried it.

- `repo/sitefile.py`, new: reads site.yaml and fills `{root}` from config.yaml's `root:`, normalizing `{root}/../` for a folder beside agent_work; a project's `data:` and `inputs:` and `paths.references` that site.yaml leaves out are taken from config.yaml. It finds config.yaml under `AGENT_TREE` or `AGENT_WORK_TREE`, or by walking up from site.yaml's folder; where none can be read, root is the folder that holds `meta/agent_def`. A site.yaml with no `{root}` reads as before. The projects' data and the references folder stay written out in site.yaml for this release, because the running release's container cannot read config.yaml; the next release can take them out.
- `repo/registry.py`: the registry and `site_doc` read site.yaml through it.
- `repo/broker.py`: the mirror pass reads `mirror.yaml` through it, so the mirror list writes its repositories and its image as `{root}/...` too.
- `repo/tools/agent_host.sh`: the launcher's four site.yaml readers read through it.
- `repo/tools/finding_rounds.py`: the contract counter reads through it.
- `repo/site.example.yaml`: the header says how a path is written against `{root}`.
- `repo/tools/release_host.sh`: the release container binds `system/config.yaml` read-only at its own path and is given `AGENT_TREE`, so a later release reads the projects' data from it.
- `repo/tests/test_sitefile.py`, new: thirteen expectations, among them that moving `root:` moves every path, that root comes from the layout where no config.yaml can be read, and that `{root}` with neither is refused.
- `repo/tests/test_jobs.py`: the fixture copies `sitefile.py` beside the registry.
- `repo/tests/test_periodic_passes.py`: expects the five passes `periodic.yaml` carries since 0.2.106, `handoff_export` among them.

## 0.2.106

An unattended session survives a registry that binds a single file read-write, and the handoff export runs as a recurring pass.

- `repo/broker.py`: the generated job script now names every read-write file bind to the image's guard through `AGENT_WRITABLE_FILES`, exactly as the launcher does, and its prepare step leaves an existing file alone instead of running `mkdir` over it. Before this, the guard refused every unattended start of an agent whose registry binds such a file, which every project manager's registry has done since the project handoff.md bind of 2026-12-07: all four manager sessions submitted that day failed at the guard. The guard side of the allowance is in image v0.1.21 and later, so an agent whose lock pins an older image still refuses.
- `repo/tests/test_agent_registry.py`: two expectations pin it: the file bind is named to the guard, and the prepare step skips an existing file.
- `repo/periodic.yaml`: the `handoff_export` pass, every quarter hour: it stages each project's non-empty `handoff.md` under the export folder and pushes it to the user's Dropbox once rclone and its `dropbox:` remote exist (the handoff-mirror decision, MQ168 in `meta/QUESTIONS.yaml`).

## 0.2.105

A start whose interactive partition is full goes to another one, and the allocation is the tmux window's own process.

- `repo/tools/agent_host.sh`: the interactive partition gives this user a fixed number of cpus in all, and a start that asks for more than is left is not refused: srun queues, the window sits there, and nothing on the screen says why. The start now counts what that user already holds there, pending requests included, and starts the session on the fallback partition when it does not fit, printing how many cpus are held and where the session went. `interactive_cpu_limit` and `interactive_fallback_partition` in the tuning policy set the number and the partition, defaulting to eight and the policy's batch partition; a fallback equal to the interactive partition leaves every start where it was, and a squeue that refuses is counted as nothing rather than ending the start. The same file also passes the allocation to `tmux new-session` as the window's own process instead of typing it in with `send-keys`: keys sent while that window's login shell is still reading its startup files are read by nothing, which is how three starts of one agent left no trace at all on 2026-11-24, and the window now stays open after the allocation ends so a refusal from Slurm can be read.
- `repo/tests/test_agent_host.sh`: four cases for the partition, that a session which does not fit starts on the fallback and says what is held, and that one which fits stays; the window cases now read the allocation on the `new-session` line and hold that nothing is typed into the window; a stand-in for squeue answers the cpu question alone.

## 0.2.104

The release pass runs even when the registry does not load, and an image release reads the definitions where the fold left them.

- `repo/broker.py`: a registry that cannot be read used to end the pass before the step that installs a new version, so the reader that refuses the registry could not be replaced by the broker that reads it: submissions stopped for every agent until someone ran the release by hand. The release now runs in that branch too, under the same guard that keeps a release problem from stopping the jobs.
- `repo/tools/images_release.sh`, `repo/tools/images_release_host.sh`: an image release refused every image folder on this machine. Both scripts looked for the definitions under `source/` or `repo/`, and the fold of the nested repositories left them in the images folder itself with `VERSION` beside them, so `bash release` stopped at "no image definitions" and no image version could be cut at all. Each now takes that folder as the source where it holds a `VERSION`, and the export is what Git tracks there, so `versions/`, `proposed/`, the `release` symlink and the built images stay out of the released copy as before.
- `repo/tests/test_images_release.py`: a second scenario releases from the flat folder, from a repository ignoring what the machine ignores, and holds four statements: the release succeeds, the copy carries the definitions, the tag names the resource and the version, and the untracked `versions/` is not in the copy.
- `repo/README.md`: the mirror store is stated as a directory no container may write, rather than one no container binds, which is what the bind that narrowed on 2026-11-24 left true.

## 0.2.103

An agent bind marked optional, which the launcher has always taken, no longer refuses the whole registry.

- `repo/registry.py`: a row of an agent's own registry may say `optional`, and the plan leaves that row out when its source is not there, which is what `launch_agent.py` does with the same row. Until now the reader took only `at`, `from`, `mode` and `jobs`, so one such row in one project's registry refused every registry this reader loads: no session of any agent could be asked for, on a machine where four were waiting on their inboxes, and the message named the row without saying that the key is the fault. The registry every machine reads holds folders one machine has and another does not, which is what the key is for.
- `repo/tests/test_agent_registry.py`: two cases, that an optional row whose source is missing is left out of the plan while every other row of that agent stands, and that one whose source is there is bound like any other.

## 0.2.102

Three answers to the Hess project manager's outbox, and two self-tests that had stopped testing anything.

- `repo/registry.py`: the contract release is resolved only for a registry row that names it. It is the one name filled from the filesystem, and the folder the releases sit in is a host path no agent's container binds, so resolving it for every row refused a manager that asked for one of its own agents' sessions from inside its container: the row being filled was `/claude_home`, which names no contract. The plan built for an agent outside a project registry already resolved it only where a bind or the image needs it. The refusal when nothing resolves now separates a `paths.contracts` that site.yaml does not name from a folder it names that this process cannot read.
- `repo/broker.py`: the commit pass skips an agent whose own job is still in the queue, not only one with a session open or a fresh session file. A session ends while the steps it submitted go on writing the agent's folder, and the pass then committed a step's output without the manifest that records its checksum: for two minutes one project's repository held an artifact its own manifest contradicted, which is what a corrupted artifact looks like to every reader of the pair. The queue is read rather than the spools' status files, which hold thousands of job folders between them.
- `repo/tests/test_lock_without_contract.py`: two cases for the above, that a row naming no contract is filled where the releases folder cannot be read, and that a plan binding `/contract` is still refused there, naming the folder.
- `repo/tests/test_agent_running.py`: four cases for the queue reading, including another agent's job and one of this agent's that has ended.
- `repo/tools/test_commit_audits.py`: the fixture now creates the contract release its project's lock pins. Without it every plan raised, `audit_binds()` read that as "not plannable here", the pass committed nothing, and eight expectations about what it commits passed or failed on an empty repository.
- `repo/tools/test_finding_rounds.py`: the contract tools folder lost its `repo/` level in the fold, and the default path still carried it, so the test ended in a traceback before its first case.

## 0.2.101

- `repo/site.yaml`, which is this machine's own file and is copied into the release rather than exported from the commit: the Binder Selection Model reads one further folder, the user's own binder-ranking model of 2026-09, read-only at its own host path. It is named as a project input so that an unattended step reads what a session started in a terminal reads; the tree's own launcher fills the same name from its `system/config.yaml` (the user, 2026-11-10, MQ139 in meta/QUESTIONS.yaml).
- `repo/agents.yaml`: the analysis role's layout row for those folders is optional, as every other role's layout row for them already was. The folder above sits on a scratch filesystem, and a purge now leaves the row out instead of building a session Apptainer refuses at container creation.
- `repo/tests/test_jobs.py`: a check that an input folder which is not there is left out of the plan while the one beside it is still bound.

## 0.2.100

Released by the broker from the commit that raised the version, within a pass of reading it. Three of the four changes had been waiting for a version line since 0.2.99.

- `repo/JOBS_FOLDER.md`: the folder's map says what becomes of a release's own Slurm log. `release-<job id>.log` is the output of one run of `release`; the newest stays as the record of the version running and every older one goes into `.trash/`, because this folder is bound read-only into every agent's container and a finished release's log is work no agent can act on.
- `repo/registry.py`: the docstring's example of a domain definition folder is a name that says nothing about any domain's subject. The code is unchanged: the helper still tries both separators for a domain and both names for the general definitions.
- `repo/tests/test_definition_folder_names.py`: the same example, and the test's account of what it pins names a second machine rather than a domain's subject.
- `repo/broker.py` and `repo/tests/test_digests_pass.py`: the digest pass counts a digest in the agent's own folder, where the `session-digest` skill now places it and where Git keeps it, rather than in the agent's Claude home.
