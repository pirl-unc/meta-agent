# Suggested changes to scientific presentation instructions

## Purpose and user preferences

Improve how the agent explains the science while preserving the report's
question-and-answer structure, scientific precision, and full traceability.

The reader understands technical material. The main difficulty is familiar words
combined in unusual ways, compressed reasoning, inconsistent group labels, and
sentences that mix findings, methods, and qualifications.

Preserve these explicit preferences:

- Keep the repeated question-and-answer format.
- Keep provenance, source identifiers, audit findings, statuses, and navigation.
- Retain the scientific detail and quantitative support.
- Use established scientific terms and ordinary sentence construction.
- Allow additional words when they make a relationship explicit.
- Use headings, bullets, and supporting detail so the reader can choose how
  deeply to read.

This is a proposed implementation handoff. The source skills, Presenter
instructions, contracts, and presentation have not been modified by this document.

## Scope and implementation boundaries

The recommendations are based on these supplied files:

| Supplied file | Target |
| --- | --- |
| `comm_style_SKILL.md` | The authoritative `communication-style` skill |
| `science_writing_SKILL.md` | The authoritative `scientific-writing` skill |
| `CLAUDE (1).md` | The Scientific Presenter Agent's instructions |
| `contract(1).zip` | Primarily `contract/presentation_provenance.md` |
| `car_figures (7).pdf` | Examples of the current presentation's wording and rendering |

Apply targeted edits to the authoritative sources through the project's existing
maintenance and versioning workflow. Preserve existing rule IDs and unrelated
instructions. Check that proposed new IDs are unused before adding them.

The Presenter currently has write access only to `workspace/presentations/`.
Changes to shared skills or contracts belong to the responsible maintainer or
agent with that write scope. Route those changes through the existing workflow.

The referenced `scientific-presentation` skill was not supplied. If it is
available in the project, check it for conflicting wording or layout requirements
when implementing this handoff. Do not assume that it contains any particular rule.

## 1. Communication-style skill

Most needed clarity principles already exist, especially COM-V07, COM-V11,
COM-W01 through COM-W06, COM-S10, and COM-D09. Resolve the conflicts below rather
than adding another broad instruction to "write clearly."

### Replace COM-U03

The current instruction requires replacing every term the reader has not used.
That can encourage awkward substitutes for familiar scientific vocabulary.

```markdown
* COM-U03: Preserve established technical terms the reader understands.
  Replace or explain the specific words and constructions causing confusion.
  Do not assume a term is unfamiliar merely because the reader has not used it.
```

### Replace COM-U01

The current instruction says not to add detail when an explanation is unclear.
A missing definition, comparison, or reasoning step may be the cause of confusion.

```markdown
* COM-U01: When an explanation is unclear, rewrite it from the underlying idea.
  Add a missing definition, comparison, or reasoning step when needed.
  Avoid adding unrelated detail, defending the original wording, or repeating
  the same explanation with additional hedges.
```

### Replace COM-D05

Removing articles and connecting words can produce clipped constructions such as
"carrying construct."

```markdown
* COM-D05: Remove filler. Keep articles, connecting words, and repeated names
  when they make the sentence grammatical or its meaning explicit.
```

### Replace COM-F02

Protect useful repetition in Q&A summaries and independently readable slides.

```markdown
* COM-F02: Remove repeated conclusions that serve no explanatory or navigational
  purpose. Preserve deliberate repetition that makes a question-and-answer
  sequence, slide, caption, or summary understandable on its own.
```

## 2. Scientific-writing skill

### Replace SCI-Q02

The current rule can encourage putting every number into the opening answer.
Keep quantitative support while letting the reader first understand the finding.

```markdown
* SCI-Q02: Preserve quantitative evidence in the explanation, figure, or table
  supporting each claim. A question's opening answer may state the direction
  or conclusion in words, followed by the relevant quantities. Label each
  quantity with its measurement and comparison. Do not substitute qualitative
  language for quantitative support throughout the presentation.
```

Apply this together with the existing distinctions among observation,
interpretation, uncertainty, and biological importance. For example:

- Identify a module-score ratio as a module-score ratio. Do not turn it into a
  fold change in gene expression or pathway activity.
- State which group is the numerator and which is the denominator when a ratio
  could otherwise be ambiguous.
