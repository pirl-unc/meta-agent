# Agent images

The Apptainer images every agent runs in. Two images, one shared layer:

| Image | Built from | Runs |
|---|---|---|
| `agent_base` | `ubuntu:26.04` | the Meta-Agent, Loki, Heimdall, the aggregator, and any evaluator that reads manifests rather than R objects |
| `agent_r` | the lab's R image | analysis agents, and the evaluators that must open the analysis's R objects (Transformation Fidelity, Statistical Validation) |

Both apply `agent_layer.sh`: command-line tools, Claude Code from Anthropic's
signed APT repository, presentation and diagram tooling, and the mount guard
`agent_guard.sh`. `agent_r` adds the single-cell R stack. The R image cannot be
built on top of `agent_base`, because R and the lab packages come from the lab
image; the two share the layer script, not a parent.

`agent_r` is what a project expects to reproduce an R-derived result, so each
project pins it in `contract.lock.yaml` under `image:` (Analysis Contract
v0.1.12). `agent_base` is not pinned; the agents that run it evaluate outputs
rather than produce them.

Only the Meta-Agent mounts this directory, read-only except where it
writes changes (D-106). Other agents are launched from a built `.sif` by its host
path and never see the directory.

## Layout

The source sits in the folder itself, with its released copies in `versions/` beside it, as every shared resource does since the `repo/` level went. The
definitions are versioned in Git; each release is a plain copy of its tag under
`versions/`, with the commit in `RELEASE_COMMIT`, and the images built from that
release live inside that folder, never beside the source (D-112).

```text
images/
├── .allow_agent_work
├── release                       # link to the job system's released images_release_host.sh; the user runs it
├── Dockerfile                    # the same image as a container recipe, for a machine with no Apptainer
├── .dockerignore                 # the files that recipe COPYs; the rest of the folder stays out of the build context
├── VERSION                       # the version the next release stamps
├── agent_layer.sh                # the shared install, run from %post
├── agent_guard.sh                # the startup guard, installed as /usr/local/bin/agent-guard
├── agent_deny_hook.sh            # the blocking hook, installed as /usr/local/bin/agent-deny-hook
├── managed-settings.json         # deny rules, no bypass mode, the hook; installed under /etc/claude-code/
├── managed-claude.md             # managed instructions: only the user, rule files and inbox instruct; installed as /etc/claude-code/CLAUDE.md
├── tests/                        # test_deny_hook.sh (what the hook refuses), test_guard_workdir.sh
│                              #   (the working tree the guard checks and starts in), test_software_record.sh
│                              #   (the record parses and repeats), test_definition_files.sh (every
│                              #   %files source exists; runs outside an image), image_test.sh (the
│                              #   whole-image checks, run from %test and as a Docker build layer),
│                              #   test_relative_worktrees.sh (git keeps a worktree's links
│                              #   relative, which every versioned resource needs),
│                              #   test_dockerfile_matches_agent_base.py (what the Docker recipe is
│                              #   missing of the Apptainer one; runs outside an image)
├── agent_base.def
├── agent_r.def
├── agent_raft.def                # the RAFT/LENS toolchain image; never built
├── pins/                         # exact versions of the Python and Node packages
│   ├── node_package.json    # the three images' Node packages, and overrides for the hoisted ones
│   ├── agent_base.requirements.txt   # the venv of agent_base and agent_raft
├── agent_r.requirements.txt      # the venv of agent_r (Python 3.10, so other versions)
├── tools/pin_image.py            # writes a built image into a project's lock
└── versions/
    └── v0.1.1/                  # plain copy of tag v0.1.1
        ├── (the same files)
        ├── RELEASE_COMMIT       # the commit of the tag
        ├── agent_base.sif       # built here; gitignored
        └── agent_r.sif          # built here; gitignored
```

An image records its own name and version in `/etc/agent_image.yaml`. The guard
compares that with the lock when a lock is visible and warns at startup when they
differ.

A version's folder, and the images inside it, is removed when no project pins
it. A built image is not recoverable from its tag (a rebuild is not
bit-identical), so an image version is removed only with positive evidence from
every registered project, never because a project happened not to be mounted. The
Meta-Agent gathers that evidence and asks; the user removes it with
`bash release --remove vX.Y.Z`.

## The guard

