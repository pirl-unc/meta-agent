---
name: update-changelog
description: Updates CHANGELOG.md with user-visible changes using Keep a Changelog style. Use when the user asks to update the changelog, document completed code changes, update the project's summary docs, wrap up code changes, or prepare release documentation.
---

# Update a changelog

Record meaningful user-visible changes for the release without turning the
changelog into a description of the diff.

## Procedure

* CHG-P01: Read the existing `CHANGELOG.md`.
* CHG-P02: Inspect the completed changes and their observable behavior.
* CHG-P03: Determine the correct release date and version from the project
  rather than guessing.
* CHG-P04: Add or update one release heading.
* CHG-P05: Classify entries under `Added`, `Changed`, `Fixed`, or `Removed`.
* CHG-P06: Omit empty categories.
* CHG-P07: Keep releases newest first.
* CHG-P08: Report anything that could not be verified.

## Format

* CHG-F01: Use this shape, omitting headings that would have no entries.
* CHG-F02: The version must match the application's version constant.

```text
## YYYY-MM-DD vNN

### Added

### Changed

### Fixed

### Removed
```

## Entries

* CHG-E01: Write entries for the person using the software, not for someone
  reading the diff.
* CHG-E02: For a `Fixed` entry, lead with the symptom the user experienced.
* CHG-E03: For a `Fixed` entry, explain the cause afterward only when the cause
  is useful or non-obvious.
* CHG-E04: For a `Changed` entry, state what the software does.
* CHG-E05: For a `Changed` entry, mention prior behavior only when the contrast
  materially helps the reader.
* CHG-E06: An entry may contain several sentences when necessary to describe
  conditions, edge cases, deliberate exclusions, or migration behavior.
* CHG-E07: Mention deliberate exclusions when they would otherwise look like
  oversights.
* CHG-E08: Mention how existing saved data behaves when a change affects
  persistence or migration.

## Style

* CHG-S01: Describe observable behavior.
* CHG-S02: Do not cite functions, line numbers, internal state, or
  implementation details unless the user can observe them.
* CHG-S03: Write full sentences rather than terse fragments.
* CHG-S04: Put UI labels, filenames, shortcuts, and identifiers in backticks.
* CHG-S05: Never use an em dash.
* CHG-S06: Do not give recent changes disproportionate weight.

## Guards

* CHG-X01: Do not add "Nothing changed" entries.
* CHG-X02: Do not invent a version number.
* CHG-X03: Do not document unfinished behavior as released behavior.
* CHG-X04: Do not modify `CHANGELOG.md` merely because code changed. An
  explicit documentation request is required.

## After editing

* CHG-A01: If project knowledge uses uploaded copies of source files, state
  which modified files need replacing there, which other project files also
  need re-uploading, and which relevant files are already current.
