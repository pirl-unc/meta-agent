# Setting up a new domain

For the Meta-Agent session that has to stand up a second domain beside the analysis one. Every mechanism named here was read from the files rather than remembered, and the page that owns each fact is named, so this one can be checked rather than believed.

## What a domain is, mechanically

* **A domain is one repository of agent definitions beside `meta/`, named `<domain>_agent_def`.** It holds the agent types the domain defines whole, and, for each type `meta/agent_def/` already defines, a folder of the same name holding only what the domain adds. `docs/layout.md` states this under "Which repository owns what".
* **The name of the folder is the whole wiring.** `tools/launch_agent.py` fills `{domain}` with `{root}/<domain>_agent_def` and `{contract}` with the newest release under `<domain>_agent_def/shared_resources/contracts/versions`. Nothing else has to be told where the repository is, and no code changes for a new domain.
* **Which domain a project belongs to is declared twice, and the narrower wins.** `domain:` in a project's own `meta_data/agent_registry.yaml` names it; `domain:` in `system/config.yaml` is this machine's default for a project whose registry names none.
* **An agent that belongs to no project has no domain.** `launch_agent.py` leaves `{domain}` and `{contract}` unset for one, so a bind of its own that uses either name stops the start. The Meta-Agent, Loki, Heimdall and the Resource Audit are those agents.
* **A type folder is looked for in the domain first and in `meta/agent_def/` second** (`code_version` in `launch_agent.py`), and a type defined in both has code in both: the general type's and the domain's refinement beside it.

## What the user decides before any of it

Each of these is on the list of changes to propose rather than make (`META-X01`), or on the list of decisions no agent takes alone (`GEN-Q04`). Write one ask per decision with `tools/asks.py --ask` and carry on with everything that does not depend on the answer (`GEN-Q01`, `GEN-Q02`).

* **Which agent types the domain has**, and for each one whether it is a type `meta/agent_def/` defines and the domain refines, or a type the domain defines alone. Creating a major new agent class is the user's (`META-X01`).
* **Whether the domain's results need a contract of their own**, in the sense the Analysis Contract is one: a statement of how its artifacts, claims, manifests and audit-visible outputs are structured. The launcher expects releases at `<domain>_agent_def/shared_resources/contracts/versions` and gives an agent no `/contract` bind when there are none.
* **What counts as evidence in this domain, and which audits check it.** Changing what counts as acceptable scientific evidence is the user's (`META-X01`), and a domain with no audits has no adversarial loop either.
* **Whether this machine's default domain changes.** Moving `domain:` in `system/config.yaml` changes which definitions every project that names none reads, which is every existing project.
* **Which image the domain's agents run.** An existing one (`agent_base`, no R; `agent_r`, with the shared R library) costs nothing. A new image is a definition, a release and a rebuild, and the build is the user's to run (`META-S01`).

## The order of the work

### 1. The repository

`<domain>_agent_def/` beside `meta/`, with `git init`, a `.gitignore`, a `README.md` using generic paths, and `.allow_agent_work` at its top: `agent_guard.sh` refuses to start a container when any read-write bind does not carry that file. The analysis domain's own `README.md` is the worked example of the layout block to copy the shape of.

### 2. The type folders and the third rule layer

One folder per type. The rule layers are four, in precedence order, and the more general governs (`docs/layout.md`, "The rule layers"):

* `rules/AGENT_TYPE_RULES.md` in the folder of a type the domain defines alone. It is the second layer, and such a type has no third.
* `rules/DOMAIN_TYPE_RULES.md` in the folder of a type `meta/agent_def/` defines. It is the third layer and holds only what the domain adds. `analysis_agent_def/project_manager/rules/DOMAIN_TYPE_RULES.md` is the example.

A rule goes in the widest layer where it stays true after a copy, so nothing that holds for every domain belongs in a domain's file, and a statement true only of this machine is a setting in `system/config.yaml` rather than a rule.

### 3. The domain's shared resources

`<domain>_agent_def/shared_resources/`, holding what the domain's agents share and nothing the general repository already holds: its own libraries, its own skills if it has any, its own charts, and `contracts/` if the user decided the domain needs one. Each versioned resource is a source folder with its released copies beside it and ignored (`docs/layout.md`), and a release exports the folder from a commit, so a change left uncommitted ships nothing (`META-V10`).

### 4. The registration, one file at a time

