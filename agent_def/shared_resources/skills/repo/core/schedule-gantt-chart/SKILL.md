---
name: schedule-gantt-chart
description: Build and keep a project schedule and the Gantt-style chart generated from it. Use when creating a schedule to completion, adding or finishing a task, recording what the work is waiting on, projecting a finish date, or producing or correcting a schedule chart for a reader. Also use when a reader says a chart is hard to read, that they cannot tell what is blocking them, or that something they are waiting on is missing from it.
---

# Schedule and its chart

A schedule is a document; the chart is a rendering of it. The document is the
only place a fact is written, and the chart is generated from it every time.

The requirements below come from charts that were wrong in practice. Each
failure named in the supporting prose actually happened.

## The writing follows the communication-style skill

* GAN-G01: Write every word of the schedule and the chart under the
  `communication-style` skill: the step names, the context, the parts of a
  step's panel, the blocker sentences and the key. A chart is read faster than
  prose and forgives loose writing less.

## The document owns the schedule

* GAN-S01: Keep the schedule in one document that holds the tasks, what each
  waits on, and a one-line description of every row.
* GAN-S02: Generate the chart from that document. Never draw a chart by hand
  and never edit a generated chart.
* GAN-S09: Write the project's open questions as YAML too, at
  `QUESTIONS.yaml` beside the schedule. Each is an id, a `short` of a few words,
  a state, who it was asked of, what it blocks, when to revisit it, and a note.
  The chart reads it, so its shape is a schema rather than a paragraph a parser
  guesses at.
* GAN-S10: Write the project's settled decisions as YAML, at `DECISIONS.yaml`.
  Each is a date, a `short` of a few words, the question, the decision, the
  rationale and the consequence: prose inside fields, which is what they already
  are.
* GAN-S21: Give every row a `short` of a few words: a step, a blocker, an input,
  a question, a decision. It is what the chart tags it with and what every other
  document calls it, so one thing is described one way wherever a reader meets
  it. Keep it the same once it is written, and change it only when the thing
  itself changes.
* GAN-S06: Write the schedule as YAML, at `schedule/SCHEDULE.yaml`. A step is a
  mapping, its parts are keys and what it waits for is a list, so a name holding
  a comma, a line that wraps onto bold markup and an absent date column are
  ordinary rather than cases a parser must survive. Each of those three was a
  defect in one week of the Markdown form, and one of them lost a step's numbers
  without a word.
* GAN-S07: Convert an existing Markdown schedule with `migrate_schedule.py`,
  and existing questions and decisions with `migrate_docs.py`. Each parses both
  forms and proves the conversion before writing: every field read back, and
  for the documents every non-blank line of the source carried. Do not retype
  one, and do not edit the YAML by hand to make a conversion pass.
* GAN-S12: Keep the Markdown as the generated view when a document is cited by
  path. The YAML is where questions and decisions are written; `migrate_docs.py
  --render` writes the Markdown from it, and the file keeps its name, so the
  1,681 places one project cites `DECISIONS.md` keep resolving. Regenerate it
  after every edit to the YAML, as the chart is regenerated after every edit to
  the schedule.
* GAN-S13: Prove a conversion by rendering the source back from it and
  comparing. It is stronger than checking that the fields read back, because it
  catches the shapes a narrow schema drops in silence: a decision entry
  carrying a fifth labelled paragraph, or a date separated from its title with
  a dash where another project uses a full stop.
* GAN-S11: A converter that refuses is doing its job. It says what it cannot
  read rather than writing something that loses what the source carried.
* GAN-S22: Read a questions document whose entries are grouped under topic
  headings: `### Qn.` under `## Topic`, as well as `## Qn.` in one list. Carry
  the topic on each question and write the Markdown view back grouped, at the
  heading level it came in. Reading only the flat shape returns no questions at
  all for such a project, and then nothing can warn that its open questions are
  carried by no blocker.
* GAN-S23: Key a decision by the id its own project cites it by: an `id` field,
  or a `D-204.` at the front of its title. Number by position only where an
  entry has neither, because numbering by position gives a project that writes
  its own ids the panel of an unrelated entry.
* GAN-S24: Look for the questions and the decisions beside the schedule first
  and in the project's documents second. A manager that may not write `docs/`
  keeps neither file there, and a hand-typed second copy is what `GAN-S07`
  forbids.
* GAN-S08: Give every row a name no other row uses. Two rows sharing a name
  merge their descriptions and their parts into one.
* GAN-S03: Regenerate the chart after any change to the document. Both forms
  of it: the generator writes the page beside the PDF every time, because the
  two are one chart and a stale page is worse than no page.
