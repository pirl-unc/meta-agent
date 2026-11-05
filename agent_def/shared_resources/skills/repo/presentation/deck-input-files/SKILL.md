---
name: deck-input-files
description: "The files a project writes for the Scientific Presenter to build a deck from: where they go under presentations/, what decks.json, slides.json and process.json hold, which audience names exist, and what the figure pack shape is. Use when creating or changing a project's slide files, before asking the presenter for a build, and when a build stops on a key. Does not govern how a deck is drawn, how many figures it carries or what its narrative is."
---

# Deck Input Files

A project supplies text and structure; the presenter's library draws the deck. The files below are the whole interface between them, so a project that writes them in this shape gets a deck built at the first attempt instead of a rejected round.

What the figures show, what each claim says and what the audits found are never written into these files: the builder reads them from each figure's `manifest.yaml` and `README.md`, from `claims/claims.yaml`, and from the audit view, at build time.

## Where the files go

* DIF-W01: Keep every deck input under the folder the project gives the presenter, which the contract's `tools/paths.py` resolves: `workspace/presentations/` where the project has one workspace, and `presenter/output/` where it has one folder per agent. `decks.json` sits at its root, and one folder per deck, named by that deck's `dir`, holds that deck's `slides.json`.
* DIF-W02: Keep in the project only a thin build script, under `build/` inside that same folder, that calls the presenter's library with the project root. Never copy the builder itself into the project.
* DIF-W03: Write no figure legend, claim sentence, audit status or figure number into a slide file. A legend may only be shortened, by the entry's `legend_cut`, and a figure's number is the position the deck gives it. A slide entry that carries a `legend` of its own stops the build, and a `collaborators` deck's build reads every slide back and stops on an audit status word anywhere but its audit statement slide, the guide slide included.
* DIF-W04: Ask the presenter about any field this skill does not name. The library is the only reader, and a guessed field stops the build.

## decks.json

* DIF-D01: Give `decks` one entry per deck, each with an `id`, the folder it is built in as `dir`, and an `audience`.
* DIF-D02: Write the audience as exactly one of `full`, `collaborators` or `figure_pack`. Any other name stops the build, because for no other is it settled what the deck shows of the chain, the claims and the independent checks.
* DIF-D03: Put every word that belongs to the project rather than to the library in the `project` block: `design_note`, the design caveat carried under each full-deck result; `audit_scope_note`, what a passed audit does not validate, for the collaborators deck's audit statement; `name`, the project's name in the review bundle's title; and `design`, a mapping the review bundle draws on, with `summary` (one line of the design), `samples_per_condition` (a number), `conditions` (the list of arm or group names), `consequence` (what the design means for every result, in a sentence or two), `platform` (the assay and what the counts layer holds) and `reviewer_note` (the same consequence as one paragraph for a reviewer). The library supplies none of them, and a build that needs a missing key stops and names it.
* DIF-D04: Carry the user's narrative for a deck in its `story`, verbatim: the deck's `title`, and `sections` in order, each with its `id`, the `label` its divider slide is headed by, the `title` that is the question the section asks, and `notes`, the user's notes on it as a list. The project transcribes the words and does not invent or reorder them.
* DIF-D05: Name what a subset deck shows in its own entry: `claims` or `figures` for what it carries, `omitted` mapping each stated claim the user ruled out to the reason, `reworded` naming an omitted claim that a shown claim's own prose cites, and `legends_shortened` naming each figure whose legend the deck shortens, with the reason.
* DIF-D06: Give a deck a `text` folder when its slide text lives elsewhere; otherwise the deck's own folder, and then the project's `full` deck's folder, is where the builder looks.

## slides.json

* DIF-S01: Hold the slide text for one deck, or for several that share it, in one `slides.json`: the builder reads the deck's `text` folder, else the deck's own folder, else the `full` deck's.
* DIF-S02: Give `slides` one entry per figure, in the order the deck shows them, each naming its figure ID as `figure` and carrying that slide's text. Every one of these is required and the build names each that is missing: `q`, the question that titles both of the figure's pages; `ctx`, why that question is asked; `answer`, what was found; `limits`, what limits the answer, which the slide shows after the evidence; `caveat`; and `methods`, the method behind the panels as a list of bullet strings.
* DIF-S09: Write a panel entry as the list `[letter, question, results, answer]`, four strings in that order, with the letter the figure draws for that panel, and a figure of one panel as one entry whose letter is `""`. A `questions` entry is the list `[question, results, answer]`. An entry written as an object, or with the fields in another order, stops the build.
* DIF-S10: Give the title and closing slides their own top-level keys: `subtitle` and `title_found`, the line under the title and the title slide's "what we found" line; `closing_q`, `closing_ctx`, `closing`, a list of `[question, answer]` pairs, and `closing_level`, the words printed after "Level of claim." on the closing slide, which say what kind of evidence the deck's answers rest on and are the project's own (`descriptive` where every result is descriptive and untested); and the top-level `claims` those two slides state, `[]` where they state none.
* DIF-S11: Add an entry's optional keys where the deck needs them: `table` for an evidence table read from an artifact's file, `legend_cut` for what the figure's own legend may lose, and `audit_notes` for a note beside an audit row of the appendix slide.
* DIF-S12: Write a `legend_cut` as a mapping keyed by `preamble` or by a panel's `panel_id`, each key holding the list of spans deleted from that part of the manifest's legend. A span is the text exactly as the manifest writes it, and the build stops when it is not found there exactly once. Nothing is added this way and no key but `preamble` and the figure's own panel ids is accepted.

