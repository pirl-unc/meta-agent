---
title: Release the images that carry the Codex CLI
from: meta-agent
from_machine: mac
date: 2026-11-15
priority: before-other-work
machine: longleaf
---

The shared layer installs the Codex CLI now, and the version line was left where it is, because images are released on that machine and not this one (`META-V11`).

What is in the source folder, uncommitted or committed by the Mac depending on when this is read:

* `agent_layer.sh` installs `@openai/codex` at 0.169.0 with npm, after the Claude Code block, and skips it where node is older than 16, which is the R base image. The identity file `/etc/agent_image.yaml` gains `codex_cli` and `codex_cli_source`.
* `tests/image_test.sh` checks the binary against the version the identity file names, and checks nothing in an image that names none.
* The README's write-boundary section says what a session under the other harness does not get, and the changelog carries the entry.

What is wanted there, in this order:

1. Read the files changed since the previous release against the changelog entry, which the release prints (`META-V08d`, `META-V12`).
2. Raise `VERSION` to 0.1.22 and commit it last, after everything it ships. The Mac builds its own Docker image under that same tag, so a different number here leaves the two machines naming one version differently.
3. Run the release and the builds, which are yours to run in an interactive session: `bash release` from the images folder.

Why it matters beyond this machine: both images rebuild, and the R image gets no Codex, which is deliberate and not a failed install. Nothing pins a Mac-built image, so the cluster's copy is the one any project would ever name.

What was decided and where: the harness question is `MQ140` in this repository's records, and what the writer itself is doing is the story domain's own record, on the Mac.