* GAN-S14: Carry everything the document says, not only what the schema
  models. A section the schema has no field for is kept whole, in order, under
  `prose`. A converter refuses unless every line of the source is carried: it
  checks the lines, not the headings, because a heading the schema knows is no
  evidence that anything under it was read. Checking the headings alone passed
  `## How the order is computed` while its four bullets went nowhere, and
  passed the whole RAFT section, which the schema had no field for at all.
  Where the document itself splits a line into a label and its text, each part
  is looked for where the YAML keeps it.
* GAN-S15: Read the critical chain wherever the document states it, and warn
  when a document states none. Reading it only under a heading that promises a
  projection forced a dateless schedule to keep a heading it could not honour.
* GAN-S16: Check the marked critical chain against the order the document
  states, and warn when the chain's head waits on an unfinished step the chain
  leaves out, or when the marked steps form more than one run. The mark is
  authored, so nothing else compares it with the dependencies: one chart marked
  twelve steps from the step after the one the whole project was waiting on.
* GAN-S17: Never empty a document to write it. A converter writes the new text
  to a temporary file beside the target and moves it into place, so a failure
  part way through leaves the document as it was. One crash between the
  emptying and the writing destroyed a live `QUESTIONS.yaml`.
* GAN-S18: Refuse to render a document's view from a source that carries no
  entries. Rendering from an emptied file spread one lost document to the
  second.
* GAN-S19: Let a step be recorded in the document and left off the chart, with
  `drawn: false` on the step. Bookkeeping a reader does not want a row for can
  still write an artifact, read an input and be named in another step's `After`,
  and deleting such a row orphans all three. The chart passes the feeds through
  it, so the order the reader sees stays the order the document declares, and
  the step keeps its entry in the descriptions.
* GAN-S20: Name every step kept off the chart in the document's own account of
  what is deliberately not on the page, and warn when one is named nowhere. An
  unexplained absence is the oversight `GAN-K03` exists to prevent.
* GAN-S04: Put a row's description in the same document as the row, not in the
  generator.
* GAN-S05: Record a finished task by marking its state in the document, never
  by deleting its row.

Hand-drawing puts dates in two places. They disagree within a day, and the
reader cannot tell which is current.

## Put on the chart everything the work waits on

* GAN-W01: Show every decision, answer, approval or fix the work waits on,
  whether or not it holds a task today.
* GAN-W01b: A document may keep them off its own chart with
  `draw_blockers: false`, and then nothing draws them: no panel, no chip beside
  a step, no legend entry, no held-by row. A project's chart draws them, which
  is what they are for.
* GAN-W01c: A chart of an architecture draws neither what the work waits on nor
  what it was given. Those are a project's, and an architecture chart's subject
  is the agents and what passes between them; the standing acts only the reader
  can perform are read in that system's own documents, not counted on its
  picture.
* GAN-W02: Give each such item an id, and name that id on every task it holds.
* GAN-W03: Say for each item whose it is: the reader, a named outside party, or
  work already on the chart.
* GAN-W04: Record an item that is waiting on a person even when no task is
  blocked yet, so that the reader can act before it becomes urgent.
* GAN-W05: Never leave a decision only in a task's description. A description
  that says a threshold, a route, a set or a setting is "decided" names the
  item that decides it.
* GAN-W06: Make the generator warn when an item the project records as open has
  no entry on the chart, and treat that warning as a defect in the schedule.
* GAN-W07: Order the list of what is blocking by what it blocks, heaviest
  first, and say on each one how many unfinished steps wait on it. Compute both
  from the dependencies. A sentence calling a blocker minor cannot be checked,
  and one in the Hess schedule was wrong about the second-heaviest blocker the
  project had.
* GAN-W10: Count in that weight only what waits. A step that reads an output
  without waiting for it (`GAN-A06`) is not held by what holds the step it
  reads, and counting those made one blocker read as the heaviest on the page,
  15 steps against the 10 it held, with the whole tail of the project reaching
  it through a single such feed. The ordering already made this distinction and
  the weight did not, so the same document said both.
* GAN-W11: Let a blocker be withdrawn as well as taken care of, and say which.
  A blocker whose question went away because its premise was false was drawable
  only as done, so the key told the reader it had been taken care of when
  nothing had been.
* GAN-W12: Let a blocker be tabled as well: a hold the reader has parked on
  purpose, with `revisit` saying what brings it back (a date, a step on the
  chart, or `later`). It is neither taken care of nor withdrawn, because the
  premise stands and the step is still stopped. Draw it faded rather than
  struck through, keep its chip on every step it holds, and order it below the
  holds the reader can act on and above the holds that are gone. Leave it out
  of the line naming what is his to do.
