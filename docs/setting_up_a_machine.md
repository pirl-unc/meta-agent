# Setting up a machine

For the session that has to make a second machine work, or repair the first. It says what `agent_work/system/` holds, which script or agent reads each part, and what fails when a part is missing. Standing up a domain is `setting_up_a_domain.md` and standing up an agent is `setting_up_an_agent.md`, both beside this page; the folder layout itself is `layout.md`. Every mechanism named here is read from the files that implement it, and the file that owns each fact is named, so the page can be checked rather than believed.

`system/` is in no repository and is never copied (`layout.md`). A clone of the Meta-Agent repository therefore arrives on a new machine with nothing of it, and this page is the list of what has to exist beside the clone before a session, a job or a project works.

**The clone is called `meta` on every machine.** The repository is `meta-agent` on GitHub, so `git clone` makes a folder of that name and the clone has to be given the other one: `git clone <url> meta`. `tools/launch_agent.py` writes that name in eight places, five of which resolve a path it then binds, so the launcher needs it and nothing has to be changed for a machine that follows the convention. The job system's registry is the insurance under it: it finds the general definitions under `meta` or `meta-agent`, or wherever `site.yaml` names as `paths.general_def`, and finds a domain's folder written with either separator, `<domain>_agent_def` or `<domain>-agent-def` (`tests/test_definition_folder_names.py`), so a machine whose clone carries the repository's own name still runs its jobs.

## Where a machine's settings live, and where they do not

* **A fact true of one machine is a setting, never a rule.** `system/config.yaml` holds it; a rule file holds what stays true after a copy to another machine (`layout.md`, "The rule layers").
* **Two files carry machine settings, and only one of them is in `system/`.** `system/config.yaml` is the launcher's, written by hand and read by nothing else on the machine. The job system keeps its own: `site.yaml` for the agents it may start and `mirror.yaml` for the repositories it mirrors, both in the job system's folder under `meta/agent_def/shared_resources/jobs/`, both gitignored, both carrying host paths, and both released with the job system rather than edited in place.
* **`tools/setup_machine.py` writes `system/config.yaml` and the folders beside it, from flags.** `--detect` prints what the machine shows about itself (the scheduler and its partitions, the runtime, the domain repositories and projects under the root, an existing settings file and whether it names another root); `--write` makes the file and the folders, refuses an existing file without `--force`, keeps a dated copy with it, and refuses a file naming another root, which is a moved machine and `tools/repoint_after_a_move.py`'s. The `machine-setup` skill is the session's procedure around it, and `tools/bootstrap.sh` is the start that needs none of this to exist (`README.md`, "The first start on a new machine, and the start after a move"). What a new machine needs is the keys below, and the reader that stops without each one is named with it.

## The folder

```text
system/
├── config.yaml          the launcher's machine settings
├── homes/<agent>/       one Claude home per agent: its sign-in and its transcripts
├── tools/               the frozen store, one folder per tool and one version per folder
├── mirrors/             a bare clone of every repository the job system mirrors
├── archive/             the Git bundles of restarted repositories, and folders a layout change took off disk
└── scratch/             deletable, except empty/ and agent_tmp/ below
```

`adversarial_runs/` sits beside `system/` at the top of the `agent_work` folder, not inside `system/`, and belongs to the machine in the same way: a held-out Loki run's copy of a project, its own `homes/`, and its rerun folder (`layout.md`).

## `system/config.yaml`

Read by `tools/launch_agent.py` at every start of every agent, by `tools/start_agent.sh` for the session's name and its partitions, and by nothing else on the machine. The job system binds it read-only into the Resource Audit agent at `/tree/config.yaml`, marked optional, so that agent can read what the machine is set to without being given the `agent_work` folder itself.

* **`root`, the host path of the `agent_work` folder itself.** Required. Without it the launcher stops with `system/config.yaml names no root` and exit code 66. Every other path the registry writes is derived from it: `{root}/analyses/<project>`, `{root}/meta/agent_def` for the general definitions, `{root}/<domain>_agent_def` for a domain's, `{root}/adversarial_runs`, `{root}/system/homes`, and `{root}/system/scratch/empty`.
* **`domain`, this machine's default.** Used for a project whose own `meta_data/agent_registry.yaml` names no domain; the project's own value wins where it has one (`setting_up_a_domain.md`). Moving it changes which definitions every project that names none reads.
* **`machine`, this machine's own name.** Read by `tools/launch_agent.py` here and by `tools/run_meta_docker.sh` on a Mac, each of which passes it into a session as `AGENT_MACHINE`. The session-start hook compares it with the `machine:` line of each inbox item: the Meta-Agent's inbox is tracked in the repository every machine clones, so one queue reaches every machine, and an item only one of them can do names that one. A machine with no name reads every item in full and is told that its name did not reach it, which is what the machines did before any was named, so nothing is lost silently. The names in use are in the record of the decision (`MQ128`).
* **`jobs.spool`, where the broker reads request folders.** The default is `{root}/system/jobs/spool`. The first machine points it into the job system's own folder instead, which is what a session's mounts show at `/managed/agent_resources/jobs/spool`.
* **`jobs.slurm.interactive_partition` and `jobs.slurm.batch_partition`.** `start_agent.sh` opens its allocation on the first and submits to the second; without them it uses `interact` and `general`.
* **`jobs.slurm.interactive_cpu_limit` and `jobs.slurm.interactive_fallback_partition`.** How many processors this user has on the interactive partition in all, and where a session that does not fit in what is left starts instead; without them it uses eight and the batch partition. `start_agent.sh` counts what the user already holds there, pending requests included, because a start that asks for more than is left queues with nothing on the screen saying why. Setting the fallback to the interactive partition turns the move off.
* **`projects.<project key>.data`, each project's dataset at its host path.** Filled into a registry row as `{data}`. A project whose rows use that name and whose entry is missing stops the start, rather than binding the wrong folder.
* **`outside.references`, the lab reference root.** Filled in as `{references}`.

