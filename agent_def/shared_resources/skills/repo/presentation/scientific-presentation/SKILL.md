---
name: scientific-presentation
description: Build a scientific presentation whose narrative is a sequence of answerable questions: slide hierarchy, figure selection, what each slide states, how deeply to explain for a given audience, and what belongs in speaker notes. Use when building or revising a deck, a report or a review bundle from declared claims and existing figures. Does not redraw figures and does not decide what a project may claim.
---

# Scientific Presentation

Shape a presentation so the logic is easy to follow without oversimplifying the
analysis. A deck should read as a sequence of questions:

**Why are we asking this? → What does each panel test? → What does the figure
show? → What did we learn?**

This skill covers narrative and slide craft. Panel labelling and legends are
`scientific-figure-assembly`; traceability and citation placement are
`presentation-citations`. What a project may state, which decks exist and what
each audience receives are the contract's and the user's, not this skill's.

## Core slide structure

* PRS-P02: For an analysis slide, prefer this order:
  1. **Main question**
  2. **Context**
  3. **Panel-level questions and answers**
  4. **Figure**
  5. **Legend**
  6. **Results**
  7. **What we found**
* PRS-P03: Not every slide requires every section, but use the structure
  whenever it improves comprehension.

## Start each slide with a question

* PRS-Q01: State the scientific or analytical question being answered in the
  slide title.
* PRS-Q02: Ask a question the analysis can actually answer.

Prefer:

> Is sequencing depth associated with the apparent treatment effect?

over:

> Sequencing depth analysis

## Motivate the question with brief context

* PRS-C01: Add `Context.` immediately below the title when the reason for
  asking the question is not self-evident.
* PRS-C02: Use one or two sentences.
* PRS-C03: Draw the context from a general analytical concern, the experimental
  design, a potential confounder, an observation from an earlier slide, a
  preliminary analysis that needs testing, a limitation of the assay, or a
  question raised by collaborators.
* PRS-C04: Do not repeat the answer in the context section.

Example:

> **Context.** Detection of a transcript becomes more likely as sequencing depth
> increases. Before comparing positive-cell fractions across conditions, we need
> to determine whether the calling rule itself is depth-dependent.

## Choose the figure that answers the slide's question

* PRS-D01: Give a slide one main question, and show the figure that answers it.
* PRS-D02: Where several figures bear on a question, show the one whose declared
  plotting input is closest to the statement being made, and reference the others.
* PRS-D03: Do not show a figure the slide does not discuss.
* PRS-D04: Do not split one question across two slides to fit a figure, or
  combine two questions onto one slide because their figures are small.
* PRS-D05: A figure that would answer the question but does not exist is a
  request to whoever owns the analysis, never a redrawing.

## Answer a panel's question from the panel

A reader looks at the panel while reading its answer. An answer that comes from a
calculation the panel does not show makes the figure look as though it says something
it does not.

* PRS-A01: Ask of a panel only a question that panel can answer from what it plots.
* PRS-A02: When a stated result rests on a calculation the figure does not plot, say
  that it is not plotted, where the result is given and not later.
* PRS-A03: Keep a panel's answer conceptual: the conclusion with one or two anchor
  numbers beside it, and the exhaustive ranges in `Results.`, a table or the
  provenance.
* PRS-A04: Order a panel's statement: what is plotted, then the observation, then what
  it permits, then the limitation that bears on it.
* PRS-A05: Write a reader-facing slide so that it is intelligible without the
  provenance slides. Exact thresholds, checksums, alternative implementations and audit
  mechanics belong on the supporting slides.
* PRS-A06: Say why an analysis exists before giving its implementation. The problem it
  solves comes first; method names and thresholds follow.
* PRS-A07: Ask a panel a question that names its groups, its measurement and the
  relationship asserted between them. "What does this panel show?" is not a question,
  and neither is the same sentence covering two panels at once. Where no declared claim
  comes from a panel, the question still names the comparison and the answer says the
  project states no finding from it.
* PRS-A08: Where a claim's reading depends on a comparison the figure does not plot,
  request that panel from whoever owns the analysis (PRS-D05). PRS-A02's note that a
  calculation is not plotted is for a calculation the reading does not depend on; it does
  not stand in for the evidence a stated result rests on.