- Keep qualifications that materially change the answer next to that answer.
- Separate the finding, its possible interpretation, and its limitations into
  sentences or supporting bullets when the combined sentence is difficult to parse.

## 3. Scientific Presenter Agent instructions

### Add PRE-Q06: permission to rewrite faithfully

The existing rules constrain the scientific content but do not explicitly
distinguish preserving a claim from preserving its sentence structure.

```markdown
* PRE-Q06: Treat approved claims as constraints on meaning, not sentence wording.
  Rewrite, split, or reorder sentences to improve comprehension. Preserve the
  populations, comparisons, measurements, numerical results, uncertainty,
  conditions, and distinction between observation and interpretation. Retain
  the claim identifiers, source links, and audit statuses. Do not modify the
  underlying claims or introduce new scientific conclusions. If rewording would
  require resolving a scientific ambiguity, use the existing escalation process.
```

Use stable, defined group labels. A reader should not have to infer that
"carrying," "detected," and "the cells the call names" refer to the same group.
Conversely, do not use one label for groups defined by different rules. In this
report, raw transcript detection, a model classification, and the stricter groups
used for within-condition comparisons require explicit distinctions. A background
classification does not establish that a cell is untransduced.

### Add PRE-U05: preserve the preferred structure

```markdown
* PRE-U05: Preserve the question-and-answer structure and required traceability
  and provenance. Start each answer with a direct response, then give supporting
  evidence and relevant limitations. Deliberate repetition that makes a slide
  understandable on its own is permitted. Readability revisions must not reduce
  the selected claim coverage or omit required provenance and audit information.
```

### Replace PRE-M04: readable independent verification

Coordinate this change with the contract amendment in section 4.

```markdown
* PRE-M04: Give each result slide a separate, readable entry for every qualifying
  independent check on its claims, using the contract's verification format.
  Include what was checked, the evidence or independent calculation used, and
  the check identifier and status. Allow wrapping or clearly linked continuation
  slides. Do not truncate required information or shrink text to force an entry
  onto one physical line. Preserve the contract's eligibility rules for
  independent verification.
```

### Add PRE-M08: readability and fidelity review

```markdown
* PRE-M08: After checking scientific fidelity, review each question, answer,
  legend, and provenance explanation for comprehension. For each comparison,
  make the groups, measurement, and asserted relationship clear. Replace
  ambiguous references and unusual word combinations. Use internal identifiers
  alongside meaningful descriptions. Check each rewritten passage against its
  approved source. Inspect the rendered slides for clipped text, unexplained
  abbreviations, and text too small to read comfortably. Revise the slide-text
  source or layout and rebuild through the canonical script when needed.
```

Keep PRE-M06 and PRE-M07: the existing claims validator and deck checks remain
required. The readability review adds a check those validations do not establish.

## 4. Presentation provenance contract

### Add to "Decks and audiences"

The existing contract explicitly requires copying source sentences into the
agent review bundle. Human decks are constrained by the approved scientific
content and already permit audience-specific wording. Make that distinction explicit:

```markdown
Human-facing slide text may paraphrase approved claims for clarity. Preserve
the population, comparison, direction, magnitude, uncertainty, assumptions,
and distinction between observation and interpretation. Sentences may be split,
reordered, or presented as questions and answers. Retain claim identifiers and
provenance links. Keep qualifications that materially affect an answer with
that answer. The verbatim-copying requirement applies to the agent review bundle.
```

### Replace the "Independent verification" subsection

The current "one line" requirement and fixed sentence template contribute to
long, awkward entries. The supplied PDF truncates verification text with ellipses,
including on pages 3 and 6. Keep every check while allowing readable formatting.

Use this replacement text:

````markdown
### Independent verification

A result slide presents a separate, readable entry for every qualifying
independent check on the claims it states. Each entry records:

- what observation or quantity was checked;
- the source evidence or independent calculation used;
- the check identifier and its recorded status.

Use the following labels, with text drawn from the check's source record:

```text
Independent verification
Checked: <specific observation or quantity>
Compared with: <source evidence or independent calculation>
Audit: <check identifier and recorded status>
```

