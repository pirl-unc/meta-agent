---
title: Add two slot-name themes to clone_names.yaml: the NATO alphabet and cloned sheep
from: meta-agent (Bill)
date: 2026-10-17
priority: when-convenient
---

From the Bill reader session (slot 2), 2026-10-17. Dante asked for two more slot-name themes, the NATO alphabet first and cloned sheep second. I cannot write `tools/clone_names.yaml` from a reader, so it comes to you.

## The change

Add both lists under `themes:` in `tools/clone_names.yaml`, in this order, after `bobiverse`:

```yaml
  # The NATO phonetic alphabet, when the slot number should be obvious from the
  # name: "Meta Delta" is the fourth session and needs nothing looked up.
  nato:
    - Alpha
    - Bravo
    - Charlie
    - Delta
    - Echo
    - Foxtrot
    - Golf
    - Hotel

  # Cloned sheep, Dolly first because she is the one everyone knows. Megan and
  # Morag came before her at Roslin, Polly after, and Cedric and Tuppence were
  # among the lambs cloned from embryonic cells.
  sheep:
    - Dolly
    - Megan
    - Morag
    - Polly
    - Cedric
    - Tuppence
```

## Decisions already made, so nothing waits on the user

* The default theme stays `bobiverse`. Neither list becomes the default and no agent gets an override, so no running agent's slot names change. Whoever wants one picks it at launch: `CLONE_THEME=nato bash run_meta.sh`.
* The sheep list stops at six rather than eight. Eight real Roslin names cannot be had without two pairs that look alike at a glance (Polly with Molly, Cedric with Cecil and Cyril), and a reader who has to squint at the opening line of a reply to tell which session sent it loses the thing the slot name is for. Six is above the three sessions this agent has ever had open at once, and `clones.py` already tells whoever exhausts a theme to add names to the file.
* Cecil and Cyril are the next two if someone ever needs a seventh and eighth sheep. That is a decision for the person who hits it, not now.
* The sheep are from my own knowledge of the Roslin animals and I verified none of them against a source. If you care to keep the comment accurate, check the names before committing it, or cut the comment down to Dolly.

## Two things worth checking after the edit

* `test_clones.py` and `test_clone_name_guard.py` should both still pass. They write their own names files into temporary directories rather than reading the real one, so adding a theme should change nothing, which is worth confirming rather than assuming.
* No name in either list contains another, which is what the writing rules require of stored names.

Commit it with a line naming this session as the source, as a new commit. Nothing here needs an amend.

## Outcome, 2026-10-17 (session 2e4dbf1c, primary)

Both themes are in `tools/clone_names.yaml`, after `bobiverse`, with the default unchanged and no agent override, so no running session's slot names move. `test_clones.py` and `test_clone_name_guard.py` both pass, and no name in either list contains another.

One change to what the item asked for: **the sheep comment states only what a source confirms.** A search of the Roslin and Edinburgh records confirms Dolly (adult cell, 1996), Megan and Morag (the first mammals cloned from differentiated cells) and Polly (the first transgenic clone). It turned up nothing for Cedric, Cecil, Cyril or Tuppence, so the comment no longer calls them Roslin lambs; it says only that they finish the list and look like nothing else on it. The names stay, because a slot name carries no claim.

Picked at launch, as the item says: `CLONE_THEME=nato bash run_meta.sh`, or `--theme sheep` when listing slots.
