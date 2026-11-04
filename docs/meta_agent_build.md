# Meta-Agent Image Build and Run Instructions

## Repository layout

The Meta-Agent repository is mounted directly at `/workspace` when the image runs;
its layout is in the repository's `README.md`, and `CLAUDE.md` is the authoritative
Meta-Agent specification.

## The image

The Meta-Agent runs in the shared `agent_base` image, defined in
`agent_resources/images/repo/agent_base.def` and built as that directory's README
describes. It includes Git, Claude Code, Graphviz, PowerPoint and slide tooling,
LibreOffice rendering, and supporting Python and Node utilities, and no R. This
repository keeps no image definition. `images/` is bound into the Meta-Agent
at `/managed/agent_resources/images` so it can maintain the definitions and
pin builds into project locks; no other agent mounts it.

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
git -C /managed/agent_resources/contracts/repo \
    worktree add --relative-paths --detach ../versions/vX.Y.Z vX.Y.Z
```

The same applies to the skills and images repositories.

`--relative-paths` sets `extensions.relativeWorktrees` in the repository. Git first understood that extension in 2.48; the cluster's own Git is older and refuses every command in these repositories with `fatal: unknown repository extension found: relativeworktrees`. Run Git for the three shared repositories from the Meta-Agent container, which ships Git 2.53. Apptainer builds need no Git and run on the host.

## Run

**In an interactive session:** run this from the Meta-Agent repository root, inside the `tmux` and `srun --pty` lines the README's run block opens with. It mounts the repository itself as `/workspace` and leaves you at the agent's prompt:

```bash
apptainer run \
    --containall \
    --cleanenv \
    --no-mount home,cwd,hostfs,bind-paths \
    --pwd /workspace \
    --bind "$PWD:/workspace:rw" \
    --bind "/host/path/meta_claude_home:/claude_home:rw" \
    /host/path/agent_resources/images/versions/<version>/agent_base.sif
```

Example with one analysis project plus shared contract and skills:

```bash
apptainer run \
    --containall \
    --cleanenv \
    --no-mount home,cwd,hostfs,bind-paths \
    --pwd /workspace \
    --bind "$PWD:/workspace:rw" \
    --bind "/host/path/meta_claude_home:/claude_home:rw" \
    --bind "/host/path/project_a:/managed/projects/project_a:rw" \
    --bind "/host/path/agent_resources/contracts:/managed/agent_resources/contracts:rw" \
    --bind "/host/path/agent_resources/skills:/managed/agent_resources/skills:rw" \
    --bind "/host/path/agent_resources/images:/managed/agent_resources/images:rw" \
    /host/path/agent_resources/images/versions/<version>/agent_base.sif
```

Additional projects can be mounted simultaneously:

```text
/managed/projects/project_a
/managed/projects/project_b
/managed/projects/project_c
```

Add auditing agents, Loki, Heimdall, or scientific-context resources only when they exist and are needed:

```bash
--bind "/host/path/auditing_agents:/managed/auditing_agents:rw" \
--bind "/host/path/loki:/managed/loki:rw" \
--bind "/host/path/heimdall:/managed/heimdall:rw" \
--bind "/host/path/scientific_context:/managed/scientific_context:rw"
```

## The writing-style skill

`/workspace/.claude/skills/writing-style` links to
`/managed/agent_resources/skills/repo/core/writing-style`, and `CLAUDE.md` imports
its `SKILL.md`, so the skills resource must be mounted at the path above for the
prose rules to load.

## Self-maintenance

The Meta-Agent may directly edit its own Git-tracked files under `/workspace`, including:

- `CLAUDE.md`;
- `docs/agent_architecture_spec.md`;
- `docs/meta_agent_build.md`;
- `agent_resources/images/repo/` (the definitions and the shared layer), through the `images` bind;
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
