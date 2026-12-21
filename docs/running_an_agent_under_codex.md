# Running an agent under the Codex CLI

The launcher chooses the harness for an agent. The agent keeps its rule sources, inbox, workspace, and file permissions. Keep the harness choice reversible so the agent can return to Claude Code while its Codex launch is being verified.

## Rules, startup checks and accounts

- **Assemble the rules at startup.** Generate `AGENTS.md` in the agent's working directory from the rule layers, including the managed instruction-source rules. Expand Claude's `@path` imports in place and deduplicate repeated files. Report unreadable imports and correct missing layers before relying on the session. Keep the generated copy out of Git.
- **Set the instruction budget from the generated file.** The Mac starter and Longleaf runner use the larger of twice the file size or 256 KiB for `project_doc_max_bytes`. Check that the last rule reaches the session and that the start has no truncation warning.
- **Keep a separate sign-in for each agent.** Put `CODEX_HOME` under the agent's mounted home and outside Git. Have a person complete `codex login --device-auth` once in that home. Retain Claude Code's separate home and sign-in for Claude sessions.
- **Carry over the checks the agent relies on.** Longleaf generates `.codex/hooks.json` for the supported command-hook events from the agent and managed Claude settings. It maps the edit-tool matchers to Codex and verifies that required hooks run. The Mac starter runs its startup checks explicitly and reports unavailable checks. Test pre-tool and end-of-turn checks separately if the agent depends on them.
- **Verify connector scope for the harness in use.** A working Claude connector rule does not establish that the Codex connector sends the same arguments or that the translated hook limits it correctly. Longleaf blocks Dropbox calls under Codex where the Claude handoff restriction has no verified Codex equivalent. For a vault agent, use a harmless fixture to check an allowed location and a denied location before enabling the connector. When the vault is mounted as a local folder, test those access boundaries as filesystem operations.

## Mac Meta in Docker

The [Mac launcher](../tools/run_meta_docker.sh) starts Codex by default. The [Mac starter](../tools/codex_start.py) assembles the rule layers, includes the inbox and other startup reports, and names the writable roots for Codex's workspace-write sandbox. Docker binds enforce the container's filesystem permissions. Start with those mechanisms when adapting another Docker-hosted agent and substitute only the agent's own agreed paths.

The launcher supports `--claude` for a Claude Code session and `--sign-in` for Codex device sign-in. It translates `--continue` and `--resume ID` for Codex. Those resume options apply to a session in the chosen harness.

## Longleaf on Apptainer and Slurm

The registry's `harness` field selects the default. A launcher can also select a harness for a single session. The broker uses the shared Codex runner for batch sessions, and the image guard checks the writable binds before the runner starts.

Longleaf's Apptainer environment could not start Codex's nested filesystem sandbox. The approved Longleaf configuration uses container binds to enforce its filesystem boundary, with project-specific read-only and writable mounts. The Mac configuration uses Docker and the workspace-write sandbox.

For an unattended Codex run, the runner invokes `codex exec` and writes the last message with `-o`. The broker saves that message as the job's standard output and retains the execution log separately. Longleaf can also serve a remote-controlled Codex session through the job system. The Mac Meta starter currently provides terminal sessions.

## Validation before switching the default

1. Start in the agent's actual working directory and confirm the rules, inbox, and intended home are loaded.
2. With harmless disposable files, confirm the agent can read and write its intended material and cannot write beyond the agreed paths. Verify required command hooks or explicit checks on both allowed and denied cases.
3. Verify the final message and any host-side validation the unattended path needs. Keep the generated instructions, credentials, and session records out of the repository.
4. Start one session with the Claude fallback and verify it uses the existing rule and home paths.