* GAN-W13: Warn when a tabled blocker's `revisit` names a step that has been
  reached, and when it names neither a step on the chart, a date, nor `later`.
  Without one of those, a hold parked for a week is parked for good.
* GAN-W14: Let a step be held as well: work the project has put off on purpose,
  with `held` saying what brings it back, in the same three forms a tabled
  blocker's `revisit` takes. Draw it faded, with "held" and what brings it back
  beside its name, and leave it out of whatever the document says is ready to
  start next. It is the tabled hold one level up: the step is not stalled, and a
  chart whose next row is held on purpose should not read as a project idling
  for want of a decision.
* GAN-W15: Warn when a held step's `held` names a step that has been reached,
  and when it names neither a step on the chart, a date, nor `later`. A step put
  off with nothing to bring it back quietly leaves the work.
* GAN-W08: Let a question be tabled: with no trigger, until a date, or until a
  named step is reached. A question tabled on purpose is not a hole in the
  chart, so it raises no warning until its trigger arrives.
* GAN-W09: Warn when a question is tabled until a step that has been reached,
  and when it is tabled until something that is neither a step on the chart nor
  a date: nothing would ever bring that one back.

A decision left in the words of a task's description decides nothing: the
chart draws the task as ready, and the reader finds the hold only by asking
what that task needs. GAN-W06 is the protection that matters: a rule in prose
is forgotten, a generator warning is not.

## What a step says

* GAN-T01: Say five things about every step, in this order: its title; the
  context, which is the problem this step solves; the input it takes; the
  transformation it performs, including which tool did which part of it; and
  the output it leaves behind.
* GAN-T07: Those five are the whole of a step's panel. Do not add its state,
  its order, what it waits on, who runs it, or a tool's version: the chart
  already carries them, and a panel that repeats the chart is read instead of
  it.
* GAN-T08: Open the context with the problem the step resolves, before any
  words about what the step does. A reader who stops after the first sentence
  knows what was in the way.
* GAN-T14: State the problem as a difficulty in the world: something that is not
  true yet, cannot be trusted, disagrees, or is not known. A sentence that names
  the step, its output or its method is not a problem, whatever it is called.
* GAN-T15: Say what the step does only after the problem, and in the
  transformation rather than the context where the two would repeat.
* GAN-T09: Call them input and output. "Reads" and "writes" describe the
  machine's action; the reader is asking what goes in and what comes out.
* GAN-T10: When a row stands for something that has a name (an agent, a
  program, a workflow), put the name in the row and let the panel say what it
  does. A reader cannot ask about a row that is only a description.
* GAN-T12: Draw on each row, just past its own bar, the ids that row is tied
  to: what it produced, what rests on it, and what shaped it: artifacts,
  figures, claims, questions, decisions and tabled items. Draw them as the same
  small tags a blocker is drawn as. Give them no column and no gutter of their
  own: a row carries its bar in one column only, so the rest of the row is
  empty and the tags belong there, beside the work they came from.
* GAN-T16: Give every one of those ids the panel a blocker has, so an id says
  what it is where it is drawn. Read each from the project's own records: an
  artifact's own README, a claim's statement and status, a question's state and
  who it was asked of, a decision's date and what was decided.
* GAN-T17: Take the words a thing is called by from the field that stores them,
  never from whatever the renderer can compose: an artifact's and a figure's
  manifest `name`, a claim's `short_name`, a question's and a decision's
  `short`, a blocker's and an input's `short`. One stored name is what keeps a
  chart, a reply, a legend and a slide describing one thing the same way.
* GAN-T18: Where a thing has no stored name, fall back and say so. A statement
  trimmed by one renderer and trimmed differently by the next is the fault the
  stored name ends, so the fallback is reported rather than passed over.
* GAN-T19: Warn when two stored names disagree, such as a manifest's `name` and
  its README's heading. Two names are how one thing becomes two in a reader's
  mind.
* GAN-T20: Warn when a stored name is built from the words of its class, such
  as "the fix" or "the requirement". Nearly every item on a schedule is a fix,
  so such a name separates nothing and the reader has to open the row to learn
  which thing it is (`COM-L13`).
* GAN-T21: Warn when two things of one kind carry the same stored name, or one
  name contains another's words, such as "Reference manifest" beside "Reference
  manifest: genome and annotation". The reader cannot tell which row means
  which thing (`COM-L12`, `COM-L15`).
