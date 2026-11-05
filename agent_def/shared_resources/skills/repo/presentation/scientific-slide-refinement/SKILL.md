---
name: scientific-slide-refinement
description: Refine scientific analysis slides so each slide has a clear question, motivated context, panel-level question/answer labels, panel-matched legends, concise results, and a defensible take-home finding. Preserve the existing analysis and figures unless explicitly asked to redesign them.
---

# Scientific Slide Refinement

Improve scientific analysis presentations so the logic is easy to follow without
oversimplifying the analysis. The presentation should tell a sequence of:

**Why are we asking this? → What does each panel test? → What does the figure
show? → What did we learn?**

* SLD-P01: Do not redesign figures, change analyses, or remove technical detail
  unless explicitly asked.

## Core slide structure

* SLD-P02: For an analysis slide, prefer this order:
  1. **Main question**
  2. **Context**
  3. **Panel-level questions and answers**
  4. **Figure**
  5. **Legend**
  6. **Results**
  7. **What we found**
* SLD-P03: Not every slide requires every section, but use the structure
  whenever it improves comprehension.

## 1. Start each slide with a question

* SLD-Q01: State the scientific or analytical question being answered in the
  slide title.
* SLD-Q02: Ask a question the analysis can actually answer.

Prefer:

> Is sequencing depth associated with the apparent treatment effect?

over:

> Sequencing depth analysis

Prefer:

> Which genes distinguish the three primary conditions?

over:

> Differential expression

## 2. Motivate the question with brief context

* SLD-C01: Add `Context.` immediately below the title when the reason for
  asking the question is not self-evident.
* SLD-C02: Use one or two sentences.
* SLD-C03: Draw the context from a general analytical concern, the experimental
  design, a potential confounder, an observation from an earlier slide, a
  preliminary analysis that needs testing, a limitation of the assay, or a
  question raised by collaborators.
* SLD-C04: Do not repeat the answer in the context section.

Example:

> **Context.** Detection of a transcript becomes more likely as sequencing depth
> increases. Before comparing positive-cell fractions across conditions, we need
> to determine whether the calling rule itself is depth-dependent.

## 3. Give every figure panel a question and apparent answer

* SLD-A01: If the figure has panels A, B, C, D, give each panel a corresponding
  short question and answer near the top of the slide.
* SLD-A02: Treat these as navigation aids, not replacements for the legend or
  results.
* SLD-A03: Keep them short enough to scan quickly.
* SLD-A04: Use cautious wording when appropriate: Yes. No. Mostly. Not
  obviously. The data suggest so. Substantially. Only in some conditions.
* SLD-A05: Do not imply certainty beyond what the figure supports.

Example:

> **A. Does sequencing depth differ across conditions? Yes, substantially.**  
> **B. Does gene detection show the same pattern? Yes.**  
> **C. Is mitochondrial content similarly different? No obvious systematic difference is apparent.**

## 4. Make panel labels consistent everywhere

* SLD-L01: Match panel lettering across the figure itself, the panel-level
  questions, the figure legend, and results text when panel-specific results
  are discussed.
* SLD-L02: Do not use positional descriptions such as top, bottom, left, or
  bottom right when panel labels already exist.
* SLD-L03: For multi-panel figures sharing common methods, state the common
  information once and then map the panels.
* SLD-L04: Do not invent panel labels for a figure that genuinely consists of
  one panel.

Replace:

> Legend. Top: counts per cell. Bottom left: gene counts. Bottom right: mitochondrial fraction.

with:

> **Legend. A:** Counts per cell. **B:** Gene counts. **C:** Mitochondrial fraction.

Common methods stated once:

> **Legend.** UMAP of 6,596 T cells after normalization, feature selection, PCA,
> and clustering were recomputed within the T-cell compartment. **A:**
> Experimental condition. **B:** Unsupervised cluster. **C:** Sequencing depth.

## 5. Preserve a real figure legend

* SLD-E01: Do not let the panel questions replace the figure legend.
* SLD-E02: Explain in the legend what is plotted, which cells or samples are
  included, relevant normalization or transformation, thresholds or reference
  lines, and important methodological details needed to understand the figure.
* SLD-E03: Keep interpretation mostly out of the legend.
* SLD-E04: Prefer concise, direct descriptions.

## 6. Keep a separate Results section

* SLD-R01: State what the data show under `Results.`
* SLD-R02: Include the important quantitative observations: effect sizes,
  ranges, percentages, counts, correlations, enrichment scores, rankings,
  notable genes or pathways.
* SLD-R03: Do not turn Results into another methods section.
* SLD-R04: Panel labels may also be used in Results when separate panels have
  distinct quantitative findings, but do not mechanically label every sentence.

Prefer:

> **Results.** Median sequencing depth ranges from 1,956 to 15,745 counts per
> cell, an approximately 12-fold difference.

over:

> **Results.** The plot shows that there are differences between groups.

## 7. End with "What we found"

* SLD-W01: Head the closing section `What we found.` rather than `Conclusion.`
* SLD-W02: Answer the slide's main question directly.
* SLD-W03: Distinguish what the data support, what remains uncertain, and what
  the analysis cannot establish.
* SLD-W04: Do not simply repeat the Results section.

Example:

> **What we found.** The treatment group has a stronger interferon-response
> transcriptional program after depth matching. This difference is robust to the
> analytical choices tested, but the experiment lacks biological replication, so
> it should be interpreted descriptively.

## 8. Separate measurement from biological interpretation