```json
"legend_cut": {"P002": ["; the hybrid's curve runs further right, holding more clonotypes"]}
```
* DIF-S03: List in each entry's `claims` every claim that entry's text states, and list every claim whose evidence names that figure. A claim the title or closing slides state goes in the top-level `claims`. The build refuses an entry with no `claims` key, an ID `claims.yaml` lacks, and a claim that is not `stated`.
* DIF-S04: Mirror the story's sections in `sections`: one entry per story section, the same ids in the same order, each holding the ordered `slides` it places by figure ID or context entry id. A slide no section places is drawn in a final section of its own rather than dropped.
* DIF-S05: Write the deck's opening guide page as `guide`, and the slides that carry no figure as `context` entries with their own `id`. `intro` is the design slide, `title_note` the note on the title slide, and `guide_at_end` says the guide belongs at the end for this audience.
* DIF-S06: Give `claim_names` the reader's name for every claim a `collaborators` deck names on its audit statement slide, which is each claim whose audits did not pass. Without the name the build stops, because that slide may carry no claim ID.
* DIF-S07: Put the figures a compressed section displaced in `supplement`, in the order they had.
* DIF-S08: Override a wording for one audience with an `audiences` block beside it, keyed by audience name. Top-level text, the guide, a section, a slide entry and a context entry each take one.

## How long the text may be

The builder neither shrinks text nor clips it, and seven slots of a deck cannot flow onto a second slide, so text written past what its slot holds stops the build with the slot named.

* DIF-L01: Write each piece of slide text to fit the slot it lands in. Nothing downstream may shorten it.
* DIF-L02: Read what each slot of a deck holds from `slot_limits.yaml`, which every build writes beside that deck's `deck.yaml`. It is measured with the estimate the build lays the page out with, so a change to the template or to the page's layout moves every number at the next build, and no number is written here.
* DIF-L03: Treat a figure text page's narrative column as one budget shared by `ctx`, `methods`, the panel entries, `limits` with its `caveat`, and `answer`. Each further paragraph costs the spacing and its part-filled last line, roughly 60 to 100 characters of the shared total, so splitting one block into two leaves the column holding less.
* DIF-L04: Keep `q` short enough to leave the figure page its picture, about 100 characters. It titles both of the figure's pages and the picture needs most of the page's height.
* DIF-L05: Count the legend against the same page. The legend column holds what the manifest's legend leaves after the analysis note and the links under it, and the narrower the legend column, the wider the narrative column, in steps; a legend too long for the page is shortened by `legend_cut` (`DIF-S12`) and nowhere else.
* DIF-L06: Keep a `collaborators` deck's `claim_names` short. Every name of a result whose audits did not pass is written out on the audit statement slide, which cannot flow onto a second slide, so with every result open the names are most of what that slide carries.

## process.json

* DIF-P01: Supply `process.json` beside the `full` deck's `slides.json` as one object keyed by artifact ID, not a list, with an entry for every artifact under `workspace/artifacts/`. Each holds `stage`, the artifact's short name; `summary`, one line of what was done, and `what`, the same as a list of bullets; `why`; `approach`; and `cite`, the citation ids of the manifest's `operation.citations` where it has any.
* DIF-P02: Take each entry's `approach` from that artifact's `manifest.yaml`: `Standard` where its `method_status` is `standard`, `Project choice` where it is `nonstandard`, and either `Project choice` or `Standard summary` where it is `descriptive`. Any approach other than `Standard` needs `because`, the reason for the choice. The build stops when an entry disagrees with the manifest, cites an id the manifest does not, cites nothing where the manifest cites, names an artifact that does not exist, or leaves an artifact with no entry.

## What the build reads from a figure's own files

* DIF-G01: Write each figure's panels and legend in its `manifest.yaml`, in the shape the contract's `figure_contract.md` states under "Panels and the legend": `panels`, one entry per panel with its constant `panel_id` and today's `letter`, and `legend`, a `preamble` and one entry per panel under `panels`, keyed by `panel_id`. A legend written as a single string, or keyed by letter, stops every deck that shows the figure.
* DIF-G02: Keep the keys of `legend.panels` exactly the `panel_id` values of `panels`. The build names the difference and stops, because a legend entry with no panel, or a panel with no entry, means the figure and its words disagree.
* DIF-G03: Write the legend for the reader of the deck, in the manifest, and nowhere else. A slide file may only delete from it, through the entry's `legend_cut`, so anything a reader must see has to be in the manifest in the first place.
* DIF-G04: List the figure's picture among the manifest's `outputs`. The build shows the PNG the manifest lists, and falls back to `figure.png` only when it lists none.

## A figure pack

* DIF-F01: Give a `figure_pack` only its `guide` page and, per figure, `figure` and `edits`: it states no claim, reads no audit and carries no process table, and every word of a figure's two pages is read from that figure's `README.md` at build time.
* DIF-F02: Use `edits` only to take something out. A pack entry may add no number and no sentence of its own.
* DIF-F03: Name the claim a pack's figure supports with `claim`, and `claim_edits`, when the pack is to show it. The claim's evidence must name that figure; its statement, interpretation and conditions are then read from `claims.yaml` and its status from the audit view.