* GAN-T22: Give a row a second line under its name where the row stands for
  something whose purpose is not obvious from its name: `subtitle`, in the
  place a step's tools take, with the question that thing answers in a few
  words. The architecture charts carry each auditor's own question there, read
  from that agent's rule file rather than composed. A row that names tools
  keeps them, and nothing is drawn twice.
* GAN-T13: Take those ids from the step's own prose, which already names them.
  Do not keep a second list of them beside the step, where it would disagree
  with the first.
* GAN-T02: Name a step's tools on the chart itself, beside or under its name,
  not only in a description the reader has to open.
* GAN-T11: Name on the chart the programs the project pins, and not the language
  its scripts are written in or the libraries they load. Read the set from the
  project's lock rather than keeping a list by hand. The language says only what
  the project is written in, which the reader knows, and its libraries filled
  the row the tools needed.
* GAN-T03: Name a tool's role, not only its name: which tool did which part of
  the work.
* GAN-T04: Say in words when a step uses no tool, rather than leaving the line
  out, so an absence reads as a fact.
* GAN-T05: Never write a tool's version in the schedule. Read each version from
  the record of what ran: the artifact's own manifest, or the project's lock
  for a tool that has not run yet.
* GAN-T06: Keep versions off the chart itself. A version on a row crowds out
  the name it qualifies; the detail panel or the entry list is where it belongs.

A chart that names what each step produces but not what produced it answers
"how far along are we" and not "what is this project actually running". The
tools were asked for twice before they were drawn.

The context was asked for three times. Each time it came back as a description
of the step wearing the word "context":

> Every delivered file identified by SHA-256 and size, so each later artifact
> can declare exactly which bytes it read.

That says what the step does. The problem is what makes it necessary, and it is
a fact about the world before the step runs:

> A delivery arrives as a pile of files with names and dates and nothing else.
> Two files can have the same name and different contents, a file can be
> replaced between two downloads, and neither leaves a trace. Until each one is
> tied to its bytes, no later result can say which delivery it rests on.

The test is mechanical: if the first sentence would still be true after the step
ran, it is not the problem.

## Inputs are a third kind

* GAN-N01: Put the project's inputs on the chart: what it was given, and what it
  is still waiting to be given.
* GAN-N02: Draw an input in a form that is neither a task's nor a blocker's, so
  three kinds read as three kinds.
* GAN-N03: Name, for each input, the steps that read it. Put a mark for the
  input on the row of each step that reads it, with a short arrow from that
  mark into the step, rather than an arrow running from the input's own row
  across the chart. Those long arrows crossed every row between and made the
  picture unreadable.
* GAN-N06: Give each input its own colour, and let that colour identify it on a
  step's row. The list of what the project was given carries the same colours,
  so nothing needs a second key. The input's id is not one of the chart's marks:
  it stays off the row and keys the page's hover panel, because fourteen ids
  printed in the column every other row gives its blockers are a second key by
  another name.
* GAN-N08: Let both lists fold away where the page can respond: each on its own
  and the whole column at once, with the choice remembered. The chart is what
  the width is for, and a reader who knows the lists does not need them taking a
  column of it.
* GAN-N10: Open the page with both lists closed, and open one only because this
  reader opened it before. The chart is what the page was opened for; the lists
  are what the reader goes to once the chart raises a question.
* GAN-N09: Redraw the arrows whenever folding moves the layout. They are
  measured from the rendered marks (`GAN-A04`), so a layout that moves without
  a redraw leaves a picture that no longer matches the chart.
* GAN-N07: Draw the given-list beside the chart, above what is blocking us,
  one line per input: its colour, its name, where it came from, and when it
  arrived or what holds it. An input is not a step and takes no column of the
  order, and the reader looks for what the project is waiting on in one place.
  This replaces the earlier form of this requirement, which put an input's
  blockers in the column a step's blockers use while the inputs were still rows
  of the chart.
* GAN-N04: Show an input that has not arrived in the same list as the rest, with
  the blocker that is holding it named on it, so an input and the thing that
  holds it are never two different stories.
* GAN-N05: Say where each input came from and when it arrived.

A reader looking at a chart of steps alone cannot tell which of them are waiting
on material and which on work. The inputs were the answer to "connect those
inputs to where they are used", and drawing them exposed eight finished steps
that were on no row at all.

## Draw the dependencies, do not only declare them

* GAN-A01: Draw an arrow from each step to the step that reads its output.
* GAN-A02: Draw only the feeds the document declares, never one inferred from
  dates, so the picture cannot say more than the schedule does.
* GAN-A03: Name a predecessor by its exact name, and make the generator warn
  about every name it cannot resolve.
