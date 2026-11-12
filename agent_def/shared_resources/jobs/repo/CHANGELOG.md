# Changelog

One entry per released version, naming every file that changed in it, so that the reading `META-V08d` asks for before a version line is committed has something to read against. Versions before 0.2.100 are in the commits that touched this folder and in the `jobs-v*` tags; nothing is reconstructed here.

A change held back from a release goes under `## Unreleased` as a bolded item naming what must change and the decision that holds it (`META-V08b`, `META-V08c`): committing the change itself here ships it at the next release whatever this file says.

## Unreleased

Nothing held.

## 0.2.104

The release pass runs even when the registry does not load, which is the one case that needs it.

- `repo/broker.py`: a registry that cannot be read used to end the pass before the step that installs a new version, so the reader that refuses the registry could not be replaced by the broker that reads it: submissions stopped for every agent until someone ran the release by hand. The release now runs in that branch too, under the same guard that keeps a release problem from stopping the jobs.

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