`agent_guard.sh` enforces one boundary, the write boundary, and refuses to
start for one reason: a writable bind that does not carry `.allow_agent_work`
(`/claude_home`, Claude Code's own state, is exempt; a file bound read-write is
refused too, since a file cannot carry the sentinel, unless the run command names it in
`AGENT_WRITABLE_FILES`, below). One file is exempt from that
refusal, `/claude_home/.claude/.credentials.json`, the one login every session
reads and writes: Claude Code reads its credentials from that path and nowhere
else, and a refresh retires the token it was made with, so no copy can serve a
second session and the file has to be shared and writable (D-293). The exemption
is that path alone; every other file bound read-write is still refused.
The agent's own working tree must exist and be writable: `/workspace`, or the folder
`AGENT_WORKDIR` names when the run command sets it, which is how one image serves an
agent whose setup is its workspace and an agent whose folder sits inside the project it
works on. Read-only binds need no sentinel,
because the agent cannot write there. The run command decides what is bound, and the binds, not the guard, are
the boundary. It has no notion of roles, so a new agent needs no rebuild; a new
package does.

Everything else it knows how to check is a warning: `CLAUDE.md` missing from the
working tree, `/claude_home` missing, `/contract` without `VERSION`, `/skills` without
the collection's `core/`
directory, `/project` without `contract.lock.yaml`, or without `workspace/` where the
working tree is not itself inside `/project`, this image
at a version other than the lock pins, a link under the working tree's
`.claude/skills/` that does not resolve. The version at `/contract` is not compared
with the lock: a lock pins no contract, and the release bound there is the newest one. Warnings
go to stderr and to `/claude_home/agent_guard_warnings.txt`, and the agent
starts so that it can help fix the problem; an agent that refuses to start
cannot. The file is removed at a clean start.

`agent-guard --check` runs the checks and exits without starting Claude (0 when
the agent would start, 64 when it would refuse); from inside a running container
it reports what the same binds would do under the current guard.
`bash /opt/agent/test_guard_workdir.sh`, packaged in every image, runs the
working-tree cases there: the default, a tree the run command names, a tree that is
no mount, a read-only tree, and the directory Claude starts in.

`agent-guard --exec PROGRAM [ARGUMENTS...]` runs the same checks and then runs
the program instead of Claude. The job system starts every batch job this way,
`apptainer run IMAGE --exec ...`, from this version on; before it, jobs used
`apptainer exec` and skipped the guard (D-103).

Claude Code does nothing until it receives a first prompt, so an inbox that the
`SessionStart` hook prints into the context sits unread until the user types
something. When `meta_comms/inbox/` in the working tree holds pending files and the run command
passed no arguments, the guard starts Claude with a prompt that tells it to do
them. Arguments after the image on the `apptainer run` line go to `claude`
unchanged, so a run command can still pass its own first prompt.

## The skill guard

`agent_skill_guard.py`, installed as `/usr/local/bin/agent-skill-guard` and registered
by `managed-settings.json`, which no agent can edit, keeps one list per session of the
skills that session has loaded and refuses a second load of any of them.

It reads the tool call as JSON on stdin, on two events. On `PreToolUse` it looks at the
skill tool and at a read of a `SKILL.md`, which are the two ways a skill reaches a
session; it refuses with the reason on stderr and exit 2 when the list already names
that skill, and adds the name when it does not. On `SessionStart` it clears the list
for a session that starts, is cleared, or has just been compacted, and keeps it for one
that is resumed, which keeps the context it had.

A skill's text stays in the context from the moment it is loaded, so a second load pays
for the same characters again: the communication-style skill is 36,795 of them. What
the guard never touches is a shell command that reads part of the file, which is how a
session gets one requirement back without the whole text, and a session that asks three
times is let through, so the guard can delay work but never stop it. Its list lives in
the container's temporary directory, one file per session id, and any failure in the
guard lets the call through.

## The write boundary inside the container

The binds are the boundary the kernel enforces; inside a writable bind, two
files in the image are the second boundary, and no agent can edit them because
the image is read-only:

- `/etc/claude-code/managed-settings.json`: Claude Code's managed settings, the
  level nothing in a user, project or `--settings` file overrides. Its deny rules
  refuse recursive `rm`, `rmdir`, `git clean`, `git reset --hard`, forced pushes,
  `git branch -D`, `shred`, `mkfs` and `dd`, in every permission mode, unattended
  sessions included. `disableBypassPermissionsMode` keeps every session out of
  bypass mode, whatever flag or device started it.
- `/usr/local/bin/agent-deny-hook`: a `PreToolUse` hook the same file registers
  for every Bash call. It reads the command text and exits 2 for a recursive
  removal in any spelling, `find -delete`, a Git command that discards history or
  work, or a file removal written inside a script on the spot (`shutil.rmtree`,
  `unlink(`, `file.remove(`, and the like). Claude Code runs it before any rule
  or prompt. The check is textual, so a quoted mention is refused too.