* GAN-A04: Measure the arrows from the rendered marks, so the drawing cannot
  drift from the rows it sits on.
* GAN-A05: When a decision changes what a step reads, change the dependency in
  the same edit as the decision.
* GAN-A12: Write a step that every step feeds as `after_all: true`, naming none
  of them. It takes the column past all of them and draws no arrows, and its
  section heading opens with "All steps" so the reader is told what reaches it.
  An arrow from every row would bury the chain the chart is for.
* GAN-A13: Draw in front of that step's block the words for what every step
  sends it, with one arrow into the block: `after_all: Performance data` draws
  "Performance data from all steps", and `after_all: true` draws "All steps".
  The section heading above a group of rows is not where a reader looks when
  reading one block, and that block is the only one on the chart whose input
  no arrow states.
* GAN-A06: Write a feed that is read but not waited for as `~Name`. The arrow
  is drawn and the order is left alone, so reading something a later step
  produced does not pretend to come after it.
* GAN-A07: Draw a feed that runs backwards from an edge to an edge: it leaves
  the top or the bottom of one block and enters the top or the bottom of the
  other, each at the centre of that edge, and touches neither side. Which pair
  of edges it takes is `GAN-A15`, not a free choice. Two blocks
  on one row both use their bottom, and the curve dips under the row between
  them. A forward feed is the other way round: it leaves the right side of one
  block and enters the left side of the next. Never drop it: the arrow that will
  not go forwards is usually the one the reader most needs. A feed looped under
  both rows enters a block from the side, where every forward arrow enters, and
  is read as one.
* GAN-A16: Finish all of an arrow's vertical movement within the span of one
  step, and run it level from there to its target, however many columns away
  that is. The climb or the drop happens as the arrow leaves, inside one step's
  width; nothing of it is left for the middle of the chart, and the arrow
  arrives flat. Two arrows that cross the same ground then lie parallel, each
  at its own target's height, instead of crossing each other wherever their
  slopes happen to meet. An arrow that is steep at both ends dives into its
  target and reads as coming from below it. (Until that date this rule set the
  slope in proportion to how far the arrow reached, which took the drop early
  but spread it over the whole run, so arrows between the same pair of columns
  still crossed.)
* GAN-A15: Route a backwards arrow round the outside, not through the rows
  between, and round whichever edge of the chart is nearer the two blocks: over
  the top when they sit near the top, under the foot when they sit near the
  foot. It leaves its own top or bottom and comes down into that
  block's own top, or up into its own bottom. The way between two blocks runs
  through every row and every arrow between them; the way round the outside
  crosses neither, and an arrow that crosses nothing can be followed. Taking
  the nearer edge keeps a short feed near the foot of the chart from being
  drawn the whole way over the top of it. Two blocks on one row are the
  exception: the curve dips under the row between them.
* GAN-A14: Make a backwards arrow tell itself apart from the forward ones by
  where it lands, not by its opacity alone. Every forward arrow enters a block
  from the left, so one arriving at the top or the bottom is read as going back
  before the reader has traced it.
* GAN-A08: Leave and arrive at the centre of the mark the arrow joins, taken
  from the same measurement the mark is drawn from, so changing a mark's size
  moves its arrows with it. A backwards arrow takes the centre of the edge it
  joins, by the same measurement.
* GAN-A09: Let a reader trace one arrow where the page can respond: pointing at
  it lights that arrow, dims the others, and marks the two steps it joins. At
  the density these charts reach, the eye cannot follow one line out of a
  bundle unaided.
* GAN-A10: Give the pointer something wide enough to catch. An arrow drawn a
  point wide cannot be pointed at, so carry an invisible stroke over it.
* GAN-A11: Name, where the arrow can be pointed at, the two steps it joins, so
  tracing it says what it is as well as where it goes. Say it where the
  highlight is, in the same panel every other mark uses, not in a second place
  the reader has to find.

Nine references were shorthand and resolved to nothing, five of them the
critical chain's own links, and the chart had been drawing the project's spine
as five independent steps. A decision recorded in three places on one evening
still left the dependency saying the opposite, and the reader found it by
reading the arrows the same hour they were drawn.

## Blockers are not tasks

* GAN-B01: Treat a blocker and a task as different kinds. A blocker is an
  answer, a decision, an approval or a fix that is waited on; a task is work
  that runs.
* GAN-B02: Do not draw a blocker in the same form as a task.
* GAN-B03: Show a blocker on the task it holds, so the reader sees the hold
  where it bites.
