---
title: Freeze the older Brudno project: a job-system change ready to install, two aliases out, two shortcuts out
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: freeze the Brudno project in the older shape now, and archive it with the rest of the older layout once Hess, Dotti and Binder have moved, with a clean audit round on the new layout's Brudno still the gate before that. Frozen means nothing writes into its folder any more; the folder stays exactly as it is, as a fallback. Its work runs in `agent_work/analyses/Brudno_InVivoCART_2026` through that project's `agent_registry.yaml`.

Why freezing rather than leaving it: it is still fully live in the job system (its analysis agent, its manager by its long name, the `brudno` and `brudno-raft` names, and every older auditor whose default project it is), and its repository was written at 7:58 pm Eastern on 2026-10-28, after the work had moved. Work landing there is work the new layout never sees.

## The draft

One commit, `33a4353`, on top of `proposed/` at `c681195`, in Bill's clone `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/jobs_registry`, branch `freeze`:

* `registry.py`: `site.yaml` may name `frozen_projects` (names under `projects`). A plan that would write into a frozen project's folder is refused with a message saying where its work runs; reading it stays allowed, so a Loki copy of it, Loki, the gamer and the resource audit run unchanged. The copy, which keeps the name, is reached through `layout_projects` and its registry and is not touched.
* `tests/test_frozen_project.py`: 8 checks. Every test file passes (`tests/test_*.py`, `tools/test_*.py`).

What Bill verified against the real `proposed/site.yaml` with `frozen_projects: [Brudno_InVivoCART_2026]` (older projects' paths mapped to where this container sees them): refused, the older Brudno analysis agent, the older Brudno manager, and the five auditors and the review at their default project; each of those six still plans against `project:Hess_DH82_Neoantigen_2026`; Loki, Heimdall, the gamer and the resource audit plan; the nine `brudno-*` agents plan as before.

## What is left for the primary

1. Fetch `33a4353` into `proposed/`, run the tests, commit.
2. In `proposed/site.yaml`: add `frozen_projects: [Brudno_InVivoCART_2026]`, and remove `agent_aliases` `brudno` (the older analysis agent) and `brudno-raft` (`{agent: raft, project: brudno}`). Keep `project_aliases: brudno`, which names the new layout's agents. Keep `projects.Brudno_InVivoCART_2026`, which the older auditors, Loki and the gamer still name as their default; that is fixed once, when the older layout is archived.
3. In `staged/bashrc_agents.sh`, remove `brudno-raft()` and `brudno-raft-job()`; the Brudno project uses no RAFT workflow. Keep the six new-layout Brudno shortcuts.
4. Raise `VERSION`, commit, and tell the user the release is ready. The user releases with Bill's batch script (`release_jobs.sbatch --yes` in the same workspace's `drafts/`), after reading the changes, which Bill will show.

Not covered by this, and said to the user: a start from the terminal by the older agent's long name (`bash agent Brudno_InVivoCART_2026`) runs its own run script and asks the registry for no plan, so the freeze does not stop it. It takes a deliberate act; making `agent_host.sh` refuse it is a second change, if wanted.

Then tell Bill's session the release is ready.

## Outcome, 2026-10-29, primary session ca407eeb: installed as 0.2.54, the release is the user's

1. **Done.** `33a4353` is in `proposed/` as `a1c18fa`, cherry-picked rather than fast-forwarded: `proposed/` had moved on by one commit, and rewriting a shared history is refused by the mirror from then on. Every test file passes, the new file's eight checks included.
2. **Done.** `site.yaml` names `frozen_projects: [Brudno_InVivoCART_2026]`; the `agent_aliases` `brudno` and `brudno-raft` are out; `project_aliases: brudno` and the `projects` entry stay. Backup: `site.yaml.bak.2026-10-29_before_freeze`.
3. **Done.** `staged/bashrc_agents.sh` no longer defines `brudno-raft()` or `brudno-raft-job()`. Backup: `bashrc_agents.sh.bak.2026-10-29_before_brudno_freeze`.
4. **Done.** `VERSION` is 0.2.54 and the release is put to the user, as a batch job with `--yes`, which is what they asked for. Bill's script is now `staged/release_jobs.sbatch` beside a new `staged/release_images.sbatch` of the same shape, so both releases run the same way and the copies the user submits are in one place.
5. **Done.** Bill's session has the item saying the release is ready and where its script now lives.

Not exercised here: the freeze against the real location. This container cannot see the older project's `contract.lock.yaml`, and the lock is read before the freeze is checked, so a plan for that project is refused for the missing lock rather than by the freeze. The fixture checks and Bill's mapped run are the evidence.

Left open on purpose, as the item says: a start from the terminal by the older agent's long name asks the registry for no plan, so the freeze does not stop it. Making `agent_host.sh` refuse it is a second change, for the user to want or not.