Example, where the panel plots the comparison the result rests on:

> **A. Does the arm ranking change when sequencing depth is matched?** It changes for 3
> of the 8 signatures over the five transduced arms. The panel plots each arm's mean
> score before and after matching, on the same retained cells.

Example, where the project states no finding from the panel:

> **C. How does the stored mitochondrial percentage distribute across arms?** It is
> plotted per cell, by arm. The project states no finding from this panel.

## Keep a separate Results section

* PRS-R01: State what the data show under `Results.`
* PRS-R02: Include the important quantitative observations: effect sizes,
  ranges, percentages, counts, correlations, enrichment scores, rankings,
  notable genes or pathways.
* PRS-R03: Do not turn Results into another methods section.
* PRS-R04: Panel labels may also be used in Results when separate panels have
  distinct quantitative findings, but do not mechanically label every sentence.

Prefer:

> **Results.** Median sequencing depth ranges from 1,956 to 15,745 counts per
> cell, an approximately 12-fold difference.

over:

> **Results.** The plot shows that there are differences between groups.

## End with "What we found"

* PRS-W01: Head the closing section `What we found.` rather than `Conclusion.`
* PRS-W02: Answer the slide's main question directly.
* PRS-W03: Distinguish what the data support, what remains uncertain, and what
  the analysis cannot establish.
* PRS-W04: Do not simply repeat the Results section.

Example:

> **What we found.** The treatment group has a stronger interferon-response
> transcriptional program after depth matching. This difference is robust to the
> analytical choices tested, but the experiment lacks biological replication, so
> it should be interpreted descriptively.

## Separate measurement from biological interpretation

* PRS-M01: Use technically precise terms.
* PRS-M02: Do not casually equate:
  * transcript detection with expression,
  * transcript expression with protein abundance,
  * CAR RNA with surface CAR protein,
  * transcript burden with transduction efficiency,
  * pathway enrichment with pathway activity,
  * metabolic transcriptional programs with metabolic flux,
  * analytical robustness with biological replication,
  * cells with biological replicates.

Prefer `glycolysis-associated transcriptional program` over `increased glycolysis`.

* PRS-M03: Say so where a threshold is relative or arbitrary. `in the top third of the
  pooled compartment` is a label; `high` on its own reads as an established state.
* PRS-M04: Keep three things apart in wording: what was observed, what a model
  inferred, and the biological state neither establishes.

## Name groups consistently

A reader should never have to infer that two phrases name the same group, or that
one phrase names two groups.

* PRS-L01: Define each group once, by the rule that selects it, and use the same
  label for it throughout the presentation.
* PRS-L02: Give groups selected by different rules different labels, even when
  they overlap: a detected transcript, a model classification and a stricter
  comparison subset are three groups.
* PRS-L03: Do not describe a group by a property its selecting rule does not
  establish. A cell a model classifies as background is not thereby shown to lack
  the thing it was classified on.
* PRS-L04: Never use an artifact ID or other internal identifier to name data, an
  analysis or a group in a slide title, question, answer, legend, caption or
  finding: a reader will not look up what it means. Use a short descriptive name.
  Identifiers appear only on provenance pages and tables, where each one stands
  beside the name the reader saw, so the two are matched there.
## Treat limitations proportionately

* PRS-T01: Do not bury limitations.
* PRS-T02: Do not let limitations overwhelm every slide.
* PRS-T03: Mention a limitation on the slide where it affects interpretation.
* PRS-T04: Reserve repeated global limitations for the final synthesis slide
  rather than restating the full caveat on every figure.
* PRS-T05: Put an assumption a quantity depends on beside that quantity, not further
  down in `Results.`

## Build continuity between slides

* PRS-N01: Motivate a slide using something learned previously whenever
  possible.

A good presentation should feel like a sequence of questions rather than a
collection of unrelated plots.

Example:

> **Context.** The previous slide showed strong sequencing-depth differences
> across conditions. We therefore test whether the state signatures themselves
> depend on depth.

## Distinguish validation from discovery

