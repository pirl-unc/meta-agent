# Meta-Agent Image Build and Run Instructions

## Repository layout

The Meta-Agent repository is mounted directly at `/workspace` when the image runs;
its layout is in the repository's `README.md`, and `CLAUDE.md` is the authoritative
Meta-Agent specification.

## The image

The Meta-Agent runs in the shared `agent_base` image: Git, Claude Code, Graphviz, PowerPoint and slide tooling, LibreOffice rendering, supporting Python and Node utilities, and no R. Two recipes build it from one software layer, in `agent_def/shared_resources/images/`:

- `agent_base.def`, for Apptainer, which is what the cluster runs and what every project's lock pins.
- `Dockerfile`, for Docker, for a machine with no Apptainer, which a Mac is.

Both copy the same files and run the same `agent_layer.sh`, so the software a session gets is installed by one script; the container format, the test step and the way a run binds folders are what differ. The folder's own README owns the recipe's details and its release; this page owns building and running the agent.

`images/` is bound into the Meta-Agent at `/managed/agent_resources/images` so it can maintain the definitions and pin builds into project locks; no other agent mounts it.

## Required persistent mounts

The Meta-Agent requires:

1. its own Git repository mounted read-write at `/workspace`;
2. a persistent writable Claude runtime home mounted at `/claude_home`.

The repository root must contain:

```text
.allow_agent_work
CLAUDE.md
```

`/claude_home` does not require `.allow_agent_work` because it contains Claude runtime state rather than an agent-managed resource.

## Managed resources

Additional resources are mounted only when they exist and are needed.

Recommended container layout:

```text
/managed/
├── projects/
│   ├── project_a/
│   └── project_b/
├── agent_resources/
│   ├── contracts/
│   └── skills/
├── auditing_agents/
├── loki/
├── heimdall/
└── scientific_context/
```

Every explicitly mounted resource root under `/managed` must:

1. be mounted read-write; and
2. contain `.allow_agent_work`.

For example:

```bash
touch /host/path/project_a/.allow_agent_work
touch /host/path/agent_resources/contracts/.allow_agent_work
touch /host/path/agent_resources/skills/.allow_agent_work
```

Missing optional resources are fine. Do not create empty resources merely to satisfy the image.

## Contract and skills repositories

The shared contract and skills resources use the versioned-resource pattern:

```text
contracts/
├── repo/
└── versions/
    └── v0.1.6/
```

Only versions that some project pins keep a worktree; the release tags in `repo/`
preserve the rest.

and similarly:

```text
skills/
├── repo/
└── versions/
```

Because linked Git worktrees may be mounted at a different path inside the container, add every worktree with relative links:

```bash
cd /managed/agent_resources/contracts/repo
git worktree add --relative-paths --detach ../versions/vX.Y.Z vX.Y.Z
```

The same applies to the skills and images repositories.

`--relative-paths` sets `extensions.relativeWorktrees` in the repository. Git first understood that extension in 2.48; the cluster's own Git is older and refuses every command in these repositories with `fatal: unknown repository extension found: relativeworktrees`. Run Git for the three shared repositories from the Meta-Agent container, which ships Git 2.53. Apptainer builds need no Git and run on the host.

## Run on the cluster, with Apptainer

Do not write the command by hand. The agent's row in `agent_registry.yaml` is the authority on what is bound and in which mode, and `tools/start_agent.sh` builds the command from that row and from `system/config.yaml`.