* GAN-B06: Put what holds a step in the column beside the step's name, and
  spend no column on who runs it. The legend already says who runs what, by the
  colour of the mark, and what is holding a step is the thing a reader scans
  the column for.
* GAN-B04: Give a blocker a short label for the chart and a full sentence in
  the key or the entries list.
* GAN-B05: Keep the key to one line per blocker, so a complete list stays on
  the page rather than running off it.

A complete list of blockers is longer than a curated one. Shorten the entries,
never the list.

## One mark, one meaning

* GAN-E01: Let a mark's fill carry exactly one meaning.
* GAN-E02: Use a solid fill for work that is done and an open fill for work
  that is not.
* GAN-E03: Do not encode a second property in a mark's outline, size or
  decoration while its fill already carries one.
* GAN-E04: Mark an optional item explicitly, in words, so nothing optional can
  be mistaken for a dependency.
* GAN-E05: Remove an encoding the reader has said they cannot interpret rather
  than explaining it again.
* GAN-E06: Draw no glyph the renderer's own font cannot draw. A check mark that
  renders as a blank gap leaves every finished row indented from the rest and
  says nothing.
* GAN-E07: Do not add a second mark for a state that a mark's fill already
  carries.

Fill once carried who performed a task, an outline carried the critical path,
and a marker's colour carried whose blocker it was. The reader asked what the
red and green arrows meant. Three meanings on three marks is two too many.

## Colour

* GAN-C01: Assign categorical colours in a fixed order and never cycle them.
* GAN-C02: Validate a categorical palette with a tool before shipping it; do
  not judge separation by eye.
* GAN-C03: Check the pairs that sit next to each other in the rendering, not
  only the pairs adjacent in the palette's own order.
* GAN-C04: Label every mark in text as well as in colour, so identity never
  rests on colour alone.
* GAN-C12: Keep the ink in order of what carries meaning: an arrow is darker
  than the rules it crosses, a section's divider is the lightest line on the
  page, and a box holding other marks is drawn part transparent so what is
  inside it stays the thing the reader sees. A rule drawn as strongly as an
  arrow competes with it, and the arrow is the part that cannot be guessed.
* GAN-C11: Give the legend a line for a mark the chart actually draws, and no
  line for one it does not. A key to inputs on a chart with no input, or to
  held steps where nothing is held, sends the reader hunting for a mark that is
  not there (`COM-Q02`).
* GAN-C13: Draw every state these rules name in both outputs the tool produces,
  the page and the printed chart, and give each one's legend its line. A state
  drawn in one and not the other makes two documents of one schedule: three
  steps held on purpose drew faded and tagged on the printed chart and as
  ordinary rows in the page, which reads as a project working on them (the Hess
  project manager).
* GAN-C10: Keep the arrows out of the legend. An arrow from one step to
  another needs no key, and explaining it spends a line of the legend on the
  one mark a reader never has to be told.
* GAN-C05: Reserve no categorical hue for an emphasis; draw an emphasis in ink
  or drop it.
* GAN-C06: When a state such as done or settled is shown in colour, take that
  hue out of the categorical set so it can mean only the state, and re-deal the
  categories that used it.
* GAN-C07: Give a state shown in colour a second signal that is not colour, so
  it reads where the hue is not separable from a category's.
* GAN-C08: Draw the critical chain as a rule beside its steps, in a hue no
  category uses, rather than describing it in a sentence. A sentence about which
  work is on the chain cannot be checked against the dependencies, and one in a
  real schedule was wrong about the second-heaviest blocker the project had.
* GAN-C09: When a hue is taken for a state or an emphasis, remove it from the
  categorical set, replace it, and re-validate the whole set. Red left the
  categorical set to mean the critical chain, and the eight that remain are
  further apart than the eight that included it.

A palette picked by eye put two outside parties at a normal-vision colour
distance of 4.7, which a reader with full colour vision cannot separate. The
validator caught it in one run.

Asking a status colour to also be a category is the same mistake in a different
place. When green was made to mean "taken care of", it was still the colour of
one of the performers, and it stayed within colour-blind reach of two others;
re-dealing the categories fixed the first, and a check mark on the settled
marks fixed the second.

## Dates, order, and what the reader asked for

* GAN-D01: Compute every date from durations and dependencies. Never write a
  date the method does not produce.
* GAN-D02: When a date is wrong, change the duration or the dependency and
  recompute; do not adjust the date.
* GAN-D03: Treat a dependency that turns out to be wrong as the finding worth
  recording, not the new date.
* GAN-D04: Name every duration that is a guess about people outside the system,
  and say it is a guess.
