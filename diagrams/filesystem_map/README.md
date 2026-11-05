# The filesystem map

One page set over the machine itself: the five top folders and what each holds, the tree three levels down with what each repository tracks and what it leaves on disk, where every agent's definition, instance and Claude home are, the released versions of each shared resource and what pins them, what nothing reads any more and what it costs to keep, what looks removable and is not, and where the written layout and the disk disagree.

```bash
python3 diagrams/filesystem_map/draw_filesystem_map.py
python3 diagrams/filesystem_map/draw_filesystem_map.py --no-sizes   # skip the du passes
```

It writes `FILESYSTEM_MAP.pdf` beside this file, which Git does not track (`META-D09`).

## What it measures, and what it does not

Every size, commit, pin, live session and ignore rule is read when it runs: `du` for the sizes, `git` for the repositories and their ignore rules, `tools/pins.py` for what pins each released version, `tools/live_sessions.py` for what is bound right now, and each project's lock for its image and its RAFT workflow release. Nothing is typed in, so a page that is out of date is a page that has not been redrawn (`META-D06`).

The full run walks the RAFT output of two projects, which is most of the disk on this machine, so it takes minutes. `--no-sizes` skips every `du` and prints "not measured" in their place, which is enough for the structure, the pins and the drift.

A size is apparent size, not blocks used, so a sparse file or a hard link is counted at its nominal length.

## What it is not

It is not a chart of the architecture and adds no third one (`META-D09`, `META-D10`): the architecture's two charts are the adversarial loop and the analysis, drawn from their schedule sources in the analysis domain's repository. This draws the filesystem the architecture sits in.

It does not replace the generated state. `docs/system_state.yaml` is the authority on what exists, what is pinned and what is built (`META-D05`), and `tools/system_state.py --check` says when it is stale. This page is measured from the filesystem rather than from the state, so the two can be read against each other.

## Reading the colours

* Green: tracked by a repository.
* Amber: on disk and outside Git, by an ignore rule that says why.
* Blue: the machine's own, in no repository and never copied to another machine.
* Red: nothing reads it.

## One thing the scan gets wrong if it is not told

An agent's skill links name container paths such as `/skills/core/<skill>`, which is where the skills collection is bound inside that agent's own container. Measured from a session that does not bind the collection there, every one of them looks like a broken link. `CONTAINER_ROOTS` in the script is the list of path prefixes that are read this way; they are counted and reported as what they are, and kept out of the list of what is out of date.
