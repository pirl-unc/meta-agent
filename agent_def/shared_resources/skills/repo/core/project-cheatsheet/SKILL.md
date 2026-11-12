---
name: project-cheatsheet
description: Write and regenerate a project's cheatsheet, the one narrow web page the reader opens beside their work to recover a project's mental model in under a minute. Use when a project gains a cheatsheet, when a session has finished work the reader will want to see there, when the reader says they cannot remember where a project stands, and whenever what the project is or where its work stands has changed.
---

# A project's cheatsheet

The reader works on several projects at once and switches between them. The
cheatsheet is what they open on the left of the screen when they come back to
one: the project's name, who it is with, what question it answers, where its
things are, what the words mean, what the last session did, and what happens
next. They should have the project back in thirty to sixty seconds, and then
have the paths and commands they need beside them while they work.

It is a page for a person, not documentation for an agent. Nothing reads it but
the reader.

## What it is not

* CHT-N01: Do not put a claim, a result, a number or a figure in the cheatsheet. The project's claims, its audits and its deck carry those, and a number copied here goes stale where nothing checks it.
* CHT-N02: Do not put the schedule in it. The schedule is its own document and its own chart, and "Next steps" names the first few things off it rather than repeating it.
* CHT-N03: Do not record a decision only in the cheatsheet. A decision lives in the project's own decision records; the cheatsheet may name one in a line.
* CHT-N04: Do not let it become the project's README. The README says how to run the project in full; the cheatsheet says the four or five things the reader actually reaches for.
* CHT-N05: Do not write a history into it. What the project did three months ago is in its records.

## Where it lives

* CHT-L01: Keep one cheatsheet per project, in a folder called `cheatsheet/` inside the output folder of the agent that keeps it, which for a project manager is `project_manager/output/cheatsheet/`.
* CHT-L02: Keep these files in it and no others: `what_the_project_is.md`, `where_the_work_stands.md`, `images/`, and the generated `PROJECT_CHEATSHEET.html`.
* CHT-L03: Never move or rename `PROJECT_CHEATSHEET.html`. The reader opens that one path and keeps the window open, so a new name is a window that stops updating.
* CHT-L04: Never edit the generated page, and never keep a second copy of the cheatsheet anywhere. The two Markdown files are where every word is written.
* CHT-L05: Keep the cheatsheet in a folder the agent already writes, and add no bind for it. One project, one cheatsheet, one agent that keeps it.
* CHT-L06: Say in the report which of the two Markdown sources the project's ignore rules keep out of Git, and give the reader the exception line that would track them. Nothing but the reader can change a project's root ignore file, and a source outside Git is lost when the folder is restored from the mirror.
* CHT-L07: An agent with no output folder, which is an agent that belongs to no project, keeps `cheatsheet/` at the top of its own folder.
* CHT-L08: An agent whose folder is cloned on several machines keeps one cheatsheet per machine, in `cheatsheet/<machine>/`, named by the machine the session is running on. The sheets differ in what is live, what is built and which work is addressed to that machine, and one shared folder would have each machine overwriting the last.
* CHT-L09: Read the machine's name from `AGENT_MACHINE`, which the launcher sets, and stop rather than guessing where it is unset. A sheet written under the wrong name is one the reader opens on the wrong machine.

## Two sources, because they change at different rates

* CHT-S01: Write in `what_the_project_is.md` the project's name, its pictures, its links, and every section about what the project is and where its things are. These change when the project itself changes, which is rarely.
* CHT-S02: Write the recent work and the next steps in `where_the_work_stands.md`. These are rewritten whenever the work moves.
* CHT-S03: Rewrite `where_the_work_stands.md` at the end of any session that finished something the reader would want to see, and regenerate.
* CHT-S04: Change `what_the_project_is.md` only when what the project is has changed: a new collaborator, a different approach, a path that moved, a term the project now uses differently.
* CHT-S05: Replace what is in a section rather than adding to it. The cheatsheet holds what is true now, at the length it was yesterday.

## The sections are the project's own

The page draws whatever `## ` sections the two sources hold, in the order they
are written, the stable source's first. The five below are what `--init` writes
and what a project that has said nothing else starts from.

* CHT-C11: Add, rename and reorder sections to fit the project. A section the reader asked for is written as they asked for it, and the generator draws it where the source puts it.
* CHT-C01: Put the project's name in the front matter's `project:`, in the words the reader uses for it. Quote it, because a title with a colon in it is otherwise not readable as YAML. A `subtitle:` saying whose data it is and who is doing what is optional, and goes only where the name does not already say it.
* CHT-C02: Name each picture under `images:` in the front matter, with the file in `images/` and a caption saying who or what it is. Up to three sit beside the project's name at the top of the page, and the generator refuses a fourth.
* CHT-C03: Give the reader a face for the collaborator whose data the project runs on. Recognising who it is with is half of remembering which project this is.
* CHT-C04: Write "Project summary" as two or three sentences: the question the project answers, whose data it runs on, and the current approach.
* CHT-C05: Write "Quick reference" as the paths, commands, scripts and links the reader reaches for while working, grouped under short bold labels.
* CHT-C06: Write "Key concepts and workflow" as the terms this project uses, what the collaborator gave, the major steps in order, and what would count as done.
* CHT-C12: Give the collaborator's own findings, where the project runs on someone else's data: what they have seen that the analysis is meant to explain, and which of it is their hypothesis rather than their result. The reader meets those findings in every conversation about the project and nothing else on the page holds them.
* CHT-C13: Write a list of terms under a bold `**Key terms**` label, each bullet reading `**the term**: what it means here`. The page draws such a list as a row of words, each opening its own meaning, so the section stays short and the reader can check a word without reading the rest.
* CHT-C07: Write "Recent work" as what the last session finished, and keep at most a line or two about the session before it.
* CHT-C08: Write "Next steps" as what happens next and whose each one is: the reader's, an agent's, or a collaborator's.
* CHT-C15: Keep the names "Project summary", "Recent work" and "Next steps" for those three sections. The caps that stop the page growing are keyed to those names, and a section renamed loses the cap that keeps it short.
* CHT-C14: Name under `links:` in the front matter the project's own pages the reader opens beside this one, each with a `label:` and the file: the schedule chart first. Give the file's host path as `host:` as well, because the reader opens this page through the cluster's file viewer, where a path relative to the page resolves against the viewer's own folder instead.
* CHT-C09: Keep a section the project has decided on in the source even where it has nothing under it, and leave it empty rather than deleting it. The generator leaves an empty section off the page and names it in its report, so the reader never reads a heading over nothing and the writer is still reminded of the section at the next rewrite.
* CHT-C10: Write every section the agent has something to say under. An agent that keeps no project has less for some of them, which is a reason for a shorter section and not for an absent one.

