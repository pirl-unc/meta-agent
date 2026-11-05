---
name: presentation-citations
description: Keep every statement in a presentation traceable to the declared claim and the artifact it rests on: where a claim ID goes, how a number is sourced and quoted, how to cite a method, and how to carry an independent check to the reader, and what a provenance page holds. Use when writing or revising slide text, captions, speaker notes or a review bundle. Does not decide what a project may claim.
---

# Presentation Citations

A reader should be able to get from any statement on a slide to the thing that
supports it. This skill governs where a reference goes and how it is worded. What
counts as a supportable statement, which decks exist and which checks qualify are
settled elsewhere: the project's claims file, and the contract the project pins.

## Every statement traces to something

* PCI-T01: A statement of a result carries the ID of the declared claim it states.
* PCI-T02: A number carries the artifact it was read from, at the precision the
  artifact holds it. Do not round a number into a claim it does not support, and do
  not restate it more precisely than its source.
* PCI-T03: Quote a number from the artifact's own table, never from another slide,
  another deck, an earlier draft, or memory of an earlier pass.
* PCI-T04: Where a number comes from a superseded state of the analysis and is shown
  anyway, mark it as an earlier chain's rather than presenting it as current.
* PCI-T05: A statement that traces to nothing does not go on the slide. Raise it
  instead with whoever owns the analysis.

## Placing the reference

* PCI-P01: Put the claim ID where the statement is made, not collected at the end
  of the deck. A reader checking one sentence should not have to find a table.
* PCI-P02: Keep the ID out of the spoken line of the sentence: a trailing
  parenthetical or a caption, not a clause the presenter has to read aloud.
* PCI-P03: Give a figure its artifact reference in the legend, once, rather than
  on every panel.
* PCI-P04: Where a slide states several claims, reference each where it is stated
  rather than listing the IDs together under the title.

## Citing a method

* PCI-M01: Cite the standard method where it is first used, not every time.
* PCI-M02: Give a reason, not only a citation, for a choice that departs from the
  standard: the citation says what was done, the reason says why it was right here.
* PCI-M03: Attribute a threshold, a filter or an exclusion to where it was decided,
  so a reader can tell a project's own choice from a field convention.

## Carrying an independent check to the reader

An audit check that reached its observation without the analysis's own code or its
own intermediate objects is the strongest thing said about a result, and it belongs
where the result is rather than only in an audit file.

* PCI-V01: State such a check on the slide that carries the result, in the form
  below, naming what was checked and what it was checked against.
* PCI-V02: Take both halves of that entry from the audit record. Do not compose the
  description from what the check appears to have done.
* PCI-V03: Show a check this way only if its method is one the contract admits as
  independent. Rerunning the code that produced a result is not an independent
  check, and a reader cannot be expected to tell the difference from a slide.
* PCI-V04: The entry describes how a claim was checked and states no finding of its
  own, so it never widens what the presentation says.
* PCI-V05: Carry the same checks into the agent review bundle beside the claim, in
  the audit record's own wording with its location recorded. The bundle need not
  repeat the deck's rewording; the check identifier ties the two together.
* PCI-V06: Give each qualifying check its own entry, headed with the user's wording
  and followed by three labelled lines:

  ```text
  Independently verified observation by checking:
  Checked: <the observation or quantity checked>
  Compared with: <the source evidence or independent calculation>
  Audit: <check identifier and recorded status>
  ```

* PCI-V07: Let an entry wrap. If the entries do not fit legibly beside the result,
  put them on a clearly labelled continuation slide next to it, linked from it.
* PCI-V08: Never cut an entry short with an ellipsis, and never shrink text to force
  it onto one line.
* PCI-V09: The explanation in an entry may be reworded for the reader, provided its
  meaning, method, evidence and recorded status are unchanged.
* PCI-V10: Never present a check that failed or was incomplete as a verification.
* PCI-V11: Leave every such check out of a deck whose audience the project's pinned
  contract excludes from them (`presentation_provenance.md`): no entry, no count of
  checks on a result slide, and no description of them on the guide slide. The agent
  review bundle keeps them (PCI-V05).

## Provenance pages

A result on a slide should be traceable in two steps: a short note on the slide,
and a page behind it that says where the result came from.

* PCI-R01: Give an important result slide a compact analysis note naming the
  population, the unit of analysis and the measure, followed by a `Provenance →`
  link to that result's provenance page. For example:

  ```text
  CD8 memory cells • donor-level pseudobulk • log-normalized expression
  Provenance →
  ```

* PCI-R02: A provenance page carries, where they apply:
  * **Source:** the source artifact IDs, paths when useful, checksum prefixes, and
    the samples or groups included;
  * **Processing chain:** each step from the raw data to the figure, for example
    `Raw counts → QC artifact → T-cell artifact → donor-level pseudobulk → figure`;
  * **Why:** a brief rationale for the important transformations and filters;
  * **Methods and citations:** the standard method with its citation, and the
    reason for any nonstandard choice;
  * **Figure-specific operations:** local filters, transforms, thresholds,
    exclusions, ordering and faceting;
  * **Input characterization:** basic plots or tables for the exact figure input,
    or a link to shared characterization;
  * **Audit status:** one line per audit, for example `Statistics: WARN`.
* PCI-R03: Link a major upstream step to its own provenance page where the format
  allows it.
* PCI-R04: Link in both directions where possible: result to provenance,
  provenance back to the result, and provenance to upstream provenance.

## Statements about the analysis itself

* PCI-S01: Read a fact about how the analysis was produced (the software, the
  contract version, the rules the prose was written under) from the project's own
  records at build time. Never type it into slide text.
* PCI-S02: A hand-kept name of this kind goes stale silently, and the reader has no
  way to tell. If a fact cannot be read from a record, say that it is not recorded
  rather than naming a value that may have moved.
* PCI-S03: Where AI agents materially performed the analysis, say so with the rest
  of the methodology, not as a footnote.

## Before reporting the presentation finished

* PCI-X01: Confirm that every stated result carries a claim ID, that every quoted
  number matches its artifact's current table, that every independent-verification
  entry names an admitted method and is shown in full, and that no reference points at something the
  audience does not receive.
* PCI-X02: Run the project's deterministic claim and number checks and report what
  they say, including when they pass.
