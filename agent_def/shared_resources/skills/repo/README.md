# Agent Skills

Canonical shared collection of Claude Code skills for the agent system. One
repository, organised by category, mounted as it is by every agent. Each agent
receives only the skills it needs.

A skill is a directory holding `SKILL.md` with YAML front matter (`name`,
`description`) followed by the procedure. That is the format Claude Code reads
from `.claude/skills/<name>/SKILL.md`.

## Layout

```text
repo/
├── CHANGELOG.md
├── core/                    # housekeeping any agent may use
├── bioinformatics/          # analysis procedures (created on first use)
├── presentation/            # deliverable-shaping procedures
├── audit/                   # for audit agents (created on first use)
├── adversarial/             # for Loki (created on first use)
├── scientific_context/      # for the scientific-context auditor (created on first use)
├── tools/
│   ├── validate_skills.py
│   ├── install_skills.py
│   └── skills_common.py
└── tests/
```

Skill names must be unique across categories because they are installed flat.
Categories are declared in `tools/skills_common.py`; add one there before
creating its directory.

## One checkout, no versions

The collection is not a versioned resource. Every agent binds this checkout,
`agent_resources/skills/repo`, read-only at `/skills`; there is no `versions/`
directory, no release tag and no `VERSION` file. A change committed here is what
every agent reads at its next session start. The Meta-Agent decided this after
the versioned layout had made each skill change a release, a worktree, a lock
edit in every project and a run-command edit for every agent, for content that
never changes a generated output: a skill tells an agent how to work; the
scripts it writes are what reproduce the analysis, and the contract, the image
and the shared software they depend on stay pinned.

A project's `contract.lock.yaml` still has a `skills` section, but it names only
the skills installed for the analysis agent:

```yaml
skills:
  selected:
    - write-commit-message
    - scientific-slide-refinement
```

`CHANGELOG.md` keeps a dated entry per change so a reader can tell what a skill
said when; Git history is the exact record.

## Installing skills into an agent

The analysis agent mounts the collection read-only at `/skills`, next to
`/contract`, and reads its skills from `workspace/.claude/skills/`. The project
root (and so the lock) is not mounted into the analysis agent, so the installer
runs where the lock is visible: on the host at the project root, or in the
Meta-Agent. Point `--collection` at the checkout and `--mount-path` at where the
agent will see it:

```bash
cd <project>
python3 "$SKILLS_DIR/tools/install_skills.py" --lock contract.lock.yaml \
    --collection "$SKILLS_DIR" --mount-path /skills --into workspace/.claude/skills
```

It creates one symlink per selected skill (`workspace/.claude/skills/<name>
-> /skills/<category>/<name>`), removes symlinks for skills no longer selected,
and leaves project-local skill directories alone. The links dangle on the host
and resolve inside the agent's container. `--check` verifies without changing
anything; `--mode copy` copies instead of linking. The symlinks are committed in
the project so the selection is visible in Git while the content comes from the
mount.

Project-specific skills stay in the project's `.claude/skills/` as ordinary
directories, versioned with the project. Promote one here when a second project
needs it.

## The writing style

`core/communication-style` is assigned to every agent. Its `SKILL.md` holds the prose
rules themselves, not a pointer to another file. Each agent's `CLAUDE.md` imports
it with `@.claude/skills/communication-style/SKILL.md`, so the rules load in every
session.

## Validation

```bash
python3 tools/validate_skills.py
python3 -m pytest -q          # or: python3 tests/test_skills.py
```

Standard library only, so the checks run inside any agent image.

## Changing a skill

Edit the skill, add a dated `CHANGELOG.md` entry, run the validation above, and
commit in this checkout. No tag, worktree, lock or run command changes. An agent
whose session is open reads the new text at its next session start.

The repository has no worktrees and no `relativeWorktrees` extension, so any
Git, the cluster's included, can read and commit it, and an agent's result can
record its commit with `git -C /skills rev-parse HEAD`.
