---
name: update-readme
description: Updates README.md so it accurately describes the project's current purpose, setup, state, capabilities, and user-visible behavior. Use when the user asks to update the README, update documentation after code changes, update the project's summary docs, wrap up code changes, or otherwise synchronize project documentation with the current code.
---

# Update a README

Keep `README.md` useful as orientation for someone encountering the project. It
is neither a changelog nor a formal specification.

## Procedure

* RDM-P01: Read the existing `README.md`.
* RDM-P02: Inspect the relevant code changes and current behavior.
* RDM-P03: Preserve useful existing documentation unless the behavior it
  describes has actually changed.
* RDM-P04: Integrate changes into the appropriate existing sections rather than
  adding a recent-changes section.
* RDM-P05: Check that setup and run instructions remain correct.
* RDM-P06: Report anything relevant that could not be verified.

## Content

* RDM-C01: Prefer this overall organization when appropriate:
  1. Project name and brief purpose
  2. Setup and running the project
  3. Detailed project purpose
  4. Current state
  5. Main capabilities
  6. Sections for individual feature areas
* RDM-C02: Make `Main capabilities` a flat bullet list of current
  capabilities, organized by subject rather than recency.
* RDM-C03: Make feature sections explain observable behavior and important
  non-obvious rules.
* RDM-C04: Under `Current state`, describe important architectural facts that
  affect how someone uses or runs the project, such as major libraries and
  whether a build step, server, or account system exists.
* RDM-C05: Use fenced `text` blocks for directory, file, or bundle layouts.

## Style

* RDM-S01: Write full sentences in prose.
* RDM-S02: Describe observable behavior rather than implementation unless the
  mechanism is itself important.
* RDM-S03: Put UI labels, filenames, shortcuts, and identifiers in backticks.
* RDM-S04: Do not use version numbers, dates, "new", "recent", or similar
  markers.
* RDM-S05: Do not overweight functionality merely because it changed recently.
* RDM-S06: Never use an em dash.

## Guards

* RDM-X01: Do not turn the README into a changelog.
* RDM-X02: Do not turn the README into a normative specification.
* RDM-X03: Do not silently remove documented behavior.
* RDM-X04: Do not modify `README.md` merely because code changed. An explicit
  documentation request is required.

## After editing

* RDM-A01: If project knowledge uses uploaded copies of source files, state
  which modified files need replacing there, which other project files also
  need re-uploading, and which relevant files are already current.