* **`docs/components.yaml`**: one row per component, with `tree: <domain>_agent_def/<type>` and, for an agent that lives inside a project, `agent: <folder name>`. Give no `setup`: that key is for an agent that has not moved into a folder of its own under `agent_work`, and `tools/system_state.py`, `tools/live_sessions.py` and `tools/pins.py` all read it.
* **`docs/layout.md`**: the repository in the top-level block and in "Which repository owns what".
* **`meta/README.md`**: the sentence that names the domain repositories beside this one.
* **`mirror.yaml`** in the job system's source folder, so the broker fetches the new repository into a bare mirror: a repository that is not listed is not mirrored and nothing reports the omission (the job system's README, "The Git mirror"). Commit it in the repository that holds the source folder; it reaches the broker at the next job-system release.
* **The job system's roles**, for each of the domain's agents that needs batch compute: a role in `repo/agents.yaml` whose binds are the agent's registry row, the agent in `site.yaml` with that role, and `spool/<agent>/`. `python3 registry.py show <agent>` prints what it would get. The full six steps are the job system's README, "Give an agent batch compute", and the last of them is asking the user to release.
* **`system/config.yaml`**: `domain:` only if the machine's default is moving, and each project's own `meta_data/agent_registry.yaml` for the projects that belong to the new domain.

### 5. The channels and the hooks of each new agent folder

`python3 tools/inbox.py <workspace> --install` creates `comms/inbox/`, `comms/outbox/` and `comms/clones/` and writes the `SessionStart` hook that prints the inbox. The check-out hook, the session-start collision check and the skill links are installed for every agent folder by `staged/reinstall_session_hooks.sh`, which runs on the host because an agent's own folder inside a project is read-only to this agent.

### 6. The skills

`core/communication-style`, `core/reader-clone`, `core/session-checkouts` and `core/session-digest` go to every agent of every domain, and `core/evaluator-conventions` to every evaluator (`META-W06`); the installer links them and commits them, so none is carried untracked. A skill the new domain writes stays in the domain until a second domain needs it, and then it is promoted to the shared collection (`META-W07`); a shared skill that turns out to carry one domain's assumptions is demoted (`META-W08`).

### 7. The first project of the domain

`docs/projects.yaml` (its mount, its host path, its status), the project's own repository, its `meta_data/agent_registry.yaml` with `domain: <domain>` and a row per agent, its `PROJECT_RULES.md`, and its lock. `tools/pins.py` reads every project listed here, so a project that exists and is not listed makes every version look unpinned.

The copy of each image recipe beside that lock is written by `python3 tools/image_recipe.py <project>` and by nothing else. It copies the `.def` and the files that recipe installs from the release the lock names, and leaves `<image>.sif` as a link into that release. Copying another project's `meta_data/image/` folder instead duplicates the built image, 3.3 GB a project, because an ordinary copy follows that link, and `check_image_recipe.py` then reports the copy at every start of every agent of the project.

Two of its parts are the user's and stop every session of the project until they are done. The machine's `system/config.yaml` has to name the project's data under `projects.<project>.data`, because that is where every bind written as `{data}` is filled from and that file is read-only to this agent; a start with it missing fails at container creation with Apptainer's own message about a bind source. And each Claude home the project's registry names for the first time needs signing in once inside it: a home with no login brings its session up at a sign-in screen, and the login cannot be copied from another home, because a refresh rotates the token and the home it came from stops working.

### 8. Check it before handing it over

Three tools read `docs/components.yaml` and one measures the pages, so between them they check the registration and the rule layers. Their self-tests come first (`GEN-K06`), and the state is regenerated last because `components.yaml` and `projects.yaml` are two of its sources (`META-D07`).

**In an agent session:** from `/workspace`. Each self-test ends with its own pass line, `pins.py` names every version and what pins it, `live_sessions.py` lists what is running, and the map's last section is "Where the written layout and the disk disagree", which should name nothing of the new domain's.

```bash
cd /workspace
python3 tools/test_system_state.py
python3 tools/test_live_sessions.py
python3 tools/test_pins.py
python3 tools/pins.py
python3 tools/live_sessions.py
python3 diagrams/filesystem_map/draw_filesystem_map.py
python3 tools/system_state.py
```

**On a login node:** on the host, not in an agent session, with the new domain's project and one of its agents named. It prints the run it would make and starts nothing; read the binds in that output against the agent's registry row.

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
bash tools/start_agent.sh <project> <agent> --dry-run
```

## What never gets copied into a domain

The general repository holds these for every domain, and a copy in a domain's folder is the drift this page exists to prevent: `ALL_AGENT_RULES.md`, the core skills, the job system, the image definitions, and the agent types every domain uses (`meta/agent_def/<type>`). What a domain adds to one of those types is the third rule layer and the code beside it, never a second copy of the type.

## What the analysis domain has that a new domain need not

Read the analysis domain as an example, not as a template: a domain whose work is not bioinformatic analysis may want none of the Analysis Contract, the five audits, the adversarial loop's mutation code for analysis artifacts, the RAFT releases, or the shared R library. What is general is the shape, not the list: one repository per domain, four rule layers, one folder per agent in a project, every path declared in a registry row, and the host as the only committer.

## If a second domain follows

Nothing automates any of this, and the first new domain is done by hand. Do not write a tool for it while one domain exists (`META-W02`); if a second is set up, the steps above are what that tool would take over, and the measurement of where a page and the disk disagree is what it would have to keep passing.
