#!/usr/bin/env python3
"""Self-test for schedule_gantt.py.

What it pins are the ways a generated chart can quietly say something the source
documents do not. A bullet or a paragraph in the source wraps over several lines,
and reading only its first line truncated the critical chain and every question's
state on the first run of this tool. A task marked done must be drawn as done. A
task with no description must be reported, not silently dropped. And the chart's
own layout must not drop a task: every row in the tables has to reach the page.

    python3 /skills/core/schedule-gantt-chart/test_schedule_gantt.py
"""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import schedule_gantt as sg

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


SCHEDULE = """# Schedule to completion

**First projected 2026-10-15 by the Meta-Agent.**

## The projection

| | |
|---|---|
| Deck to the lab | **22 December 2026** |
| Lab turnaround assumed | 12 working days |

**The critical chain.** The lab answers scope (Q10)
→ the first run → the deck.

**What this means in practice.** The binding constraint is Q10,
asked on 2026-10-02.

## The tasks

## The blockers

| Id | Blocker | Short | Runs | Start | End | Days | State |
|---|---|---|---|---|---|---|---|
| B1 | Send the drafted reply | Reply sent | You | 15 Oct | 15 Oct | 1 | done |
| B2 | Name the predictor set (Q10) | Predictor set | You | 15 Oct | 16 Oct | 2 |  |
| B3 | Duke releases the spectra | Duke spectra | Duke | 16 Oct | 2 Nov | 12 |  |

## The work, by output

## The inputs

| Id | Input | Short | From | Arrived | State | Used by |
|---|---|---|---|---|---|---|
| I1 | The reads we were sent | Reads | VetOmics | 9 Oct | in hand | Install the guard |
| I2 | The spectra nobody has sent | Spectra | Duke | — | waiting (B3) | The re-search |

## The work, by output

### Output A — An analysis that passes its own audits

| Task | Runs | Start | End | Days | After | Blocked by | State |
|---|---|---|---|---|---|---|---|
| Install the guard | Project scripts | 15 Oct | 15 Oct | 1 | — | — | done |

### Output B — The deck

| Task | Runs | Start | End | Days | After | Blocked by | State |
|---|---|---|---|---|---|---|---|
| Deck for the lab **\\*** | RAFT | 18 Dec | 22 Dec | 3 | Review | B2 |  |

### Output C — Mass-spectrometry evidence (a bonus)

| Task | Runs | Start | End | Days | After | Blocked by | State | Optional |
|---|---|---|---|---|---|---|---|---|
| The re-search | You | 3 Nov | 10 Nov | 6 | Install the guard | B3 |  | yes |

## What runs through RAFT

One process runs through RAFT, and the chart
marks it.

### Through RAFT

* **The first canine LENS run.** The lab's own pinned copy reaches a run
  as a read-only release.

### Not through RAFT, by decision

* **The mass-spectrometry search.** Decided 2026-10-13: outside RAFT.

### What has to be true before the run can start

| # | What has to be true | Whose | Where it stands |
|---|---|---|---|
| 1 | The lab says which stages run | Hess lab | Asked 2026-10-02 (Q10) |
| 2 | You name the predictors | You | Open (Q10) |

**Two of the two are yours:** naming the predictor set.

## What each task is

* **Install the guard** — Each script checks the object it writes
  against the step it declares.
* **Name the predictor set (Q10)** — Say which predictors the lab's copy
  must run.
* **Deck for the lab** — The deck that goes to the lab.

## How the dates are computed

* Durations are working days.
"""

