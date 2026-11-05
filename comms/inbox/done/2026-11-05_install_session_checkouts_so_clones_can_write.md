# Install session check-outs, so clones of three agent types can write

From the session Mario, 2026-11-05.

## Decision

The user decided this in the session Mario: later sessions of the Meta-Agent, the project manager and the analysis agent write the agent's own folder by check-out, all sessions share one Git working tree, and the job spool and releases stay with the primary. This widens a filesystem boundary, and the user's answers are the approval the rule file requires for a boundary change (`META-X01`). The record to install is `MQ107` in `records_and_rules.md`.

## What is ready

All of it is in `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Mario/workspace/drafts`, drafted against commit 46f5cf5:

* `tools/checkouts.py`, `tools/session_checkout.py`, `tools/test_checkouts.py`: new files for `tools/`.
* `patches/`: `launch_agent`, `clone_setup`, `inbox`, `test_clone_launch`, and `commit_audits` for the job system. Full patched copies are in `tools/` and `jobs/`.
* `jobs/test_commit_held.py`: new file for the job system's `tools/`.
* `skills/session-checkouts/SKILL.md`: new core skill.
* `pre-commit`: Git's hook for this repository.
* `records_and_rules.md`: the decision record, the requirement text and the requirement-change report.

## What was verified

* `test_checkouts.py`, on NFS: every check passed, including three sessions committing in a tight loop and six racing for one path.
* `test_commit_held.py`: every check passed.
* In a sandbox copy of `tools/`: `test_launch_agent.sh`, `test_clone_launch.sh`, `test_clones.py`, `test_clone_setup_imports.py`, `test_inbox_delivery.py` and `test_tool_index.py` pass.
* `--print-binds` from the sandbox for meta, Dotti analysis and Dotti project manager: each clone keeps its folder read-write with the spool read-only. A later session of any other type stays a reader, which the fixture cases in `test_launch_agent.sh` check.

## What could not be settled here

* No clone that writes has started in a real container, because this session has no Apptainer.
* `test_commit_audits.py` ends in an IndexError in this session, with and without the patch.

## Do these in order

1. Commit the `commit_audits` patch and `test_commit_held.py` in the job system's source folder, and have it released. This comes first: until it is live, a host commit can take a file a session has checked out.
2. Install the tools, the patches, the skill and `pre-commit` at `.git/hooks/pre-commit`, with mode 755.
3. Apply `records_and_rules.md`, run `check_history.py` on each changed rule file, and regenerate the state.
4. Run `tools/inbox.py --install` on this agent and on each project's manager and analysis agent, when no session of that agent is live.
5. Start one clone of this agent and confirm its `--print-binds` list, a `take`, a refused edit and a `commit`.

The launcher creates `comms/checkouts/` at the next start of a clone, which is what turns enforcement on for that agent. A session already live keeps its old binds until it restarts.

## Outcome (2026-11-05, primary session 15478283)

Installed, in the order the item gives, bar two steps this session cannot take.

1. **The job system's part is released as 0.2.95** (`047ef3f` here, released by the broker's own pass): the host's commit of an agent's folder excludes every path the folder's `comms/checkouts/` says a session holds, with three checks. `test_commit_audits.py` ends in an IndexError with and without the patch, which predates it and is on the worklist.
2. **The tools, the patches and the skill are in** (`afdfe16`): `checkouts.py`, `session_checkout.py` and `test_checkouts.py` in `tools/`, the patched launcher, clone setup, inbox installer and clone-launch test, and `core/session-checkouts` in the shared skills with its changelog entry. 52 checks pass in the check-out suite, including three sessions committing in a tight loop and six racing for one path, and the launcher, clone-start, clone, clone-setup, inbox-delivery, tool-index and stop-hook suites pass with them. Both launcher listings now say a clone writes by check-out rather than calling it a reader, which the patch left reading "reader".
3. **The record and the rules are in** (`0aa1514` here, `cb3fc52` in the analysis domain): `MQ107`, `ARC-CM18` and `ARC-CM19` modified with `ARC-CM23` to `ARC-CM27` added in both copies of the specification, `META-M21`, `META-M26` and `META-W06` modified with `META-M30` added in both copies of this agent's rules, the reader-clone skill's opening, and the two type rules. One change to the draft: the manager's requirement is `PM-S10`, because `PM-S09` is already that file's requirement about a project's tabled revisits (`IFM-I06`).
4. **The hooks are not rewritten anywhere.** `inbox.py --install` refuses on every project agent: a project's agent folder is read-only to this session, which is the rule that sends such a change to a host script. `staged/reinstall_session_hooks.sh` does it, and this session corrected its list of the agents that belong to no project, which still named the archived older layout for Loki and Heimdall and nothing for the Resource Audit. Running it is the user's.
5. **Git's pre-commit hook is not placed.** This session's permission layer refuses to write an executable Git hook, so `drafts/pre-commit` at `.git/hooks/pre-commit`, mode 755, is the user's to place.

What follows from 4 and 5: until that script runs, no agent carries the guard, so the mechanism is inert and nothing of the old behaviour changed; until the Git hook is placed, a commit a session makes is not refused for a file it does not hold. The first start of a clone that writes creates `comms/checkouts/` and is what turns the guard on for that agent, and the verification the item's last step asks for waits on it.