* SLD-M01: Use technically precise terms.
* SLD-M02: Do not casually equate:
  * transcript detection with expression,
  * transcript expression with protein abundance,
  * CAR RNA with surface CAR protein,
  * transcript burden with transduction efficiency,
  * pathway enrichment with pathway activity,
  * metabolic transcriptional programs with metabolic flux,
  * analytical robustness with biological replication,
  * cells with biological replicates.

Prefer:

> glycolysis-associated transcriptional program

over:

> increased glycolysis

unless metabolism was measured directly.

Prefer:

> scFv-detected cells

over:

> CAR-positive cells

when positivity is based only on RNA detection.

Prefer:

> CAR transcript burden

over:

> transduction efficiency

when the analysis measures RNA counts rather than the fraction of cells actually
transduced.

## 9. Treat limitations proportionately

* SLD-T01: Do not bury limitations.
* SLD-T02: Do not let limitations overwhelm every slide.
* SLD-T03: Mention a limitation on the slide where it affects interpretation.
* SLD-T04: Reserve repeated global limitations for the final synthesis slide
  rather than restating the full caveat on every figure.

Examples:

> Condition-aligned technical effects cannot be separated from biology.

> These states are not independent biological replicates.

> The result is descriptive because there is one manufacturing sample per condition.

> RNA-seq cannot distinguish ambient RNA from genuine off-target transduction here.

## 10. Build continuity between slides

* SLD-N01: Motivate a slide using something learned previously whenever
  possible.

A good presentation should feel like a sequence of questions rather than a
collection of unrelated plots.

Examples:

> **Context.** The previous analysis showed that the unusual CD19+ cells do not
> have elevated doublet scores. We next ask whether their transcriptional
> identity supports a T+B doublet explanation.

> **Context.** The previous slide showed strong sequencing-depth differences
> across conditions. We therefore test whether the state signatures themselves
> depend on depth.

## 11. Distinguish validation from discovery

* SLD-V01: Say so when a result was already apparent in preliminary analysis.
* SLD-V02: Do not imply that a reanalysis discovered something new when it
  primarily confirmed it, quantified it, controlled a confounder, localized it
  to a cell population, tested robustness, or clarified its biological
  interpretation.

Prefer:

> The reanalysis strengthens and clarifies a signal already visible in the
> preliminary analysis.

## 12. Avoid overstating negative evidence

* SLD-G01: State what the data do not support rather than asserting a negative.

Prefer:

> The data do not support the doublet explanation.

over:

> These cells are definitely not doublets.

Prefer:

> No independently identifiable batch variable was found.

over:

> There is no batch effect.

Prefer:

> We cannot distinguish these explanations using this dataset.

over choosing one explanation without supporting evidence.

## 13. Keep prose compact and natural

* SLD-S01: Write slides that are readable while presenting.
* SLD-S02: Prefer short sentences and familiar scientific language.
* SLD-S03: Avoid unnecessarily formal prose, excessive hedging, unexplained
  jargon, long strings of subordinate clauses, and statements that merely
  describe what a plot looks like without explaining why it matters.
* SLD-S04: Preserve important numbers and technical details, but remove words
  that do no work.
* SLD-S05: Keep an adjective or adverb on a slide only where it rules something
  out. A slide gives the reader no room to resolve a qualifier that separates
  nothing, and they read it as a distinction the deck never explains (`COM-Q01`,
  `COM-Q02`).
* SLD-S06: Call one thing by one set of words across every slide in the deck,
  taking them from the thing's stored name where it has one (`COM-Q05`,
  `GAN-T17`).
* SLD-S07: Remove the formulaic patterns `COM-F13` to `COM-F27` name from slide
  text, speaker notes and captions: an invented contrast, an announced
  significance, a closing aphorism, an imposed list of three, an inflated
  adjective. An audience reading a slide once has no way to recover the content
  from under them.

## 14. Final synthesis slide

* SLD-F01: End a substantial analysis with a slide framed as a question, such
  as **What does this dataset support, and what remains unresolved?**
* SLD-F02: Useful subsections include:
  * **What can we conclude?**
  * **What analytical explanations were tested?**
  * **What can we not rule out?**
  * **What else did the analysis clarify?**
  * **What experiment or data would resolve the remaining questions?**
* SLD-F03: Finish with one concise `What we found.` statement representing the
  strongest claim the experiment actually supports.

## Workflow when refining an existing deck

* SLD-K01: For each slide, work in this order:
  1. Identify the actual question the analysis answers.
  2. Rewrite the title as that question.
  3. Add brief context explaining why the question matters.
  4. Map each existing figure panel to A/B/C and so on.
  5. Add a short question and apparent answer for each panel.
  6. Rewrite the legend using those same panel labels.
  7. Rewrite Results for clarity while preserving quantitative information.
  8. Rewrite `What we found` as the direct answer to the slide question.
  9. Check for overstatement or confusion between measurement and biological
     inference.
  10. Check that the slide logically motivates the next slide.
* SLD-K02: Do not modify the underlying analysis, figure, or presentation
  design unless explicitly requested.

## Final quality check

* SLD-X01: Before considering a slide finished, confirm that:
  * the title is a question,
  * the reader understands why the question matters,
  * every labeled panel has a corresponding panel question,
  * panel labels match between figure, questions, legend, and Results,
  * the legend explains what is plotted,
  * Results report the important observations and numbers,
  * `What we found` answers the main question,
  * measurement is not confused with biological interpretation,
  * limitations are stated where they materially affect the conclusion,
  * the wording does not claim more than the experiment supports.
  * the slide naturally connects to the surrounding analysis.