QUESTIONS = """# Open questions

## Q10. The canine build: scope

* **State: Asked.** The scope went to the lab with the request of
  2026-10-02; the predictor part went to the user.
* **Asked of:** the lab for the scope; the user for the predictors.
* **Blocks:** DH82-S02 and DH82-C01. It does not block the package.

## Q26. The other files — DECIDED, moved to `DECISIONS.md`

* **State: Decided.** Nothing here.

## Q31. The measurement does not separate the tightening

* **State: Open.** Raised by the agreement check.
* **Blocks:** nothing. The totals stand.
"""


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    docs = tmp / "docs"
    docs.mkdir()
    (docs / "SCHEDULE.md").write_text(SCHEDULE)
    (docs / "QUESTIONS.md").write_text(QUESTIONS)

    sched = sg.parse_schedule(str(docs / "SCHEDULE.md"), 2026)

    # Steps are bars; blockers are annotations and must never become bars.
    expect(len(sched.tasks) == 3, "every step row is read, across the outputs")
    expect([t.name for t in sched.tasks] ==
           ["Install the guard", "Deck for the lab", "The re-search"],
           "step names lose their markup")
    expect(len(sched.blockers) == 3, "every blocker row is read")
    expect([b.bid for b in sched.blockers] == ["B1", "B2", "B3"],
           "blockers keep their ids")
    expect(all(b.bid not in [t.name for t in sched.tasks]
               for b in sched.blockers),
           "a blocker is not also a step")

    guard, deck, research = sched.tasks
    b1, b2, b3 = sched.blockers
    expect(guard.done and not deck.done, "the State column marks a step done")
    expect(b1.done and not b2.done, "the State column marks a blocker done")
    expect(deck.critical and not guard.critical,
           "the asterisk marks a step on the critical chain")
    expect(guard.start == dt.date(2026, 10, 15) and
           deck.end == dt.date(2026, 12, 22), "day-month dates carry the year")
    expect(guard.section.startswith("Output A") and
           deck.section.startswith("Output B"),
           "each step keeps the output it belongs to")

    # The link the chart draws: a step names the blockers that hold it.
    expect(deck.blocked_by == ["B2"] and research.blocked_by == ["B3"],
           "a step names the blockers that hold it")
    expect(guard.blocked_by == [], "an em dash is not read as a blocker id")
    expect(sched.blocker("B2") is b2 and sched.blocker("B9") is None,
           "a blocker can be looked up by id")
    expect(b2.short == "Predictor set" and b2.name.startswith("Name the"),
           "a blocker carries both a short chart label and its full name")

    # The correction that prompted this shape: a bonus gates nothing.
    expect(research.optional and not deck.optional,
           "an optional step is marked, so nothing appears to wait on it")
    expect(sg.runs_color("RAFT") != sg.runs_color("Project scripts"),
           "RAFT is drawn in its own colour")

    r = sched.raft
    expect([n for n, _ in r.through] == ["The first canine LENS run"],
           "the one process that runs through RAFT is named")
    expect([n for n, _ in r.not_through] == ["The mass-spectrometry search"],
           "what deliberately does not run through RAFT is named")
    expect(r.through[0][1].endswith("read-only release."),
           "a RAFT bullet is read past its first source line")
    expect(len(r.rows) == 2 and r.rows[1][2] == "You",
           "each precondition carries whose it is")
    expect(r.closing.startswith("Two of the two are yours"),
           "the line saying which preconditions are the user's is kept")

    expect(sched.chain.endswith("the deck."),
           "the critical chain is read past its first source line")
    expect(sched.chain.startswith("The lab answers"),
           "the critical chain drops its own label")
    expect("asked on 2026-10-02" in sched.practice,
           "the practice paragraph is read past its first source line")
    expect(dict(sched.projection).get("Deck to the lab") == "22 December 2026",
           "the projection table is read and unbolded")
    expect(sched.descriptions["Install the guard"].endswith("it declares."),
           "a wrapped description is read whole")
    expect("Name the predictor set (Q10)" in sched.descriptions,
           "a blocker's expanded label is read too")
    expect("The re-search" not in sched.descriptions,
           "a row with no description is left absent, to be reported")

    qs = sg.parse_questions(str(docs / "QUESTIONS.md"))
    expect([q.qid for q in qs] == ["Q10", "Q31"],
           "a decided question is left out")
    q10 = qs[0]
    expect(q10.state.startswith("Asked.") and
           q10.state.endswith("went to the user."),
           "a question's state is read past its first source line")
    expect(q10.asked_of.startswith("the lab for the scope"),
           "'Asked of' drops its label and keeps its body")
    expect(q10.blocks.startswith("DH82-S02") and
           q10.blocks.endswith("block the package."),
           "'Blocks' is read whole")
    expect(qs[1].blocks.startswith("nothing"),
           "a question that stops nothing says so")

    # The pages render, and the chart carries every task's name.
    pages = [sg.page_gantt(sched, "Test_Project", dt.date(2026, 10, 15))]
    chart0 = pages[0].svg()
    expect("B2" in chart0 and "Predictor set" in chart0,
           "a blocker reaches the chart by id and short label")
    expect(chart0.count("B2") >= 2,
           "the id appears both in the key and on the step it holds")
    expect(sg.runs_color("You") in chart0,
           "a blocker is drawn in the colour of whoever we wait on")
    expect(sg.SETTLED not in sg.RUNS_COLOR.values(),
           "green belongs to no performer, so it can only mean taken care of")
    expect(sg.SETTLED in chart0,
           "a blocker already taken care of is drawn green")

    # The chart orders by stage, so nothing on it stands for a date.
    st = sg.stages(sched.tasks)
    expect(st["Install the guard"] == 1 and st["Deck for the lab"] > 1,
           "a step sits after everything that finishes before it starts")
    expect(len({st[t.name] for t in sched.tasks}) > 1,
           "the stages separate the work rather than collapsing it")
    pages.append(sg.page_raft(sched, dt.date(2026, 10, 15)))
    pages += sg.pages_descriptions(sched, dt.date(2026, 10, 15))
    pages += sg.page_holds(qs, sched, dt.date(2026, 10, 15))
    chart = pages[0].svg()
    expect(all(t.name.split("(")[0].strip() in chart for t in sched.tasks),
           "every step is drawn on the chart")
    expect("22 December 2026" not in chart,
           "the projection panel is off the chart, as asked")
    expect(dict(sched.projection).get("Deck to the lab") == "22 December 2026",
           "the projection is still read, so the panel can come back")
    everything = "".join(p.svg() for p in pages)
    expect("Q10" in everything and "Q31" in everything,
           "every open question reaches the holds page")
    expect("You name the predictors" in everything,
           "the preconditions the user owns reach the RAFT page")
    expect("&amp;" not in everything or "&" not in everything.replace("&amp;", ""),
           "text is XML-escaped")

    # An input is material, not work: it has its own kind, its own mark, and
    # an arrow to each step that reads it.
    expect(len(sched.inputs) == 2 and sched.inputs[0].here
           and not sched.inputs[1].here,
           "an input that has arrived is distinguished from one that has not")
    expect([i.name for i in sched.tasks if i.name in
            [x.name for x in sched.inputs]] == [],
           "an input is never also a task")
    expect(sched.inputs[1].used_by == ["The re-search"],
           "an input names the steps that read it")
    expect("diamond: an input" in chart,
           "the chart says what the third mark means")

    # A feed is drawn only where the document names a step exactly. Both of
    # these were wrong on 2026-10-15: a name holding a comma was split in two,
    # and thirteen shorthand references resolved to nothing, five of them the
    # critical chain's own links, so the chart drew those steps as independent.
    names = {"Run: review, evidence and QC", "Run: read support", "Figures"}
    expect(sg.after_names("Run: review, evidence and QC", names)
           == ["Run: review, evidence and QC"],
           "a step name holding a comma is not split in two")
    expect(sg.after_names("Run: read support, Figures", names)
           == ["Run: read support", "Figures"],
           "two named steps are still two")
    drawn, unresolved = sg.feeds(sched.tasks)
    expect(drawn == [("Install the guard", "The re-search")],
           "a step named exactly is drawn as a feed into the step that reads it")
    expect(unresolved == [("Deck for the lab", "Review")],
           "a shorthand that names no step is reported, not silently dropped")
    expect("arrow: this step" not in chart,
           "the legend spends no line on the arrows (GAN-C10)")

    # A long task name is cut to the column rather than overrunning it.
    long_name = "x" * 400
    expect(sg.text_width(long_name, 9.3) > 238,
           "the width estimate grows with the string")
    wrapped = sg.wrap(long_name, 9.0, 100)
    expect(all(sg.text_width(ln, 9.0) <= 101 for ln in wrapped),
           "an unbreakable word is broken rather than overflowing")

    # Where the document is. A project with a manager keeps it in its own folder;
    # one without keeps it in docs/, and the chart is written beside whichever it
    # reads. The move of 2026-10-16 left the generator reading the pointer stub in
    # docs/, which is what these two pin.
    own = tmp / "schedule"
    own.mkdir()
    (own / "SCHEDULE.md").write_text(SCHEDULE)
    expect(sg.schedule_path(str(tmp)) == str(own / "SCHEDULE.md"),
           "the schedule folder wins over docs/ when it holds the document")
    plain = pathlib.Path(tempfile.mkdtemp())
    (plain / "docs").mkdir()
    (plain / "docs" / "SCHEDULE.md").write_text(SCHEDULE)
    expect(sg.schedule_path(str(plain)) == str(plain / "docs" / "SCHEDULE.md"),
           "a project with no schedule folder is still read from docs/")

    # The step panel's five parts, and the labels a document may still use for
    # them. The reader asked for title, context, input, transformation and
    # output and for nothing else, so a stray label must be reported rather
    # than drawn.
    legacy = [("Reads", "the counts matrix"), ("Does", "normalises it"),
              ("Tools", "`scran` for the size factors"),
              ("Writes", "the normalised object")]
    parts = dict(sg.step_parts(legacy))
    expect(list(dict(sg.step_parts(legacy))) == ["Input", "Transformation", "Output"],
           "the panel's parts are input, transformation and output, in that order")
    expect(parts["Input"] == "the counts matrix",
           "Reads is shown to the reader as Input")
    expect(parts["Output"] == "the normalised object",
           "Writes is shown to the reader as Output")
    expect("scran" in parts["Transformation"] and "normalises it" in parts["Transformation"],
           "the tools fold into the transformation rather than a sixth part")
    expect(sg.unmapped_step_fields(legacy) == [],
           "the four labels a document writes today are all shown")
    expect(sg.unmapped_step_fields([("Owner", "the analysis agent")]) == ["Owner"],
           "a label the panel cannot show is reported, not dropped in silence")

    # An input's mark is a diamond, not a bar. Measuring only `.bar` left every
    # input-to-step arrow undrawn while the pairs were in the page all along,
    # which is what the reader saw as inputs not connecting to the steps below.
    src = pathlib.Path(sg.__file__).read_text()
    expect("querySelectorAll('[data-step]')" in src,
           "the arrow geometry measures every mark, so an input's diamond is found")
    expect("querySelectorAll('.bar[data-step]')" not in src,
           "the bar-only selector that skipped the inputs is gone")

    # The counts panel's note wraps inside the panel. Drawn as one line it ran
    # across the column beside it the first time a document wrote a sentence.
    probe = sg.Page()
    end = probe.paragraph(0, 0, "a note long enough to need more than one line "
                          "inside a narrow panel, several times over, and then "
                          "some more words after that", 8.6, 204.0, leading=10.5)
    expect(end > 10.5 * 2,
           "a long counts note wraps to several lines instead of one")

    # A feed written `~Name` is drawn but does not order. Without it, saying
    # that the auditors read Loki's copy put them after Loki in the order,
    # which is not what happens.
    names = {"Loki", "Rationale Audit", "Analysis agent"}
    expect(sg.after_names("Analysis agent, ~Loki", names)
           == ["Analysis agent", "Loki"],
           "a tilde feed is still drawn as a feed")
    expect(sg.ordering_names("Analysis agent, ~Loki", names) == ["Analysis agent"],
           "a tilde feed does not order the step that reads it")
    expect(sg.ordering_names("~Loki", names) == [],
           "a step whose only feed is a tilde feed waits for nothing")

    src = pathlib.Path(sg.__file__).read_text()
    expect("if (x2 <= x1) continue;" not in src,
           "a backward feed is no longer dropped on the page")
    expect("if x2 <= x1:" not in src,
           "a backward feed is no longer dropped in the PDF")

    # A schedule that tracks steps carries no dates at all (GAN-D08, GAN-D09).
    # An empty cell is that absence; a typo is still an error, so a mistyped
    # date cannot quietly become "no date".
    expect(sg.parse_date("", 2026) is None, "an empty date cell is no date")
    expect(sg.parse_date("\u2014", 2026) is None, "a dash is no date")
    expect(sg.parse_date("15 Oct", 2026) == dt.date(2026, 10, 15),
           "a written date is still read")
    try:
        sg.parse_date("sometime", 2026)
        expect(False, "an unreadable date is still an error")
    except ValueError:
        expect(True, "an unreadable date is still an error")

    # A wrapped line that begins with bold markup is a continuation, not a new
    # bullet. Treating it as one dropped it silently, and the Hess scoring
    # step lost two counts from its description that way.
    wrapped = tempfile.mkdtemp()
    doc = SCHEDULE.replace(
        "## What each task is",
        "## What each task is\n\n"
        "* **Set up** \u2014 the first sentence of it.\n"
        "  **29,020** of them survived, and 16,796 did not.\n", 1)
    (pathlib.Path(wrapped) / "SCHEDULE.md").write_text(doc)
    try:
        # A name of its own: rebinding `sched` here left every later check in
        # this file silently reading this fixture instead of the first one.
        wrapped_sched = sg.parse_schedule(
            str(pathlib.Path(wrapped) / "SCHEDULE.md"), 2026)
        text = " ".join(wrapped_sched.descriptions.values())
        expect("29,020" in text and "16,796" in text,
               "a continuation line opening in bold is kept, not dropped")
    except SystemExit:
        expect(False, "a continuation line opening in bold is kept, not dropped")

    # The chart names the programs the project pins, not R or its packages.
    fields = [("Tools", "`R`, `GenomicRanges` and `Biostrings`, with `bwa` for "
                        "the alignment and `samtools` after it")]
    pinned = {"bwa", "samtools", "picard"}
    expect(sg.tools_of(fields, pinned) == ["bwa", "samtools"],
           "only the tools the project pins reach the chart's row")
    expect(sg.tools_of([("Tools", "`R` only")], pinned) == [],
           "a step whose only tool is the language shows none on the chart")
    expect("GenomicRanges" in sg.tools_of(fields, None),
           "without a lock the older filter still applies")

    # Each input wears its own colour, which is how a step's row names it.
    ins = [sg.Input(iid="I1", name="a", short="a", source="x", arrived="", state="", used_by=[]),
           sg.Input(iid="I2", name="b", short="b", source="y", arrived="", state="", used_by=[])]
    expect(sg.input_colour(ins, "I1") != sg.input_colour(ins, "I2"),
           "two inputs never share a colour")

    # The YAML form. A step is a mapping, its parts are keys and what it waits
    # for is a list, so the three faults the Markdown parser had, a wrapped
    # line opening in bold, a date column that could not be absent, and a name
    # holding a comma, cannot happen here (D-245).
    yws = pathlib.Path(tempfile.mkdtemp())
    (yws / "schedule").mkdir()
    (yws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
project: Example
performers: [You, Meta-Agent]
inputs:
  - id: I1
    input: The thing we were given
    from: You
    state: in hand
    used_by: ["Run: review, evidence and QC"]
blockers:
  - id: B1
    blocker: A decision only you can make
    short: The decision
    runs: You
outputs:
  - output: A — The one thing it delivers
    note: why this output exists
    steps:
      - step: "Run: review, evidence and QC"
        runs: Meta-Agent
        state: done
        blocked_by: [B1]
        context: |
          **29,020** of them survived, and 16,796 did not.
        input: the counts matrix
        transformation: normalises it
        tools: "`scran` for the size factors"
        output: the normalised object
      - step: The step that reads it
        runs: You
        after: ["Run: review, evidence and QC"]
        output: "`A004` the resolved entries, behind claim `C025`"
""".lstrip())
    y = sg.parse_schedule_yaml(str(yws / "schedule" / "SCHEDULE.yaml"), 2026)
    expect(sg.schedule_path(str(yws)).endswith("SCHEDULE.yaml"),
           "the YAML form is read in preference to the Markdown one")
    expect([t.name for t in y.tasks]
           == ["Run: review, evidence and QC", "The step that reads it"],
           "a step name holding a comma needs no rejoining in the YAML form")
    expect(y.tasks[1].after == "Run: review, evidence and QC",
           "what a step waits for is a list, so a comma in a name is safe")
    expect(y.tasks[0].start is None and y.tasks[0].end is None,
           "a step with no dates is ordinary in the YAML form")
    expect("29,020" in y.descriptions["Run: review, evidence and QC"],
           "a context opening in bold is just a string here")
    expect(dict(y.fields["Run: review, evidence and QC"])["Input"]
           == "the counts matrix",
           "a step's parts are keys, in the panel's own order")
    expect(y.project == "Example" and y.heading == "What this is",
           "the document names itself and its heading")
    expect(y.inputs[0].used_by == ["Run: review, evidence and QC"],
           "an input names its readers as a list")
    expect(y.tasks[0].blocked_by == ["B1"] and y.blockers[0].bid == "B1",
           "a blocker is carried the same way")
    expect(sg.stages(y.tasks)["The step that reads it"] == 2,
           "order comes from what each step waits for, with no dates at all")

    # A row the document keeps and the chart leaves out. The reader asked for
    # bookkeeping off the page, and the row could not simply be deleted: it
    # writes an artifact, reads an input and is named in another step's `After`
    # (2026-10-16).
    hws = pathlib.Path(tempfile.mkdtemp())
    (hws / "schedule").mkdir()
    (hws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
outputs:
  - output: A — The one thing it delivers
    steps:
      - step: The first step
        runs: You
      - step: The bookkeeping
        runs: You
        drawn: false
        after: [The first step]
      - step: The step after it
        runs: You
        after: [The bookkeeping]
""".lstrip())
    h = sg.parse_schedule_yaml(str(hws / "schedule" / "SCHEDULE.yaml"), 2026)
    kept = {t.name: t for t in h.tasks}
    expect(len(h.tasks) == 3 and not kept["The bookkeeping"].drawn,
           "a step marked `drawn: false` is still read, and says it is not drawn")
    expect(kept["The first step"].drawn and kept["The step after it"].drawn,
           "every other step is drawn by default")
    drawn_feeds, _ = sg.feeds(h.tasks)
    expect(("The first step", "The step after it") in drawn_feeds,
           "a feed passes through the row the chart leaves out")
    expect(not any("The bookkeeping" in pair for pair in drawn_feeds),
           "nothing is drawn into or out of a row that is not on the chart")
    expect(sg.stages(h.tasks)["The step after it"] == 3,
           "the order the document declares is unchanged by hiding a row")

    # What a row is tied to, read from its own prose and listed on the right.
    tied_fields = [("Input", "the candidate VCF (`A004`)"),
                   ("Transformation", "resolves the entries, deciding Q17 under "
                                      "`D-128` and the project's `DH82-L07`"),
                   ("Output", "`A011` the resolved entries, behind claim C025, "
                              "drawn as `F001`")]
    tied = sg.ids_of(tied_fields, "the step that settles the list")
    expect(tied[:2] == ["A004", "A011"],
           "the artifacts come first, in the order the step names them")
    expect("F001" in tied and "C025" in tied and "Q17" in tied
           and "D-128" in tied and "DH82-L07" in tied,
           "the figure, the claim, the question, the decision and the "
           "project id are all tied to the step")
    expect(len(tied) == len(set(tied)), "no id is listed twice")

    # A project that numbers a split thing with a letter. Every reader of an id
    # used its own shape, and the Brudno project's ids reached none of them: no
    # tag was drawn, the orphan check never ran, and `F12` was given `F12c`'s
    # title (its manager, 2026-10-16).
    split = sg.ids_of([("Output", "`A02` the counts, split into `A12c`, "
                                  "drawn as `F12c` beside `F12`")])
    expect(split[:2] == ["A02", "A12c"],
           "a two-digit artifact id and a lettered one are both read")
    expect("F12c" in split and "F12" in split,
           "a lettered figure id is read, and so is its unlettered neighbour")
    expect(sg.ids_of([("Output", "nothing here but `DH82-A05` and `DH82-F02`")])
           == ["DH82-A05", "DH82-F02"],
           "a project id is one id, not a project id and an artifact")

    aws = pathlib.Path(tempfile.mkdtemp())
    (aws / "figures" / "F12_lineage").mkdir(parents=True)
    (aws / "figures" / "F12c_scfv_call_combined").mkdir(parents=True)
    (aws / "artifacts" / "A02_all_cells_counts").mkdir(parents=True)
    (aws / "artifacts" / "A12c_scfv_call_combined").mkdir(parents=True)
    refs = sg.references(str(aws), [])
    expect(refs.get("F12", {}).get("title") == "lineage"
           and refs.get("F12c", {}).get("title") == "scfv call combined",
           "a figure keeps its own title, not its lettered neighbour's")
    expect(sg.artifact_dir_ids(str(aws / "artifacts")) == ["A02", "A12c"],
           "the artifacts on disk are read under the ids the project gave them")

    # The words a thing is called by are stored with it and read, never written
    # again by whatever is rendering: one stored name, so a chart, a reply, a
    # legend and a slide say the same words (the reader, 2026-10-17).
    nws = pathlib.Path(tempfile.mkdtemp())
    (nws / "artifacts" / "A004_candidate_vcf").mkdir(parents=True)
    (nws / "artifacts" / "A004_candidate_vcf" / "manifest.yaml").write_text(
        "artifact_id: A004\nname: the candidate VCF on CanFam3.1\n")
    (nws / "artifacts" / "A004_candidate_vcf" / "README.md").write_text(
        "# A004: the candidate VCF on CanFam3.1\n")
    (nws / "artifacts" / "A005_flow").mkdir(parents=True)
    (nws / "artifacts" / "A005_flow" / "README.md").write_text(
        "# A005: the variant consequence flow\n")
    (nws / "claims").mkdir()
    (nws / "claims" / "claims.yaml").write_text(
        "claims:\n"
        "  - claim_id: C025\n"
        "    short_name: the cancer-testis entries resolve\n"
        "    statement: >-\n"
        "      Eight reported entries resolve to one release-107 protein each,\n"
        "      and six carry no release-107 gene symbol at all.\n"
        "  - claim_id: C026\n"
        "    statement: >-\n"
        "      A claim with no short name of its own, whose statement every\n"
        "      reader will trim its own way.\n")
    qs_ = [sg.Question(qid="Q10", title="Which predictors does the canine copy run?",
                       short="the canine predictor set", state="Asked")]
    refs = sg.references(str(nws), qs_)
    expect(refs["A004"]["title"] == "the candidate VCF on CanFam3.1",
           "an artifact is called what its manifest's name says")
    expect(refs["A005"]["title"] == "the variant consequence flow",
           "with the README's heading where there is no manifest")
    expect(refs["C025"]["title"] == "the cancer-testis entries resolve"
           and any(lab == "Says" for lab, _ in refs["C025"]["rows"]),
           "a claim is called its short_name, and still says what it claims")
    expect(refs["C026"]["title"].startswith("A claim with no short name"),
           "a claim with no short name falls back to its statement")
    expect(refs["Q10"]["title"] == "the canine predictor set"
           and any(lab == "Asks" for lab, _ in refs["Q10"]["rows"]),
           "a question is called its short, and still says what it asks")

    # A decision keeps the id its own project cites it by. Numbering by
    # position gave D-204 the panel of an unrelated entry, and a manager that
    # may not write `docs/` keeps the file beside its schedule (the Brudno
    # manager, 2026-10-16 and 2026-10-17).
    dws = pathlib.Path(tempfile.mkdtemp())
    (dws / "schedule").mkdir()
    (dws / "schedule" / "DECISIONS.yaml").write_text("""
decisions:
  - date: 2026-09-08
    title: D-204. Start from the all-cells object using raw RNA counts
    short: the all-cells object
  - date: 2026-09-09
    id: D-208
    title: Count molecules, not reads
  - date: 2026-09-10
    title: An entry with no id of its own
""")
    drefs = sg.references(str(dws), [])
    expect("D-204" in drefs and drefs["D-204"]["title"] == "the all-cells object",
           f"a decision is keyed by the id at the front of its title: "
           f"{sorted(drefs)}")
    expect("D-208" in drefs,
           "and by an `id` field where the entry carries one")
    expect("D-003" in drefs,
           "an entry with no id of its own keeps its position as before")
    expect(not drefs["D-204"]["title"].startswith("D-204"),
           "the id is the key, not the first words of the name")

    # A question grouped under a topic heading, written a level deeper. Reading
    # only `## Qn.` returned nothing at all for a project that writes `### Qn.`
    # under topics, and then nothing warned that six open questions were on no
    # blocker (the Brudno manager, 2026-10-16).
    gws = pathlib.Path(tempfile.mkdtemp())
    (gws / "docs").mkdir()
    (gws / "docs" / "QUESTIONS.md").write_text("""# Questions

## Transduction

### Q8. Are the detected B cells transduced, or contaminated
* **State: Asked.** Put to the Brudno lab on 2026-09-11.
* **Asked of:** the Brudno lab.

### Q9. Which control the comparison uses
* **State: Open.**

## Depth

### Q10. Whether the shallow library is deep enough to keep
* **State: Open.**
""")
    gqs = sg.read_questions(str(gws))
    expect([q.qid for q in gqs] == ["Q8", "Q9", "Q10"],
           f"every question under a topic heading is read: "
           f"{[q.qid for q in gqs]}")
    expect([q.topic for q in gqs] == ["Transduction", "Transduction", "Depth"],
           "and each one carries the topic it was written under")
    expect(gqs[0].asked_of.startswith("the Brudno lab"),
           "its fields are read as they are for an ungrouped question")

    # A stored name has to separate its thing from the others of its kind. "The
    # fix" names nothing here, because nearly every item is a fix (the reader,
    # 2026-10-17).
    found = sg.report_names({
        "B7": {"kind": "blocker", "title": "the fix"},
        "B8": {"kind": "blocker", "title": "the pMHC filter drops canine alleles"},
        "A001": {"kind": "artifact", "title": "Reference manifest"},
        "A002": {"kind": "artifact",
                 "title": "Reference manifest: genome and annotation"},
    })
    faults = {f[2] for f in found}
    expect("a name that fits a whole class" in faults,
           "a blocker called the fix is reported")
    expect("a name that contains another" in faults,
           "one artifact's name inside another's is reported")
    expect(not any(f[1] == "B8" for f in found),
           "a name that says what the thing is about is left alone")

    # Questions as data, and `revisit`: tabled with no trigger, tabled on a
    # date, or tabled until a named step is reached (D-247).
    qws = pathlib.Path(tempfile.mkdtemp())
    (qws / "docs").mkdir()
    (qws / "docs" / "QUESTIONS.yaml").write_text("""
questions:
  - id: Q10
    question: Which predictors does the canine copy run?
    state: Asked
    asked_of: Hess lab
    blocks: ["Run: class I typing"]
  - id: Q31
    question: Does a third proteome join the self-filter?
    state: Punted
    revisit: Apply the self-filter
  - id: Q40
    question: Something for much later
    state: Punted
    revisit: later
  - id: Q41
    question: Already settled
    state: Decided
""".lstrip())
    qs = sg.parse_questions_yaml(str(qws / "docs" / "QUESTIONS.yaml"))
    expect([q.qid for q in qs] == ["Q10", "Q31", "Q40"],
           "a decided question leaves the open list")
    expect(qs[0].asked_of == "Hess lab" and qs[0].blocks == "Run: class I typing",
           "a question keeps who it was asked of and what it blocks")
    expect(not qs[0].tabled and qs[1].tabled and qs[2].tabled,
           "a question with a revisit, or punted, is tabled")
    expect(qs[1].waits_for_step({"Apply the self-filter"}) == "Apply the self-filter",
           "a question can be tabled until a named step is reached")
    expect(qs[2].waits_for_step({"Apply the self-filter"}) == "",
           "a question tabled with no trigger waits for no step")
    expect(sg.questions_path(str(qws)).endswith("QUESTIONS.yaml"),
           "the YAML questions file is read in preference to the Markdown one")

    # The page builds end to end. `weight` was used in the detail panels before
    # it was assigned, and only building the page showed it: the self-test had
    # been exercising the parts, never the whole.
    hout = pathlib.Path(tempfile.mkdtemp()) / "chart.html"
    try:
        sg.write_html(y, "Example", dt.date(2026, 10, 16), str(hout))
        page = hout.read_text()
        ok_ = ("<h1>" in page and 'class="ids"' in page
               and 'class="barwrap"' in page)
        expect(ok_, "the page builds, with the row's tags and the bar wrapper")
    except Exception as exc:
        page = ""
        expect(False, f"the page builds, with the row's tags and the bar "
                      f"wrapper ({type(exc).__name__}: {exc})")

    # The ids are drawn on the row, inside the chart, rather than in a column
    # of their own at the page's edge: the reader asked for the artifact beside
    # its step and for the chart to reach the right margin (2026-10-16).

    expect('<th class="ids"' not in page and '<td class="ids"' not in page,
           "the chart's table has no column of its own for the ids")
    # An arrow can be traced. The behaviour needs a browser; what is pinned
    # here is that the page carries every part of it, because each went in
    # untested (2026-10-16).
    expect("--trace" in page and ":has(.feed:hover)" in page
           and "'hit'" in page and "classList.toggle('lit'" in page,
           "hovering an arrow lights it, dims the rest, and lights the two "
           "steps it joins")
    # The lists fold, each on its own and the column as a whole, because the
    # chart is what the width is for (the reader, 2026-10-17).
    expect(page.count('<details class="card" id=') == 2
           and "<summary>What we were given</summary>" in page
           and "<summary>What is blocking us</summary>" in page,
           "each list is a disclosure that opens and folds on its own")
    # Both start closed: the chart is what the page was opened for, and a list
    # opens only because this reader opened it before (the reader, 2026-10-17).
    expect("<details class=\"card\" open" not in page,
           "neither list is open when the page loads")
    expect("localStorage.getItem('gantt.card.' + d.id)" in page
           and "localStorage.setItem('gantt.card.' + d.id" in page,
           "a list the reader opened is open again on the next visit")
    expect('id="fold"' in page and 'id="unfold"' in page
           and 'class="unfold" id="unfold" hidden' in page,
           "the column folds away, and the way back starts hidden")
    expect("cols.classList.toggle('folded'" in page
           and page.index("function setFolded(") < page.index("drawFeeds();\n}"),
           "folding the column redraws the arrows, which are measured from the "
           "rendered bars")
    expect("addEventListener('toggle', drawFeeds)" in page,
           "so does folding one list on its own")
    expect("localStorage.setItem('gantt.lists.folded'" in page
           and "try {" in page,
           "the choice is remembered, and a browser that refuses to remember "
           "it is not an error")

    expect("function showFeed(" in page and "dataset.from" in page
           and "feeds" in page
           and "SVGNS, 'title'" not in page,
           "a traced arrow names the two steps it joins, in the panel rather "
           "than in a second tooltip of the browser's")

    row_ = re.search(r'<tr class="step[^>]*>.*?A004.*?</tr>', page, re.S)
    expect(bool(row_) and 'class="barwrap"' in row_.group(0)
           and row_.group(0).index('class="barwrap"')
           < row_.group(0).index('class="ids"'),
           "a row's ids are drawn in its own bar's cell, past the bar")

    # Red belongs to the critical chain, not to a category, and the eight
    # categorical hues are further apart without it (GAN-C08, GAN-C09).
    expect(sg.CRITICAL not in sg.RUNS_COLOR.values(),
           "the critical hue is no category" + chr(39) + "s")
    expect(sg.SETTLED not in sg.RUNS_COLOR.values(),
           "the settled hue is no category" + chr(39) + "s either")
    expect(len(set(sg.RUNS_COLOR.values())) == len(sg.RUNS_COLOR),
           "no two categories share a hue")

    # The chain's head is the row a reader looks for, and the mark is authored,
    # so the generator compares it with the order the document states. The Hess
    # chart marked the chain from the step after the one the project was waiting
    # on, and nothing said so (2026-10-16). Parsed again here: `sched` belongs to
    # another fixture by this point in the file.
    cdocs = pathlib.Path(tempfile.mkdtemp()) / "docs"
    cdocs.mkdir(parents=True)
    (cdocs / "SCHEDULE.md").write_text(SCHEDULE)
    cs = sg.parse_schedule(str(cdocs / "SCHEDULE.md"), 2026)
    chead, _cdeck, ctail = cs.tasks
    expect(sg.chain_faults(cs) == [],
           "a chain whose head waits on nothing unfinished is no fault")
    ctail.critical, chead.state = True, ""
    faults = sg.chain_faults(cs)
    expect(any("'The re-search' waits on 'Install the guard'" in f
               for f in faults),
           "a chain marked after an unfinished step it waits on is reported")
    expect(any("not one chain" in f and "2 of them" in f for f in faults),
           "marked steps that do not form one run are reported as several")
    chead.state = "done"
    expect(len(sg.chain_faults(cs)) == 1,
           "a finished predecessor is no fault, and the loose head still is")

    # What a blocker holds is what waits on it. A step written `~Name` reads
    # that step without waiting for it, and counting those made B5 look like the
    # heaviest blocker on the Hess chart, 15 steps against the 10 it held, with
    # the whole tail of the project reaching it through one `~` feed
    # (2026-10-16). And a blocker whose question went away was drawable only as
    # done, so the key said "taken care of" when nothing had been.
    wws = pathlib.Path(tempfile.mkdtemp())
    (wws / "schedule").mkdir()
    (wws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
blockers:
  - id: B1
    blocker: The thing we wait for
    runs: You
  - id: B2
    blocker: The question that went away
    runs: You
    state: withdrawn
outputs:
  - output: A — The one thing it delivers
    steps:
      - step: The held step
        runs: You
        blocked_by: [B1]
      - step: The step that waits for it
        runs: You
        after: [The held step]
      - step: The step that only reads it
        runs: You
        after: ["~The held step"]
""".lstrip())
    w = sg.parse_schedule_yaml(str(wws / "schedule" / "SCHEDULE.yaml"), 2026)
    weight = sg.blocker_weight(w)
    expect(weight["B1"][0] == 1, "a blocker holds the steps that name it")
    expect(weight["B1"][1] == 2,
           "a step that waits for a held step is counted as waiting on the blocker")
    expect("The step that only reads it" not in str(weight) and weight["B1"][1] == 2,
           "a step that reads a held step without waiting for it is not counted")
    expect(sg.blocker_weight(w)["B1"][2] == 2,
           "the longest chain through a blocker counts only what waits")
    b2 = w.blocker("B2")
    for written in ("withdrawn", "Withdrawn 2026-10-16", "done, withdrawn 2026-10-16",
                    "dropped"):
        b2.state = written
        expect(b2.withdrawn and b2.done,
               f"a state written {written!r} reads as withdrawn")
    b2.state = "withdrawn"
    expect(b2.withdrawn and b2.done,
           "a withdrawn blocker is drawn as one that is gone, because it is")
    expect(not w.blocker("B1").withdrawn and not w.blocker("B1").done,
           "a blocker still waited on is neither")
    page = sg.write_html(w, "Test", dt.date(2026, 10, 15),
                         str(wws / "out.html"), {})
    html = (wws / "out.html").read_text()
    expect("withdrawn" in html and "B2" in html,
           "the page says a withdrawn blocker was withdrawn, not taken care of")

    # The given-list sits beside the chart, above what is blocking us, and not
    # in rows of the order: an input is not a step and takes no column. The
    # panel of counts that used to stand there is gone (the reader, 2026-10-16).
    import copy
    gw = copy.deepcopy(y)
    gl = sg.page_gantt(gw, "Test", dt.date(2026, 10, 15)).svg()
    expect("What we were given" in gl and "What is blocking us" in gl,
           "both lists are drawn beside the chart")
    expect(gl.index("What we were given") < gl.index("What is blocking us"),
           "what we were given comes first, above what is blocking us")
    # One document can drop them while every project's chart keeps them: the
    # agent-architecture chart did on 2026-10-18, at the reader's word.
    off = copy.deepcopy(gw)
    off.draw_blockers = False
    go = sg.page_gantt(off, "Test", dt.date(2026, 10, 15)).svg()
    expect("What we were given" in go and "What is blocking us" not in go,
           "a document that turns the drawing off keeps the given-list and loses the holds")
    expect("B#" not in go and "B1" not in go,
           "and then no step carries a held chip, nor the legend an entry for one")
    oh = pathlib.Path(tempfile.mkdtemp()) / "off.html"
    sg.write_html(off, "Test", dt.date(2026, 10, 15), oh)
    page_off = oh.read_text()
    expect("What is blocking us" not in page_off
           and 'class="btag' not in page_off
           and "Held by" not in page_off,
           "the page loses the folded list, the chips and the held-by rows with it")
    expect("What is done" not in gl and "Artifacts produced" not in gl,
           "the panel of counts is off the chart")
    expect("The thing we were given" in gl or "thing we were given" in gl,
           "each input is named in the list beside the chart")
    short = sg.page_gantt(gw, "Test", dt.date(2026, 10, 15)).h
    tall = copy.deepcopy(gw)
    for n in range(30):
        extra = copy.copy(gw.inputs[0])
        extra.iid = f"I{n + 40}"
        tall.inputs.append(extra)
    expect(sg.page_gantt(tall, "Test", dt.date(2026, 10, 15)).h > short,
           "a project with many inputs and few steps gets a page tall enough "
           "for the column they are drawn in")

    # The width is sized to the work like the height: a stage column has to
    # hold a bar, the row's tags beside it and the gap the arrows are drawn in,
    # so more stages make a wider page rather than narrower columns.
    wide = sg.page_gantt(gw, "Test", dt.date(2026, 10, 15))
    many = copy.deepcopy(gw)
    tailstep = many.tasks[-1]
    # Enough stages that the content passes the page floor, so the growth is
    # visible: at the column width of 2026-10-18, half what it was, six stages
    # still fitted inside A3 and both pages came out at the floor.
    for k in range(16):
        nxt = copy.deepcopy(tailstep)
        nxt.name = f"A later step {k}"
        nxt.after = tailstep.name
        many.tasks.append(nxt)
        tailstep = nxt
    wider = sg.page_gantt(many, "Test", dt.date(2026, 10, 15))
    expect(wider.w > wide.w and wider.w >= sg.PAGE_W,
           "a chart of more stages is drawn on a wider page")
    stage_n = max(sg.stages(many.tasks).values())
    expect(wider.w >= 44 + sg.LEFT_W + 24 + sg.NAME_W + 48
           + stage_n * sg.STAGE_W,
           "every stage column keeps the width the arrows and tags need")

    # The tags are drawn inside the chart, beside the bar of the row they
    # belong to, and nothing is anchored at the page's right edge for them.
    svg_ = wide.svg()
    tag_ = re.search(r'<text x="([\d.]+)"[^>]*text-anchor="start"[^>]*>'
                     r'A004\s+C025</text>', svg_)
    expect(bool(tag_), "a row's ids are drawn on the row, left to right")
    cx_ = 44 + sg.LEFT_W + 24 + sg.NAME_W + 48
    expect(bool(tag_) and cx_ < float(tag_.group(1)) < wide.w - 44,
           "they are drawn inside the chart, not in a gutter at the edge")

    # The bar is thinner than its row, and every arrow leaves and arrives at a
    # bar's own centre. Thinning the bar without moving the arrows with it
    # would have left them floating above the marks they join.
    sv = wide.svg()
    bars = [tuple(float(v) for v in r) for r in re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" '
        r'height="([\d.]+)"', sv)]
    expect(any(abs(h - sg.BAR_H) < 0.01 for _x, _y, _w, h in bars),
           "a step's bar is drawn at the thickness the constant states")
    expect(sg.BAR_H < sg.ROW_H - 8,
           "the bar leaves the row room for the arrows to pass through")
    # A quarter of the width of the 58 it was, at the reader's instruction
    # (2026-10-17). The thickness is not part of that quarter: cutting it as
    # well left a bar whose border filled it, and every step read as done.
    expect(sg.BAR_W <= 14.0 and sg.BAR_H >= 10.0,
           f"the block is a quarter of the width it was, at its own thickness "
           f"({sg.BAR_W} by {sg.BAR_H})")
    strokes = [float(m) for m in re.findall(
        r'<rect [^>]*height="%.1f" [^>]*fill="#ffffff"[^>]*stroke-width="([\d.]+)"'
        % sg.BAR_H, sv)]
    expect(strokes and max(strokes) <= sg.BAR_H / 2,
           f"an unfinished bar keeps a hole in it: strokes {strokes[:3]}")
    # A step every other step feeds stands past all of them and names none of
    # them, so no arrow is drawn into it (the reader, 2026-10-17).
    fed = copy.deepcopy(many)
    last_step = copy.deepcopy(fed.tasks[-1])
    last_step.name = "Resource Audit"
    last_step.after = ""
    last_step.after_all = True
    fed.tasks.append(last_step)
    st = sg.stages(fed.tasks)
    expect(st["Resource Audit"] == max(
        v for k, v in st.items() if k != "Resource Audit") + 1,
        f"a step every step feeds takes the column past all of them: {st}")
    expect(not any(to == "Resource Audit" for _f, to in sg.feeds(fed.tasks)[0]),
           "and no arrow is drawn into it")

    # The block every step feeds takes no arrows, so the words in front of it
    # are the only thing that says what reaches it (the reader, 2026-10-17).
    expect(sg.all_steps_label(last_step) == "All steps",
           "a bare `after_all: true` block is labelled 'All steps'")
    last_step.after_all_label = "Performance data"
    expect(sg.all_steps_label(last_step) == "Performance data from all steps",
           "and a named one says what every step sends it")
    fed_page = sg.page_gantt(fed, "Fed", dt.date(2026, 10, 17))
    fsv = fed_page.svg()
    expect("Performance data from all steps" in fsv,
           "the words are drawn in the chart itself, not only in the heading")
    bar = re.search(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" '
                    r'height="([\d.]+)"[^>]*stroke', fsv)
    arrows = [tuple(float(v) for v in m) for m in re.findall(
        r'<path d="M ([\d.]+) ([\d.]+) L ([\d.]+) ([\d.]+) L', fsv)]
    label = re.search(r'<text x="([\d.]+) ?" y="[\d.]+"[^>]*text-anchor="end"'
                      r'[^>]*>Performance data from all steps</text>', fsv)
    expect(bool(label), "and drawn right up against the block, not centred")
    expect(any(a[0] > 0 for a in arrows),
           "with an arrowhead of its own into the block")

    # A hold the reader has parked on purpose. It is not taken care of and not
    # withdrawn: the premise stands and the step is still stopped, so it keeps
    # its chip, drops below the holds he can act on, and says what brings it
    # back (the Hess manager, 2026-10-17).
    tws = pathlib.Path(tempfile.mkdtemp())
    (tws / "schedule").mkdir()
    (tws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
project: Parked
performers: [You, Meta-Agent]
blockers:
  - id: B1
    blocker: Name the predictor set
    short: Predictor set
    runs: You
  - id: B2
    blocker: Write the viral arm of the workflow
    short: Viral arm
    runs: You
    state: tabled 2026-10-17
    revisit: 2026-11-30
  - id: B3
    blocker: Duke releases the spectra
    short: Duke spectra
    runs: Duke
    state: done
outputs:
  - output: A - The one thing it delivers
    steps:
      - step: The first step
        runs: You
        blocked_by: [B1]
        state: done
        context: c
        input: i
        transformation: t
        output: o
      - step: The parked step
        runs: You
        after: [The first step]
        blocked_by: [B2]
        context: c
        input: i
        transformation: t
        output: o
""")
    parked = sg.parse_schedule_yaml(
        str(tws / "schedule" / "SCHEDULE.yaml"), 2026)
    b1, b2, b3 = parked.blockers
    expect(b2.tabled and not b2.done and not b2.withdrawn,
           "a blocker tabled on purpose is held, not taken care of")
    expect(not b1.tabled and not b3.tabled,
           "a live hold and a hold that is gone are not tabled")
    expect(b2.waits_for_step({"The first step"}) == ""
           and sg.Blocker("B4", "n", "n", "You", None, None, "", "",
                          revisit="The first step").waits_for_step(
                              {"The first step"}) == "The first step",
           "a blocker can be tabled until a named step is reached")
    pout = pathlib.Path(tempfile.mkdtemp()) / "parked.html"
    sg.write_html(parked, "Parked", dt.date(2026, 10, 17), str(pout))
    ph = pout.read_text()
    order = [m for m in re.findall(r'class="kid"[^>]*>(B\d)<', ph)]
    expect(order == ["B1", "B2", "B3"],
           f"what he can act on comes first, then what he parked, then what "
           f"is gone: {order}")
    expect("btag tabled" in ph,
           "the chip on the step it holds is faded, not struck through")
    expect("tabled, back at 30 Nov" in ph,
           "and the key says what brings it back")
    psvg = sg.page_gantt(parked, "Parked", dt.date(2026, 10, 17)).svg()
    expect("tabled, back at 30 Nov" in psvg,
           "the page says it too")
    expect("B2 is yours" not in psvg and "B1 is yours" in psvg,
           "a parked hold is not in the line naming what is yours to do")

    # A step the project put off on purpose is drawn differently from one that
    # is stalled, and says what brings it back (GAN-W14, GAN-W15). Until
    # 2026-10-19 the two were the same open bar and the difference lived in a
    # sentence of the practice note (the Hess manager, 2026-10-17).
    (tws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
project: Parked
performers: [You, Meta-Agent]
blockers: []
outputs:
  - output: A - The one thing it delivers
    steps:
      - step: The first step
        runs: You
        state: done
        context: c
        input: i
        transformation: t
        output: o
      - step: The held step
        runs: You
        after: [The first step]
        state: held
        held: The last step
        context: c
        input: i
        transformation: t
        output: o
      - step: The stalled step
        runs: You
        after: [The first step]
        context: c
        input: i
        transformation: t
        output: o
      - step: The last step
        runs: You
        after: [The stalled step]
        context: c
        input: i
        transformation: t
        output: o
""")
    hs = sg.parse_schedule_yaml(str(tws / "schedule" / "SCHEDULE.yaml"), 2026)
    held, stalled, first = hs.tasks[1], hs.tasks[2], hs.tasks[0]
    expect(held.on_hold and not stalled.on_hold and not first.on_hold,
           "a step held on purpose is on hold; a stalled step and a finished one are not")
    expect(held.held_step({"The last step"}) == "The last step"
           and held.held_step({"Another step"}) == "",
           "a held step can name the step that brings it back")
    expect(not sg.Task("t", "You", None, None, "", "", "done", False, "s",
                       held="later").on_hold,
           "a finished step is not on hold, whatever it once said")
    hsvg = sg.page_gantt(hs, "Parked", dt.date(2026, 10, 17)).svg()
    expect("held, back at The last step" in hsvg,
           "the row says it is held and what brings it back")
    expect("faded: held on purpose" in hsvg,
           "and the legend says what the fading means")
    plain_svg = sg.page_gantt(
        sg.parse_schedule_yaml(str(tws / "schedule" / "SCHEDULE.yaml"), 2026),
        "Parked", dt.date(2026, 10, 17)).svg()
    expect(plain_svg.count('opacity="0.45"') >= 1,
           "the held step's own bar is faded, not struck through")
    nohold = copy.deepcopy(hs)
    for t in nohold.tasks:
        t.held, t.state = "", "done" if t.state.startswith("done") else ""
    expect("faded: held on purpose" not in sg.page_gantt(
               nohold, "Parked", dt.date(2026, 10, 17)).svg(),
           "a chart with nothing held spends no legend line on it")

    # The same hold in the page the reader opens. It drew there as an ordinary
    # row, with nothing to say it was held, while the printed chart faded it
    # and tagged it (the Hess manager, 2026-10-19).
    hheld = pathlib.Path(tempfile.mkdtemp()) / "held.html"
    sg.write_html(hs, "Parked", dt.date(2026, 10, 17), str(hheld))
    hhtml = hheld.read_text()
    expect(re.search(r'class="step[^"]*\bheld\b"', hhtml) is not None,
           "the page marks the held row as held")
    expect("held, back at The last step" in hhtml,
           "the page's held row says what brings it back")
    expect("tr.step.held .bar" in hhtml and "faded: held on purpose" in hhtml,
           "the page fades the held row's bar and its legend says what that means")
    hplain = pathlib.Path(tempfile.mkdtemp()) / "nohold.html"
    sg.write_html(nohold, "Parked", dt.date(2026, 10, 17), str(hplain))
    expect("faded: held on purpose" not in hplain.read_text(),
           "a page with nothing held spends no legend line on it")

    # A long name reached the tag, and the two drew over each other: the tag
    # beside "Full audit round and the fixes it finds" started before the name
    # ended (the Hess manager, 2026-10-19). The name is fitted to what the tag
    # and the ids beside it leave, so neither can be read over the other.
    longest = copy.deepcopy(hs)
    longest.tasks[1].name = ("Full audit round and every fix the five auditors "
                             "between them find in it")
    longest.tasks[1].held = "The last step of the whole analysis"
    lsvg = sg.page_gantt(longest, "Long", dt.date(2026, 10, 17)).svg()
    drawn = re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)" '
                       r'font-family="Helvetica" font-size="([\d.]+)"'
                       r'[^>]*>([^<]*)</text>', lsvg)
    tags = [(float(x), float(y), float(s)) for x, y, s, t in drawn
            if t.startswith("held, back at")]
    expect(len(tags) == 1, f"one hold tag is drawn: {len(tags)}")
    overlap = []
    for tx, tyy, _ts in tags:
        for x, y, s, t in drawn:
            if abs(float(y) - tyy) > 0.2 or t.startswith("held, back at"):
                continue
            if float(x) + sg.text_width(t, float(s)) > tx - 1:
                overlap.append(t)
    expect(not overlap,
           f"nothing on the held row is drawn under its tag: {overlap}")

    # What has come due, without drawing anything (D-281). The chart warns
    # about a revisit whose step is reached, but it is rebuilt when a manager
    # edits the schedule, which is exactly what is not happening when the hold
    # comes due.
    (tws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
project: Due
performers: [You]
blockers:
  - id: B1
    blocker: Decide the threshold
    short: Threshold
    runs: You
    state: tabled 2026-10-01
    revisit: The first step
  - id: B2
    blocker: Decide the other threshold
    short: Other threshold
    runs: You
    state: tabled 2026-10-01
    revisit: The second step
outputs:
  - output: A - The one thing it delivers
    steps:
      - step: The first step
        runs: You
        state: done
        context: c
        input: i
        transformation: t
        output: o
      - step: The second step
        runs: You
        after: [The first step]
        context: c
        input: i
        transformation: t
        output: o
      - step: The held step
        runs: You
        after: [The first step]
        state: held
        held: The first step
        context: c
        input: i
        transformation: t
        output: o
""")
    dues = sg.due(str(tws), 2026)
    expect(any("B1" in d for d in dues),
           f"a hold tabled until a step that is done has come due: {dues}")
    expect(not any("B2" in d for d in dues),
           "a hold tabled until a step that is not done has not")
    expect(any("The held step" in d for d in dues),
           "a step held until a step that is done has come due too")

    # A section drawn as one box: its rows sit inside it, and every feed
    # between one step outside and that box is drawn as one arrow to the box's
    # own edge (GAN-F16, the reader, 2026-10-19).
    (tws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
project: Boxed
performers: [You, Meta-Agent]
blockers: []
outputs:
  - output: The one outside
    steps:
      - step: The step outside
        runs: You
        context: c
        input: i
        transformation: t
        output: o
  - output: The whole of the work
    box: true
    steps:
      - step: The first step inside
        runs: Meta-Agent
        after: [The step outside]
        context: c
        input: i
        transformation: t
        output: o
      - step: The second step inside
        runs: Meta-Agent
        after: [The step outside, The first step inside]
        context: c
        input: i
        transformation: t
        output: o
""")
    boxed = sg.parse_schedule_yaml(str(tws / "schedule" / "SCHEDULE.yaml"), 2026)
    expect(boxed.boxes == {"The whole of the work"},
           f"a section with `box: true` is drawn as a box: {boxed.boxes}")
    bsvg = sg.page_gantt(boxed, "Boxed", dt.date(2026, 10, 17)).svg()
    boxrect = lambda t: len(re.findall(
        r'<rect[^>]*fill="%s"' % re.escape(sg.BOX_FILL), t))
    expect(boxrect(bsvg) == 1,
           "the box is drawn, on its own light ground behind the marks")
    bx = re.search(r'<rect x="([\d.]+)"[^>]*fill="%s"' % re.escape(sg.BOX_FILL),
                   bsvg)
    firstname = re.search(r'<text x="([\d.]+)"[^>]*>The first step inside<',
                          bsvg)
    expect(bx and firstname and float(bx.group(1)) > float(firstname.group(1)),
           "the box holds the marks and not the step names beside them")
    loose = copy.deepcopy(boxed)
    loose.boxes = set()
    lsvg = sg.page_gantt(loose, "Boxed", dt.date(2026, 10, 17)).svg()
    expect(boxrect(lsvg) == 0,
           "a document that boxes nothing draws no box")
    heads = lambda t: t.count(f'fill="{sg.FEED}"')
    expect(heads(bsvg) == heads(lsvg) - 1,
           f"the two feeds from one step into the box are one arrow to the "
           f"box: {heads(bsvg)} against {heads(lsvg)}")
    expect(heads(bsvg) >= 2,
           "the feed inside the box is still drawn row to row")

    # A feed into a box arrives by the same rule as a feed into a block: going
    # forward it enters the left side at its middle, going back it enters the
    # top or the bottom (GAN-A07, GAN-F16; the reader, 2026-10-19).
    bl, bt, bw_, bh_ = (float(v) for v in re.search(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"'
        r'[^>]*fill="%s"' % re.escape(sg.BOX_FILL), bsvg).groups())
    heads_at = [(float(m.group(1)), float(m.group(2))) for m in re.finditer(
        r'<path d="M ([\d.]+) ([\d.]+) L [\d.]+ [\d.]+ L [\d.]+ [\d.]+ Z"'
        r'[^>]*fill="%s"' % re.escape(sg.FEED), bsvg)]
    on_left = [h for h in heads_at if abs(h[0] - bl) < 1.5 and abs(h[1] - (bt + bh_ / 2)) < 1.5]
    expect(len(on_left) == 1,
           f"the feed from outside lands on the box's left side at its middle: {heads_at}")

    back = copy.deepcopy(boxed)
    back.tasks[0].after = "The second step inside"   # the step outside reads the box
    bksvg = sg.page_gantt(back, "Boxed", dt.date(2026, 10, 17)).svg()
    bl2, bt2, bw2, bh2 = (float(v) for v in re.search(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"'
        r'[^>]*fill="%s"' % re.escape(sg.BOX_FILL), bksvg).groups())
    heads2 = [(float(m.group(1)), float(m.group(2))) for m in re.finditer(
        r'<path d="M ([\d.]+) ([\d.]+) L [\d.]+ [\d.]+ L [\d.]+ [\d.]+ Z"'
        r'[^>]*fill="%s"' % re.escape(sg.FEED), bksvg)]
    expect(any(abs(h[0] - (bl2 + bw2 / 2)) < 1.5 for h in heads2)
           or all(abs(h[0] - bl2) > 1.5 for h in heads2),
           f"a feed that runs backwards does not enter the box from the side: {heads2}")

    # A step drawn past others without waiting for them (GAN-D10).
    late = copy.deepcopy(boxed)
    outside = [t for t in late.tasks if t.name == "The step outside"][0]
    first_in = [t for t in late.tasks if t.name == "The first step inside"][0]
    before = sg.stages(late.tasks)[outside.name]
    outside.draw_after = ("The second step inside",)
    after = sg.stages(late.tasks)
    expect(after[outside.name] > after["The second step inside"],
           f"a step drawn past another takes a later column: {after}")
    expect(after[outside.name] > before,
           "and it moved because of that, not because of a dependency")
    expect("The second step inside" not in sg.ordering_names(outside.after, {t.name for t in late.tasks}),
           "while waiting for nothing, so no arrow is drawn from it")

    # A backwards arrow goes round the outside and lands on the far block's own
    # top or bottom, never on the edge facing it (GAN-A15; the reader,
    # 2026-10-19).
    (tws / "schedule" / "SCHEDULE.yaml").write_text("""
heading: What this is
project: Back
performers: [You]
blockers: []
outputs:
  - output: A - the one thing it delivers
    steps:
      - step: The step that reads the last one
        runs: You
        after: ['~The last step of the run']
        context: c
        input: i
        transformation: t
        output: o
      - step: The middle step
        runs: You
        after: [The step that reads the last one]
        context: c
        input: i
        transformation: t
        output: o
      - step: The last step of the run
        runs: You
        after: [The middle step]
        context: c
        input: i
        transformation: t
        output: o
""")
    rev = sg.parse_schedule_yaml(str(tws / "schedule" / "SCHEDULE.yaml"), 2026)
    rsvg = sg.page_gantt(rev, "Back", dt.date(2026, 10, 17)).svg()
    rbars = sorted(((float(a), float(b), float(c)) for a, b, c, d in re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', rsvg)
        if float(d) == sg.BAR_H), key=lambda b: b[1])
    rheads = [(float(a), float(b)) for a, b in re.findall(
        r'<path d="M ([\d.]+) ([\d.]+) L [\d.]+ [\d.]+ L [\d.]+ [\d.]+ Z"'
        r'[^>]*fill="%s"' % re.escape(sg.FEED), rsvg)]
    top_bar = rbars[0]
    land = [h for h in rheads if abs(h[0] - (top_bar[0] + top_bar[2] / 2)) < 2]
    expect(land and all(abs(h[1] - top_bar[1]) < 1.5 for h in land),
           f"the arrow back comes down into the first step's own top: "
           f"{land} against {top_bar}")

    # An arrow does all of its climbing or dropping within the span of one step
    # and runs level from there (GAN-A16), and a row can carry its question
    # under its name (GAN-T22).
    steepy = copy.deepcopy(boxed)
    for t in steepy.tasks:
        if t.name == "The first step inside":
            t.subtitle = "What does this one ask?"
    spage = sg.page_gantt(steepy, "Boxed", dt.date(2026, 10, 17))
    ssvg = spage.svg()
    expect("What does this one ask?" in ssvg,
           "the row's question is drawn under its name")
    # A forward feed is one curve and then a straight run: the curve carries the
    # whole height change and the run holds the target's height.
    feeds = [tuple(float(v) for v in m) for m in re.findall(
        r'<path d="M ([\d.]+) ([\d.]+) C ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) '
        r'([\d.]+) ([\d.]+) L ([\d.]+) ([\d.]+)"', ssvg)]
    sloped = [f for f in feeds if abs(f[7] - f[1]) > 1]
    expect(sloped, f"an arrow that changes height is drawn: {feeds}")
    expect(sloped and all(f[6] - f[0] <= spage.step_span + 1 for f in sloped),
           f"all of its vertical movement happens inside one step's span "
           f"({spage.step_span:.1f}): {[(f[0], f[6]) for f in sloped]}")
    expect(sloped and all(abs(f[9] - f[7]) < 0.6 for f in sloped),
           f"and from there it runs level into its target: {sloped}")
    expect(sloped and all(f[8] >= f[6] - 0.6 for f in sloped),
           f"the level run goes forwards, never back on itself: {sloped}")

    # The page draws the same boxes as the printed chart, and lets one arrow
    # stand for the same feeds (GAN-F16). The two drawings are two programs, and
    # the page carried no box at all until the reader opened it and said so
    # (2026-10-19), so what they agree on is checked here rather than by eye.
    bout = pathlib.Path(tempfile.mkdtemp()) / "boxed.html"
    sg.write_html(boxed, "Boxed", dt.date(2026, 10, 17), str(bout))
    bhtml = bout.read_text()
    page_boxes = json.loads(re.search(r"const BOXES = (\[.*?\]);\n", bhtml, re.S).group(1))
    page_chain = json.loads(re.search(r"const CHAIN = (\{.*?\});\n", bhtml, re.S).group(1))
    page_feeds = json.loads(re.search(r"const FEEDS = (\[.*?\]);\n", bhtml, re.S).group(1))
    drawn_boxes = {t.section for t in boxed.tasks if t.section in boxed.boxes}
    drawn_boxes |= {b for t in boxed.tasks for b in t.box}
    expect({b["name"] for b in page_boxes} == drawn_boxes,
           f"the page knows every box the printed chart draws: "
           f"{[b['name'] for b in page_boxes]} against {sorted(drawn_boxes)}")
    expect(all(b["members"] for b in page_boxes),
           f"and which steps each one holds: {page_boxes}")
    nested_page = pathlib.Path(tempfile.mkdtemp()) / "nested.html"
    nested_for_page = copy.deepcopy(boxed)
    for t in nested_for_page.tasks:
        if t.name == "The second step inside":
            t.box = "The inner"
    sg.write_html(nested_for_page, "Boxed", dt.date(2026, 10, 17), str(nested_page))
    nested_boxes = json.loads(re.search(r"const BOXES = (\[.*?\]);\n",
                                        nested_page.read_text(), re.S).group(1))
    expect(any(b["depth"] for b in nested_boxes),
           f"and which of them sits inside another, so the page can draw it a "
           f"shade deeper: {nested_boxes}")

    def collapsed(chain, boxes, pairs):
        """One arrow per pair of ends, a box standing for what it holds."""
        def crossed(u, v):
            cu, cv = list(chain.get(u, ())), list(chain.get(v, ()))
            i = 0
            while i < min(len(cu), len(cv)) and cu[i] == cv[i]:
                i += 1
            return cu[i] if len(cu) > i and cu[i] in boxes else None
        out = set()
        for u, v in pairs:
            if u not in chain or v not in chain:
                continue
            out.add(((crossed(u, v) or u), (crossed(v, u) or v)))
        return out

    print_chain = {t.name: tuple(b for b in ((t.section if t.section in boxed.boxes
                                              else ""), *t.box) if b)
                   for t in boxed.tasks if t.drawn}
    print_arrows = collapsed(print_chain, drawn_boxes,
                             [tuple(f) for f in sg.feeds(boxed.tasks)[0]])
    page_arrows = collapsed(page_chain, {b["name"] for b in page_boxes},
                            [tuple(f) for f in page_feeds])
    expect(page_arrows == print_arrows,
           f"the page draws the same arrows as the printed chart: "
           f"{sorted(page_arrows ^ print_arrows)}")
    expect(len(page_arrows) < len(page_feeds),
           f"and fewer of them than the schedule has feeds, which is what a box "
           f"is for: {len(page_arrows)} against {len(page_feeds)}")

    # The chart takes the left column when nothing is drawn there (GAN-F19).
    wide = sg.page_gantt(boxed, "Boxed", dt.date(2026, 10, 17)).svg()
    first_name_x = float(re.search(r'<text x="([\d.]+)"[^>]*>The step outside<',
                                   wide).group(1))
    withpanel = copy.deepcopy(boxed)
    withpanel.inputs = [sg.Input("I1", "The one thing it was given", "The data",
                                 "You", "", "in hand", ["The step outside"])]
    narrow = sg.page_gantt(withpanel, "Boxed", dt.date(2026, 10, 17)).svg()
    panel_name_x = float(re.search(r'<text x="([\d.]+)"[^>]*>The step outside<',
                                   narrow).group(1))
    expect(first_name_x < panel_name_x - 100,
           f"with no given-list and no holds the chart starts at the margin: "
           f"{first_name_x:.0f} against {panel_name_x:.0f}")

    # A legend line only for a mark the chart draws (GAN-C11).
    expect("diamond: an input" not in bsvg,
           "a chart with no inputs spends no legend line on the input diamond")

    # The box is drawn around its own marks, not to the width of the chart, and
    # a box inside a box is drawn inside it (the reader, 2026-10-19).
    rect = re.search(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" '
                     r'height="([\d.]+)"[^>]*fill="%s"' % re.escape(sg.BOX_FILL), bsvg)
    bx0, bw0 = float(rect.group(1)), float(rect.group(3))
    page_w = float(re.search(r'<svg[^>]*width="([\d.]+)"', bsvg).group(1))
    expect(bx0 + bw0 < page_w - 44,
           f"the box stops at its own last mark, short of the page: "
           f"{bx0 + bw0:.0f} against {page_w - 44:.0f}")

    nested = copy.deepcopy(boxed)
    for t in nested.tasks:
        if t.name == "The second step inside":
            t.box = "The inner"
    nsvg = sg.page_gantt(nested, "Boxed", dt.date(2026, 10, 17)).svg()
    inner = re.search(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" '
                      r'height="([\d.]+)"[^>]*fill="%s"' % re.escape(sg.BOX_FILL_IN), nsvg)
    outer = re.search(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" '
                      r'height="([\d.]+)"[^>]*fill="%s"' % re.escape(sg.BOX_FILL), nsvg)
    expect(inner and outer, "a box inside a box is drawn, in its own shade")
    ix, iy, iw, ih = (float(v) for v in inner.groups())
    ox, oy, ow, oh = (float(v) for v in outer.groups())
    expect(ix >= ox and ix + iw <= ox + ow and iy >= oy and iy + ih <= oy + oh,
           f"and it sits inside the one that holds it: {inner.groups()} in {outer.groups()}")

    # A backwards arrow joins the top or the bottom of each block, whichever
    # edges face each other. Every forward arrow enters from the left, so this
    # is what tells the two apart at a glance (the reader, 2026-10-17).
    back = copy.deepcopy(many)
    back.tasks[0].after = back.tasks[-1].name     # the first step reads the last
    bpage = sg.page_gantt(back, "Back", dt.date(2026, 10, 17))
    bsv = bpage.svg()
    bbars = [tuple(float(v) for v in r) for r in re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" '
        r'height="([\d.]+)"', bsv)]
    heads = [tuple(float(v) for v in m) for m in re.findall(
        r'<path d="M ([\d.]+) ([\d.]+) L ([\d.]+) ([\d.]+) L ([\d.]+) '
        r'([\d.]+) Z"', bsv)]
    on_edge = [h for h in heads
               if any(abs(h[0] - (x + w / 2)) < 0.6
                      and (abs(h[1] - y) < 0.6 or abs(h[1] - (y + hh)) < 0.6)
                      for x, y, w, hh in bbars)]
    expect(bool(on_edge),
           "a backwards arrow's head lands on a block's top or bottom edge, "
           "at its centre")
    flat = [h for h in on_edge if abs(h[3] - h[5]) < 0.01]
    expect(bool(flat),
           "and the head points along the arrow, so its base is level")
    # It leaves an edge too, never a side: the curve starts at the centre of
    # the source block's top or bottom (the reader, 2026-10-17).
    starts = [tuple(float(v) for v in m) for m in re.findall(
        r'<path d="M ([\d.]+) ([\d.]+) C [^"]*"[^>]*stroke-opacity="%s"'
        % sg.BACK_OPACITY,
        bsv)]
    on_edge_out = [t_ for t_ in starts
                   if any(abs(t_[0] - (x + w / 2)) < 0.6
                          and (abs(t_[1] - y) < 0.6 or abs(t_[1] - (y + hh)) < 0.6)
                          for x, y, w, hh in bbars)]
    expect(len(on_edge_out) == len(starts) and bool(starts),
           f"a backwards arrow leaves the centre of an edge, not a side: "
           f"{starts[:2]}")

    curve = re.search(r'<path d="M ([\d.]+) ([\d.]+) C ', sv)
    expect(bool(curve), "a feed between two steps is drawn as a curve")
    if curve:
        fx, fy = float(curve.group(1)), float(curve.group(2))
        at_bar = [b for b in bars
                  if abs(b[0] + b[2] - fx) < 0.6
                  and abs(b[1] + b[3] / 2 - fy) < 0.6]
        expect(bool(at_bar),
               "the arrow leaves the right edge of its bar, at its centre")

    # A project with one folder per agent: the schedule is the manager's and the
    # analysis tree is the analysis agent's, so no one folder holds both and the
    # schedule is named (the Dotti project manager, 2026-10-30).
    proj = pathlib.Path(tempfile.mkdtemp()) / "A_Project"
    (proj / "analysis" / "output" / "docs").mkdir(parents=True)
    (proj / "project_manager" / "output").mkdir(parents=True)
    (proj / "contract.lock.yaml").write_text("contract:\n  version: v0.1.66\n")
    sched_file = proj / "project_manager" / "output" / "SCHEDULE.yaml"
    sched_file.write_text("""
heading: What this is
outputs:
  - output: A — The one thing it delivers
    steps:
      - step: The first step
        runs: You
        state: done
      - step: The step after it
        runs: You
        after: [The first step]
""".lstrip())
    tree = str(proj / "analysis" / "output")
    expect(sg.schedule_path(tree, str(sched_file)) == str(sched_file),
           "the schedule named outside the analysis tree is the one read")
    expect(sg.schedule_path(tree) == os.path.join(tree, "docs", "SCHEDULE.md"),
           "and with none named the lookup inside the tree is unchanged")
    try:
        sg.schedule_path(tree, str(proj / "nowhere" / "SCHEDULE.yaml"))
        expect(False, "a named schedule that does not exist is refused")
    except SystemExit:
        expect(True, "a named schedule that does not exist is refused")
    expect(sg.project_name_of(tree) == "A_Project",
           "the project's name is read from the folder holding its lock, not from "
           "the analysis tree's own name")
    expect(sg.project_name_of(str(proj / "workspace")) == "A_Project",
           "and the same for a project with one workspace")
    out = proj / "project_manager" / "output" / "SCHEDULE_GANTT.pdf"
    sg.build(tree, str(out), 2026, dt.date(2026, 10, 30), schedule=str(sched_file))
    expect(out.exists() and out.stat().st_size > 0,
           "the chart is written beside the schedule the manager keeps")

    src = pathlib.Path(sg.__file__).read_text()
    expect("Critical chain: " not in src,
           "the chain is drawn, not described in a sentence at the foot")

    if FAILED:
        print(f"\n{len(FAILED)} failed")
        return 1
    print("\nall passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