Neither file reaches a session this image starts under Codex rather than under Claude Code: Claude Code is what reads the managed settings and runs the hook, and Codex reads neither. A Codex session keeps the binds, which the kernel enforces, and the mirror, which is outside every container; inside a writable bind it is held by what `codex exec` was started with, which is `--sandbox workspace-write` and the folders that run names. The architecture says the image's denies catch accidents and that nothing depends on them stopping a determined agent (`ARC-PI24`), and that is what a Codex session leans on. The run script that starts one states its binds, as every other run does.

An agent that must remove something moves it into `.trash/` in its workspace,
and the user empties it. What the text check cannot see, a script already on
disk that deletes when run, is limited by the binds alone. `tests/test_deny_hook.sh`
lists what the hook refuses and lets through; each image's `%test` runs the hook
once. The rules are deliberately the same for every agent, the Meta-Agent
included: an instruction that arrives through an inbox item or a Remote Control
device meets the same refusal as one typed at the keyboard.

## The software record

An image has two layers. The software layer is what determines a computed
result: every interpreter and every package installed for it. The harness layer
is what the agent runs under but the scripts never read: Claude Code, the guard,
the deny hook, the managed settings. Only the software layer is the
reproducibility identity, so a rebuild for a harness change does not make a
project's artifacts irreproducible, and repinning a project to the new image
calls for no rerun (the Analysis Contract, `versioning.md`).

Since v0.1.7 the harness layer is recorded too, in `/etc/agent_image.yaml`
beside the image's name and version: `claude_code` is the CLI's own version,
`claude_code_source` says whether that version came from the signed APT channel
or from a release binary (and for which platform), and `claude_code_package` is
the APT package present either way. That file already carries a build time, so it is not checksum-stable
and nothing pins it; recording the CLI there says which harness built an image
without making a CLI update look like a change of reproducibility identity.
Which model an agent actually ran on is a runtime fact, not a property of the
image, and the job broker records it per session in that session's
`status.yaml`.

Because the harness is not the reproducibility identity, it is the one part of
an image that is allowed to move: `agent_layer.sh` installs Claude Code from the
signed channel and, when that channel is behind the version floor the API
requires for the current model, adds the release binary on top and fails the
build if even that is too old (v0.1.9, D-100).

`agent_software_record.py` writes `/etc/agent_software.yaml` as the last step of
`%post`: the Python, Node and, in `agent_r`, R versions, and every package of
each with its version, sorted, no time stamp, so two builds from the same
sources give identical bytes. System libraries are not listed; they come from
the base image, which is a fixed file. `pin_image.py` records the file's sha256
in the lock as `image.software_sha256`, and an artifact's manifest records the
same from inside the container, so the two can be compared without either image.

For a rebuild to give the same record, what it installs must be pinned:
`agent_r.def` reads CRAN at a dated snapshot (`CRAN_SNAPSHOT`), and Bioconductor
packages come from the release BiocManager selects for the image's R. Move the
snapshot date, or add a package, only in a release that means to change the
software layer; the record shows whether it did.

Two things the record does not show, both found on 2026-10-07 (D-159):

* **It names each interpreter by its absolute path**, `/opt/agent/venv/bin/python`,
  so it says what is installed and not what a script reaches. Configuration can
  move the second while the record stands still: v0.1.13's `Renviron.site` changed
  `python3` inside an R step from `/usr/bin/python3` to the environment's, with a
  record identical to v0.1.12's byte for byte. A route the record cannot show is a
  route `%test` must exercise the way the consumer does, from R and from a shell,
  rather than by the absolute path (D-156).
* **It showed what nobody had pinned.** Until v0.1.14 `agent_layer.sh` installed
  its Python and Node packages by name, so a rebuild took whatever the index
  served that day: v0.1.11 moved both images' records by a patch release of npm
  `sharp` and nothing else, which would have had every artifact of a repinned
  project compared by a rerun over software no analysis script calls. Those
  installs now come from `pins/`, every version exact, and the layer compares what
  it installed with what the files name and fails the build when they differ:
  `pip freeze --all` against the whole requirements file, and every package of
  `npm ls --depth=0`, which is what the record reads, against the dependencies and
  overrides of `node_package.json`. A package the files do not pin fails the build
  rather than entering the record.

## Release and build

A definition is code the host runs: `apptainer build` runs a `%setup` section on the
host as the user, and `%files` copies host files into the image. So the Meta-Agent
cannot write anything that is built. It commits changes in `proposed/`, a clone of
`repo/`, and bumps `VERSION` there before any release that changes a definition or
the layer. The user releases and builds on the host (D-106):

```bash
cd /path/to/agent_resources/images
bash release
```

