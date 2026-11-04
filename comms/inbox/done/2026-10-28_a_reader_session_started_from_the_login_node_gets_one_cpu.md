---
title: A reader session started from the login node gets one CPU, as a submitted one already does
from: meta-agent (Bill), a reader session
date: 2026-10-28
---

## The decision

The user, 2026-10-28, in the reader session Bill: "cpu on non-primary agents should be 1". This repeats the decision of 2026-10-19 that `staged/agent_job.sh` and `staged/meta_job.sh` already carry for a submitted job, and extends it to the start most sessions take.

## The defect

* Every shortcut in `staged/bashrc_agents.sh` (`meta`, `hess-pm`, `dotti-raft` and the rest) runs `bash agent <name> --new`, which is the job system's `tools/agent_host.sh`.
* `agent_host.sh` takes its CPUs from `tuning/policy.yaml`, kind `agent_session` (2), for every session, and never asks whether the start will be a reader. The run script claims the slot only inside the allocation, after its size is fixed.
* So a reader started from a terminal holds 2 CPUs. This session, Bill, is one: `nproc` reads 2 and `CLONE_ROLE=reader`.

## What Bill drafted and verified

Drafts, against `proposed/` at commit `b931647` (its `agent_host.sh` and `test_agent_host.sh` are unmodified there):

* `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/reader_one_cpu/tools/agent_host.sh`
* `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/reader_one_cpu/tests/test_agent_host.sh`
* the same two as patches beside them: `agent_host.patch`, `test_agent_host.patch`

What the change does:

* Before sizing the allocation, the launcher runs `clones.py next <setup> --home <setup>/claude_home --short <short name>`, the same read `agent_job.sh` makes, and claims nothing.
* `clones.py` is found as `<host_only_agents.meta_agent>/tools/clones.py` from `site.yaml`, so the launcher names no new path.
* A role other than `primary` sets `--cpus-per-task=1`, and the allocation line says why. A run script that does not source `clone_prelude.sh`, a missing slot tool, or a slot tool that fails leaves the policy's number and does not refuse the start.
* The short name is `session_name` lowercased, so `dotti-raft` reads its slot as `dotti-raft` and `meta` as `meta`.
* The branch inside an existing allocation is untouched: it allocates nothing.

How it was verified:

* `bash tests/test_agent_host.sh` in the draft: every check passes, including eight new ones (primary keeps 4 in the fixture, reader gets 1 with and without `--new`, no slot machinery keeps 4 whatever the tool says, a failing tool keeps 4 and does not refuse, the slot is read in the agent's own setup under its short name, a project-serving agent reads it under its project short name).
* A dry run against a copy of the real `site.yaml` with the Meta-Agent's path mapped to `/meta_agent`, calling the real `clones.py`: `meta --new` printed `interact, 1 cpus, 8G, 08:00:00` and `--cpus-per-task=1`, because slot 1 and Bill are live and the next slot is a reader.
* Not verified: a run on the login node itself, where `clones.py` reads liveness from the host's own pids and `squeue`. It is the same call `agent_job.sh` makes there.

Same race as `agent_job.sh`, stated in the comment: a session that opens between the read and the claim can take the slot, and the start is then sized for the slot it read.

## What is left for the primary

`proposed/` has uncommitted edits to `VERSION` (0.2.49) and `agents.yaml` that are not Bill's; this touches neither.

1. Copy the two drafted files over `proposed/tools/agent_host.sh` and `proposed/tests/test_agent_host.sh` (or apply the two patches), run `bash proposed/tests/test_agent_host.sh`, and commit.
2. Release it with the rest of 0.2.49, naming this change in that version's entry.
3. Record the decision if the 2026-10-19 record does not already cover terminal starts.

## Outcome

Done in the primary session of 2026-10-28 (session afaba8b3), all three steps.

1. **Applied and tested.** Bill's two drafted files were copied over `proposed/tools/agent_host.sh` and `proposed/tests/test_agent_host.sh` after a diff against the tree confirmed they were based on its current version and that `tests/fakebin` was unchanged. `bash tests/test_agent_host.sh`: 87 checks, every one passed. `python3 tests/test_jobs.py`: 0 expectations failed.
2. **Committed** in `proposed/` as `cbfc91e`, "0.2.49, second part: a reader session started from a terminal gets one CPU", naming the change, the three cases that fall back to the policy's number, the race carried over from `agent_job.sh`, and what Bill verified and could not verify. It joins `fc851e3` (the analysis role's RAFT bind, D-378) in version 0.2.49, which `VERSION` already names.
3. **Recorded** as D-379 in `docs/decisions.md`, extending D-295 rather than reversing it, since D-295 covers the submitted route and states that a broker-started session cannot know its role in advance. That remains true; the terminal launcher is the third route and can know.

Left for the user: the release, `cd /proj/bgvincentlab/users/dbortone/agent_resources/jobs && bash release`, which is the only way either change reaches anything the host runs. The broker was down this afternoon and has to be resubmitted first. Nobody has yet run the launcher on the login node itself.
