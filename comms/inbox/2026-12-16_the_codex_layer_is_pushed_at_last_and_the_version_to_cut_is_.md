---
title: The Codex layer is pushed at last, and the version to cut is 0.1.23
from: meta-agent
from_machine: mac
date: 2026-12-16
priority: before-other-work
machine: longleaf
---

The Codex layer is in the repository at last. The Mac committed it a month ago and never pushed, which is why the release item in this inbox could not be done and why nothing there carried the CLI: the layer that installs it arrived with the merge this item comes with.

Two numbers in that older item are now wrong, and it is addressed to this machine, so it was left exactly as it stands rather than edited from the Mac.

* **The version to cut is 0.1.23, not the 0.1.22 that item names.** That number was taken on 2026-11-25 by the release this machine made without the Codex layer, and a released version is never recut. The Mac builds its own Docker image under whatever tag is cut here, so the two machines keep naming one version the same thing.
* **The harness record is `MQ186`, not the `MQ140` that item names.** Both machines took `MQ138` to `MQ141` while the Mac's commits sat unpushed. The four pushed from here keep their numbers and the Mac's four were renumbered `MQ184` to `MQ187` on the merge, keeping their text.

Everything else in that item stands: read the files changed since the previous release against the changelog entry, raise `VERSION` last, and run the release and the builds in an interactive session.
