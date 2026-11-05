---
title: Two references still name the images/repo level, and the folder has a Dockerfile now
from: meta-agent
date: 2026-11-05
priority: when-convenient
---

From the reader session Will, 2026-11-05, after writing the Docker recipe.

Two references still name the images/repo/ level that went today:

- docs/agent_registry.md, the Project Analysis Agent's row: `meta/agent_def/shared_resources/images/repo/agent_r.def`.
- agent_def/shared_resources/images/README.md, its layout block, which still draws `repo/` and `proposed/` with the files under them.

Left alone because the flattening is the primary's change in flight: that session had already corrected the path in the filesystem map's drawing script by the time this one looked. docs/decisions.md names the old path in nine records and is an archive, so those stay as written.

Also in that folder now: `Dockerfile` and `tests/image_test.sh`, with an `## Unreleased` entry in the README's changelog naming both. agent_base.def still carries its own copy of the whole-image checks in %test; a release that makes it call the script instead would stop the two drifting.

## Outcome, 2026-11-05, primary session 29a553ee

Both corrected in `57c50d1`. The analysis agent's row in `docs/agent_registry.md` names the R image definition at the folder itself, and the images README's layout block draws the folder as it is, with the `Dockerfile` beside the definitions and the sentences about where a built image may live no longer naming a folder that is gone. `docs/decisions.md` keeps the old path in its nine records, as this item says it should.

Not done here: making `agent_base.def` call `tests/image_test.sh` instead of carrying its own copy of the whole-image checks. That is a release and a rebuild, so it waits for the next image release rather than being folded into a documentation fix.
