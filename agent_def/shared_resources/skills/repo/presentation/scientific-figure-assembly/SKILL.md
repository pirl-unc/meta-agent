---
name: scientific-figure-assembly
description: Assemble existing figure panels into a display for a presentation: panel lettering, per-panel questions and apparent answers, consistent labels across figure and text, and a real legend. Use when placing one or more already-generated figures onto a slide or into a report. Never licenses redrawing, recolouring, recropping or recomputing a figure.
---

# Scientific Figure Assembly

Place figures that already exist into a display a reader can navigate. The
panels, their content and their appearance come from the analysis; what this
skill governs is how they are lettered, labelled, described and read.

* PFA-Z01: Assemble only. Do not redraw a panel, change its scales, colours,
  crop or aspect, recompute what it shows, or generate a replacement.
* PFA-Z02: A display that needs a panel which does not exist is a request to
  whoever owns the analysis, and the presentation says what is missing rather
  than substituting a different panel.
* PFA-Z03: Do not combine panels from different chain states into one display.
  Panels shown together must come from the same version of the analysis.

## Give every panel a question and apparent answer

* PFA-A01: If the figure has panels A, B, C, D, give each panel a corresponding
  short question and answer near the top of the slide.
* PFA-A02: Treat these as navigation aids, not replacements for the legend or
  results.
* PFA-A03: Keep them short enough to scan quickly.
* PFA-A04: Use cautious wording when appropriate: Yes. No. Mostly. Not
  obviously. The data suggest so. Substantially. Only in some conditions.
* PFA-A05: Do not imply certainty beyond what the figure supports.

Example:

> **A. Does sequencing depth differ across conditions? Yes, substantially.**
> **B. Does gene detection show the same pattern? Yes.**
> **C. Is mitochondrial content similarly different? No obvious systematic difference is apparent.**

## Make panel labels consistent everywhere

* PFA-L01: Match panel lettering across the figure itself, the panel-level
  questions, the figure legend, and results text when panel-specific results
  are discussed.
* PFA-L02: Do not use positional descriptions such as top, bottom, left, or
  bottom right when panel labels already exist.
* PFA-L03: For multi-panel figures sharing common methods, state the common
  information once and then map the panels.
* PFA-L04: Do not invent panel labels for a figure that genuinely consists of
  one panel.

Replace:

> Legend. Top: counts per cell. Bottom left: gene counts. Bottom right: mitochondrial fraction.

with:

> **Legend. A:** Counts per cell. **B:** Gene counts. **C:** Mitochondrial fraction.

Common methods stated once:

> **Legend.** UMAP of 6,596 T cells after normalization, feature selection, PCA,
> and clustering were recomputed within the T-cell compartment. **A:**
> Experimental condition. **B:** Unsupervised cluster. **C:** Sequencing depth.

## Preserve a real figure legend

* PFA-E01: Do not let the panel questions replace the figure legend.
* PFA-E02: Explain in the legend what is plotted, which cells or samples are
  included, relevant normalization or transformation, thresholds or reference
  lines, and important methodological details needed to understand the figure.
* PFA-E03: Keep interpretation mostly out of the legend.
* PFA-E04: Prefer concise, direct descriptions.
* PFA-E05: Take what the legend states about the figure's content from the
  figure's own declared record, not from the panel's appearance. A legend
  written by looking at the picture is a second, unchecked description of it.
* PFA-E06: Keep sentences out of the picture. The image carries a short title,
  its axes, its key and its panel letters; a results subtitle, a source or
  method note, and a caveat belong in the legend, or on the slide that carries
  the question and the context.

## Ordering and grouping

* PFA-O01: Order panels in the order the slide's argument uses them, and letter
  them in that order.
* PFA-O02: Keep one panel per question wherever the existing figures allow it.
* PFA-O03: Where panels share an axis or a scale, say so in the legend; where
  they do not and a reader might assume they do, say that instead.