A name a registry row uses and the machine cannot fill stops the start with a message saying nothing on this machine fills it. That is deliberate: it is what keeps an agent with no project, this one and the Resource Audit, from carrying a bind that needs a project's names.

## `system/homes/<agent>/`

* **One Claude home per agent, bound at `/claude_home`, and in no repository.** It holds the sign-in (`.claude/.credentials.json`), `.claude/settings.json`, the session transcripts, the agent's memory folder, and the warnings the image's guard writes as `agent_guard_warnings.txt`. No home is in a project, and a held-out run's homes are in that run's folder (`layout.md`).
* **The launcher makes the folder; the first session fills it.** A start creates the writable folders it needs, and the first session in a home signs Claude Code in, after which later sessions come straight up.
* **`system/homes/.gitconfig`, beside the homes, is the user's Git identity.** A real start copies it into any home that has no `.gitconfig` of its own, so a commit made inside a session is authored as the user and GitHub credits it; without one, Git falls back to `<user>@<node>`, an address GitHub links to no account. The user writes the template once per machine (`git config -f`), and the host's own `~/.gitconfig` covers the commits the job system's host programs make.
* **An expired login starts and then fails to authenticate.** The launcher says so before starting and names the credentials file to move aside, because the failure otherwise arrives inside the session.
* **A held-out run gets a fresh home per agent, seeded with this machine's login.** A login that the run refreshes is copied back to the machine's home, because a refresh rotates the token and the machine's copy would otherwise stop working.
* **On a Mac there is one home and no launcher.** `tools/run_meta_docker.sh` derives it from the clone's own location, creates `system/homes/meta`, and reads no `config.yaml` at all (`meta_agent_build.md`, "Build and run on a Mac, with Docker").

## `system/tools/`

* **The frozen store: one folder per tool, one version per folder, and no tool inside an agent image.** `tools/tool_index.py` indexes it and `tools/pins.py` counts which versions the projects pin. Both default to `{root}/system/tools` and both take another path, so a second machine's store can be read from a copy.
* **Nothing in the store is rebuilt by a release.** A tool is installed once into its own version folder, and what a project pins stays readable for as long as that folder does.

## `system/mirrors/`

* **A bare clone of each repository, so a wiped working folder loses no history.** No container binds the folder, and a restore clones out of it.
* **The broker's mirror pass does the fetching, from `mirror.yaml` in the job system's folder.** That file names the mirror directory, the image the fetch runs in, how often the pass runs (every 600 seconds today), and every repository to mirror. A repository missing from the list is silently not mirrored, and nothing reports it.
* **Each mirror is named from the source path.** The leading slash is dropped, every other slash becomes a double underscore, and `.git` is appended.
* **The fetch has no `+` in its refspec on purpose.** A rewritten history is refused from then on, once per pass, with one line in the broker's log that nothing reads. So no shared repository is ever amended, reset or force-pushed, and `tools/repair_mirror.sh` is the user's route back when one was: it keeps the mirror's current master as a dated branch, force-fetches inside the agent image, and prints both tips.

## `system/archive/`

* **The Git bundles of every restarted repository, and the folders a layout change took off disk.** No tool reads it; it is the record a restore reads, and the reason a repository can be restarted without losing what it held.

## `system/scratch/`

* **Deletable at any time, with two parts that have to exist.** `empty/` is a folder that must stay empty, because the launcher lays it read-only over any path an agent must not see; a file left in it would be visible through every such bind, and `tools/test_launch_agent.sh` checks that case. `agent_tmp/` is where a session's own copy of a project's lock is made, so that a repin during the session changes nothing it reads.
* **Everything else in it is temporary by agreement.** Reruns, logs and working trees, and no agent keeps anything there it needs again (`GEN-T01`).

## What a machine without Slurm leaves out

* **No broker, so nothing unattended.** It calls `sbatch`, `squeue`, `sacct` and `scancel` and refuses to start without them, so there are no request folders, no unattended sessions, no mirror pass and no digest pass. Everything an agent would queue, it does in the session or hands to the user.
* **No mirrors, so a clone and its GitHub remote are the only copies of a repository's history.**
* **One agent, driven by a person.** A Mac session is started by `tools/run_meta_docker.sh`, which builds the command itself rather than from a registry row, and the four other differences are in `meta_agent_build.md`.
* **An unattended session on such a machine is started by a domain's own launcher, and it must be given no terminal and no standard input.** Where the job system runs one, `sbatch` hands the job a closed standard input and the question never arises. A launcher that calls `docker run` from a person's shell inherits that shell's terminal, and `-i` passes it through as a pipe: Claude Code in print mode reads a pipe to its end before it starts work, the end never comes, and the session sits there until someone presses Ctrl-D. So `-i` and `-t` go only to a session a person types into, and the launcher starts an unattended one with its standard input closed.

## Checking a machine before trusting it

* **`python3 tools/launch_agent.py <agent> --print-binds`** lists the folders an agent would be given, and `--dry-run` prints the whole start command, both without starting anything. A name the machine cannot fill fails here rather than in a session.
* **`python3 tools/system_state.py`** regenerates `docs/system_state.yaml` and `.md` from the repositories, locks, image files and session records, which is where a missing or stale part of the machine shows up.
* **`python3 tools/pins.py`** reads every listed project's lock against the tool store and the released resources, so a version nothing pins and a pin with nothing behind it both appear.
