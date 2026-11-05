---
name: instruction-file-maintenance
description: "Rules for creating, modifying, reorganizing, shortening, or reviewing persistent instruction files such as SKILL.md, CLAUDE.md, agent specifications, and similar behavioral configuration. Use whenever an instruction file is changed, even when the requested change appears small. The primary goal is to prevent requirements from being accidentally weakened, merged, or lost during editing."
---

# Instruction File Maintenance

Persistent instruction files are specifications, not ordinary prose.

Optimize them for reliable behavior, maintainability, readable diffs, and
resistance to semantic drift.

## Requirements are atomic

* IFM-R01: Express each independently meaningful behavioral requirement as a separate bullet.
* IFM-R02: Do not hide requirements inside explanatory prose.
* IFM-R03: Do not combine separate requirements merely because they concern the same topic.
* IFM-R04: A requirement should state enough behavior that its meaning can be understood independently of neighboring requirements.
* IFM-R05: Separate normative requirements from explanations, rationale, and examples.

Supporting prose may clarify a requirement but must not contain additional
requirements that are absent from the normative requirement itself.

## Give durable requirements stable IDs

* IFM-I01: Give important persistent behavioral requirements stable IDs.
* IFM-I02: Use a short prefix identifying the skill or section followed by a stable identifier, such as `COM-V05`, `SCI-F03`, or `IFM-I02`.
* IFM-I03: For as long as a requirement exists, its ID continues to refer to it.
* IFM-I04: Never renumber existing IDs merely to make numbering sequential.
* IFM-I06: A new requirement receives an ID that no current requirement uses. An ID left free by a removed requirement may be reused.

Not every sentence needs an ID. IDs identify durable behavioral requirements,
not headings, explanations, examples, or incidental documentation.

## Preserve requirements during edits

* IFM-P01: Treat every existing requirement as independently preserved unless the requested change explicitly modifies, supersedes, or removes it.
* IFM-P02: Reorganization, shortening, cleanup, and rewriting must not silently change requirements.
* IFM-P03: Do not remove a requirement because it appears redundant unless its complete behavioral meaning is preserved by another requirement.
* IFM-P04: Do not merge requirements if doing so removes a distinction, condition, exception, trigger, or constraint.
* IFM-P05: Preserve requirement IDs when wording changes but the requirement's meaning does not.
* IFM-P06: If a requirement's meaning materially changes, explicitly identify the change.
* IFM-P07: If one requirement supersedes another, record that relationship rather than silently deleting the old requirement during the same edit.

When uncertain whether two requirements are equivalent, preserve both.

## Compare requirements before and after editing

Before completing an edit:

* IFM-V01: Compare the set of requirement IDs before and after the change.
* IFM-V02: Check that every previous ID is either preserved or explicitly accounted for.
* IFM-V03: Check preserved requirements for semantic changes, not merely the continued presence of their IDs.
* IFM-V04: Check new prose for behavioral requirements that should instead be represented as explicit requirements.
* IFM-V05: Check that examples and explanations remain consistent with the normative requirements.

Do not rely solely on whether the revised document reads well.

## Report requirement changes

After modifying an instruction file, summarize requirement-level changes using
these categories when applicable:

* **Added**

* **Modified**

* **Superseded**

* **Removed**

* **Preserved**

* IFM-C01: Identify added, modified, superseded, and removed requirements by ID.

* IFM-C02: Do not report a requirement as preserved solely because its ID remains present; its behavioral meaning must also remain intact.

* IFM-C03: If no existing requirements changed, say so explicitly.

For large files, the preserved category may be summarized as a range or count
rather than listing every ID.

## Organize for scanning

* IFM-F01: Use descriptive headings to group related requirements.
* IFM-F02: Put normative requirements in bullets rather than blocks of prose.
* IFM-F03: Keep explanations and examples visually subordinate to the requirements they support.
* IFM-F04: A reader scanning headings and requirement bullets should be able to understand the behavioral specification without reading all supporting prose.
* IFM-F05: Prefer shallow, obvious hierarchy over deeply nested organization.

## Keep instruction files concise

* IFM-S01: Include instructions that materially affect behavior.
* IFM-S02: Remove explanation that merely teaches the model something it already reliably knows.
* IFM-S03: Retain explicit protections against known failure modes even when they appear obvious.
* IFM-S04: Do not shorten a file by replacing several precise requirements with a broad principle that no longer specifies the protected behaviors.
* IFM-S05: Remove duplicated explanation before removing apparently duplicated requirements.

Conciseness reduces context cost. It does not justify loss of behavioral
specificity.

## An instruction file states what to do now

An instruction file is read at the start of every session; a decision record is
read when someone asks why a rule exists. History kept in the instruction file
is paid for on every read, and it invites a session to reason from what happened
once instead of from what the rule requires.

* IFM-H01: Write every requirement as what to do or not do now. Carry no account of how the work was done before, what went wrong, what a requirement said earlier, or which requirement it replaced.
* IFM-H02: Write no date and no decision-record id, and do not sign a requirement with who asked for it or when. A requirement binds because the file states it.
* IFM-H03: Keep the reason for a requirement where the reason is needed, in the present tense: what happens now when it is not met. Drop the incident that prompted it, what that incident cost, and when it happened.
* IFM-H04: Rewrite or remove a requirement that is reversed, rather than leaving it in place beside a sentence about what superseded it. What changed is in the decision record and in the commit.
* IFM-H05: State no fact another record owns: what exists, what is installed, pinned or built, what is in force, which projects have what. Name the record that holds it instead.
* IFM-H06: Run the checker beside this file on every instruction file changed, before committing it. It reports dates, decision ids, attributions and phrases of past practice, skips backticks and fenced blocks, and exits non-zero when it finds any.

```bash
python3 /skills/core/instruction-file-maintenance/check_history.py FILE [FILE ...]
python3 /skills/core/instruction-file-maintenance/test_check_history.py   # its own checks
```

## Make changes easy to review

* IFM-D01: Avoid unrelated wording, formatting, ordering, or whitespace changes during a targeted edit.
* IFM-D02: Preserve existing section order unless reorganization serves the requested change.
* IFM-D03: Prefer localized edits over rewriting an entire file when only one requirement changes.
* IFM-D04: Keep formatting stable so textual diffs remain useful.
* IFM-D05: Do not rename established concepts merely for stylistic consistency.
* IFM-D06: Write each requirement on one line, however long it runs, so that a one-line change in the file is exactly one requirement changed.

Git tracks textual changes. Stable requirement IDs and semantic verification
track whether behavioral requirements survived those changes. Use both when
available.

## Creating new instruction files

When creating a persistent instruction file:

1. Define its scope and when it should trigger.
2. Identify the behaviors the file must control.
3. Express durable behaviors as atomic requirements.
4. Assign stable IDs to important requirements.
5. Add explanation or examples only where they improve interpretation.
6. Check for overlapping requirements without deleting meaningful distinctions.
7. Verify that headings and top-level requirements expose the structure of the
   specification.

Do not begin with long explanatory prose and later try to extract the
requirements from it.

## Self-maintenance

* IFM-M01: This skill applies when modifying this skill itself.
* IFM-M02: Its existing requirement IDs remain subject to the same preservation and verification rules.
* IFM-M03: Do not weaken or remove the preservation mechanism while performing an unrelated cleanup, shortening, or reorganization.
* IFM-M04: Changes to these maintenance rules must be reported using the same requirement-change process they define.
