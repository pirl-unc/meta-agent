---
title: The deck builder reads a lock block that no longer exists, and the one-line verification wording is measured to fit
from: meta-agent
date: 2026-11-05
priority: before-other-work
---

From the reader session in slot Bill, 2026-11-05, on the two changes the Dotti decks wait on. The user asked whether this slot and the primary could divide the work to get the decks sooner, then called it off when the fold finished; what this slot had already measured is below, so it is not measured again.

## The deck builder cannot run against any current lock

`/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/presenter/lib/presentation/build_deck.py` read `_lock["contract"]["version"]` with no guard, and the pinning change (`MQ95`) took that block out of every lock, so a presenter session raises `KeyError: 'contract'` before it lays out a slide. The sweep of 2026-11-04 repaired the five evaluator libraries, the Scientific Context Review and the presenter's review bundle; the deck builder was missed, and `build_review_bundle.py` still reads the same key once more, where it writes the bundle's `contract_lock_version`. Nothing told anyone, because the only thing that runs the builder is a presenter session, and none has run since.

## The one-line verification wording fits the whole full deck

Measured here, not estimated: with the provenance link and one link to the first check page on one line, a fit run of the Dotti full deck reports 0 columns over the floor, every text-page column at 10 pt or more, 48 independent-verification entries on 8 of 8 result slides. The library's tests then run 154 passed, 3 failed, 4 skipped: the two failures that read the full deck on disk clear at the first rebuild, and the third is the collaborators-guide test the Dotti presenter reported on 2026-11-03, which reads the collaborators guide out of the full deck's slide file.

How it was measured, so it can be repeated: the library copied into this slot's workspace, a stand-in project root that symlinks each folder of the Dotti project and carries a lock whose contract block names the release on disk, `PRESENTER_PROJECT` pointed at it, and `build_deck.py --project ROOT dotti_full --fit`, which writes nothing.

## The patch

Against `presenter/lib/presentation/build_deck.py` and `presenter/tests/presentation/test_audience.py` in the analysis domain's repository. It carries the contract repair, the wording, the link detection that resolves the new run, the mention test extended to the new text, and the removal of `ver_count_phrase`, which nothing calls once the wording changes; keeping that helper instead is your call. The review bundle's own line is not in the patch.