**On a login node:** from the Meta-Agent repository root. It opens a `tmux` session holding an interactive allocation holding the container, so a dropped connection leaves the session running; `tmux attach -t meta-1` returns to it. Run it again while that session is open and the next one is a reader, which reads everything and writes only its own workspace.

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
bash tools/start_agent.sh meta
```

**On a login node:** to read the command before running it, or to copy it to a machine with no launcher. It prints every bind with its mode, the image version and the working tree, and starts nothing.

```bash
cd /proj/bgvincentlab/users/dbortone/agent_work/meta
python3 tools/launch_agent.py meta --dry-run
```

To build a release of the image, see "Release and build" in `agent_def/shared_resources/images/README.md`: the build is a batch job and the release is the user's to run.

## Build and run on a Mac, with Docker

For a machine that holds a clone of this repository and no cluster: reading and editing the design, and running a session against this repository and a domain of its own. There is no Slurm on a Mac, so there is no job broker and no unattended session; a session there is one you drive.

**On your Mac:** from the image definitions folder of the clone. The build runs the same software layer as the cluster's recipe and then the same whole-image checks, and it ends with the image's own identity and the first lines of its software record. It needs the network, and it has not been timed on a Mac; the same software layer under Apptainer, on the cluster, takes twenty to forty minutes.

```bash
cd ~/agent_work/meta/agent_def/shared_resources/images
docker build -t "agent_base:$(tr -d '[:space:]' < VERSION)" .
```

**On your Mac:** from the clone, to start a session with Remote Control on, so it can be driven from claude.ai/code or the Claude app while this terminal stays open. `--continue` or `--resume ID` picks up an earlier session. `tools/run_meta_docker.sh` is the counterpart of `tools/start_agent.sh`: it binds this repository at `/workspace`, a Claude home beside the clone, and the skills collection where every agent's skill links point, and it writes the `.allow_agent_work` the guard requires of a writable bind. It binds every `*_agent_def` folder beside the clone at the same name under `/managed`, read-write because this agent writes a domain's definitions, and `PROJECTS` names a sibling folder of that domain's projects to bind the same way (`analyses` on the cluster, `stories` on a machine that writes stories). A machine carrying neither starts with the other three binds. The first run signs Claude Code in and leaves the login in that home, so later runs come straight up. `--print` shows the command without running it, and `--check` runs the guard's checks and starts nothing.

```bash
cd ~/agent_work/meta
bash tools/run_meta_docker.sh
```

Four differences from the cluster, and what each means for you:

- **The image runs on your Mac's own architecture.** On Apple silicon that is arm64, and the cluster's images are amd64, so the two are not byte-identical and nothing should pin a Docker build. If a package refuses to install, `--platform linux/amd64` builds the cluster's architecture under emulation, several times slower.
- **Nothing checks the image version against a lock.** The guard compares what it finds with a project's lock only where a lock is bound, and on a Mac there is none, so it starts and says what it could not check.
- **No job system.** The broker calls `sbatch`, `squeue`, `sacct` and `scancel` and refuses to start without them, so a Mac session submits nothing and asks for no unattended session. Everything an agent would queue, it does itself or hands to you.
- **The container runs as root, which is Docker's default.** Under Docker Desktop the files it writes beneath your home still appear as yours, because the file sharing maps ownership; on a Linux host they would be root's. `bash tools/run_meta_docker.sh --print` gives you the command to copy if you want to add `--user` yourself.

## The shared skills

`/workspace/.claude/skills/` holds one link per installed skill, each pointing at `/managed/agent_resources/skills/repo/core/<name>`, and `CLAUDE.md` imports `communication-style/SKILL.md`, so the skills collection must be mounted at that path or no session loads the prose rules. `python3 tools/inbox.py <workspace> --install` writes the links.

## Self-maintenance

The Meta-Agent may directly edit its own Git-tracked files under `/workspace`, including:

- `CLAUDE.md`;
- `docs/agent_architecture_spec.md`;
- `docs/meta_agent_build.md`;
- `agent_def/shared_resources/images/` (the two recipes and the shared layer), through the `images` bind;
- diagrams, tests, and helper scripts.

The Meta-Agent is not a pinned dependency and does not need versioned worktrees. Ordinary Git history provides review and rollback.

Changing an image definition does not modify the running image. Rebuild the image, with a new `VERSION`, to apply the change.

## Project resource locks

Projects pin only shared resources that can affect generated analysis outputs, in
`contract.lock.yaml` at the project root (the Analysis Contract's
`schemas/contract-lock.schema.yaml` defines it):

```yaml
contract:
  version: v0.1.6
  commit: <exact commit>
skills:
  version: v0.4.0
  commit: <exact commit>
  selected:
    - write-commit-message
    - writing-style
image:
  name: agent_r
  version: "2026-09-17"
  sha256: <checksum of the built .sif>
  path: <host path of the built .sif>
```

Audit agents, Loki, Heimdall, the Scientific Context Review, and the Meta-Agent are not project-locked, and neither is the `agent_base` image they run in. Evaluator outputs should record their exact revision where useful for traceability.
