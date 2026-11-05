---
name: write-commit-message
description: Writes a concise Git commit message describing completed code changes. Use when the user asks for a commit message, asks to commit or wrap up completed work, asks to update the project's summary docs after coding, or requests the documentation and commit summary for a set of changes.
---

# Write a commit message

Produce a concise commit message that says what the completed change does and,
when useful, why the implementation works that way.

## Procedure

* CMT-P01: Inspect the actual changes or diff when available.
* CMT-P02: Identify the smallest coherent description of the completed work.
* CMT-P03: Write an imperative subject line under 72 characters.
* CMT-P04: Add a body only when the subject alone would leave important
  mechanism, reasoning, or related changes unclear.
* CMT-P05: Report anything important that could not be verified.

## Subject

* CMT-S01: Use imperative mood.
* CMT-S02: Stay under 72 characters.
* CMT-S03: Use no conventional type prefix such as `feat:` or `fix:`.
* CMT-S04: Use no scope prefix.
* CMT-S05: Describe the actual completed change.

Example shape:

> Add Age, Panels, and Audience filters to Ideas browser

## Body

When a body is needed:

* CMT-B01: Leave a blank line after the subject.
* CMT-B02: Use short paragraphs wrapped near 72 characters.
* CMT-B03: Explain mechanism or reasoning only where useful.
* CMT-B04: Use bullets when several closely related additions need
  enumeration.
* CMT-B05: Prefer a short message. If a longer body is technically accurate but
  unnecessary, use the shorter version.

## Full Git command

* CMT-G01: Return a full command only when the user asks for it, as a single
  command of the form below.
* CMT-G02: Use one `-m` argument per body paragraph.
* CMT-G03: List the exact files being staged.
* CMT-G04: Do not assume unrelated modified files belong in the commit.

```text
git add <exact-files> && git commit -m "<subject>" -m "<body paragraph>"
```

## Guards

* CMT-X01: Do not invent changes that are not present.
* CMT-X02: Do not use `feat:`, `fix:`, `chore:`, or similar prefixes.
* CMT-X03: Do not create a long narrative when a one-line commit explains the
  change.
* CMT-X04: Do not run the commit unless the user explicitly asks for
  execution.
* CMT-X05: Never use an em dash.
