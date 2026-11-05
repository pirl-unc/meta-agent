---
name: scientific-writing
description: Additional rules for scientific prose, applied together with communication-style. Use when writing or revising manuscripts, scientific reports, methods, results, summaries, abstracts, and figure or table captions.
---

# Scientific Writing

Follow `communication-style`. These rules add requirements specific to
scientific prose.

## Write about the science

* SCI-W01: Write about observations, methods, results, and interpretations
  rather than about the document that contains them.
* SCI-W02: Refer to a figure or table when the reference helps the reader
  locate evidence, not as a substitute for stating the result.

Prefer:

> CD8 T cells were more abundant in condition A than condition B.

over:

> Figure 2 shows that CD8 T cells were more abundant in condition A.

## Let evidence carry the claim

* SCI-E01: Do not tell the reader that a result is interesting, important,
  striking, robust, or concerning. State the evidence that makes it so.
* SCI-E02: Distinguish observations from interpretations.
* SCI-E03: Do not state an interpretation with greater certainty than the
  evidence supports.
* SCI-E04: Where the design has one sample per condition, describe what was observed
  rather than asserting an effect. Prefer `has a higher mean` or `the observed pattern
  is` over `differs`, `drives`, `distinguishes` or `the effect of`, and say that the
  comparison is between single samples.

Prefer:

> Mean size differed by only a few centimetres among most populations, but
> populations C and D differed by 25 cm.

over:

> The difference between populations C and D was particularly interesting.

## Preserve quantitative information

* SCI-Q01: Prefer effect sizes, measurements, counts, uncertainty, and other
  informative quantities to qualitative labels.
* SCI-Q02: Do not replace an available quantitative result with words such as
  *higher*, *strong*, *substantial*, or *robust*. An opening answer may state
  the direction or conclusion in words, provided the quantities follow in the
  explanation, figure, or table that supports it.
* SCI-Q05: Label each quantity with what was measured and what it is compared
  with. Name a ratio as the ratio it is (a module-score ratio is not a fold
  change in expression or pathway activity), and say which group is the
  numerator where that could be misread.
* SCI-Q06: Keep a qualification that materially changes an answer next to that
  answer.
* SCI-Q07: When one sentence combining a finding, its interpretation, and its
  limitations is hard to parse, split them into separate sentences or
  supporting bullets.
* SCI-Q03: Keep these distinct from one another:
  * statistical significance,
  * effect size,
  * biological importance,
  * uncertainty,
  * confidence in an interpretation.
* SCI-Q04: Do not imply that one of those establishes another.
* SCI-Q08: Name the unit that was measured, and never a neighbouring unit's name for
  it. A count of molecules is not a count of reads, and a rate is not a count.

## Frame scientific questions scientifically

* SCI-F01: State hypotheses in terms of the biological or scientific question,
  not the statistical test.
* SCI-F02: Use *significant* for statistical significance only when that
  meaning is intended. Otherwise use a more specific description.

The scientific question is not whether *p* is below a threshold. Statistical
tests evaluate evidence about a scientific hypothesis.

## Keep methods concrete

* SCI-M01: Describe what was actually done.
* SCI-M02: Name relevant samples, transformations, algorithms, parameters,
  thresholds, software, and comparisons when they matter to interpretation or
  reproducibility.
* SCI-M03: Do not replace a concrete procedure with an abstract methodological
  label when the label obscures what happened.
* SCI-M04: Preserve the distinction between:
  * what was done,
  * why it was done,
  * what assumptions it requires,
  * and what can be concluded from it.
* SCI-M05: Define an operational term in one clause where it is first used, before any
  interpretation rests on it. A term that names a rule (`detected`, `called`,
  `corrected`, `high`) is a definition the reader does not have.
* SCI-M06: Never name a dataset, an analysis step or a group of cells or samples
  by an internal identifier (an artifact ID, a script number, a file name) in
  prose a reader reads. Give it a short descriptive name and use that name every
  time. Identifiers belong only in provenance records and tables, where each one
  stands beside its name.

* SCI-M07: Qualify a sample, a step, a dataset or a group only by what tells it
  apart from the others in the same analysis. A modifier every one of them shares
  ("the filtered counts" where all counts are filtered) reads as a distinction
  and sends the reader looking for the unfiltered set (`COM-Q01`, `COM-Q02`).

## Organize around the scientific argument

* SCI-O01: Make each paragraph make one identifiable scientific point.
* SCI-O02: Put established information before new information, and place the
  main result or conclusion where the sentence gives it appropriate emphasis.
* SCI-O03: Do not let the order in which experiments or analyses were performed
  determine the order of the scientific argument.
* SCI-O04: Do not include background merely because it is relevant to the
  general topic. Include it when the reader needs it to understand the
  question, method, interpretation, or significance of the result.
* SCI-O05: Repeat the noun where several candidates are in play. `it`, `the rule`, `the
  correction` and `the shortfall` name nothing once a passage holds two models or two
  quantities.

## Figures and tables

* SCI-T01: Decide the scientific story first, then use the minimum set of
  figures and tables needed to support it.
* SCI-T02: Write about the result rather than narrating the visual.
* SCI-T03: Write a caption that allows the figure or table to stand on its own.
  Explain as needed:
  * what is shown,
  * which groups or conditions are compared,
  * relevant units and encodings,
  * summary statistics,
  * error bars or uncertainty,
  * sample sizes,
  * and statistical notation.
* SCI-T04: Do not merely name the figure.

Prefer:

> Expression increased after treatment (Fig. 2).

over:

> Figure 2 shows expression before and after treatment.

## Citations

* SCI-C01: Cite scientific claims and ideas, not authors, unless the identity
  of the authors is relevant.
* SCI-C02: Use author-focused construction when comparing studies, discussing a
  research group's interpretation, or otherwise talking about the researchers
  themselves.

Prefer:

> Treatment X reduced Y in mice (Smith et al., 2024).

over:

> Smith et al. (2024) found that treatment X reduced Y in mice.

## Drafting process

* SCI-D01: For substantial scientific writing, work in this order:
  1. Decide what scientific points the text must establish.
  2. Identify the evidence supporting each point.
  3. Order those points into an argument.
  4. Select the figures and tables needed to support it.
  5. Write the prose.
  6. Revise for clarity, precision, unsupported claims, and unnecessary text.
* SCI-D02: Do not try to discover the scientific argument by polishing
  sentences.