```diff
--- lib/presentation/build_deck.py.orig	2026-11-05 09:51:13.687941000 -0500
+++ lib/presentation/build_deck.py	2026-11-05 09:51:44.333867000 -0500
@@ -228,12 +228,19 @@
 # the lock's contract.path on the host, where the lock sits beside the workspace.
 _CONTRACT = Path("/contract")
 _lock = yaml.safe_load(lock_of(ROOT).read_text())
-if not (_CONTRACT / "VERSION").exists():
-    _CONTRACT = Path(_lock["contract"]["path"])
-# The contract version the project is pinned to, for the transparency slide, read from the lock
-# like the skills below rather than typed (PRE-M05). Each provenance slide keeps the version its
-# figure was made under, from the figure's own manifest.
-CONTRACT_VERSION = str(_lock["contract"]["version"])
+# A lock pins no contract since MQ95, so the block it used to carry may be absent; a copy that
+# still carries one is read by the release it names, as a held-out run is (MQ101).
+_named = _lock.get("contract") or {}
+if not (_CONTRACT / "VERSION").exists() and _named.get("path"):
+    _CONTRACT = Path(_named["path"])
+# The version of the contract this build read, for the transparency slide: the bound release's own
+# VERSION file, and the lock's version where a copy still pins one (PRE-M05). Each provenance slide
+# keeps the version its figure was made under, from the figure's own manifest.
+CONTRACT_VERSION = (((_CONTRACT / "VERSION").read_text().strip() if (_CONTRACT / "VERSION").exists()
+                     else "") or str(_named.get("version") or ""))
+if not CONTRACT_VERSION:
+    raise SystemExit(f"build_deck.py: no contract VERSION at {_CONTRACT} and none in "
+                     f"{lock_of(ROOT)}; the transparency slide cannot name the version.")
 # The transparency slide and the agent review bundle name the writing skills in force and the
 # skills collection's commit, both read here rather than typed into slide text (0.1.42,
 # presentation_provenance.md, "Transparency"): a hand-kept name goes stale silently, as
@@ -972,26 +979,6 @@
     return out
 
 
-def ver_count_phrase(ver, claims_order):
-    """What the result slide says about its entries: how many, from which audits, did not use the
-    analysis's own code."""
-    st = [r for r in ver if r.get("kind") != "bound"]
-    bd = [r for r in ver if r.get("kind") == "bound"]
-    cl = sorted({r["claim_id"] for r in st}, key=claims_order.index)
-    parts = []
-    if st:
-        parts.append(f"{len(st)} check{'s' if len(st) != 1 else ''} in the statistics audit{'s' if len(cl) > 1 else ''} of "
-                     + (" and ".join([", ".join(cl[:-1]), cl[-1]]) if len(cl) > 1 else cl[0]))
-    if bd:
-        parts.append(f"{len(bd)} of {'a bound' if len(bd) == 1 else 'bounds'} declared for "
-                     f"{'a step' if len(bd) == 1 else 'steps'} of {'their' if len(claims_order) > 1 else 'its'} evidence")
-    if len(parts) == 1 and st:
-        return f"{parts[0]} did not use the analysis's own code"
-    parts = [re.sub(r"^(\d+) checks? ", r"\1 ", x) for x in parts]
-    n = len(ver)
-    return f"{n} check{'s' if n != 1 else ''} did not use the analysis's own code ({'; '.join(parts)})"
-
-
 if DRY and not SHOW_CHECKS:
     print(f"dry run, {SPEC['id']} deck: audience {AUDIENCE} is shown no independent checks (PRE-U11); nothing written.")
     raise SystemExit(0)
@@ -1306,26 +1293,24 @@
     # ladder the two columns share (PRE-U21, PRE-U27, PRE-M10).
     avail = TXT_BOTTOM - top_in
 
-    # Under the legend, the full deck's analysis note and links (PCI-R01, PCI-V07): how many checks
-    # on the slide's claims did not use the analysis's own code, each shown in full on the slides
-    # after the figure page. A deck whose audience is shown no check carries none of this (PRE-U11),
-    # and a collaborators deck no note or link into a chain it does not have (PRE-U17).
+    # Under the legend, the full deck's analysis note and links (PCI-R01, PCI-V07): the provenance
+    # link, and how many checks on the slide's claims did not use the analysis's own code, linking
+    # to the first of the slides that show them after the figure page. A deck whose audience is
+    # shown no check carries none of this (PRE-U11), and a collaborators deck no note or link into
+    # a chain it does not have (PRE-U17).
     ver = slide_verification(fig)
     fig["verification"] = ver
     fig["ver_pages"] = verification_pages(ver)
     note = []
     if CHAIN:
         note.append([(analysis_note(fig), False, INK3)])
-        note.append([("Provenance →", True, ACC)])
+        # The provenance link and the checks on one line, which is what fits: the check pages run
+        # consecutively after the figure page, so one link to the first of them reaches every one.
+        line = [("Provenance →", True, ACC)]
         if SHOW_CHECKS and ver:
-            line = [(f"Independent verification: {ver_count_phrase(ver, s.get('claims') or [])}; each is shown in "
-                     f"full on the slide{'s' if len(fig['ver_pages']) > 1 else ''} after the figure:  ", False, INK2)]
-            for k in range(1, len(fig["ver_pages"]) + 1):
-                line.append((f"Independent checks, page {k} →", True, ACC))
-                if k < len(fig["ver_pages"]):
-                    line.append(("  ", False, INK2))
-            note.append(line)
-        elif SHOW_CHECKS:
+            line.append((f"   {len(ver)} independent check{'s' if len(ver) != 1 else ''} →", True, ACC))
+        note.append(line)
+        if SHOW_CHECKS and not ver:
             note.append([("Independent verification: no claim on this slide has a passing check that did not use "
                           "the analysis's own code.", False, INK3)])
     def note_height(lw):
@@ -1359,7 +1344,7 @@
             r = run(p, t, NOTE_PT, b, c)
             if t == "Provenance →":
                 link = r
-            elif t.startswith("Independent checks, page"):
+            elif "independent check" in t:
                 ver_links.append(r)
 
     _, f = tb(sl, Inches(rx), Inches(top_in), Inches(rw), Inches(avail))
--- presenter/tests/presentation/test_audience.py	2026-10-28 08:27:53.329191000 -0400
+++ /reader/scratch/deck_fix/presenter/tests/presentation/test_audience.py	2026-11-05 09:57:25.079502000 -0500
@@ -33,6 +33,8 @@
 def test_mentions_of_the_checks_are_found():
     for t in ["Independent verification: 3 checks in the statistics audit of C001 did not use the analysis's own code",
               "Independent checks, page 1 →",
+              "   3 independent checks →",
+              "   1 independent check →",
               "Independent checks of this result (page 1 of 2)",
               "Independently verified observation by checking:",
               "What is an independent check?"]:
```

## What is not done

The audit statement slide the user asked to have dropped from the collaborators deck is not drafted at all: the session was called off before that half. This slot read the user's word of 2026-11-04 as covering the Dotti deck only, so the narrower change, a per-deck setting rather than every collaborators deck, is what it would have written; nothing was put to the user about it.

Three Dotti deck inputs disagree with their manifests and stop both decks whatever the library does. They are the analysis agent's, and they went to the Dotti project manager in an item of the same date, so no presenter session should be commissioned before that manager reports them fixed.

The working copy, the stand-in project and this diff are in `/proj/bgvincentlab/users/dbortone/agent_work/meta/comms/clones/Bill/workspace/scratch/deck_fix/`, which the clone slot does not keep, so the diff above is the copy that lasts.

## Outcome (2026-11-05, primary session 15478283)

Both are in. The deck builder takes the contract version from the release it read, with the lock's where a copy still pins one, and stops with a sentence where neither answers; the review bundle's own read of that key is repaired with it, which this item said was not in its patch. The one-line verification wording was already in the drafted presenter patch from the other slot, so that patch carried it and `ver_count_phrase` went with it. The presenter's suite runs 156 passed with one failure that reads a project at `/project`, which is not bound here. The audit statement slide setting is in the same patch. Commit `eded039` in `analysis_agent_def`.