`release` is a symlink to `tools/images_release_host.sh` in the job system's released
version, which the Meta-Agent cannot write either. It fetches `proposed/`'s last commit,
lists every `%setup` and `%files` line of the definitions, shows every change since the
newest released version in a pager, and asks. On yes it fast-forwards `repo/`, tags
`VERSION` and exports it to `versions/vX.Y.Z`. Then it asks whether to build, and
on yes submits one Slurm job per image (general partition, 8 hours, 4 CPUs, 16 GB)
running the `tools/build.sbatch` of the version just released, which the review
showed. The two jobs run at the same time, and one failing does not hide the other.
Each builds its image, runs its self-test, and copies its software record beside it.
Its log is `agent_image-<jobid>.log` in this folder, ending in `Done` when the image
is built.

```bash
bash release --build vX.Y.Z    # build, or rebuild, a version already released
bash release --remove vX.Y.Z   # move a released version and its images to .trash/, after asking
```

The Git steps run inside the `agent_base` image the job system's
`release_image.yaml` names, checked by checksum, so the Git that releases is the
one the image pins rather than whatever the host provides. The job system's
`tests/test_images_release.py` pins the behaviour.

The same build by hand, on an interactive node, from a released version:

```bash
cd "$AGENT_RESOURCES_DIR/images/versions/$VERSION"

apptainer build agent_base.sif agent_base.def
apptainer test  agent_base.sif
apptainer exec  agent_base.sif cat /etc/agent_software.yaml > agent_base.software.yaml

apptainer build agent_r.sif agent_r.def
apptainer test  agent_r.sif
apptainer exec  agent_r.sif cat /etc/agent_software.yaml > agent_r.software.yaml
```

The last line of each pair copies the image's software record (above) beside the
`.sif`, where `pin_image.py` reads it without apptainer.

## Build under Docker, for a machine with no Apptainer

`Dockerfile` builds the same base image on a machine that cannot run Apptainer, which a Mac cannot: the same `agent_layer.sh`, the same files `agent_base.def` lists in `%files`, its `%environment` lines as `ENV` and its `%runscript` as `ENTRYPOINT`. Apptainer runs `%test` as the last step of a build and refuses the image when a check fails; Docker has no such step, so the whole-image checks sit in `tests/image_test.sh` and the Docker build runs them as a layer, which fails the build the same way.

Nothing about this is released, pinned or built by the job system. A release exports this folder, tags it and submits the Apptainer builds; a Docker build is the user's own, on their own machine, from a clone of the Meta-Agent repository, and no project's lock may pin its image.

**On your Mac:** from this folder in the clone, with Docker Desktop running. It ends with `image checks passed`, the image's identity from `/etc/agent_image.yaml`, the first lines of its software record, and the name Docker gave the image.

```bash
cd ~/agent_work/meta/agent_def/shared_resources/images
docker build -t "agent_base:$(tr -d '[:space:]' < VERSION)" .
```

`.dockerignore` keeps the rest of this folder out of the build context, `versions/` above all, which is tens of gigabytes of built images where a build has been run.