* GAN-D05: When the reader wants order rather than time, derive each task's
  position from the dependencies already encoded, so the order cannot disagree
  with the document.
* GAN-D06: Draw every task the same size when the chart shows order rather than
  time.
* GAN-D07: Schedule a preparation task against the thing it prepares for, not at
  the earliest date it could start, unless something else waits on it.
* GAN-D08: Track steps by default, and add dates only where someone outside has
  been promised one. Most work is a sequence of steps and what each waits on;
  a projected finish date is what a contract needs, not what a reader needs to
  see what is moving.
* GAN-D09: A schedule without dates leaves the `Start`, `End` and `Days` columns
  out of its tables rather than filling them with nominal values, and carries no
  projection block. A nominal date is read as a real one.
* GAN-D10: Let a step be drawn past others without waiting for them, with
  `draw_after`. It takes a later column and no arrow is drawn, because nothing
  is read: a step that runs on finished work alongside others belongs past them
  on the page even where it reads nothing of theirs. The Scientific Context
  Review is the case, since the audits are hidden from it on purpose. Never use
  it for a step that does wait: that is `After`, and the arrow is the point.

An optional arm was recorded as a dependency of an output on the critical path.
Nothing was late, but the chart said an optional thing gated the finish. The
correction was to the dependency; the finish date did not move.

## Organise for the reader

* GAN-F01: Group tasks by the outputs the project delivers, not by phase or by
  activity.
* GAN-F02: Name a group for what it produces.
* GAN-F03: Place a group heading closer to its own rows than to the group
  above it.
* GAN-F04: Balance multi-column entry lists across the columns they need
  instead of filling each to the bottom and trailing a stub page.
* GAN-F05: Report a count of what changed, not a count of what is affected by
  what changed.
* GAN-F06: Put the work already finished on the chart as its own outputs, not
  only as a count. A chart that starts at the remaining work does not show what
  the project has been doing.
* GAN-F07: Size the page to the work. When a readable row height will not fit
  the rows, make the page taller rather than the rows smaller, and compute the
  page's height from the same row height the drawing uses.
* GAN-F08: Size the page's width the same way. Give every stage column room for
  a bar, for the row's own tags beside it, and for the gap the feed arrows are
  drawn in, and make the page wider rather than the columns narrower when the
  work has more stages.
* GAN-F09: Let the chart reach the page's right margin. Nothing drawn beside it
  may hold a column of the width.
* GAN-F19: Give the chart the left column too when nothing is drawn there. A
  document with no inputs and no holds on its own chart leaves that column
  empty, and empty space beside a chart reads as room for something that is
  not there.
* GAN-F10: Hold a bar to its own width rather than letting it fill its column.
  What the bar leaves is the room the arrows and the row's tags are drawn in,
  and a bar that fills the column leaves none.
* GAN-F14: Draw a bar thinner than its row for the same reason. What the bar
  leaves above and below it is the lane the arrows between rows pass through.
* GAN-F15: Where the fill of a bar is the whole of what says a step is finished,
  scale its border with its thickness. A border sized for a thick bar fills a
  thin one, and then every step reads as done.
* GAN-F11: Give the last column the room its own rows' tags need, measured from
  those tags: no column stands to its right for them to run into, and a column
  widened for tags no row has is empty space at the edge.
* GAN-F12: Draw a tag that sits over the arrows on a ground of its own, so an
  arrow passing under the row never crosses the text.
* GAN-F13: Keep the page's other sheets the width of the chart's, so the
  document does not change size as the reader scrolls through it.
* GAN-F16: Draw a group of steps as one box when the reader deals with what it
  holds as a whole rather than row by row: `box: true` on an output draws that
  section, and `box:` on a step names the boxes it is in, outermost first, so a
  box may hold the rows of several sections and the sections keep their own
  headings. The box holds
  the marks of its steps and not the names beside them, on a light ground no
  category uses, and the section's heading above it names it. A feed that
  crosses the boundary joins the box's own edge, by the same rule a feed
  between two steps follows: forward, out of the right side at its middle and
  into the left side at its middle; backwards, out of the top or the bottom and
  into the facing edge of the other. One arrow stands for every feed between
  that step and that box: the step outside hands work to the whole of what the
  box holds, and an arrow per row says the opposite. Feeds inside the box are
  drawn as they always are.
* GAN-F20: Draw one picture in both forms. The PDF and the page are two
  programs over one schedule, so a rule about what the chart shows is met twice
  or not at all, and a check compares the two rather than reading either by
  eye. The page carried no box and drew an arrow to every row for as long as
  the boxes existed: twenty-four arrows where the printed chart drew twelve, of
  one architecture, to one reader.