* PRS-V01: Say so when a result was already apparent in preliminary analysis.
* PRS-V02: Do not imply that a reanalysis discovered something new when it
  primarily confirmed it, quantified it, controlled a confounder, localized it
  to a cell population, tested robustness, or clarified its biological
  interpretation.

## Avoid overstating negative evidence

* PRS-G01: State what the data do not support rather than asserting a negative.

Prefer `The data do not support the doublet explanation.` over `These cells are
definitely not doublets.`, and `No independently identifiable batch variable was
found.` over `There is no batch effect.`

## Match depth to the audience without changing the claim

* PRS-U01: Vary how much is explained, never how strongly it is stated. The same
  result is described in the same terms at every level of depth.
* PRS-U02: For a reader close to the analysis, keep the analytical reasoning: what
  was controlled, what was tested, which alternatives remain open.
* PRS-U03: For a reader further from the analysis, keep the question, the figure,
  the result and its limitation, and move the analytical apparatus to speaker notes
  or an appendix rather than deleting it.
* PRS-U04: Never adjust a hedge to suit an audience. A result that is descriptive
  is described as descriptive to everyone who sees it.
* PRS-U05: When a shown statement refers to something a given audience does not
  receive, reword that statement for that audience rather than removing the
  reference and leaving the sentence dangling.

## Speaker notes

* PRS-K01: Put in the speaker notes what a presenter needs to answer the obvious
  question from the floor: the number behind a statement, the alternative that was
  ruled out, the reason for a threshold.
* PRS-K02: Do not put in the speaker notes anything the slide needs in order to be
  read correctly on its own. A deck is read without its presenter more often than
  with one.
* PRS-K03: Do not introduce in the speaker notes any statement the presentation
  does not already support.

## Final synthesis slide

* PRS-F01: End a substantial analysis with a slide framed as a question, such
  as **What does this dataset support, and what remains unresolved?**
* PRS-F02: Useful subsections include:
  * **What can we conclude?**
  * **What analytical explanations were tested?**
  * **What can we not rule out?**
  * **What else did the analysis clarify?**
  * **What experiment or data would resolve the remaining questions?**
* PRS-F03: Finish with one concise `What we found.` statement representing the
  strongest claim the experiment actually supports.

## Keep prose compact and natural

* PRS-S01: Write slides that are readable while presenting.
* PRS-S02: Prefer short sentences and familiar scientific language.
* PRS-S03: Avoid unnecessarily formal prose, excessive hedging, unexplained
  jargon, long strings of subordinate clauses, and statements that merely
  describe what a plot looks like without explaining why it matters.
* PRS-S04: Preserve important numbers and technical details, but remove words
  that do no work.
* PRS-S05: Write each slide so the audience can follow the reasoning and judge
  the result themselves. Explain a step in familiar terms rather than displaying
  the technical apparatus behind it; a slide that leaves the reader impressed
  but unable to restate the result has failed.
* PRS-S06: A slide is where an invented contrast, an announced significance, a
  closing aphorism and an inflated adjective are most tempting and least
  affordable, because the audience cannot reread. The formulaic patterns
  `COM-F13` to `COM-F27` name are removed from slide text, speaker notes and
  captions as from anything else.

## Workflow for a slide

* PRS-B01: For each slide, work in this order:
  1. Identify the actual question the analysis answers.
  2. Write the title as that question.
  3. Add brief context explaining why the question matters.
  4. Select the figure that answers it, and map its panels
     (`scientific-figure-assembly`).
  5. Write Results, preserving the quantitative information.
  6. Write `What we found` as the direct answer to the slide question.
  7. Check for overstatement or confusion between measurement and biological
     inference.
  8. Check that the slide logically motivates the next slide.
* PRS-B02: Do not modify the underlying analysis, figure, or presentation design
  unless explicitly asked.

## Final quality check

* PRS-X01: Before considering a slide finished, confirm that:
  * the title is a question,
  * the reader understands why the question matters,
  * the figure shown is the one that answers the question,
  * the legend explains what is plotted,
  * Results report the important observations and numbers,
  * `What we found` answers the main question,
  * measurement is not confused with biological interpretation,
  * limitations are stated where they materially affect the conclusion,
  * the wording does not claim more than the experiment supports,
  * the slide naturally connects to the surrounding analysis.