## Writing the sections

* CHT-W01: Follow the `communication-style` skill for every word of it. A page read in thirty seconds forgives loose writing less than prose does.
* CHT-W02: Say what finished work means for the project's science, not which agent, session or job did it. "The three arms land in the same clusters, so the comparison is within-cluster" tells the reader where they are; "the analysis agent completed step 4" does not.
* CHT-W09: Write one idea in a bullet. A bullet carrying two is split into two bullets, because the reader scans this page rather than reading it.
* CHT-W03: Write every path as the host path the reader's own shell resolves. A container mount such as `/project` or `/workspace` exists only inside an agent and fails in the reader's terminal.
* CHT-W04: Write a command so it can be pasted whole: one block, filled in, inside 72 columns, and no backslash continuation. The generator reports a command too wide for a pasted block, because the reader pastes what is on it.
* CHT-W05: Say where a command runs, in the words the `communication-style` skill fixes, when the place is not obvious from the command itself.
* CHT-W06: Define every term the project uses in a way a collaborator would not. A term the reader meets in a report and cannot place is what this section is for.
* CHT-W07: Say whose lab it is every time: "your lab", "the Brudno lab", "the Hess lab". "The lab" and "they" name nobody to a reader who works with several.
* CHT-W08: Put an identifier after the words that say what it is, never on its own.

## Keeping it short

The document is useful because it is short. It stops being useful by growing,
one true sentence at a time.

* CHT-K01: Keep "Recent work" to the last session's work. The generator refuses more than eight bullets.
* CHT-K02: Keep "Next steps" to what is actually next. The generator refuses more than six bullets.
* CHT-K03: Keep the whole page inside the words the generator allows. When it refuses, cut the longest section rather than raising the cap.
* CHT-K04: When a bullet in "Recent work" is older than the last session and still matters, move what it says into another section or into the project's own records, and delete it here.
* CHT-K05: Prefer bullets to paragraphs everywhere but the summary.

## Building it

* CHT-B01: Regenerate the page in the same session that changed either source. A source the reader cannot see is a cheatsheet that did not change.
* CHT-B02: Run the generator's own self-test in the image before relying on it, and do none of this work where it does not end with `0 expectation(s) failed`.
* CHT-B03: Read the generator's refusal as the fault it names and repair the source. It refuses a section written twice, a line before the first heading, a cheatsheet with no project name, front matter that is never closed, a picture that is not on disk or that a browser will not draw, a fourth picture, a link with nothing to click, and a page past its caps.
* CHT-B04: Report a warning it prints rather than passing over it: a command the reader cannot paste, a summary too long to take in at a glance, front matter it had to read without YAML, and a link whose file is not on disk and was left off the page.
* CHT-B05: Tell the reader the host path of the page and the local time it was built, the first time a project gets one.

**In an agent session:** start a project's cheatsheet, which writes the two
sources with their sections in place and leaves an existing one alone.

```bash
cd /project/project_manager/output
python3 /skills/core/project-cheatsheet/cheatsheet.py --init cheatsheet
```

**In an agent session:** rebuild the page after editing either source. It
prints the path it wrote, the sections it drew and how many words came out.

```bash
cd /project/project_manager/output
python3 /skills/core/project-cheatsheet/cheatsheet.py cheatsheet
```

`--check` reads the sources and reports without writing a page, and
`test_cheatsheet.py` beside this file is the self-test to run before relying on
the generator (`CHT-B02`). The generator needs nothing but python3, so the
reader can rebuild the page from their own shell as well.

## What the page looks like

The page is one column that scrolls, with the project's name, its portraits and
the time it was built held at the top of the window, and the links from
`links:` beside that time. Every section is a heading the reader can collapse,
and which ones this reader left closed is remembered in their own browser. A
list of key terms is a row of words, each opening its meaning under the row.
Body text is sans, a path or a command is monospace on a tint, and the page is
drawn for a dark window as well as a light one. The pictures are carried inside
the file, so the one page opens from disk, through the cluster's file viewer or
over a web server. None of that is set in the sources: the two Markdown files
hold words, and the generator holds the page.

The Markdown it reads is headings (`##` for a section, `###` or a bold line for
a label inside one), paragraphs, bullets nested two deep, numbered lists, fenced
code blocks, `` `code` ``, `**bold**`, `*italic*`, `[text](url)` and
`![caption](images/file.png)`.
