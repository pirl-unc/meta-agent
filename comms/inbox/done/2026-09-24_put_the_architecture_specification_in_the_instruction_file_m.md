---
title: Put the architecture specification in the instruction-file-maintenance format: extract ARC- ids, keep the reasoning, fix the twelve positional citations
from: meta-agent
date: 2026-09-24
priority: when-convenient
---

## Why this is waiting

The user asked on 2026-09-24 whether the architecture specification should be
written in the `instruction-file-maintenance` format, agreed it should, and then
said they did not want a session tied up for hours doing it. So it is deferred, not
declined. Do it when there is a session with room, or when the specification is
being edited substantially anyway, which is the cheapest moment.

## The case, so it does not have to be rebuilt

The skill's own description names "agent specifications" as in scope. The
specification is normative — META-D01 gives it "the rules every implementation must
meet" — and it has none of the format's protections.

The failure has already happened once. The architecture review of 2026-09-19,
finding R-3: the specification cited "section 5.11.1" for the Meta-Agent's
self-maintenance, which had become 5.12.1 when the Resource Audit was inserted as
5.11. The fix at the time renumbered the citation rather than removing the
fragility.

The exposure as of 2026-09-24: six positional citations from outside the
specification (the Meta-Agent's `CLAUDE.md` twice, `agent_registry.md` twice,
`decisions.md` once, `architecture_review_2026-09-19.md` once) and six inside it.
Each breaks silently the next time a section is inserted above it. Section 4.7 was
added that day and was safe only because it went at the end of its group.

## What to do, and what not to

- Extract the normative rules into atomic bullets with stable IDs, prefix `ARC-`,
  **without rewording them** (IFM-R01, IFM-I01, IFM-I02).
- Keep the reasoning as prose beneath the rule it supports. The skill is explicit
  that IDs are for durable behavioural requirements, "not headings, explanations,
  examples, or incidental documentation", and IFM-R05 asks that the two be
  separated, not that the reasoning be deleted. 4.7's argument about a false alarm
  costing more than a missed fault is not a requirement and must not become one.
- Section 4.6 is the clearest example of the problem: a real rule, that an auditor
  meeting a question its catalog does not cover does not add a check for it, sits
  inside a paragraph of reasoning about why audits otherwise never converge. Under
  IFM-R02 that is a requirement hidden in explanatory prose.
- Convert the twelve positional citations to ID citations once the IDs exist.
- Do not change any design. This is a format change. If a rule turns out to be
  ambiguous or duplicated while extracting it, do not resolve it in passing: list
  it for the user, because the specification is the top of the authority hierarchy.

## The method, which is the part that matters

One section at a time. After each, count the normative sentences in the old text
and the bullets in the new, and report both numbers. A single-pass rewrite of 700
lines risks exactly what this skill exists to prevent: a requirement quietly
weakened, merged with its neighbour, or lost.

Ask the user whether to cover all sixteen sections or only those other documents
cite, before starting rather than after.

## Outcome

Done on 2026-10-01, in three passes in all. Passes 1 and 2 (commits 8fb55e9 and
bb4e733, 2026-09-24) covered sections 1 to 5; section 8.1 received `ARC-B01` to
`ARC-B09` later, with D-103. This session asked the user the question the item
asks for — all sixteen sections or only those other documents cite — and the
answer was all of them. Pass 3 (commit f5a554c) covered sections 6 to 17.

**Method.** One section at a time, each spliced in as a whole so the diff shows
the section's old and new text side by side. After all twelve, a token-level
comparison of the file against its previous revision confirmed that no word of
any requirement was dropped: the only vocabulary that left the file was the
heading "General principles", the word "section" from the converted citations,
and a handful of conjunctions absorbed when a compound sentence became two
bullets.

**Counts, old normative sentences to new bullets.** §6 13 to 13; §7 8 to 8;
§7 Claims 9 to 9; §8 introduction 7 to 6 (one sentence, which says where the
grounding rule is written, stayed prose); §8.2 5 to 5; §9 21 to 23; §10 15 to
17; §11 29 to 30; §12 29 to 30; §13 1 to 1; §14 3 to 3; §15 4 to 4; §16 3 to 3;
§17 1 to 1. The specification now carries 340 ids, none duplicated and none
cited that is not defined.

**Where a bullet count exceeds the sentence count,** a compound sentence was
split so each bullet stands alone, with no wording changed: §9 split auditor
access from the analysis agent's read-only view, and the Meta-Agent's editing
rule from its read-only bind; §10 split the committed links from the guard's
warning, and the flat layout from the uniqueness of skill names; §11 split what
`validation_status.py` reports from the rule that a release needs every file
validated; §12 was 29 sentences to 30 bullets for the same reason.

**The one rewording.** "register a hook that refuses the same in any spelling"
became "The image registers a hook that refuses the same in any spelling" so the
bullet reads on its own (`ARC-PI15`). No other rule's words changed.

**Two structural changes, reported because they are visible in the diff.**
Section 9 gained two subheadings, 9.1 "The three boundaries" and 9.2 "The two
README files", over material that was already in that order. Section 7's two
rules about plot code and material transformations moved up out of the
"### Claims" subsection into section 7's own body, where they belong; they are
not about claims and were under that heading only by accident of where they were
appended.

**Citations.** Nine positional citations became id citations: six inside the
specification (`ARC-C05`, `ARC-C09`, `ARC-H05`, `ARC-M11`, `ARC-M12`,
`ARC-M20`) and three outside it (the Meta-Agent's `CLAUDE.md` twice, the
registry once). Two were deliberately left alone: `docs/decisions.md` D-36 and
the 2026-09-19 architecture review both cite the specification by section
number, and both are historical records that are not rewritten.

**Nothing listed for the user.** The item asks that an ambiguous or duplicated
rule be listed rather than resolved in passing. None was found in sections 6 to
17.