* GAN-F17: Size a box to its own contents: from its first mark to its last and
  from its first row to its last, never to the width of the chart. Empty space
  inside a box reads as room for something that is not there.
* GAN-F18: Let a box hold a box, for a set of steps that is one thing to the
  work outside it while the box around it is another: the five auditors inside
  the analysis are reached as one, and so is the analysis as a whole. Draw the
  inner one a shade deeper, and let a feed crossing only the inner boundary
  join the inner box, not the outer.

Twenty-seven claims once read as stale because four subjects they cite had
changed. The work was four subjects. A count of affected rows overstates it.

## A run that uses several modules

* GAN-R01: Draw a workflow run as several tasks when it executes several
  modules, so a run that is half done is distinguishable from one that has not
  started.
* GAN-R02: Do not invent a run's stage list. Ask the agent or the document that
  owns that workflow.
* GAN-R03: Draw the stages that are fixed and leave the rest as one task when
  the stage list depends on an unanswered question.
* GAN-R04: Ask for the stage list even when an open question looks as though it
  blocks it. The list is often fixed, and the question decides only which
  stages are switched on.
* GAN-R05: Draw a role that does the same work in two settings twice, once in
  each, and put the setting in the row's name. Five auditors reading the real
  analysis and the same five reading a copy with faults hidden in it are ten
  rows, because a reader who sees five cannot tell which of the two the chart
  means.

## Keep it true

* GAN-K01: Update the schedule when a blocker clears, when a task finishes, or
  when a stated assumption turns out to be wrong.
* GAN-K02: Record in the document what changed and why, with the date.
* GAN-K03: State in the document what is deliberately not on the chart, so an
  absence reads as a decision rather than an oversight.
* GAN-K04: Check what the project has produced against what the chart draws, and
  treat anything produced that no row accounts for as a missing row.
* GAN-K07: Every artifact the project holds belongs to a step on the chart. Make
  the generator warn about one that no step names, and treat that warning as a
  missing row rather than as noise. It found one on its first run.
* GAN-K05: Keep one chart per schedule. When a second drawing of the same
  schedule exists, delete it rather than maintain both.
* GAN-K06: Write a rule down when the chart teaches it, in the same sitting.
  Rules earned and not recorded are learned again from the same reader.

## The generator ships with this skill

`schedule_gantt.py`, beside this file, is the program that implements the rules
above. It reads the project's schedule document and `QUESTIONS.md`, and writes
the chart, the entry list and the holds.

```
python3 /skills/core/schedule-gantt-chart/schedule_gantt.py <analysis tree> \
    --project <name> --html CHART.html -o CHART.pdf
python3 /skills/core/schedule-gantt-chart/schedule_gantt.py <analysis tree> \
    --schedule /project/project_manager/output/SCHEDULE.yaml
python3 /skills/core/schedule-gantt-chart/schedule_gantt.py <analysis tree> --due
python3 /skills/core/schedule-gantt-chart/migrate_schedule.py <project workspace> --write
python3 /skills/core/schedule-gantt-chart/migrate_docs.py <project workspace> --write
python3 /skills/core/schedule-gantt-chart/test_schedule_gantt.py     # the chart's
python3 /skills/core/schedule-gantt-chart/test_migrate_schedule.py   # the schedule's
python3 /skills/core/schedule-gantt-chart/test_migrate_docs.py       # the documents'
```

The first argument is the project's analysis tree, where the claims, the
artifacts, the figures and `docs/QUESTIONS.md` are: `workspace/` in a project
with one workspace, and the analysis agent's `output/` in a project with one
folder per agent. `--schedule` names the schedule document where the manager
keeps it outside that tree, which is every project of the second kind, and the
chart is written beside the file it names; without it the schedule is looked for
in `schedule/` or `docs/` inside the tree, as a project with one workspace keeps
it. `--project` names the subject in the chart's title; without it the schedule's
own `project:` is used, and failing that the name of the directory holding the
project's `contract.lock.yaml`. `--due` writes no chart and prints what the schedule says has come
due: a hold, a question or a step put off until a step that is now done
(`GAN-W15`). It is what something periodic runs, since the chart's own
warning fires only when the chart is redrawn. `migrate_schedule.py` turns a Markdown schedule into the YAML one and
writes nothing unless both forms read the same.

It warns, on stderr, about a row with no description, an `After` that names no
step, and a question open in `QUESTIONS.md` that no blocker carries. Each warning
is a defect in the schedule document, not in the program (`GAN-W06`, `GAN-A03`).