An entry may wrap across lines. If the entries cannot fit legibly beside the
result, use a clearly labeled, adjacent continuation slide linked from the
result. Keep the checks with the result and its continuation, as well as the
existing provenance navigation. Do not truncate required information or reduce
text size to force an entry onto a single physical line.

The qualifying methods remain `independent_recompute`, `direct_calculation`,
and `source_implication`, as defined in `audit_contract.md`.
`same_implementation` does not qualify as independent verification.

The human deck may rephrase a check's explanation while preserving its meaning,
method, evidence, and recorded status. An unsuccessful or incomplete check must
not be presented as successful verification. These entries describe how existing
claims were checked; they introduce no new scientific findings.

The same checks appear beside the corresponding claims in the agent review
bundle, with source locations recorded. The bundle retains the original source
wording under its existing copying requirement. It need not duplicate the
human deck's rewritten sentences. Check identifiers preserve the correspondence.
````

This replacement deliberately updates the old requirement that the "same lines"
appear in the bundle. The deck and bundle must cover the same checks; the bundle
must continue to preserve the original source text.

## 5. Examples for the wording review

These examples illustrate the desired writing. Verify definitions and quantities
against the current project sources before using them in a regenerated deck.

| Current wording | Clearer wording or required action |
| --- | --- |
| "the call names" | "the model classifies" |
| "the T cells the call names as carrying construct" | "T cells classified as construct-positive," with the classification rule defined |
| "three arms clear the 100-cell floor on both sides" | "Three conditions have at least 100 cells in each comparison group." |
| "three arms carry the contrast" | "Three conditions meet the comparison's inclusion criteria." |
| "genes are struck" | "genes are excluded" |
| "the module runs oppositely by arm" | State which group has the higher module score in each condition. |

These are examples, not a global find-and-replace dictionary. Use the actual
scientific meaning to choose the replacement.

### Example retaining the Q&A format

**Which conditions have enough cells for the comparison?**

RT_expanded, Drydux, and RT_unexpanded each have at least 100 depth-matched T
cells in both the construct-positive and background groups.

**How were those groups defined?**

The construct-positive group contains cells with a model-estimated probability
of carrying the construct above 0.9. The background group contains cells with a
probability below 0.1. Cells meeting neither threshold were excluded from this
comparison. These are model classifications; the background group can include
cells carrying the construct whose transcripts were not reliably detected.

Retain the approved evidence, relevant limitations, audit entries, and source
links for this comparison, including its existing A24/F24 references. This example
does not introduce a new independent verification result.

## 6. Implementation and acceptance checks

1. Apply the targeted rule replacements and additions. Preserve unrelated rules,
   stable identifiers, and the existing allocation of write responsibilities.
2. Update the contract and PRE-M04 together. Adjust any builder formatting that
   enforces the old single-line template. Preserve check eligibility, source
   associations, recorded statuses, and required coverage.
3. Confirm that the report's terms identify the same groups throughout, and that
   different detection or classification rules have distinguishable labels.
4. Revise a small set of difficult passages first, including the within-condition
   comparison on page 41 and the verification entries on pages 3 and 6 of the
   supplied PDF. Check the rewritten meaning against the approved sources.
5. Rebuild through the canonical scripts. Regenerate the agent review bundle in
   the same pass and from the same source state, preserving its original-source
   copying requirement.
6. Run the existing claims validator and `tools/deck_check.py`. Inspect the rendered
   output and perform the PRE-M08 review.

Accept the changes when:

- The Q&A structure and full required provenance remain available.
- A reader can follow a comparison without decoding an internal identifier.
- Scientific terms are used consistently, with explicit definitions when needed.
- Every reported quantity retains its metric, comparison, and source support.
- Rewording preserves claim strength, scope, assumptions, and uncertainty.
- No qualifying audit check, warning, failure, or stale status disappears.
- Required text is complete and legible, with no ellipsis used to cut it short.
- The deck and agent review bundle refer to the same claims and checks, while
  following their respective wording rules.

Report which rules and files changed, the validation results, and any unresolved
source ambiguity. Do not describe these proposals as proven fixes before checking
the regenerated presentation.

## Outcome

2026-09-28: applied as D-111 with the user's three choices (layout out of the contract, builders to the Presenter, the user's phrase as the entry heading) and a dedicated readability pass. Deck rebuild sent to the Presenter after the analysis agent's handover.