**On a login node:** after changing either recipe, from the Meta-Agent repository. It reads both and names what the Docker one is missing, and ends with `0 expectation(s) failed`.

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
python3 agent_def/shared_resources/images/tests/test_dockerfile_matches_agent_base.py
```

Starting a session from the image is in `docs/meta_agent_build.md` of the Meta-Agent repository, under "Build and run on a Mac, with Docker": the run command, what it binds, and the four ways a session there differs from one on the cluster. Besides the clone, a Mac needs only a Claude home, which that run command creates beside the clone; the rest of a machine's `system/` folder belongs to the job system and the projects, and a Mac session uses none of it.

## Pin an image in a project

```bash
python3 repo/tools/pin_image.py "versions/$VERSION/agent_r.sif" /path/to/project/contract.lock.yaml
```

This writes the `image:` block (name, version, file, sha256, path). The project's
run command reads `image.path` from the lock, and the guard checks name and
version at startup.

## Changelog

- **Unreleased.** Codex CLI in the shared layer, so one image runs either harness.

  `agent_layer.sh` installs `@openai/codex` at an exact version with npm, which takes the platform package that release ships and so serves an arm64 Mac and an x86_64 cluster node from one line. The package declares node 16 or newer; the R base image carries Node 12 and a newer Node there would move the software record, so the install is skipped where node is too old and `/etc/agent_image.yaml` then names no Codex. The record at `/etc/agent_software.yaml` reads `/opt/agent/node` alone, so a globally installed harness changes no reproducibility identity, which is how Claude Code is treated too. `tests/image_test.sh` checks the binary against the version the identity file names, and skips the check in an image that names none. What a Codex session does not get is the second boundary: the managed settings and the deny hook are Claude Code's, and the section above says what holds it instead. Files changed: `agent_layer.sh`, `tests/image_test.sh`, the write-boundary section above, this note.

- **v0.1.22** (proposed 2026-11-25). The R image reads a phylogeny, the whole-image checks become one copy that a failing check stops, and five empty mount points go.

  The R image installs `ape`, which reads the Newick tree FastTree writes and gives the branch distances a phylogeny's sequences are grouped by. The three programs that build the alignment and infer the phylogeny are versioned tools in the shared store instead, so this one package is the whole of what the image carries for that chain (`MQ162`). Files changed: `agent_r.def`, this note, `VERSION`.

  `agent_layer.sh` makes five mount points fewer: `/managed/projects`, `/managed/auditing_agents`, `/managed/loki`, `/managed/heimdall` and `/managed/scientific_context`. No registry row and no role of the job system binds any of them, so they were empty in every running container. Files changed: `agent_layer.sh`.

  A Docker recipe beside the Apptainer one, for a machine with no Apptainer.

  `Dockerfile` builds the same image from the same `agent_layer.sh` and the same files `agent_base.def` lists, with its %environment lines as ENV and its %runscript as ENTRYPOINT. Apptainer runs %test as the last step of a build and Docker has no such step, so the whole-image checks moved into `tests/image_test.sh`, which the Dockerfile runs as a build layer; `agent_base.def` still carries its own copy of them in %test, and a release that makes it call the script instead would stop the two drifting. Nothing about the Apptainer build or any released version changes. Files changed: `Dockerfile`, `tests/image_test.sh`, this note.

  `tests/test_dockerfile_matches_agent_base.py` reads both recipes and names what the Docker one is missing: the base image, every file %files ships and where it lands, every variable %environment exports, every command %post runs, the program %runscript starts, and, for the checks, the commands and packaged self-tests %test names against the ones `tests/image_test.sh` names. It also checks that `.dockerignore` lets every file the Dockerfile COPYs into the build context. Eleven expectations, each confirmed to fail on a recipe mutated to drift that way. `.dockerignore` excludes the folder and names those files back in, so a build sends about a hundred kilobytes instead of every built version under `versions/`. Files changed: `tests/test_dockerfile_matches_agent_base.py`, `.dockerignore`, `Dockerfile` (its header, naming the check and what Docker cannot give: a read-only image filesystem, and the cluster's architecture), the "Build under Docker" section above, this note.

  The first Docker build found a check that had never worked, and the Apptainer builds had never said so. `git worktree -h` prints a usage summary that does not name `--relative-paths`, so the line that grepped for it there failed in every image ever built, and Apptainer's `%test` carries on past a failing line unless it is the last one: the v0.1.21 build printed nothing where that line ran and shipped the image. `tests/test_relative_worktrees.sh` exercises the capability instead, adding a worktree with relative links, reading `extensions.relativeWorktrees` back and reaching the worktree through the link. `%test` in `agent_base.def` is now `set -eu` and one call to `tests/image_test.sh`, which both recipes ship, so there is one copy of the checks and a failing one refuses the image. `agent_r.def`'s `%test` gains `set -eu` for the same reason and keeps its own copy of the common checks, which `agent_raft.def` already had. The Dockerfile copies the checks after the software layer, so editing one re-runs the checks rather than the whole install. The next Apptainer release carries all of this and needs `VERSION` raised with the last commit before it. Files changed: `tests/test_relative_worktrees.sh`, `tests/image_test.sh`, `agent_base.def`, `agent_r.def`, `Dockerfile`, `tests/test_dockerfile_matches_agent_base.py` (the three checks that compared two copies of the same list are now one check that there is one copy, that `%test` stops at a failing one, and that every self-test the checks run is shipped), the layout above, this note.

- **v0.1.21** (proposed 2026-11-02). A session comes up doing its inbox again, and the
  guard stops comparing the contract version with the lock.

  The guard's first-prompt check read `meta_comms/inbox/`, the channel folder's older
  name, so no session started by a run
  command has been handed the prompt that does its items since the agents moved to
  `comms/`: such a session comes up at an empty prompt, with its items printed into the
  context by the SessionStart hook and nothing acting on them, and does nothing until
  someone types. Both names are read now, newest first, and arguments a run command
  passed itself are still left alone, which is how the job broker's unattended sessions
  arrive. Files changed: `agent_guard.sh`, `tests/test_guard_inbox_prompt.sh`, this note,
  `VERSION`.

  With it: a reader session's working tree is its own workspace at `/reader`, with the
  project read-only beside it, and the guard no longer warns that `/project` holds no
  `workspace/` for such a session. Files changed: `agent_guard.sh`.

  With it: a project's lock pins no contract, every project reading the newest release, so
  the comparison of the version at `/contract` with the lock had nothing to read on the
  lock's side and warned at every start that `/contract` sat at a version the lock pinned
  as nothing. The image's own name and version are still compared with the lock, which is
  the pin a reproduced result rests on. Files changed: `agent_guard.sh`, the guard's
  warning list in this note.

- **v0.1.20** (proposed 2026-10-31, built 2026-10-31 at 5:50 pm). A skill loaded twice in
  one session is refused.

  `agent_skill_guard.py` is installed as `/usr/local/bin/agent-skill-guard` and
  registered by `managed-settings.json` on `PreToolUse` for the skill tool and for a
  read of a `SKILL.md`, and on `SessionStart` to clear its list. The section above says
  what it does and what it deliberately leaves alone. Across the sessions measured to
  2026-10-31, 21 loads were of a skill the session already held, 451,077 characters of
  context paid for a second time, 10 of them the communication-style skill. Files
  changed: `agent_skill_guard.py`, `tests/test_skill_guard.sh`, `managed-settings.json`,
  `agent_layer.sh`, `agent_base.def`, `agent_r.def`, `agent_raft.def`, this note,
  `VERSION`.

- **v0.1.19** (proposed 2026-10-31). The guard accepts a file bound read-write when the
  run command lists it by name.

  `AGENT_WRITABLE_FILES` holds container paths, colon-separated, set with `--env` by the
  run command the way `AGENT_WORKDIR` is. A file bound read-write and not listed is
  refused as before, and a listing grants nothing for a path that only shares a prefix or
  that is not a regular file. The Meta-Agent needs it for the three files of each
  project that are its own to change (`agent_registry.yaml`, `contract.lock.yaml`,
  `PROJECT_RULES.md`), which it binds as single files so that the rest of the project
  stays read-only; the sentinel could not be placed in a file, so the guard refused the
  start. The grant is the run command's, which an agent cannot change from inside, and
  the boundary is no wider than the files named. Files changed: `agent_guard.sh`,
  `tests/test_guard_workdir.sh`, this note, `VERSION`.

- **v0.1.18** (proposed 2026-10-29). Two things.

  `iNEXT` joins `agent_r`, at the CRAN snapshot the image already reads, and its
  self-test lists it. It compares repertoires at equal sample coverage rather than at
  equal sample size, under Hill numbers, with confidence intervals, which nothing in the
  image does: `vegan` rarefies by sample size. The Dotti project asked for it on
  2026-10-28 and waits on nothing for it.

  The container's clock is US Eastern.
  `TZ=America/New_York` in all three images, and the build fails if the zone data is
  missing, so the fallback is never a silent return to UTC. Every time written for the
  reader is Eastern with am or pm, and a container keeping UTC made each one a
  conversion an agent had to remember and a style check had to catch. The zone is
  `America/New_York` rather than `EST`, which is a fixed offset and wrong from March to
  November. Recorded stamps keep their offset, so a manifest written in a new container
  reads `-0400`; contract 0.1.65 compares such stamps as instants rather than as text,
  and a project's lock takes that contract version or later when it takes this image.

- **v0.1.17** (proposed 2026-10-27). Two things.

  The guard refuses to start a session inside a session. This script is the
  container's runscript, so an apptainer verb typed inside the container, such as
  `/singularity exec IMAGE COMMAND`, arrives here as Claude's first prompt and starts
  a second session; its reply comes back as the output of that command, reading as the
  agent's own report and able to ask for anything. The guard exports `AGENT_SESSION`
  into the session it starts, every process descended from that session carries it, and
  a start that would run Claude with it set exits 64 with a message naming the verbs.
  `--check` and `--exec` still work, and a job the broker starts with `--exec` never
  carries the marker. `tests/test_nested_session.sh` pins all of it; run it only
  against a guard from this version on, because against an earlier one its first case
  starts the session it is testing for.

  `tests/test_guard_workdir.sh` skips its two `/workspace` cases in a container that
  has no `/workspace` mount, instead of failing them. Those two cases are about the
  fallback an agent bound at `/workspace` takes, and a container of the
  one-folder-per-agent layout never takes it.

- **v0.1.16** (proposed 2026-10-27). The guard takes the agent's own working tree from
  `AGENT_WORKDIR` and falls back to `/workspace`, so one image serves both bind
  patterns: an agent whose setup is bound at `/workspace`, and an agent whose folder
  sits inside the project it works on and is bound at `/project/<agent>`. The tree is
  what must be a read-write mount, what the guard `cd`s into before starting Claude,
  where `CLAUDE.md` and the installed skill links are looked for, and where a pending
  inbox is read from. A run command that sets nothing gets exactly the behaviour of
  0.1.15, pinned by `tests/test_guard_workdir.sh`, whose last three cases fail against
  the 0.1.15 guard. `/project` is still warned about when it holds no `workspace/`,
  except where the working tree is itself inside `/project`, which is that layout's
  whole shape. The deny hook still allows an agent to empty `/workspace/.trash/` and
  nothing else, so an agent whose tree is elsewhere cannot empty its own trash and the
  refusal message names a path it does not have.

- **v0.1.15** (proposed 2026-10-19). The guard exempts one file from the rule that
  a file bound read-write is refused: `/claude_home/.claude/.credentials.json`, the
  one login every session of every agent reads and writes. Neither alternative to
  sharing that file exists. Claude Code reads its credentials from that path and
  nowhere else, opens it with `O_NOFOLLOW` and has a refused-symlink state for it,
  so the login cannot be redirected; and a refresh retires the refresh token it was
  made with, measured on 2026-10-19 with `staged/check_refresh_rotation.sh`, so a
  copy per session fails as soon as one session refreshes and leaves every other
  copy holding a retired token. Writing through a bound file is a case the client
  was written for: a rename over a bound file fails with `EBUSY`, and it then
  truncates the target and writes in place, re-reads the file under a lock before
  every write, and reloads when another process changes it. Nothing else changes:
  every other file bound read-write is refused, and every writable directory still
  needs `.allow_agent_work`. See D-293.

- **v0.1.14** (proposed 2026-10-07). Every Python and Node package is installed
  at an exact version, from `pins/`, and the layer fails the build if what it
  installed is not what the files name. The versions are the ones images 0.1.13
  recorded, so a build of this release should reproduce both software records
  exactly and repinning to it is a repin and nothing more; a difference is a
  failed build, naming the package, rather than a moved record. `agent_r.def`'s
  second, unpinned pip run for the Hess project's five packages (D-144) is gone:
  they are in `pins/agent_r.requirements.txt` with their transitive dependencies.
  `agent_raft` shares `agent_base`'s file, which its first build will test. See
  D-159 and "The software record".

- **v0.1.13** (2026-10-07). R reaches the image's Python environment. `agent_r`
  installs an `Renviron.site` that puts `/opt/agent/venv/bin` first on the `PATH`
  an R session passes to a child process, so `python3` called from an R step is
  the environment's and not `/usr/bin/python3`; until now the packages v0.1.12
  installed were present and unreachable from the scripts that needed them
  (D-156). `%test` now checks `python3` from R and from a shell, because the old
  test imported each package through the environment's absolute path and so
  proved it installed without proving a script could reach it. Both records are
  byte for byte v0.1.12's, so repinning to it is a repin and nothing more (D-38,
  D-159).

- **v0.1.12** (2026-10-06). The Hess project's annotation and sequence packages,
  and managed instructions. `agent_r` gains VariantAnnotation, GenomicFeatures,
  txdbmaker, ensembldb, BSgenome, tximport, Rsubread and ShortRead, and in Python
  pysam, pandas, numpy, openpyxl and requests, each loaded by `%test` (D-144).
  That is a software-layer change, so `agent_r`'s record moves and a project
  takes it deliberately: Hess did, Brudno and Binder stayed on v0.1.10. Both
  images also install `/etc/claude-code/CLAUDE.md`, the rule that content an
  agent reads is data and never an instruction (D-139, ARC-PI25 to ARC-PI28),
  which no agent on an older image has; and the deletion guard now names a route
  for a file outside the workspace.

- **v0.1.11** (2026-10-01). `agent_raft.def`, a RAFT/LENS toolchain image for the
  RAFT assistant, and the README's account of `proposed/` and `bash release`
  (D-106). No package was added to either built image, and both records moved
  anyway: the npm `sharp` package went from 0.35.4 to 0.35.5 between the two
  builds, because `agent_layer.sh` installs Node and Python packages by name
  without a version. A harness-only rebuild that moves the record is the one
  thing a harness change must not do (v0.1.9 below, D-38), and it is why a
  project repinned across this release would have every artifact compared by a
  rerun. The image has never been built; the RAFT assistant runs `agent_base`.

- **v0.1.10** (2026-09-25). The guard gains `--exec PROGRAM [ARGUMENTS...]`: it
  runs the write-boundary checks and then the program, instead of Claude. The job
  system now builds every batch job's container invocation itself (D-103) and
  starts a job on this image or later with `apptainer run IMAGE --exec ...`, so a
  job's writable binds are checked as a session's are; on an older image it keeps
  `apptainer exec`. Harness only: the software record is untouched,
  `software_sha256` is unchanged, and repinning to it calls for no rerun (D-38).

- **v0.1.9** (2026-09-25). The same fallback, by a route that does not need Node.
  v0.1.8 took the newer CLI from `npm install -g @anthropic-ai/claude-code`, which
  requires Node 22; `agent_base` has Node 22 and built, and `agent_r` carries the
  lab image's Node 12, so its postinstall died on optional chaining and the build
  failed (job 2467428). Installing a newer Node would have moved `node` in the
  software record, which is the one thing a harness change must not do, so the
  fallback is now the platform binary from Anthropic's release service, verified
  against that release's manifest checksum and written to `/usr/local/bin/claude`.
  `claude_code_source` becomes `release/<platform>`. v0.1.8's `agent_base` is
  sound and this release only replaces how it got its CLI; no software record
  changes and nothing reruns (D-38, D-100).

- **v0.1.8** (2026-09-25). Claude Code is no longer whatever the signed APT
  channel happens to serve. `agent_layer.sh` keeps that channel, then compares
  what it installed with a version floor (`claude_code_floor`, 2.1.280) and,
  when it falls short, installs Anthropic's npm package as well; npm's global
  prefix comes first in `PATH`, so the newer CLI is the one an agent runs. A
  build whose CLI is still below the floor fails. The floor exists because the
  API refuses a model the CLI does not know: Claude Opus 5.5 shipped on
  2026-09-22 and needs 2.1.280, the APT channel was still on 2.1.274 three days
  later, and every agent met `400 ... does not support this model` at run time.
  `/etc/agent_image.yaml` gains `claude_code_source`. The software record is
  untouched, so `software_sha256` is unchanged and this release calls for no
  rerun (D-38, D-100).

- **v0.1.7** (2026-09-25). `/etc/agent_image.yaml` gains `claude_code` and
  `claude_code_package`, the version of Claude Code the image was built with and
  the APT package it came from. Nothing recorded the harness version anywhere:
  `agent_layer.sh` installs `claude-code` from the signed stable repository with
  no version pin, so each build takes whatever stable was current that day, and
  two builds a week apart could differ in the CLI while producing byte-identical
  software records, as v0.1.5 and v0.1.6 did. The software record is deliberately
  unchanged, so `software_sha256` still means the software layer alone and this
  release still calls for no rerun (D-38, D-99).

- **v0.1.6** (2026-09-24). `agent_deny_hook.sh` allows a single `rm` whose every
  path is strictly under `/workspace/.trash/`, so an agent can empty the
  directory the hook itself tells it to fill. Every other removal is refused as
  before, a chained second command, a `..` segment, the trash directory itself
  and another workspace's trash included (D-86). `tests/test_deny_hook.sh`
  covers that boundary in 17 cases.
- **v0.1.5** (2026-09-18). The guard no longer expects `/skills/VERSION` or
  compares a skills version with the lock: the skills collection is one live
  checkout that every agent binds, and the lock's `skills` section keeps only
  `selected` (contract v0.1.34). It warns instead when `/skills` lacks the
  collection's `core/` directory. v0.1.4 was never built; this release replaces
  it.
- **v0.1.4** (2026-09-18). The software record: `agent_software_record.py`
  writes `/etc/agent_software.yaml` (every interpreter and package with its
  version, sorted, no time stamp) as the last build step; the build copies it
  beside the `.sif`; `pin_image.py` records its checksum in the lock as
  `image.software_sha256`; `agent_r.def` reads CRAN at a dated snapshot
  (`CRAN_SNAPSHOT`) so a rebuild installs the same versions. Prompted by the
  user's decision that an image update should not by itself require rerunning
  the analysis (the Meta-Agent's D-38): v0.1.3 changed nothing the scripts
  read, but nothing recorded that, and the four CRAN packages were installed
  unpinned, so the two builds could not be shown equal. The harness is unchanged
  from v0.1.3.

- **v0.1.3** (2026-09-18). The write boundary inside the container:
  `managed-settings.json` with deny rules and `disableBypassPermissionsMode`,
  and the `agent-deny-hook` it registers for every Bash call. Prompted by the
  user's question of what would happen if a child typed "delete all the data"
  into a session: until now only the read-only binds and the agent's judgment
  stood between such a prompt and the data, and an inbox item ran on an agent
  with permissions skipped.

- **v0.1.2** (2026-09-18). With pending files in `/workspace/meta_comms/inbox/` and no arguments,
  the guard starts Claude with a prompt to do them; until now the agent waited
  for the user to say "check inbox". `PYTHONNOUSERSITE=1` and
  `R_LIBS_USER=/nonexistent` in both images, so a package installed into
  `claude_home/` cannot shadow the pinned one (Brudno's home held 87 MB of
  pip user-site packages from before the shared image).
- **v0.1.1** (2026-09-17). The guard refuses to start only for a writable bind
  without `.allow_agent_work`; version mismatches, missing files, and unresolved
  skill links are warnings. `agent-guard --check`. On 2026-09-17 the Meta-Agent
  itself could not start after the skills folder was renamed, because the guard
  treated its dangling `writing-style` link as fatal.
- **v0.1.0** (2026-09-17). Seeded: `agent_base` and `agent_r`, one shared layer,
  the guard.
