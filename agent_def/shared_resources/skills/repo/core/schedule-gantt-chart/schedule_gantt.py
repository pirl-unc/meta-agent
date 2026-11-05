#!/usr/bin/env python3
"""Render a project's schedule to a Gantt chart PDF.

Everything on the chart comes from the project's own files: the task tables,
their `State` column and the task descriptions from the schedule document,
`schedule/SCHEDULE.md`, or `docs/SCHEDULE.md` in a project with no schedule
folder, the open items from `docs/QUESTIONS.md`, and the counts from the
analysis tree itself. Nothing is written into this program that those files do
not say, so the chart cannot disagree with them.

    python3 /skills/core/schedule-gantt-chart/schedule_gantt.py <analysis tree> [-o out.pdf]
    python3 .../schedule_gantt.py /project/analysis/output \
        --schedule /project/project_manager/output/SCHEDULE.yaml

The analysis tree is where the claims, artifacts, figures and `docs/QUESTIONS.md`
are. The schedule document is found beside them, in `schedule/` or `docs/`, unless
`--schedule` names it: a project with one folder per agent keeps the schedule in
its manager's `output/` and the analysis tree in the analysis agent's, so no one
folder holds both.

The PDF is three parts: the chart, what each task is, and what the holds are.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import os
import re
import subprocess
import sys
import tempfile

import yaml
from dataclasses import dataclass, field

PAGE_W, PAGE_H = 1190.0, 842.0  # A3 landscape, in points

INK = "#1a1d21"
MUTED = "#6b7280"
RULE = "#d8dce2"
# The line under a section heading: lighter than the rule above, so it separates
# without competing with the arrows (the reader, 2026-10-19).
SECTION_RULE = "#eceff3"
PANEL = "#f4f6f8"
DONE = "#8e9aa6"
# The tools a step runs, named on its own row. Muted ink: a second line of fact
# about the same row, not a second category.
TOOL = "#5c6672"

# The critical chain is stated once in a sentence under the chart and marked on
# nothing: a reader asked for the fill to mean done or not done, and two
# meanings on one mark is what made the earlier chart unreadable.
CHAIN = "#0b0b0b"
# A section drawn as one box (GAN-F16): a light tan ground behind the marks it
# holds, with a slightly darker edge. It is behind every mark and every arrow,
# and no category uses this hue, so it carries no meaning of its own beyond
# "these steps are one thing to the work outside" (the reader, 2026-10-19).
BOX_FILL = "#f7efe0"
BOX_EDGE = "#ddcdb0"
# A box inside a box: a shade deeper, so the reader sees one inside the other
# rather than two that happen to touch.
BOX_FILL_IN = "#efe1c6"
BOX_EDGE_IN = "#d2bd97"

# The feed arrows: output of one step reaching the step that reads it. Ink,
# not a hue — a categorical colour here would be a fourth meaning on the chart
# (GAN-C05), and the reader has already said what too many meanings cost.
FEED = "#5a646f"   # darker than the rules it crosses, so a feed reads as a line of its own
# How solid a feed is drawn: a backwards arrow a shade lighter than a forward one,
# which is how it was told apart before its landing said so (GAN-A14).
BACK_OPACITY = 0.85
TODAY = "#52514e"

# The categorical slots of the validated default palette, in its fixed order,
# assigned once to the things that perform work. Checked with the skill's
# validator on the light surface: every pair that sits next to another on this
# chart clears the normal-vision and CVD floors. Three slots fall under 3:1
# contrast, which the relief rule allows because every bar carries its name in
# text beside it as well as in the legend. Do not re-order or cycle these.
RUNS_COLOR = {
    "Project scripts": "#2a78d6",   # blue
    "RAFT": "#eb6834",              # orange
    "You": "#4a3aa7",               # violet
    "Hess lab": "#8e3b73",          # plum
    "Duke": "#eda100",              # yellow
    "Audit agents": "#e87ba4",      # magenta
    "Meta-Agent": "#92400e",        # brown
    "Presenter agent": "#1baf7a",   # aqua
}
# Taken care of. A status, so no category may hold it: the reader asked for
# green to mean done, and the eight above were re-dealt to free it.
SETTLED = "#008300"
# The critical chain. A status, like SETTLED, so no category may hold it: red
# left the categorical set when the reader asked for it here, and the eight
# that remain are further apart than the eight that included it (worst pair
# 9.4 against 7.3 in CIEDE2000, under normal vision and both common
# dichromacies).
CRITICAL = "#d62828"
OTHER_RUNS = "#52514e"
BLOCKER, STEP = "blocker", "step"

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


# ---------------------------------------------------------------- text sizing

# Helvetica advance widths, per 1000 units, for the characters these documents
# use. Anything else falls back to the average. Used only to wrap and to centre
# text; cairo does the real layout.
_W = {
    " ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667,
    "'": 191, "(": 333, ")": 333, "*": 389, "+": 584, ",": 278, "-": 333,
    ".": 278, "/": 278, ":": 278, ";": 278, "<": 584, "=": 584, ">": 584,
    "?": 556, "@": 1015, "[": 278, "]": 278, "_": 556, "`": 333, "|": 260,
    "—": 1000, "–": 556, "’": 191, "‘": 191, "•": 350,
    "✓": 600, "×": 584,
}
for _c in "0123456789":
    _W[_c] = 556
for _c, _w in zip("abcdefghijklmnopqrstuvwxyz",
                  (556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222,
                   833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500,
                   500, 500)):
    _W[_c] = _w
for _c, _w in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                  (667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556,
                   833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667,
                   667, 611)):
    _W[_c] = _w


def text_width(s: str, size: float, bold: bool = False) -> float:
    total = sum(_W.get(c, 556) for c in s)
    return total / 1000.0 * size * (1.06 if bold else 1.0)


def wrap(s: str, size: float, limit: float, bold: bool = False) -> list[str]:
    """Greedy wrap, breaking an over-long word rather than overflowing."""
    lines: list[str] = []
    for paragraph in s.split("\n"):
        words, cur = paragraph.split(), ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if text_width(trial, size, bold) <= limit or not cur:
                cur = trial
                while text_width(cur, size, bold) > limit and len(cur) > 1:
                    cut = len(cur)
                    while cut > 1 and text_width(cur[:cut], size, bold) > limit:
                        cut -= 1
                    lines.append(cur[:cut])
                    cur = cur[cut:]
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return [ln for ln in lines if ln != ""] or [""]


def plain(s: str, keep_code: bool = False) -> str:
    """Markdown inline markup to plain text.

    `keep_code` leaves the backticks in place, for a line whose code spans are
    read again later: a step's `Tools:` line names each tool in backticks, and
    that is how the chart knows which words are tool names.
    """
    s = s.replace("\\*", "*").replace("\\_", "_")
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    if not keep_code:
        s = s.replace("`", "")
    s = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ------------------------------------------------------------------ the model

@dataclass
class Task:
    name: str
    runs: str
    start: "dt.date | None"
    end: "dt.date | None"
    days: str
    after: str
    state: str
    critical: bool
    section: str
    blocked_by: list[str] = field(default_factory=list)
    optional: bool = False
    # Recorded in the document and left off the chart. Bookkeeping a reader
    # does not want a row for, which still produces an artifact, reads an
    # input and is named in another step's `After`: deleting such a row would
    # orphan all three, so the document keeps it and the chart passes the feeds
    # through it (the reader, 2026-10-16).
    drawn: bool = True
    # Every step feeds this one. Written `after_all: true` instead of naming
    # them, because an arrow from each would bury the chain the chart is for:
    # the resource audit reads the record of every job that ran (the reader,
    # 2026-10-17). It takes the last column and no arrows; its section heading
    # says "All steps" so the reader is told what feeds it.
    after_all: bool = False
    # What every step sends it, drawn in front of its block as
    # "<this> from all steps ->". A section heading above the block says what
    # feeds it; a reader looking at the block itself sees nothing, and the
    # arrow a fed-by-all step cannot be given is the one thing it needs
    # (the reader, 2026-10-17). `after_all: Performance data` writes it;
    # `after_all: true` leaves it empty and the label reads "All steps".
    after_all_label: str = ""
    # A step the project has put off on purpose, and what brings it back: a date,
    # a step on the chart, or `later`, the three forms a tabled blocker's
    # `revisit` takes (GAN-W14). A held step is not stalled: a chart whose next
    # row is held on purpose should not read as a project idling for want of a
    # decision (the Hess manager, 2026-10-17).
    held: str = ""
    # The boxes this step is in, outermost first. A box may hold rows of several
    # sections, so a group the reader deals with as one is not forced to be a
    # section, and a box may hold a box: the five auditors inside the analysis
    # are one thing to the step that hands work to them, and an arrow to each
    # says the opposite (GAN-F16, GAN-F18, the reader, 2026-10-19).
    box: tuple = ()

    def boxes_in(self, section_boxes) -> tuple:
        """The boxes this step is in, outermost first: its section's, then its own.

        `box` holds names, and a single name written as a plain string is read as
        that one name rather than letter by letter: both drawings of a chart ask
        this method, so neither can read it the other way (2026-10-19).
        """
        own = (self.box,) if isinstance(self.box, str) else tuple(self.box or ())
        return tuple(b for b in ((self.section if self.section in section_boxes
                                  else ""), *own) if b)
    # Steps this one is drawn past on the page, waiting for none of them and
    # taking no arrow from them: a column is a stage of the work, and a step
    # that runs on finished work alongside others belongs past them even where
    # it reads nothing of theirs. The Scientific Context Review is the case:
    # the audits are hidden from it on purpose, and it still comes after them
    # (GAN-D10, the reader, 2026-10-19).
    draw_after: tuple = ()
    # A second line under the row's name, in the place a step's tools take. For
    # a chart whose rows are agents rather than runs, it is what that agent is
    # for in a few words: the question each auditor asks (GAN-T22, the reader,
    # 2026-10-19). A row that names tools keeps them; nothing is drawn twice.
    subtitle: str = ""

    @property
    def done(self) -> bool:
        return self.state.lower().startswith("done")

    @property
    def on_hold(self) -> bool:
        if self.done:
            return False
        return bool(self.held) or bool(
            re.search(r"\b(held|parked)\b", self.state, re.I))

    def held_step(self, names) -> str:
        """The step this hold waits for, when `held` names one on the chart."""
        return self.held if self.held in names else ""


@dataclass
class Blocker:
    """Something waited on. Not work, so it is an annotation, never a bar."""
    bid: str
    name: str
    short: str
    runs: str
    start: "dt.date | None"
    end: "dt.date | None"
    days: str
    state: str
    # When this hold comes back, for one the reader has parked on purpose. A
    # tabled blocker is still a hold: the premise stands and the work is still
    # stopped, so it is neither taken care of nor withdrawn, and the reader
    # does not want it at the head of what is blocking him either (the Hess
    # manager, 2026-10-17). Written as a date, a step on the chart, or
    # "later", the same three forms a question's `revisit` takes.
    revisit: str = ""

    @property
    def tabled(self) -> bool:
        """Parked by the reader: held, and not in front of him today."""
        if self.done:
            return False
        return bool(self.revisit) or bool(
            re.search(r"\b(tabled|parked)\b", self.state, re.I))

    def waits_for_step(self, names) -> str:
        """The step this blocker is parked until, when it names one."""
        return self.revisit if self.revisit in names else ""

    @property
    def withdrawn(self) -> bool:
        """Its question went away: the premise was false, or it was dropped.

        Nothing was taken care of, so the chart may not say that. It draws like
        a blocker that is gone, because it is, and says which it was.
        """
        # Anywhere in the state, not only at its front: a document that has
        # had no other way to say it writes "done, withdrawn 2026-10-16", and
        # that is the sentence this reads.
        return bool(re.search(r"\b(withdrawn|dropped)\b", self.state, re.I))

    @property
    def done(self) -> bool:
        return self.state.lower().startswith("done") or self.withdrawn


@dataclass
class Input:
    """Material the project was given. Not work and not a decision, so the
    chart draws it as a third kind: a diamond, never a bar."""
    iid: str
    name: str
    short: str
    source: str
    arrived: str
    state: str
    used_by: list[str] = field(default_factory=list)

    @property
    def here(self) -> bool:
        return self.state.lower().startswith("in hand")


@dataclass
class Question:
    qid: str
    title: str
    # The few words this question is called by, stored with it. Everything that
    # names it takes these words, so a chart, a reply and a slide do not each
    # shorten the question differently (the reader, 2026-10-17).
    short: str = ""
    state: str = ""
    asked_of: str = ""
    blocks: str = ""
    # The heading it was written under, where a project groups its questions
    # by topic rather than numbering them in one list. Read so that a grouped
    # document reaches the chart at all (the Brudno manager, 2026-10-16).
    topic: str = ""
    # When to come back to it. A question may be tabled with no trigger
    # ("later"), on a date, or until a named step is reached. A tabled question
    # is deliberately not holding anything yet, so it is not a chart defect.
    revisit: str = ""
    note: str = ""

    @property
    def tabled(self) -> bool:
        return bool(self.revisit) or self.state.lower().startswith("punt")

    def waits_for_step(self, names) -> str:
        """The step this question is held until, when it names one."""
        return self.revisit if self.revisit in names else ""


@dataclass
class Raft:
    """What runs through RAFT, what does not, and what the run waits on."""
    intro: str = ""
    through: list[tuple[str, str]] = field(default_factory=list)
    not_through: list[tuple[str, str]] = field(default_factory=list)
    columns: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    closing: str = ""


@dataclass
class Schedule:
    # The document's heading, lower-cased into the chart's title after the
    # subject's name. "Schedule to completion" for a project's schedule.
    heading: str = "Schedule to completion"
    # The subject's name, when the document gives one rather than leaving it to
    # the directory above the workspace.
    project: str = ""
    # The line under the counts panel. The document says it, because what is
    # worth noting about a project's progress is not the program's to know.
    counts_note: str = ""
    projection: list[tuple[str, str]] = field(default_factory=list)
    chain: str = ""
    practice: str = ""
    tasks: list[Task] = field(default_factory=list)
    # Sections drawn as one box with their rows inside it, named by the output
    # they belong to. A feed that crosses the boundary joins the box's own edge
    # rather than a row inside it, because what the step outside deals with is
    # the whole of what the box holds (GAN-F16, the reader, 2026-10-19).
    boxes: set = field(default_factory=set)
    descriptions: dict[str, str] = field(default_factory=dict)
    # Per step, the labelled lines under its description: what it reads, what
    # it does, which tools and what each one did, what it writes. The order
    # they are written in is the order they are shown in.
    fields: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    # Per artifact id, the tool versions its manifest recorded. Read from the
    # artifacts, never written here.
    versions: dict[str, dict[str, str]] = field(default_factory=dict)
    # The tools the project's lock pins, lower-cased: the programs it runs, as
    # distinct from the language and the libraries its scripts load.
    pinned: set = field(default_factory=set)
    first_projected: str = ""
    sections: list[str] = field(default_factory=list)
    section_notes: dict[str, str] = field(default_factory=dict)
    blockers: list[Blocker] = field(default_factory=list)
    # Whether the chart draws what the work waits on. A project's chart does, which is
    # what the blockers are for; a document can turn it off with `draw_blockers: false`,
    # as the agent-architecture chart does, where the holds are four standing acts of the
    # user's rather than a worklist (the reader, 2026-10-18).
    draw_blockers: bool = True
    inputs: list[Input] = field(default_factory=list)
    # Everything the document says that this schema does not model: the lead,
    # the change record, what is deliberately off the page, the prose about how
    # the order is computed. None of it is on the chart, and all of it is the
    # schedule, so a conversion that drops it loses the document (D-248).
    prose: list[dict] = field(default_factory=list)
    # Everything before the first `## `: the page's own explanation of itself.
    lead: str = ""
    # The performers this chart draws, in the order the document names them.
    # Empty when the document names none, and the built-in categories apply.
    performers: list[str] = field(default_factory=list)
    raft: Raft = field(default_factory=Raft)

    def blocker(self, bid: str) -> "Blocker | None":
        return next((b for b in self.blockers if b.bid == bid), None)


def parse_date(token: str, year: int) -> "dt.date | None":
    """A date, or None where the document gives none.

    A schedule that tracks steps carries no dates at all: most work is a
    sequence of steps and what each waits on, and a projected finish date is
    wanted only where someone outside has been promised one. An empty cell, a
    dash or a missing column is that absence; anything else that cannot be read
    as a date is still an error, so a typo cannot quietly become "no date".
    """
    t = (token or "").strip()
    if t in ("", "\u2014", "-", "\u2013"):
        return None
    m = re.match(r"(\d{1,2})\s+([A-Za-z]{3})", t)
    if not m:
        raise ValueError(f"cannot read a date from {token!r}")
    return dt.date(year, MONTHS[m.group(2).lower()[:3]], int(m.group(1)))


def _row_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


KNOWN_PARTS = ("The projection", "The critical chain", "The order",
               "How the order is computed", "The performers", "The blockers",
               "The inputs", "The work, by output", "What runs through RAFT",
               "What each task is")


def parse_schedule(path: str, year: int) -> Schedule:
    sched = Schedule()
    lines = open(path, encoding="utf-8").read().split("\n")

    part = None          # which '## ' block we are in
    field_name = None    # the labelled line being continued
    section = ""         # which '### ' block
    header: list[str] | None = None
    desc_name = None
    desc_buf: list[str] = []
    para_key = None      # which lead paragraph of '## The projection' we are in
    prose_head, prose_buf = None, []   # a section this schema does not model
    lead_buf: list[str] = []           # everything before the first `## `

    def flush_prose():
        nonlocal prose_head, prose_buf
        if prose_head is not None:
            sched.prose.append({"heading": prose_head,
                                "body": "\n".join(prose_buf).strip("\n") + "\n"})
        prose_head, prose_buf = None, []
    para_buf: list[str] = []
    pending_bullet = None  # a '* **name' whose closing ** is on the next line

    def flush_desc():
        nonlocal desc_name, desc_buf
        if desc_name:
            sched.descriptions[desc_name] = plain(" ".join(desc_buf))
        desc_name, desc_buf = None, []

    def flush_para():
        """A lead paragraph runs to the next blank line, not to the line end."""
        nonlocal para_key, para_buf
        if para_key:
            text = plain(" ".join(para_buf))
            text = re.sub(r"^[A-Z][^.]*\.\s*", "", text, count=1)
            setattr(sched, para_key, text)
        para_key, para_buf = None, []

    for raw in lines:
        line = raw.rstrip()
        s = line.strip()

        if s.startswith("# ") and not s.startswith("## "):
            sched.heading = plain(s[2:].strip()) or sched.heading
            continue
        if s.startswith("## "):
            flush_desc()
            flush_para()
            flush_prose()
            if part is None and lead_buf:
                sched.lead = "\n".join(lead_buf).strip("\n") + "\n"
            part, section, header = s[3:].strip(), "", None
            if part not in KNOWN_PARTS:
                prose_head, prose_buf = part, []
            continue
        if prose_head is not None:
            prose_buf.append(raw.rstrip())
            continue
        if part is None:
            lead_buf.append(raw.rstrip())
            continue
        if s.startswith("### "):
            flush_desc()
            flush_para()
            section, header = s[4:].strip(), None
            if part == "The work, by output" and section not in sched.sections:
                sched.sections.append(section)
                sched.section_notes.setdefault(section, "")
            continue

        if part in ("The projection", "The critical chain", "The order",
                    "How the order is computed"):
            if not s:
                flush_para()
            elif s.startswith("**First projected"):
                sched.first_projected = plain(s)
            elif s.startswith("**The critical chain."):
                flush_para()
                para_key, para_buf = "chain", [s]
            elif s.startswith("**What this means in practice."):
                flush_para()
                para_key, para_buf = "practice", [s]
            elif s.startswith("**What the counts leave out."):
                flush_para()
                para_key, para_buf = "counts_note", [s]
            elif para_key and not s.startswith(("|", "*", "#")):
                para_buf.append(s)
            elif s.startswith("|") and "---" not in s:
                flush_para()
                cells = _row_cells(s)
                if len(cells) == 2 and cells[0]:
                    sched.projection.append((plain(cells[0]), plain(cells[1])))
            continue

        if part == "The performers" and s.startswith("|"):
            cells = _row_cells(line)
            if cells and cells[0] not in ("", "Performer") \
                    and not set(cells[0]) <= set("-: "):
                name = plain(cells[0])
                if name not in sched.performers:
                    sched.performers.append(name)
            continue
        if part == "The blockers" and s.startswith("|"):
            cells = _row_cells(s)
            if set("".join(cells)) <= set("-: ") or cells[0] == "Id":
                if cells and cells[0] == "Id":
                    header = [c.lower() for c in cells]
                continue
            if not header:
                continue
            row = dict(zip(header, cells + [""] * (len(header) - len(cells))))
            sched.blockers.append(Blocker(
                bid=plain(row.get("id", "")),
                name=plain(row.get("blocker", "")),
                short=plain(row.get("short", "")) or plain(row.get("blocker", "")),
                runs=plain(row.get("runs", "")),
                start=parse_date(row.get("start", ""), year),
                end=parse_date(row.get("end", ""), year),
                days=plain(row.get("days", "")),
                state=plain(row.get("state", "")),
                revisit=plain(row.get("revisit", "")),
            ))
            continue

        if part == "The inputs" and s.startswith("|"):
            cells = _row_cells(s)
            if set("".join(cells)) <= set("-: ") or cells[0] == "Id":
                if cells and cells[0] == "Id":
                    header = [c.lower() for c in cells]
                continue
            if not header:
                continue
            row = dict(zip(header, cells + [""] * (len(header) - len(cells))))
            used = [u.strip() for u in
                    re.split(r",(?![^(]*\))", row.get("used by", ""))]
            sched.inputs.append(Input(
                iid=plain(row.get("id", "")),
                name=plain(row.get("input", "")),
                short=plain(row.get("short", "")) or plain(row.get("input", "")),
                source=plain(row.get("from", "")),
                arrived=plain(row.get("arrived", "")),
                state=plain(row.get("state", "")),
                used_by=[plain(u) for u in used if u and u != "\u2014"],
            ))
            continue

        if part == "The work, by output" and section and not s.startswith("|") \
                and s and not s.startswith("#"):
            # the paragraph under an output heading is why that output exists
            cur = sched.section_notes.get(section, "")
            sched.section_notes[section] = (cur + " " + s).strip() \
                if cur else s
            continue

        if part == "The work, by output" and s.startswith("|"):
            cells = _row_cells(s)
            if set("".join(cells)) <= set("-: "):
                continue
            if cells and cells[0] == "Task":
                header = [c.lower() for c in cells]
                continue
            if not header:
                continue
            row = dict(zip(header, cells + [""] * (len(header) - len(cells))))
            name_raw = row.get("task", "")
            critical = bool(re.search(r"\*\*\\?\*\*\*", name_raw))
            name = plain(re.sub(r"\*\*\\?\*\*\*", "", name_raw))
            blocked = [b for b in re.split(r"[,\s]+",
                                           plain(row.get("blocked by", "")))
                       if re.fullmatch(r"B\d+", b)]
            sched.tasks.append(Task(
                name=name,
                runs=plain(row.get("runs", "")),
                start=parse_date(row.get("start", ""), year),
                end=parse_date(row.get("end", ""), year),
                days=plain(row.get("days", "")),
                after=plain(row.get("after", "")),
                state=plain(row.get("state", "")),
                critical=critical,
                section=section,
                blocked_by=blocked,
                optional=plain(row.get("optional", "")).lower().startswith("y"),
                held=plain(row.get("held", "")),
            ))
            continue

        if part == "What runs through RAFT":
            r = sched.raft
            m = re.match(r"\*\s+\*\*(.+?)\*\*\s*(?:\u2014\s*)?(.*)", s)
            if m:
                flush_para()
                target = r.through if section.lower().startswith("through") \
                    else r.not_through
                target.append([plain(m.group(1)).rstrip("."), m.group(2)])
                para_key, para_buf = "_raft_bullet", [m.group(2)]
                continue
            if s.startswith("|"):
                flush_para()
                cells = _row_cells(s)
                if set("".join(cells)) <= set("-: "):
                    continue
                if not r.columns:
                    r.columns = [plain(c) for c in cells]
                else:
                    r.rows.append([plain(c) for c in cells])
                continue
            if not s:
                flush_para()
                continue
            if para_key == "_raft_bullet":
                target = r.through if section.lower().startswith("through") \
                    else r.not_through
                target[-1][1] += " " + s
                continue
            if s.startswith("**") and r.rows:
                r.closing = plain(s)
            elif not section:
                r.intro = (r.intro + " " + plain(s)).strip()
            continue

        if part == "What each task is":
            # A bolded name may wrap, so an opened bullet is held until its
            # closing ** arrives rather than being read as a continuation.
            if pending_bullet is not None:
                s = (pending_bullet + " " + s).strip()
                pending_bullet = None
            m = re.match(r"\*\s+\*\*(.+?)\*\*\s*(?:\u2014|-{1,2})\s*(.*)", s)
            fm = re.match(r"-\s+\*\*(.+?):\*\*\s*(.*)", s)
            if m:
                flush_desc()
                desc_name = plain(m.group(1))
                desc_buf = [m.group(2)]
                field_name = None
            elif re.match(r"\*\s+\*\*", s) and "**" not in s[3:]:
                pending_bullet = s
            elif desc_name and fm:
                # a labelled line: what the step reads, does, uses, writes
                field_name = plain(fm.group(1))
                sched.fields.setdefault(desc_name, []).append(
                    (field_name, plain(fm.group(2), keep_code=True)))
            elif desc_name and field_name and s \
                    and not s.startswith(("* ", "- ", "#", "|")):
                rows = sched.fields[desc_name]
                rows[-1] = (rows[-1][0],
                            (rows[-1][1] + " " + plain(s, keep_code=True)).strip())
            elif desc_name and s and not s.startswith(("* ", "#", "|")):
                desc_buf.append(s)
            elif desc_name and not s:
                flush_desc()
                field_name = None
            continue

    flush_desc()
    flush_para()
    for group in (sched.raft.through, sched.raft.not_through):
        for item in group:
            item[1] = plain(item[1])
    flush_prose()
    if not sched.chain.strip():
        print(f"warning: {path} states no critical chain, so the chart draws "
              "none. Write it as `**The critical chain.** ...` under "
              "`## The projection`, `## The critical chain` or "
              "`## How the order is computed`.", file=sys.stderr)
    if not sched.tasks:
        raise SystemExit(f"{path}: no task rows found under '## The tasks'")
    global PALETTE
    PALETTE = deal_palette(sched.performers)
    if len(sched.performers) > len(RUNS_COLOR):
        print(f"warning: {len(sched.performers)} performers named and only "
              f"{len(RUNS_COLOR)} validated hues, so the rest are drawn in "
              "grey; merge performers or validate more hues (GAN-C01)",
              file=sys.stderr)
    report_schedule_names(sched)
    return sched


def _as_text(v) -> str:
    """A scalar the document wrote, as the one-line string the chart wants."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "yes" if v else ""
    if isinstance(v, dt.date):
        return v.strftime("%d %b")
    return str(v).strip()


def _as_list(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [c.strip() for c in v.split(",") if c.strip()]
    return [_as_text(x) for x in v if _as_text(x)]


def _yaml_date(v, year: int) -> "dt.date | None":
    """A date a YAML document gives, however it wrote it.

    YAML reads `2026-10-15` as a date of its own and `15 Oct` as a string, and
    both mean the same day here.
    """
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    return parse_date(_as_text(v), year)


def report_schedule_names(sched: "Schedule") -> list:
    """Say which of the schedule's own stored names separate nothing.

    The blockers are where this hurts most: a blocker called "the fix" tells a
    reader nothing, because nearly every task on the schedule is a fix (the
    reader, 2026-10-17).
    """
    rows = [("blocker", b.bid or b.short, b.short) for b in sched.blockers]
    rows += [("input", i.iid or i.short, i.short) for i in sched.inputs]
    rows += [("step", t.name, t.name) for t in sched.tasks]
    return report_names({rid: {"kind": kind, "title": name}
                         for kind, rid, name in rows if rid})


def parse_schedule_yaml(path: str, year: int) -> Schedule:
    """The schedule as data.

    The Markdown form had to be parsed out of tables and bullets, and three of
    its faults in one week were the parser's rather than any author's: a
    wrapped line that opened in bold was dropped without a word, a date column
    could not be left out, and a step's name holding a comma had to be rejoined
    by longest match. Here a step is a mapping, its five parts are five keys,
    and what it waits for is a list, so none of those can happen.
    """
    sched = Schedule()
    doc = yaml.safe_load(open(path, encoding="utf-8").read()) or {}
    if not isinstance(doc, dict):
        raise SystemExit(f"{path}: the schedule must be a mapping")

    sched.heading = _as_text(doc.get("heading")) or sched.heading
    sched.project = _as_text(doc.get("project"))
    sched.chain = _as_text(doc.get("chain"))
    sched.practice = _as_text(doc.get("practice"))
    sched.counts_note = _as_text(doc.get("counts_note"))
    if "draw_blockers" in doc:
        sched.draw_blockers = bool(doc.get("draw_blockers"))
    for block in doc.get("prose") or []:
        if isinstance(block, dict) and block.get("heading"):
            sched.prose.append({"heading": _as_text(block["heading"]),
                                "body": str(block.get("body") or "")})
    sched.first_projected = _as_text(doc.get("first_projected"))
    raft = doc.get("raft") or {}
    if raft:
        sched.raft.intro = _as_text(raft.get("intro"))
        for key, group in (("through", "through"), ("not_through", "not_through")):
            setattr(sched.raft, group,
                    [[_as_text(b.get("name")), _as_text(b.get("note"))]
                     for b in raft.get(key) or []])
        sched.raft.columns = [_as_text(c) for c in raft.get("columns") or []]
        sched.raft.rows = [[_as_text(c) for c in row]
                           for row in raft.get("rows") or []]
        sched.raft.closing = _as_text(raft.get("closing"))
    sched.lead = str(doc.get("lead") or "")

    for row in doc.get("projection") or []:
        if isinstance(row, dict):
            for k, v in row.items():
                sched.projection.append((_as_text(k), _as_text(v)))

    for row in doc.get("performers") or []:
        if isinstance(row, dict):
            name = _as_text(row.get("performer")) or _as_text(
                next(iter(row), ""))
            if name and name not in sched.performers:
                sched.performers.append(name)
        elif _as_text(row) and _as_text(row) not in sched.performers:
            sched.performers.append(_as_text(row))

    for row in doc.get("blockers") or []:
        bid = _as_text(row.get("id"))
        name = _as_text(row.get("blocker"))
        sched.blockers.append(Blocker(
            bid=bid, name=name,
            short=_as_text(row.get("short")) or name,
            runs=_as_text(row.get("runs")),
            start=_yaml_date(row.get("start"), year),
            end=_yaml_date(row.get("end"), year),
            days=_as_text(row.get("days")),
            state=_as_text(row.get("state")),
            revisit=_as_text(row.get("revisit")),
        ))
        _absorb(sched, name, row)

    for row in doc.get("inputs") or []:
        name = _as_text(row.get("input"))
        sched.inputs.append(Input(
            iid=_as_text(row.get("id")),
            name=name,
            short=_as_text(row.get("short")) or name,
            source=_as_text(row.get("from")),
            arrived=_as_text(row.get("arrived")),
            state=_as_text(row.get("state")),
            used_by=_as_list(row.get("used_by")),
        ))
        _absorb(sched, name, row)

    for block in doc.get("outputs") or []:
        section = _as_text(block.get("output")) or _as_text(block.get("name"))
        if section and section not in sched.sections:
            sched.sections.append(section)
        note = _as_text(block.get("note"))
        if note:
            sched.section_notes[section] = note
        if block.get("box"):
            sched.boxes.add(section)
        for row in block.get("steps") or []:
            name = _as_text(row.get("step")) or _as_text(row.get("task"))
            sched.tasks.append(Task(
                name=name,
                runs=_as_text(row.get("runs")),
                start=_yaml_date(row.get("start"), year),
                end=_yaml_date(row.get("end"), year),
                days=_as_text(row.get("days")),
                after=", ".join(_as_list(row.get("after"))),
                state=_as_text(row.get("state")),
                critical=bool(row.get("critical")),
                section=section,
                blocked_by=[b for b in _as_list(row.get("blocked_by"))
                            if re.fullmatch(r"B\d+", b)],
                optional=bool(row.get("optional")),
                held=_as_text(row.get("held")),
                box=tuple(_as_list(row.get("box"))),
                draw_after=tuple(_as_list(row.get("draw_after"))),
                subtitle=_as_text(row.get("subtitle")),
                drawn=row.get("drawn", True) is not False,
                after_all=bool(row.get("after_all")),
                after_all_label=("" if row.get("after_all") is True
                                 else _as_text(row.get("after_all"))),
            ))
            _absorb(sched, name, row)

    if not sched.tasks:
        raise SystemExit(f"{path}: no steps found under 'outputs'")
    global PALETTE
    PALETTE = deal_palette(sched.performers)
    report_schedule_names(sched)
    return sched


# The keys that are a row's own parts, in the order a panel shows them. Every
# other key of a row is data about the row, not prose about it.
PART_KEYS = (("context", None), ("input", "Input"),
             ("transformation", "Transformation"), ("tools", "Tools"),
             ("output", "Output"))


def _absorb(sched: Schedule, name: str, row: dict) -> None:
    """A row's prose: its context becomes the description, and the rest become
    the labelled parts the panel shows."""
    if not name:
        return
    context = _as_text(row.get("context")) or _as_text(row.get("description"))
    if context:
        sched.descriptions[name] = context
    parts = [(label, _as_text(row.get(key)))
             for key, label in PART_KEYS if label and _as_text(row.get(key))]
    if parts:
        sched.fields[name] = parts


FIELDS = (("State", "state"), ("Asked of", "asked_of"), ("Blocks", "blocks"))


def parse_questions(path: str) -> list[Question]:
    """Each wanted bullet runs on until the next bullet, heading or blank line.

    The label is written `* **State: Asked.** ...`, so the colon and the first
    words sit inside the bold; only the label itself is dropped.
    """
    if not os.path.exists(path):
        return []
    out: list[Question] = []
    cur: Question | None = None
    attr: str | None = None
    buf: list[str] = []

    def flush():
        nonlocal attr, buf
        if cur and attr and not getattr(cur, attr):
            body = plain(" ".join(buf))
            body = re.sub(r"^\*\s*", "", body)
            for label, a in FIELDS:
                if a == attr:
                    body = re.sub(r"^%s\s*:?\s*" % re.escape(label), "", body)
            setattr(cur, attr, body.strip())
        attr, buf = None, []

    topic = ""
    for raw in open(path, encoding="utf-8"):
        s = raw.strip()
        # Two or three hashes: one project numbers its questions in a single
        # list, another groups them under topic headings and writes each one a
        # level deeper. Reading only the first shape returned no questions at
        # all for the second, and then nothing warned that six open questions
        # were on no blocker (the Brudno manager, 2026-10-16).
        m = re.match(r"(#{2,3})\s+(Q\d+)[.:]?\s+(.*)", s)
        if m:
            flush()
            title = m.group(3)
            if "DECIDED" in title.upper():
                cur = None
                continue
            cur = Question(m.group(2),
                           plain(re.sub(r"\s*\u2014.*$", "", title)),
                           topic=topic if len(m.group(1)) > 2 else "")
            out.append(cur)
            continue
        g = re.match(r"##\s+(?!Q\d)(.+?)\s*$", s)
        if g:
            flush()
            topic = plain(g.group(1))
            cur = None
            continue
        if cur is None:
            continue

        started = False
        for label, a in FIELDS:
            if s.startswith(f"* **{label}"):
                flush()
                attr, buf, started = a, [s], True
                break
        if started:
            continue
        if attr and s and not s.startswith(("* ", "#", "|")):
            buf.append(s)
        elif attr:
            flush()
    flush()
    return out


def parse_questions_yaml(path: str) -> list[Question]:
    """The project's open questions as data.

    `revisit` is the one the reader asked for: a question may be tabled with no
    trigger, tabled until a date, or tabled until a named step is reached, and
    a question tabled on purpose is not a hole in the chart (D-247).
    """
    doc = yaml.safe_load(open(path, encoding="utf-8").read()) or {}
    rows = doc.get("questions") if isinstance(doc, dict) else doc
    out: list[Question] = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        state = _as_text(row.get("state"))
        if state.lower().startswith(("decided", "closed", "answered")):
            continue
        out.append(Question(
            qid=_as_text(row.get("id")),
            title=_as_text(row.get("question")) or _as_text(row.get("title")),
            short=_as_text(row.get("short")),
            state=state,
            asked_of=_as_text(row.get("asked_of")),
            blocks=", ".join(_as_list(row.get("blocks"))),
            topic=_as_text(row.get("topic")),
            revisit=_as_text(row.get("revisit")),
            note=_as_text(row.get("note")),
        ))
    return out


def questions_path(ws: str) -> str:
    """The questions document, YAML in preference to Markdown."""
    for folder in ("schedule", "docs"):
        for name in ("QUESTIONS.yaml", "QUESTIONS.yml", "QUESTIONS.md"):
            p_ = os.path.join(ws, folder, name)
            if os.path.exists(p_):
                return p_
    return os.path.join(ws, "docs", "QUESTIONS.md")


def read_questions(ws: str) -> list[Question]:
    path = questions_path(ws)
    return (parse_questions_yaml(path) if path.endswith((".yaml", ".yml"))
            else parse_questions(path))


def references(ws: str, questions: list["Question"]) -> dict[str, dict]:
    """What every id on the chart stands for, read from the project itself.

    An id on a row is useless to a reader who has to go and look it up, so each
    one says what it is where it is drawn. Every fact here is read from the
    project's own records, never kept beside the chart (META-D06).
    """
    out: dict[str, dict] = {}

    # Artifacts and figures: the directory is the id, and the words it is
    # called by are its manifest's `name`. One stored name per thing, read
    # rather than written again here, so the chart, a reply, a legend and a
    # slide all say the same words (the reader, 2026-10-17). The README's first
    # heading is the fallback, and the two are checked against each other.
    for sub, kind in (("artifacts", "artifact"), ("figures", "figure")):
        root = os.path.join(ws, sub)
        if not os.path.isdir(root):
            continue
        for entry in sorted(os.listdir(root)):
            # The id runs to the separator. Matched three characters deep,
            # `F12c_...` was read as `F12` and gave F12 its neighbour's title.
            m = re.match(rf"({ART_ID})(?:[_-](.*))?$", entry)
            if not m:
                continue
            aid = m.group(1)
            title = (m.group(2) or "").replace("_", " ").strip()
            heading = ""
            readme = os.path.join(root, entry, "README.md")
            if os.path.exists(readme):
                try:
                    for line in open(readme, encoding="utf-8"):
                        if line.startswith("# "):
                            heading = re.sub(r"^%s\s*[:.\-\u2014]\s*" %
                                             re.escape(aid), "",
                                             plain(line[2:].strip()))
                            break
                except OSError:
                    pass
            name = ""
            manifest = os.path.join(root, entry, "manifest.yaml")
            if os.path.exists(manifest):
                try:
                    doc = yaml.safe_load(open(manifest, encoding="utf-8").read()) or {}
                    name = " ".join(str(doc.get("name") or "").split())
                except Exception:
                    name = ""
            if name and heading and name != heading:
                print(f"warning: {entry} is called two things: its manifest's "
                      f"name {name!r} and its README's heading {heading!r}. One "
                      "stored name is what keeps a reply, a legend and this "
                      "chart saying the same words.", file=sys.stderr)
            out[aid] = {"kind": kind, "title": name or heading or title,
                        "rows": []}

    # Claims: the statement is the point, trimmed to what a panel can hold.
    claims = os.path.join(ws, "claims", "claims.yaml")
    if os.path.exists(claims):
        try:
            doc = yaml.safe_load(open(claims, encoding="utf-8").read()) or {}
        except Exception:
            doc = {}
        unnamed = []
        for c in doc.get("claims") or []:
            cid = str(c.get("claim_id", "")).strip()
            if not cid:
                continue
            text = " ".join(str(c.get("statement", "")).split())
            trimmed = text[:300] + ("\u2026" if len(text) > 300 else "")
            # The words a claim is called by, stored with it (`short_name` in
            # the claims contract). Without one, every reader of the claim trims
            # its statement its own way, which is the fault the field ends, so
            # the fallback is reported rather than passed over.
            short = " ".join(str(c.get("short_name") or "").split())
            if not short:
                unnamed.append(cid)
            rows = [(k, str(c[k])) for k in
                    ("status", "kind", "importance") if c.get(k)]
            if short:
                rows = [("Says", trimmed)] + rows
            out[cid] = {"kind": "claim", "title": short or trimmed, "rows": rows}
        if unnamed:
            print("warning: no `short_name`, so this chart trims the statement "
                  "and another reader will trim it differently: "
                  + ", ".join(unnamed), file=sys.stderr)

    # Questions: whatever the project records about each open one.
    for q in questions:
        rows = [(lab, val) for lab, val in
                (("State", q.state), ("Asked of", q.asked_of),
                 ("Blocks", q.blocks), ("Topic", q.topic),
                 ("Revisit", q.revisit)) if val]
        # The stored words first; the question itself moves into the panel so
        # nothing is lost by naming it in a few words.
        if q.short:
            rows = [("Asks", q.title)] + rows
        out[q.qid] = {"kind": "question", "title": q.short or q.title,
                      "rows": rows}

    # Decisions: the date and the title, and the decision itself when the
    # document is the YAML form that separates it.
    # Beside the schedule or in the project's documents, the two places a
    # question is looked for, because a manager that may not write `docs/`
    # keeps neither file there (the Brudno manager, 2026-10-17).
    for folder, name in [(f, n) for f in ("schedule", "docs")
                         for n in ("DECISIONS.yaml", "DECISIONS.yml")]:
        path = os.path.join(ws, folder, name)
        if not os.path.exists(path):
            continue
        try:
            doc = yaml.safe_load(open(path, encoding="utf-8").read()) or {}
        except Exception:
            break
        for i, d in enumerate(doc.get("decisions") or [], 1):
            body = ""
            for part in d.get("parts") or []:
                if str(part.get("label", "")).lower().startswith("decision"):
                    body = " ".join(str(part.get("text", "")).split())
                    break
            short = " ".join(str(d.get("short") or "").split())
            title = str(d.get("title", ""))
            # The entry's own id where it has one, in the field or at the
            # front of its title. Numbering by position gave D-204 the panel
            # of an unrelated entry in a project that writes its own ids
            # (the Brudno manager, 2026-10-16).
            did = str(d.get("id") or "").strip()
            m_ = re.match(r"\s*(D-\d{1,4})[.:]?\s*(.*)$", title)
            if not did and m_:
                did, title = m_.group(1), m_.group(2)
            rows = [("Date", str(d.get("date", "")))]
            if short:
                rows.append(("About", title))
            out[did or f"D-{i:03d}"] = {
                "kind": "decision", "title": short or title,
                "rows": rows + ([("Decided", body[:240])] if body else [])}
        break

    report_names(out)
    return out


def report_names(refs: dict[str, dict]) -> list:
    """Say which stored names cannot tell one thing from another.

    A name built from the words of its class names nothing: nearly every item
    here is a fix or a change, so "the fix" leaves the reader to guess which one
    (the reader, 2026-10-17). The test is the communication skill's, beside this
    one, so a chart's label and a reply are judged the same way.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(os.path.dirname(here), "communication-style"))
    try:
        from check_identifiers import check_names
    except Exception:
        return []            # the chart draws without the other skill installed
    rows = [(str(v.get("kind", "")), rid, str(v.get("title", "")))
            for rid, v in sorted(refs.items())]
    found = check_names(rows)
    for kind, ident, fault, name in found:
        print(f"warning: {kind or 'thing'} {ident}: {fault}: {name}. A name has "
              "to separate the thing from every other one of its kind, or the "
              "reader cannot tell which is meant.", file=sys.stderr)
    return found


# ------------------------------------------------------------------- drawing

class Page:
    def __init__(self, w=PAGE_W, h=PAGE_H):
        self.w, self.h = w, h
        self.body: list[str] = []

    def rect(self, x, y, w, h, fill, rx=0, opacity=None, stroke=None, sw=1):
        extra = f' opacity="{opacity}"' if opacity is not None else ""
        if stroke:
            extra += f' stroke="{stroke}" stroke-width="{sw}"'
        self.body.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0):.1f}" '
            f'height="{max(h,0):.1f}" rx="{rx}" fill="{fill}"{extra}/>')

    def line(self, x1, y1, x2, y2, stroke=RULE, sw=0.8, dash=None,
             opacity=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        if opacity is not None:
            extra += f' stroke-opacity="{opacity}"' 
        self.body.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}"{extra}/>')

    def text(self, x, y, s, size=10, fill=INK, bold=False, anchor="start",
             opacity=None):
        weight = ' font-weight="bold"' if bold else ""
        op = f' opacity="{opacity}"' if opacity is not None else ""
        self.body.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="Helvetica" '
            f'font-size="{size:.1f}" fill="{fill}"{weight} '
            f'text-anchor="{anchor}"{op}>{esc(s)}</text>')

    def path(self, d, stroke=None, sw=0.8, fill="none", opacity=None):
        op = f' stroke-opacity="{opacity}"' if opacity is not None else ""
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.body.append(f'<path d="{d}" fill="{fill}"{st}{op}/>')

    def diamond(self, cx, cy, r, fill, stroke=None, sw=1.3):
        pts = f"{cx:.1f},{cy - r:.1f} {cx + r:.1f},{cy:.1f} " \
              f"{cx:.1f},{cy + r:.1f} {cx - r:.1f},{cy:.1f}"
        extra = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.body.append(f'<polygon points="{pts}" fill="{fill}"{extra}/>')

    def strike(self, x, y, w, color, sw=0.9, opacity=None):
        """A line through text that has been dealt with."""
        self.line(x, y - 2.6, x + w, y - 2.6, stroke=color, sw=sw,
                  opacity=opacity)

    def paragraph(self, x, y, s, size, limit, leading=None, fill=INK,
                  bold=False) -> float:
        leading = leading or size * 1.32
        for ln in wrap(s, size, limit, bold):
            self.text(x, y, ln, size=size, fill=fill, bold=bold)
            y += leading
        return y

    def svg(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}">'
                f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>'
                + "".join(self.body) + "</svg>")


def header(p: Page, title: str, sub: str, today: dt.date) -> float:
    p.text(44, 52, title, size=23, bold=True)
    p.text(p.w - 44, 52, f"Generated {today.isoformat()}", size=9.5,
           fill=MUTED, anchor="end")
    # The lede keeps a readable measure however wide the page gets.
    y = p.paragraph(44, 72, sub, 10, min(p.w - 320, 820.0), fill=MUTED)
    p.line(44, y + 4, p.w - 44, y + 4, sw=1.1)
    return y + 26


def after_names(after: str, names) -> list[str]:
    """The steps an `After` cell names, longest match first.

    A step's name may hold a comma ("Run: review, evidence and QC"), so the
    cell cannot simply be split on one: the fragments are rejoined while the
    joined form is a step's name. A fragment that matches nothing is returned
    as it stands, for the caller to report.

    A name written `~Name` is read but not waited for: the arrow is drawn and
    the order is left alone. That is how an adversarial copy reaches the
    auditors, who read it without coming after it.
    """
    parts = [c.strip().lstrip("~").strip() for c in (after or "").split(",")]
    out, i = [], 0
    while i < len(parts):
        for j in range(len(parts), i, -1):
            cand = ", ".join(parts[i:j])
            if cand in names:
                out.append(cand)
                i = j
                break
        else:
            out.append(parts[i])
            i += 1
    return [o for o in out if o and o != "\u2014"]


def ordering_names(after: str, names) -> list[str]:
    """The steps an `After` cell waits for: every name it gives except those
    written `~Name`, which are read without being waited for."""
    kept = ", ".join(c.strip() for c in (after or "").split(",")
                     if not c.strip().startswith("~"))
    return after_names(kept, names)


def feeds(tasks: list["Task"]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """(from, to) for every declared feed, and every name that resolves to none.

    Only what the document declares. A feed inferred from dates alone is not
    drawn: the picture must say what the schedule says, not what a date
    coincidence implies.
    """
    names = {t.name for t in tasks}
    drawn, unresolved = [], []
    for t in tasks:
        for token in after_names(t.after, names):
            if token in names and token != t.name:
                drawn.append((token, t.name))
            elif token not in names:
                unresolved.append((t.name, token))
    hidden = {t.name for t in tasks if not t.drawn}
    if hidden:
        # A row the document keeps and the chart leaves out must not take its
        # dependents' arrows with it: the order the reader sees stays the order
        # the document declares.
        for h in hidden:
            before = [a for a, b in drawn if b == h]
            after = [b for a, b in drawn if a == h]
            drawn = [(a, b) for a, b in drawn if h not in (a, b)]
            drawn += [(a, b) for a in before for b in after if a != b]
        seen, out = set(), []
        for pair in drawn:
            if pair not in seen:
                seen.add(pair)
                out.append(pair)
        drawn = out
    return drawn, unresolved


# The R plumbing every step carries. Naming it on each row would say only
# that the project is written in R, which the reader knows.
# The bookkeeping every step carries. R itself is not in the list: a step whose
# only tool is R should say so rather than name nothing.
PLUMBING = {"data.table", "yaml", "digest", "housekeeping", "openssl",
            "jsonlite", "methods", "utils", "stats"}


def all_steps_label(t: "Task") -> str:
    """The words drawn in front of a block every step feeds.

    The block takes no arrows (`GAN-A12`), so without these words the reader
    has only the section heading above it to say where its input comes from.
    """
    return (f"{t.after_all_label} from all steps" if t.after_all_label
            else "All steps")


def without_code(text: str) -> str:
    return text.replace("`", "")


def tools_of(fields: list[tuple[str, str]],
             pinned: set | None = None) -> list[str]:
    """The tool names a step's `Tools:` line gives, in the order written.

    A name is what the document puts in backticks, so the sentence can say
    what each tool did without the chart having to read the sentence.

    `pinned` is the set of tools the project's lock names: the programs it
    runs. When it is known, nothing outside it reaches the chart, so the
    language and its libraries stay in the sentence where they explain
    themselves and off a row that has no room for them. The reader asked for
    "no need to list the packages or to say R for project scripts", and the
    lock is the only record that can tell a program from a library without
    anyone maintaining a list by hand.
    """
    for label, text in fields or []:
        if label.lower().startswith("tool"):
            names = re.findall(r"`([^`]+)`", text)
            if pinned:
                return [n for n in names if n.lower() in pinned]
            return [n for n in names if n.lower() not in PLUMBING]
    return []


def artifacts_of(fields: list[tuple[str, str]]) -> list[str]:
    """The artifact ids a step's output names."""
    for label, text in fields or []:
        if label.lower().startswith(("write", "output")):
            return re.findall(r"\bA(\d{3})\b", text)
    return []


# What a step may be tied to, and the order the chart lists them in. An
# artifact and a figure are what the step produced; a claim is what rests on
# it; a question, a decision and a project-scoped id are what shaped it. Each
# is matched where the step's own prose names it, so nothing is kept twice
# (META-D06).
# An artifact or a figure id: two or three digits and an optional letter, which
# is how a project numbers a thing it had to split (`A12c`, `F14g`). Written
# once and read everywhere, because three places read it and two of them read a
# different shape: the Brudno project's ids reached none of them (its manager,
# 2026-10-16).
ART_ID = r"[AF]\d{2,3}[a-z]?"
ID_KINDS = (
    # Not after a hyphen or a word character: `DH82-A05` is one project id,
    # not a project id and an artifact (caught on the Hess chart, 2026-10-16).
    ("artifact", r"(?<![\w-])A\d{2,3}[a-z]?\b"),
    ("figure", r"(?<![\w-])F\d{2,3}[a-z]?\b"),
    ("claim", r"\bC\d{2,3}\b"),
    ("question", r"\bQ\d{1,3}\b"),
    ("decision", r"\bD-\d{1,4}\b"),
    ("project", r"\b[A-Z][A-Za-z0-9]{2,9}-[A-Z]\d{2,3}\b"),
)


def ids_of(fields: list[tuple[str, str]], description: str = "",
           extra: list[str] | None = None) -> list[str]:
    """Every id a step is tied to, in a fixed order and each once.

    The reader asked for an artifact's number beside its step, and for the
    decisions, tabled items and questions that bear on that step beside it too,
    so that a row answers "what came out of this, and what shaped it" without
    anything being opened.
    """
    text = " ".join([description] + [t for _, t in fields or []])
    out: list[str] = []
    for _kind, pattern in ID_KINDS:
        for m in re.findall(pattern, text):
            if m not in out:
                out.append(m)
    for e in extra or []:
        if e and e not in out:
            out.append(e)
    return out


def artifact_dir_ids(art_dir: str) -> list[str]:
    """The artifact ids a project holds on disk, from its own directory names.

    Read with the same shape every other reader uses: a directory named `A12c`
    is the artifact `A12c`, and reading it as `A12` is how a project's whole
    artifact set went unseen by the check that every artifact belongs to a step.
    """
    out: list[str] = []
    try:
        entries = sorted(os.listdir(art_dir))
    except OSError:
        return out
    for entry in entries:
        m = re.match(rf"(A\d{{2,3}}[a-z]?)(?:[_-]|$)", entry)
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def tool_versions(ws: str) -> dict[str, dict[str, str]]:
    """Per artifact id, the versions its manifest records.

    The versions are state: a manifest records what actually ran, so the chart
    reads them rather than anyone writing a version into the schedule by hand,
    where it would go stale the first time a tool was rebuilt (META-D06).
    """
    out: dict[str, dict[str, str]] = {}
    # The lock names the version of every tool this project is pinned to, which
    # is the answer for a step that has not run yet.
    lock = os.path.join(os.path.dirname(os.path.abspath(ws)), "contract.lock.yaml")
    if os.path.exists(lock):
        try:
            text = open(lock, encoding="utf-8").read()
        except OSError:
            text = ""
        block = text.split("\ntools:", 1)
        if len(block) > 1:
            body = re.split(r"\n(?=[A-Za-z_][\w_]*:)", block[1])[0]
            out["lock"] = {m.group(1): m.group(2).strip() for m in
                           re.finditer(r"^  (\S+):\n(?:.*\n)*?    version: (.+)$",
                                       body, re.M)}
    root = os.path.join(ws, "artifacts")
    if not os.path.isdir(root):
        return out
    for name in sorted(os.listdir(root)):
        m = re.match(r"A(\d{3})", name)
        path = os.path.join(root, name, "manifest.yaml")
        if not m or not os.path.exists(path):
            continue
        try:
            text = open(path, encoding="utf-8").read()
        except OSError:
            continue
        block = text.split("\nsoftware:", 1)
        if len(block) < 2:
            continue
        body = re.split(r"\n(?=[A-Za-z_][\w_]*:)", block[1])[0]
        pairs = re.findall(r"^- name: (.+)$\n^  version: (.+)$", body, re.M)
        out[m.group(1)] = {n.strip(): v.strip() for n, v in pairs}
    return out


def tool_label(names: list[str]) -> str:
    """`bwa \u00b7 samtools \u00b7 picard`: the tool names a step runs.

    No version. The reader asked for the names alone on the chart: a version is
    what the manifest is for, and on a row it crowds out the name it qualifies.
    """
    return " \u00b7 ".join(names)


def version_label(names: list[str], ids: list[str],
                  versions: dict[str, dict[str, str]]) -> str:
    """The same tools with the version each one ran at, for the detail panel."""
    out = []
    for n in names:
        v = ""
        for i in list(ids) + ["lock"]:
            v = versions.get(i, {}).get(n, "")
            if v:
                break
        out.append(f"{n} {v}".strip() if v else n)
    return " \u00b7 ".join(out)


def stages(tasks: list["Task"]) -> dict[str, int]:
    """Each step's position in the order.

    A step sits after every step it names in `After` and after every step that
    finishes before it starts. Naming a predecessor is what lets several steps
    of one run be ordered inside a single window of dates, which the dates alone
    cannot express at day resolution.
    """
    by_name = {t.name: t for t in tasks}

    def declared(t: "Task") -> list["Task"]:
        return [by_name[n] for n in ordering_names(t.after, set(by_name))
                if n in by_name and n != t.name]

    floor = dt.date.min
    order = sorted(tasks, key=lambda t: (t.start or floor, t.end or floor, t.name))
    st = {t.name: 1 for t in tasks}
    for _ in range(len(tasks) + 1):
        moved = False
        for t in order:
            prior = ([o for o in tasks
                      if o.end and t.start and o.end < t.start] + declared(t)
                     + [by_name[n] for n in t.draw_after if n in by_name])
            want = 1 + max((st[o.name] for o in prior), default=0)
            if want > st[t.name]:
                st[t.name], moved = want, True
        if not moved:
            break
    # A step every other step feeds stands past all of them, wherever its own
    # row is drawn, and names none of them.
    fed_by_all = [t for t in tasks if t.after_all]
    if fed_by_all and len(fed_by_all) < len(tasks):
        last = max(st[t.name] for t in tasks if not t.after_all)
        for t in fed_by_all:
            st[t.name] = last + 1
    return st


PALETTE: dict[str, str] = {}   # set from the document's own performer list

# The hues an input wears. An input is identified on a step's row by colour
# alone, which the reader asked for: the arrows from the given-list to the steps
# that read them crossed the whole page and made a mess of it, and the same
# colour in the "what we were given" block names each one.
INPUT_HUES = ["#2a78d6", "#eb6834", "#4a3aa7", "#e34948", "#eda100",
              "#e87ba4", "#008a8a", "#7a4ba0", "#92400e", "#1baf7a"]


def input_colour(inputs: list["Input"], iid: str) -> str:
    order = [i.iid for i in inputs]
    return INPUT_HUES[order.index(iid) % len(INPUT_HUES)] \
        if iid in order else OTHER_RUNS


def blocker_weight(sched: "Schedule") -> dict[str, tuple[int, int, int]]:
    """Per blocker: steps it holds, unfinished steps downstream of those, and
    the longest chain of steps running through them.

    The reader asked which blockers matter most, and the answer is already in
    the document: a blocker's weight is what cannot proceed until it clears.
    Computed rather than judged, because a sentence saying a blocker is "not on
    the chain" cannot be checked, and the Hess schedule carried one that was
    wrong about the second-heaviest blocker it had.
    """
    names = {t.name for t in sched.tasks}
    by = {t.name: t for t in sched.tasks}
    succ: dict[str, list[str]] = {}
    for t in sched.tasks:
        # What waits, not what reads: a step written `~Name` reads that step's
        # output without waiting for it (GAN-A06), and counting it made B5 look
        # like the heaviest blocker on the Hess chart at 15 steps when it held
        # 10. The whole tail of the project reached it through one `~` feed
        # (2026-10-16). `stages()` already made this distinction; the weight did
        # not, so the two disagreed in the same document.
        for pred in ordering_names(t.after, names):
            if pred in names:
                succ.setdefault(pred, []).append(t.name)

    depth: dict[str, int] = {}

    def chain(n: str, seen: frozenset = frozenset()) -> int:
        if n in depth:
            return depth[n]
        if n in seen:          # a cycle the document should not have
            return 1
        depth[n] = 1 + max([chain(m, seen | {n}) for m in succ.get(n, [])]
                           or [0])
        return depth[n]

    out: dict[str, tuple[int, int, int]] = {}
    for b in sched.blockers:
        held = [t.name for t in sched.tasks if b.bid in t.blocked_by]
        reached, stack = set(held), list(held)
        while stack:
            for m in succ.get(stack.pop(), []):
                if m not in reached:
                    reached.add(m)
                    stack.append(m)
        undone = sum(1 for n in reached if n in by and not by[n].done)
        out[b.bid] = (len(held), undone, max([chain(h) for h in held] or [0]))
    return out


def chain_faults(sched: "Schedule") -> list[str]:
    """What is wrong with the steps the document marks as the critical chain.

    The chain's head is where the project is held, so it is the one row a
    reader looks for. A chain marked from the second step onward says the work
    waits on something it does not: the Hess chart marked 12 steps from `Run:
    alignment`, whose own `After` named the unfinished configuration step that
    no mark reached, and that step was what the whole project was waiting on
    (2026-10-16). Checked rather than read, because the mark is authored in the
    document and nothing else compares it with the order the document states.

    A step off the chain may feed a step on it, so an unfinished predecessor is
    reported only where it feeds the chain's head: anywhere else it is a branch
    joining a longer path, which is ordinary.
    """
    by_name = {t.name: t for t in sched.tasks}
    heads, out = [], []
    for t in sched.tasks:
        if not t.critical:
            continue
        preds = [by_name[n] for n in after_names(t.after, set(by_name))
                 if n in by_name]
        if any(p.critical for p in preds):
            continue
        heads.append(t.name)
        unfinished = [p.name for p in preds if not p.done]
        if unfinished:
            out.append(
                f"the critical chain starts after a step it waits on, so the "
                f"chart shows the project held later than it is: {t.name!r} "
                f"waits on " + ", ".join(repr(n) for n in unfinished) +
                ". Mark the earlier step too, or correct its `After`.")
    if len(heads) > 1:
        out.append(
            f"the steps marked as the critical chain are not one chain: "
            f"{len(heads)} of them begin a run of their own "
            f"({', '.join(repr(h) for h in heads)}). A chain has one head.")
    return out


def runs_color(runs: str) -> str:
    return PALETTE.get(runs) or RUNS_COLOR.get(runs, OTHER_RUNS)


def deal_palette(performers: list[str]) -> dict[str, str]:
    """Deal the validated hues to the performers the document names, in the
    order it names them (GAN-C01). The hues are the same eight that were
    checked for separation; only who wears them changes, so a chart of
    something other than one lab's project is not forced into that lab's
    vocabulary or into grey."""
    hues = list(RUNS_COLOR.values())
    return {name: hues[i] for i, name in enumerate(performers) if i < len(hues)}


def kv(p: Page, x: float, y: float, w: float, label: str, value: str,
       size: float = 9.2, swap: bool = False, opacity=None) -> float:
    """Label left, value right; the value drops to its own line if they clash.

    `swap` puts the weight on the label instead, for a list whose left side is
    the heading and whose right side is the aside.
    """
    lbold, vbold = (True, False) if swap else (False, True)
    lfill, vfill = (INK, MUTED) if swap else (MUTED, INK)
    if text_width(label, size, lbold) + text_width(value, size, vbold) + 14 <= w:
        p.text(x, y, label, size=size, fill=lfill, bold=lbold, opacity=opacity)
        p.text(x + w, y, value, size=size, bold=vbold, anchor="end",
               fill=vfill, opacity=opacity)
        return y + 14.5
    p.text(x, y, label, size=size, fill=lfill, bold=lbold, opacity=opacity)
    p.text(x + w, y + 11, value, size=size, bold=vbold, anchor="end",
           fill=vfill, opacity=opacity)
    return y + 25.5


# The chart page grows with the work rather than squeezing it: a row has to stay
# readable, so when there are more steps than a fixed page holds, the page gets
# taller. It is read on a screen, and a short unreadable page serves nobody.
# A row is always ROW_H: the page is sized from these numbers, so the drawing
# must not then choose a different height and overrun what was reserved.
ROW_H = 25.0          # the step on one line, the tools it runs on the next,
                      # with room under the second for its descenders: at 21
                      # the tool line sat 1.8pt above the row rule and clipped
BAR_H = 12.0          # the bar's thickness. The rest of the row is the room
                      # the arrows between rows are drawn in, and the reader
                      # asked for it twice (2026-10-16). It was cut to 3 on
                      # 2026-10-17 and put back the same day: the quarter the
                      # reader asked for was of the width alone
ROW_MID = (ROW_H - 5.2) / 2 + 1.4   # where a bar is centred in its row, and so
                                    # where every arrow leaves and arrives
SECTION_H = 31.0      # 16 of gap above a heading, 15 for the heading itself
CHART_MARGIN = 274.0  # the header above the rows, and the legend below them
# The width is sized to the work the same way. The stage columns are where the
# room is wanted: the feed arrows are drawn in the gap beside the bars, and so
# are the ids each row is tied to, so a chart of many stages gets a wider page
# rather than narrower columns (the reader, 2026-10-16).
STAGE_W = 62.0        # one stage column, at least. Half the 124 it was: the reader
                      # asked for the horizontal distance between steps to be cut by
                      # half, the arrows and tags having room enough at that width
                      # (2026-10-18)
BAR_W = 14.0          # a bar never grows past this; the rest of the column is
                      # the room the arrows and the row's own tags are drawn in.
                      # A quarter of the 58 it was (the reader, 2026-10-17)
ID_SIZE = 7.4         # the tags on a row: artifacts, figures, claims, ids
ALL_STEPS_SIZE = 7.7  # the words in front of a block every step feeds
LEFT_W = 232.0        # the given-list and what is blocking us
NAME_W = 300.0        # the step names and what holds them


def _blocker_panel(p, sched, col_w, ty, open_b):
    """What the work waits on, as a panel under the given-list. Drawn only when
    the document asks for it: the agent-architecture chart turned it off on 2026-10-18 and
    document keeps the same list."""
    p.text(44, ty, "What is blocking us", size=12, bold=True)
    ty += 6
    p.line(44, ty, 44 + col_w, ty, sw=1.0)
    ty += 15
    # One line each: the id the chart tags with, the short label it stands for,
    # and whose it is. The sentence behind each lives on the entries page, so a
    # long list of blockers stays on the page instead of running off it.
    # Heaviest first: a blocker's weight is how much cannot proceed until it
    # clears, computed from the dependencies rather than judged.
    # A hold the reader has parked drops below the ones he can act on, and a
    # hold that is gone drops below both (the Hess manager, 2026-10-17).
    weight = blocker_weight(sched)
    ordered = sorted(sched.blockers,
                     key=lambda b: (b.done, b.tabled, -weight[b.bid][1],
                                    -weight[b.bid][2], b.bid))
    for b in ordered:
        color = SETTLED if b.done else runs_color(b.runs)
        # the same filled chip the chart puts on a held step, so the key and
        # the chart are read with one eye
        op = 0.5 if b.done or b.tabled else None
        p.text(44, ty, b.bid, size=8.6, fill=color, bold=True, opacity=op)
        if b.done:
            p.strike(44, ty, text_width(b.bid, 8.6, True), color, opacity=0.5)
        held, down, _ch = weight[b.bid]
        tail = f"{b.runs}" + (f" \u00b7 by {b.end.strftime('%d %b')}"
                              if b.end else "") if not b.done \
            else ("withdrawn" if b.withdrawn else "taken care of")
        if b.tabled:
            tail += " \u00b7 tabled" + (f", back at {b.revisit}"
                                        if b.revisit else "")
        if not b.done and down:
            tail += f" \u00b7 {down} step{'s' if down != 1 else ''} wait"
        before = ty
        ty = kv(p, 44 + 28, ty, col_w - 28, b.short, tail, size=8.6,
                swap=True, opacity=op) + 1.5
    yours = [b.bid for b in open_b if b.runs == "You" and not b.tabled]
    if yours:
        p.paragraph(44, ty + 2,
                    f"{', '.join(yours)} {'is' if len(yours) == 1 else 'are'} "
                    "yours.", 8.8, col_w, leading=11.0,
                    fill=INK, bold=True)
    return ty


def page_gantt(sched: Schedule, project: str, today: dt.date) -> Page:
    n_sections = len({t.section for t in sched.tasks if t.drawn})
    needed = (CHART_MARGIN + len(sched.tasks) * ROW_H
              + n_sections * SECTION_H)
    # The left column holds the given-list and the blockers now, so it can be
    # the taller of the two sides: a project with many inputs and few steps
    # would otherwise draw off the foot of the page.
    needed = max(needed, CHART_MARGIN + 80.0
                 + (len(sched.inputs)
                    + (len(sched.blockers) if sched.draw_blockers else 0)) * 17.0)
    stage_of = stages(sched.tasks)
    n_stage = max(stage_of.values())
    # The left column carries the given-list and what is blocking us. A chart
    # with neither draws no panel, and then the column is empty space the chart
    # should have: the chart is what the width is for (the reader, 2026-10-19).
    has_panel = bool(sched.inputs) or bool(sched.draw_blockers and sched.blockers)
    col_w = LEFT_W if has_panel else 0.0
    nx = 44 + col_w + (24 if has_panel else 0)   # where the step names start
    nw = NAME_W
    cx = nx + nw + 48            # the gap holds a blocked step's tags
    # A row's tags are drawn on the row, past its bar, in the part of it no bar
    # occupies. The last column has no column to its right to run into, so
    # whatever its own steps' tags need the page carries (GAN-T12).
    tag_room = 0.0
    for t in sched.tasks:
        if not t.drawn or stage_of[t.name] != n_stage:
            continue
        tags = ids_of(sched.fields.get(t.name, []),
                      sched.descriptions.get(t.name, ""))
        if tags:
            tag_room = max(tag_room,
                           text_width("  ".join(tags), ID_SIZE, True) / 2
                           + 10 - (STAGE_W - BAR_W - 8))
    tag_room = min(max(tag_room, 0.0), 170.0)
    p = Page(w=max(PAGE_W, cx + n_stage * STAGE_W + tag_room + 44),
             h=max(PAGE_H, needed))
    y = header(p, f"{project.replace('_', ' ')}: "
               f"{sched.heading[:1].lower()}{sched.heading[1:]}",
               "Each block is one output this project delivers, and the "
               "columns are the order of the work, not dates: every step is "
               "the same size, and steps in one column can run at the same "
               "time. A solid bar is done and an open one is not. "
               + ("A B# beside a step is something it is held on, coloured by "
                  "who we are waiting on, faded while it is tabled, and struck "
                  "through once it is taken care of or withdrawn."
                  if sched.draw_blockers else
                  "What the work waits on is in the schedule document rather "
                  "than on this chart." if sched.blockers else ""),
               today)

    # --- left column -----------------------------------------------------
    # What the project was given, then what it is waiting on. The inputs were
    # rows of their own at the top of the chart until the reader asked for them
    # here, beside the blockers: an input is not a step, it takes no column of
    # the order, and what ties it to the work is the colour it wears on the row
    # of every step that reads it (GAN-N06). The panel of counts that stood
    # here is gone at the reader's word.
    ty = y + 14
    if sched.inputs:
        p.text(44, ty, "What we were given", size=12, bold=True)
        ty += 6
        p.line(44, ty, 44 + col_w, ty, sw=1.0)
        ty += 15
        for inp in sched.inputs:
            colour = input_colour(sched.inputs, inp.iid)
            r = 3.6
            if inp.here:
                p.diamond(44 + r, ty - 3.0, r, colour)
            else:
                p.diamond(44 + r, ty - 3.0, r, "#ffffff", stroke=colour)
            held = re.findall(r"\bB\d+\b", inp.state)
            when = inp.arrived if inp.arrived not in ("", "\u2014") else (
                "waiting (" + ", ".join(held) + ")" if held else "not here yet")
            ty = kv(p, 44 + 16, ty, col_w - 16, inp.short,
                    f"{inp.source} \u00b7 {when}", size=8.6, swap=True) + 1.5
        ty += 14
    panel_top = ty

    # the key: what every triangle on the chart means
    open_b = [b for b in sched.blockers if not b.done]
    ty = panel_top
    if sched.draw_blockers:
        ty = _blocker_panel(p, sched, col_w, ty, open_b)

    # --- the chart: order of steps, not time -----------------------------
    runs_w = 66.0
    # The chart runs to the page's right margin. Nothing it draws is reserved
    # for what a row is tied to: those ids are drawn on the row itself, past
    # its bar, where the reader asked for them (GAN-T12). `tail` is the room
    # the last column's own tags need, and only they are drawn in it.
    rx = p.w - 44
    cw = rx - cx - tag_room
    colw = cw / n_stage
    # The span of one step, which is as far as an arrow may climb or drop before
    # it runs level (`GAN-A16`). Kept on the page so a check of the drawn chart
    # measures an arrow against the chart's own step rather than against a
    # number written into the check.
    p.step_span = colw
    box_w = min(colw - 10, BAR_W)

    top = y + 44
    floor_y = p.h - 92
    row_h = ROW_H
    axis_y = y + 26
    grid_bottom = floor_y + 6

    def col_x(stage: int) -> float:
        return cx + (stage - 1) * colw

    # No vertical rule per column: the reader asked them out, and the column
    # numbers above carry the axis without them.
    for i in range(n_stage):
        p.text(cx + i * colw + box_w / 2, axis_y - 16, str(i + 1), size=8.6,
               bold=True, anchor="middle", fill=MUTED)
    p.text(cx, axis_y - 30, "ORDER OF STEPS: a column is a stage, not a date; "
                            "steps in the same column can run at the same time",
           size=8.6, bold=True, fill=MUTED)
    p.line(cx, axis_y - 8, rx, axis_y - 8, sw=1.0)

    rows: list[tuple[Task, float]] = []
    ty = top
    last_section = None
    section_at: list[tuple[float, str]] = []
    for task in sched.tasks:
        if not task.drawn:
            continue
        if task.section != last_section:
            if last_section is not None:
                ty += 16
            section_at.append((ty, task.section))
            ty += 14
            last_section = task.section
        rows.append((task, ty))
        ty += row_h

    for sy, name in section_at:
        label = re.sub(r"^Output\s+([A-Z])\s*\u2014\s*", r"\1. ", name)
        p.text(nx, sy + 9, label, size=9.6, bold=True, fill=INK)
        p.line(nx, sy + 12.5, rx, sy + 12.5, stroke=SECTION_RULE, sw=0.7)

    def fit(s_: str, size: float, limit: float) -> str:
        if text_width(s_, size) <= limit:
            return s_
        while s_ and text_width(s_ + "\u2026", size) > limit:
            s_ = s_[:-1]
        return s_.rstrip() + "\u2026"

    # --- a section drawn as one box --------------------------------------
    # Its rows sit inside it and a feed from outside joins the box itself
    # (GAN-F16). The box is drawn before the feeds and the bars, with no fill,
    # so nothing it encloses is covered and the section heading inside it stays
    # the box's own title.
    # Which boxes a row is in, outermost first: its section's, then its own.
    def box_chain(t: "Task") -> tuple:
        return t.boxes_in(sched.boxes)

    members: dict[str, list] = {}
    depth: dict[str, int] = {}
    for t, ty_ in rows:
        for d, b in enumerate(box_chain(t)):
            members.setdefault(b, []).append((t, ty_))
            depth[b] = max(depth.get(b, 0), d)
    # Just big enough: from the first mark in the box to the last, and from its
    # first row to its last. A box drawn to the width of the chart is mostly
    # empty space, and the space reads as room for something (the reader,
    # 2026-10-19).
    box_rect: dict[str, tuple[float, float, float, float]] = {}
    for name, rws in members.items():
        pad = 7.0 + 5.0 * (1 - depth[name] if depth[name] == 0 else 0)
        xs_ = [col_x(stage_of[t.name]) for t, _ in rws]
        ys_ = [yy for _, yy in rws]
        left = min(xs_) - pad
        right = max(xs_) + box_w + pad
        top_ = min(ys_) - 3.0 - (pad - 7.0)
        bot_ = max(ys_) + row_h - 3.0 + (pad - 7.0)
        box_rect[name] = (left, top_, right - left, bot_ - top_)
    # Outermost first, so an inner box is drawn over its ground rather than under it.
    for name in sorted(box_rect, key=lambda n: depth[n]):
        bx, by, bw, bh = box_rect[name]
        inner = depth[name] > 0
        p.rect(bx, by, bw, bh, BOX_FILL_IN if inner else BOX_FILL, rx=7,
               stroke=BOX_EDGE_IN if inner else BOX_EDGE, sw=1.0,
               opacity=0.55)

    # --- the feeds: what one step's output reaches -----------------------
    # Drawn before the marks so a line never crosses a box, and from the
    # document's own `After` column so the picture cannot say more than the
    # schedule does. A curve rather than a straight line: at this density the
    # eye follows a curve out of a box and into the next without mistaking it
    # for a row rule.
    at = {t.name: (col_x(stage_of[t.name]), ty_, box_w) for t, ty_ in rows}
    drawn_feeds, _unresolved = feeds(sched.tasks)
    # A feed that crosses a box's boundary joins the box itself, at the centre
    # of the edge facing the step outside, and one arrow stands for all the
    # feeds between that step and that box: what the step outside deals with is
    # the whole of what the box holds (GAN-F16). Feeds inside a box, and feeds
    # where no box is involved, are drawn as they always were.
    chain_of = {t.name: box_chain(t) for t in sched.tasks}

    def crossed(a, b):
        """The innermost box of `a` that `b` is outside of, or None."""
        ca, cb = chain_of.get(a, ()), chain_of.get(b, ())
        common = 0
        while common < min(len(ca), len(cb)) and ca[common] == cb[common]:
            common += 1
        return ca[common] if len(ca) > common and ca[common] in box_rect else None

    crossing, plain_feeds = [], []
    for src, dst in drawn_feeds:
        if src not in at or dst not in at:
            continue
        bs, bd = crossed(src, dst), crossed(dst, src)
        if bs or bd:
            crossing.append((src, dst, bs, bd))
        else:
            plain_feeds.append((src, dst))
    seen_cross = set()

    def geom(name, box):
        """Where a thing is: its left, right, centre x and centre y."""
        if box:
            bx_, by_, bw_, bh_ = box_rect[box]
            return bx_, bx_ + bw_, bx_ + bw_ / 2, by_, by_ + bh_, by_ + bh_ / 2
        x0_, y0_, w0_ = at[name]
        y_ = y0_ + ROW_MID
        return (x0_, x0_ + w0_, x0_ + w0_ / 2,
                y_ - BAR_H / 2, y_ + BAR_H / 2, y_)

    for src, dst, bs, bd in crossing:
        key = (bs or src, bd or dst)
        if key in seen_cross:
            continue
        seen_cross.add(key)
        sl, sr, scx, st, sb, scy = geom(src, bs)
        dl, dr, dcx, dt, db, dcy = geom(dst, bd)
        if dl >= sr - 1.0:
            # Forward only when the target's left edge is at or past the
            # source's right edge: a box wider than the step it feeds would
            # otherwise be drawn leaving its right side and arriving to its
            # left. Out of the right side at its middle, into the left side at
            # its middle, whether each end is a bar or a box (GAN-A07).
            x_from, y_from, x_to, y_to = sr, scy, dl, dcy
            # Every bit of this arrow's vertical movement inside the span of one
            # step, and then a level run into the target. Arrows that change
            # height all the way along cross one another wherever two of them
            # run between the same pair of columns; arrows that have finished
            # climbing within a step lie parallel for the rest of the way
            # (GAN-A16, the reader, 2026-10-19).
            x_end = x_to - 4.2
            span = max(0.0, min(colw, x_end - x_from))
            k = span * 0.45
            x_turn = x_from + span
            p.path(f"M {x_from:.1f} {y_from:.1f} "
                   f"C {x_from + k:.1f} {y_from:.1f} "
                   f"{x_turn - k:.1f} {y_to:.1f} {x_turn:.1f} {y_to:.1f} "
                   f"L {x_end:.1f} {y_to:.1f}",
                   stroke=FEED, sw=0.75, opacity=0.9)
            p.path(f"M {x_to:.1f} {y_to:.1f} L {x_to - 4.2:.1f} {y_to - 2.6:.1f} "
                   f"L {x_to - 4.2:.1f} {y_to + 2.6:.1f} Z", fill=FEED, opacity=0.9)
        else:
            # Backwards: out of the top or the bottom, into an edge of the
            # other, so an arrow that goes back is told apart by where it lands
            # rather than by its opacity alone (GAN-A14). Which pair of edges
            # is chosen by how many rows the curve would cross, not by which is
            # nearer: the shortest way between two blocks runs through every
            # row between them, and going over the top or under the foot often
            # crosses none (GAN-A15, the reader, 2026-10-19).
            # Out of the chart and back into it, rather than through the
            # rows between: the way between two blocks runs through every row
            # and every arrow between them, and the way round the outside
            # crosses nothing. Over the top when the other is above, under the
            # foot when it is below, so the arrow comes down into that block's
            # own top or up into its own bottom and cannot be read as one of
            # the forward arrows, which all enter from the left (GAN-A15, the
            # reader, 2026-10-19).
            chart_top = min(yy for _t, yy in rows) - 6.0
            chart_bot = max(yy for _t, yy in rows) + row_h + 6.0
            over_cost = min(st, dt) - chart_top
            under_cost = chart_bot - max(sb, db)
            route = 1 if over_cost <= under_cost else 2
            x_from, x_to = scx, dcx
            if route == 1:                      # over the top of everything
                y_from, y_to = st, dt   # down into the target's own top
                y1 = y_to - 4.2
                mid = min(st, dt) - 14.0
            else:                               # under the foot of everything
                y_from, y_to = sb, db   # up into the target's own bottom
                y1 = y_to + 4.2
                mid = max(sb, db) + 14.0
            p.path(f"M {x_from:.1f} {y_from:.1f} C {x_from:.1f} {mid:.1f} "
                   f"{x_to:.1f} {mid:.1f} {x_to:.1f} {y1:.1f}",
                   stroke=FEED, sw=0.75, opacity=BACK_OPACITY)
            p.path(f"M {x_to:.1f} {y_to:.1f} L {x_to - 2.6:.1f} {y1:.1f} "
                   f"L {x_to + 2.6:.1f} {y1:.1f} Z", fill=FEED, opacity=BACK_OPACITY)
    for src, dst in plain_feeds:
        x0s, y0s, w0s = at[src]
        x0d, y0d, _ = at[dst]
        ys = y0s + ROW_MID
        yd = y0d + ROW_MID
        x1 = x0s + w0s
        x2 = x0d - 4.2
        if x2 > x1:
            # All of the vertical movement inside the span of one step, then a
            # level run into the target, however far away it is: the climb or
            # the drop is over within a step of leaving, and from there the
            # arrow runs at its target's own height. Arrows still changing
            # height in the middle of the chart cross every other arrow
            # crossing the same ground (GAN-A16, the reader, 2026-10-19).
            span = max(0.0, min(colw, x2 - x1))
            k = span * 0.45
            x_turn = x1 + span
            p.path(f"M {x1:.1f} {ys:.1f} "
                   f"C {x1 + k:.1f} {ys:.1f} "
                   f"{x_turn - k:.1f} {yd:.1f} {x_turn:.1f} {yd:.1f} "
                   f"L {x2:.1f} {yd:.1f}",
                   stroke=FEED, sw=0.75, opacity=0.95)
            p.path(f"M {x2 + 4.2:.1f} {yd:.1f} L {x2 - 0.4:.1f} {yd - 2.6:.1f} "
                   f"L {x2 - 0.4:.1f} {yd + 2.6:.1f} Z", fill=FEED, opacity=0.95)
        else:
            # A feed that runs backwards: the reader of it does not wait for
            # it. Dropped, it hid the only picture of how the adversarial copy
            # reaches the auditors. It joins the top or the bottom of each
            # block, whichever faces the other, rather than a side: every
            # forward arrow enters a block from the left, so an arrow arriving
            # from above or below is told apart at a glance (the reader,
            # 2026-10-17).
            xs = x0s + w0s / 2
            xd = x0d + at[dst][2] / 2
            same_row = abs(yd - ys) < 1.0
            up = yd < ys
            # Both ends take an edge, never a side. Round the outside rather
            # than through the rows between: over the top when the reader of
            # the feed sits above, under the foot when it sits below, so the
            # arrow comes down into that block's own top or up into its own
            # bottom and crosses neither a row nor another arrow (GAN-A15).
            # Two blocks on one row both use their bottom, and the curve dips
            # under the row between them.
            chart_top = min(yy for _t, yy in rows) - 6.0
            chart_bot = max(yy for _t, yy in rows) + row_h + 6.0
            hi_edge = min(ys, yd) - BAR_H / 2
            lo_edge = max(ys, yd) + BAR_H / 2
            over = (hi_edge - chart_top) <= (chart_bot - lo_edge)
            if same_row:
                y0 = ys + BAR_H / 2
                edge = yd + BAR_H / 2
                y1 = edge + 4.2
                mid = y0 + row_h * 0.62
            elif over:
                y0, edge = ys - BAR_H / 2, yd - BAR_H / 2
                y1 = edge - 4.2
                mid = min(y0, y1) - 14.0
            else:
                y0, edge = ys + BAR_H / 2, yd + BAR_H / 2
                y1 = edge + 4.2
                mid = max(y0, y1) + 14.0
            p.path(f"M {xs:.1f} {y0:.1f} C {xs:.1f} {mid:.1f} "
                   f"{xd:.1f} {mid:.1f} {xd:.1f} {y1:.1f}",
                   stroke=FEED, sw=0.75, opacity=BACK_OPACITY)
            p.path(f"M {xd:.1f} {edge:.1f} L {xd - 2.6:.1f} {y1:.1f} "
                   f"L {xd + 2.6:.1f} {y1:.1f} Z", fill=FEED, opacity=BACK_OPACITY)

    name_size = 9.3
    tool_size = 7.7

    reads_input: dict[str, list["Input"]] = {}
    for inp in sched.inputs:
        for u in inp.used_by:
            reads_input.setdefault(u, []).append(inp)

    for task, ty in rows:
        x0 = col_x(stage_of[task.name])
        color = runs_color(task.runs)
        bar_h = BAR_H
        bar_y = ty + ROW_MID - bar_h / 2
        # The inputs this step reads, on its own row: a diamond in the input's
        # own colour, then a short arrow into the bar. Drawn from the given-list
        # across the page they crossed every other row and made a mess of it.
        mine = reads_input.get(task.name, [])
        # A step every step feeds takes no arrows, so the words say what
        # reaches it: "Performance data from all steps" with one arrow into
        # the block (the reader, 2026-10-17). Drawn in the room its own
        # column leaves to its left, and shortened to fit it.
        if task.after_all:
            cya = bar_y + bar_h / 2
            room = x0 - cx - 16.0
            words = fit(all_steps_label(task), ALL_STEPS_SIZE, max(room, 0.0))
            p.text(x0 - 15.0, cya + 2.8, words, size=ALL_STEPS_SIZE,
                   fill=MUTED, anchor="end")
            p.path(f"M {x0 - 13.0:.1f} {cya:.1f} L {x0 - 1.4:.1f} {cya:.1f}",
                   stroke=FEED, sw=0.75, opacity=0.95)
            p.path(f"M {x0 - 0.2:.1f} {cya:.1f} L {x0 - 4.0:.1f} {cya - 2.4:.1f} "
                   f"L {x0 - 4.0:.1f} {cya + 2.4:.1f} Z", fill=FEED, opacity=0.95)
        if mine:
            dr = min((row_h - 11.0) / 2, bar_h / 2 + 1.0)
            cyi = bar_y + bar_h / 2
            step = dr * 2 + 3.0
            right = x0 - 7.0
            left = right - step * len(mine)
            for k, inp in enumerate(mine):
                dcx = left + step * k + dr
                c = input_colour(sched.inputs, inp.iid)
                if inp.here:
                    p.diamond(dcx, cyi, dr, c)
                else:
                    p.diamond(dcx, cyi, dr, "#ffffff", stroke=c)
            p.path(f"M {right - 1.0:.1f} {cyi:.1f} L {x0 - 1.4:.1f} {cyi:.1f}",
                   stroke=FEED, sw=0.75, opacity=0.95)
            p.path(f"M {x0 - 0.2:.1f} {cyi:.1f} L {x0 - 4.0:.1f} {cyi - 2.4:.1f} "
                   f"L {x0 - 4.0:.1f} {cyi + 2.4:.1f} Z", fill=FEED, opacity=0.95)
        # Solid means done, open means not done. Nothing else is encoded in the
        # fill, so the chart answers "how far along are we" at a glance.
        # A step held on purpose is faded, as a tabled blocker is, and tagged
        # with what brings it back. It is not struck through: the work is still
        # to do, and a strike says the item is gone (GAN-W14).
        hold_op = 0.45 if task.on_hold else None
        if task.done:
            p.rect(x0, bar_y, box_w, bar_h, color, rx=min(2.2, bar_h / 2))
        else:
            # The border is the whole of the difference between a step that is
            # done and one that is not, so at this thickness it is thinned to
            # leave a hole in the middle: a 1.3 stroke on a 3 point bar fills it
            # and every step reads as finished (2026-10-17).
            p.rect(x0, bar_y, box_w, bar_h, "#ffffff", rx=min(2.2, bar_h / 2),
                   stroke=color, sw=min(1.3, bar_h / 4), opacity=hold_op)

        base = ty + row_h - 8.0
        # No check mark before a finished step: the PDF's font has no glyph for
        # one, so it drew as a blank gap and the reader asked for it out. The
        # fill already says done, and one mark carries one meaning.
        tools = tool_label(tools_of(sched.fields.get(task.name, []),
                                    sched.pinned)) or task.subtitle
        name_y = base - 6.2 if tools else base - 2.0
        # The row's right-hand cluster, rightmost first: the hold tag, then the
        # ids this step waits on. It is measured before the name is fitted,
        # because a fixed reserve is reached by a long name and the tag then
        # draws over it (the Hess manager, 2026-10-19: the tag over "Full audit
        # round and the fixes it finds" and its own id).
        right_bits = []
        if task.on_hold:
            right_bits.append(
                ("held" + (f", back at {task.held}" if task.held else ""),
                 None))
        for bid in reversed(task.blocked_by if sched.draw_blockers else []):
            bl = sched.blocker(bid)
            if bl is not None:
                right_bits.append((bid, bl))
        cluster_w = sum(text_width(s_, name_size - 1.1, True) + 6
                        for s_, _ in right_bits)
        p.text(nx, name_y,
               fit(task.name, name_size, nw - max(runs_w, cluster_w) - 8),
               size=name_size, fill=INK)
        # What holds this step, where the performer's name used to be. The
        # legend already says who runs what, by the colour of the bar.
        bx_ = nx + nw - 2
        for s_, bl in right_bits:
            w_ = text_width(s_, name_size - 1.1, True)
            if bl is None:
                p.text(bx_ - w_, name_y, s_, size=name_size - 1.1, fill=INK,
                       bold=True, opacity=0.5)
            else:
                c_ = SETTLED if bl.done else runs_color(bl.runs)
                # Faded, not struck, for a hold the reader has parked: the step
                # is still held, and the strike says the hold is gone.
                p.text(bx_ - w_, name_y, s_, size=name_size - 1.1, fill=c_,
                       bold=True,
                       opacity=0.5 if (bl.done or bl.tabled) else None)
                if bl.done:
                    p.strike(bx_ - w_, name_y, w_, c_, opacity=0.5)
            bx_ -= w_ + 6
            bx_ -= w_ + 6
        if tools:
            # The tools the step runs, on the row itself: the reader asked to
            # see them without opening anything.
            p.text(nx, base + 3.4, fit(tools, tool_size, nw - 4),
                   size=tool_size, fill=TOOL)

        p.line(nx, ty + row_h - 1.5, cx, ty + row_h - 1.5, stroke="#f3f5f7",
               sw=0.6)
        if task.critical:
            # A red rule beside the step. Consecutive critical steps make one
            # continuous bar, which is the chain the chart used to describe in
            # a sentence nobody could check.
            p.rect(nx - 11, ty, 2.6, row_h, CRITICAL, rx=1)
        # What the row is tied to, drawn on the row itself just past its bar.
        # Every row carries its bar in one column only, so the rest of the row
        # is empty and the tags sit in the chart beside the work they belong
        # to, not in a gutter the eye has to travel to (GAN-T12). A white
        # ground under them keeps a feed arrow from crossing the text.
        tx_ = x0 + box_w + 7
        if task.optional:
            p.text(tx_, base - 1.5, "bonus", size=7.6, fill=MUTED)
            tx_ += text_width("bonus", 7.6) + 8
        tied = ids_of(sched.fields.get(task.name, []),
                      sched.descriptions.get(task.name, ""))
        if tied:
            size_ = ID_SIZE
            limit_ = rx - tx_
            rows_ = wrap("  ".join(tied), size_, limit_, bold=True)
            if len(rows_) > 2:
                rows_ = rows_[:2]
                rows_[1] = fit(rows_[1] + " \u2026", size_, limit_)
            yy_ = base - 8.0 if len(rows_) > 1 else base - 1.5
            wide_ = max(text_width(ln.strip(), size_, True) for ln in rows_)
            p.rect(tx_ - 2.5, yy_ - 7.0, wide_ + 5.0,
                   8.6 * len(rows_) + 2.0, "#ffffff")
            for ln in rows_:
                p.text(tx_, yy_, ln.strip(), size=size_, fill=MUTED, bold=True)
                yy_ += 8.6


    # legend
    ly = p.h - 72
    p.line(nx, ly - 14, rx, ly - 14, sw=0.8)
    right = rx
    lx = nx

    def legend_entry(label, draw):
        nonlocal lx, ly
        width = 22 + text_width(label, 9.0) + 20
        if lx + width > right:
            lx, ly = nx, ly + 15
        draw(lx, ly)
        p.text(lx + 22, ly, label, size=9.0, fill=INK)
        lx += width

    for runs in (PALETTE or RUNS_COLOR):
        if not any(t.runs == runs for t in sched.tasks) and \
                not any(b.runs == runs for b in sched.blockers):
            continue
        legend_entry(runs, lambda x, yy, c=runs_color(runs):
                     p.rect(x, yy - 7.5, 16, 8, c, rx=2))
    lx, ly = nx, ly + 15
    if sched.draw_blockers:
        legend_entry("B#: held, coloured by who we wait on", lambda x, yy:
                     p.text(x + 2, yy, "B#", size=8.0, fill=OTHER_RUNS, bold=True))
        legend_entry("struck through: taken care of or withdrawn", lambda x, yy: (
            p.text(x + 2, yy, "B#", size=8.0, fill=SETTLED, bold=True,
                   opacity=0.5),
            p.strike(x + 2, yy, text_width("B#", 8.0, True), SETTLED,
                     opacity=0.5)))
    # Only where one is drawn: a legend line for a mark the chart does not use
    # sends the reader looking for it (GAN-C04, the reader, 2026-10-19).
    if sched.inputs:
        legend_entry("diamond: an input, not work", lambda x, yy:
                     p.diamond(x + 8, yy - 3.5, 5.5, OTHER_RUNS))
    legend_entry("solid: done", lambda x, yy:
                 p.rect(x, yy - 7.5, 16, 8, OTHER_RUNS, rx=2))
    legend_entry("open: not done yet", lambda x, yy:
                 p.rect(x, yy - 7.5, 16, 8, "#ffffff", rx=2,
                        stroke=OTHER_RUNS, sw=1.3))
    # Only where one is drawn: a legend line for a state no row is in sends the
    # reader looking for it (GAN-W14).
    if any(t.on_hold for t in sched.tasks):
        legend_entry("faded: held on purpose, with what brings it back",
                     lambda x, yy: p.rect(x, yy - 7.5, 16, 8, "#ffffff", rx=2,
                                          stroke=OTHER_RUNS, sw=1.3,
                                          opacity=0.45))
    p.text(44, p.h - 20, sched.first_projected, size=8.0, fill=MUTED)
    return p


def _columns(p: Page, n: int = 2, gutter: float = 34.0):
    col_w = (p.w - 88 - gutter * (n - 1)) / n
    return [(44.0 + i * (col_w + gutter), col_w) for i in range(n)], col_w


def pages_descriptions(sched: Schedule, today: dt.date,
                       width: float = PAGE_W) -> list[Page]:
    """The expanded labels: every blocker, then every step, under its output.

    Heights are measured first and the columns balanced, so a run that needs a
    little over three columns comes out even rather than trailing a stub page.
    """
    SUB = ("The blockers first, each with the id the chart marks it by, then "
           "every step under the output it produces. Descriptions, dates and "
           "dependencies are the schedule's own.")
    probe = Page(w=width)
    y0 = header(probe, "What each blocker and step is", SUB, today)
    # One entry column keeps about the measure it had on the narrower page: a
    # wider chart page must not turn these descriptions into long lines.
    ncol = max(3, int((width - 88) // 340))
    cols, col_w = _columns(probe, ncol)
    bottom = probe.h - 26
    usable = bottom - y0

    # one entry shape for both kinds
    entries = []
    for b in sched.blockers:
        meta = f"{b.runs}" + (f"  \u00b7  by {b.end.strftime('%d %b')}"
                              if b.end else "") + "  \u00b7  " \
               f"{b.days} d" if not b.done else f"{b.runs}  \u00b7  done"
        held = [t.name for t in sched.tasks if b.bid in t.blocked_by]
        meta += "  \u00b7  holds " + (", ".join(held) if held
                                     else "nothing on this chart")
        entries.append(dict(
            section="WHAT WE ARE WAITING ON", tag=b.bid, name=b.name,
            meta=meta, desc=sched.descriptions.get(b.name, ""),
            fields=sched.fields.get(b.name, []),
            color=SETTLED if b.done else runs_color(b.runs),
            done=b.done, critical=False, blocker=True))
    last_section = None
    for t in sched.tasks:
        meta = f"{t.runs}" + (
            f"  \u00b7  {t.start.strftime('%d %b')}"
            f"\u2013{t.end.strftime('%d %b')}  \u00b7  {t.days} d"
            if t.start and t.end else "")
        if t.after and t.after not in ("\u2014", "-"):
            meta += f"  \u00b7  after {t.after}"
        if t.blocked_by:
            meta += "  \u00b7  blocked by " + ", ".join(t.blocked_by)
        if t.optional:
            meta += "  \u00b7  bonus, nothing waits on it"
        entries.append(dict(
            section=t.section.upper(), tag="", name=t.name, meta=meta,
            desc=sched.descriptions.get(t.name, ""),
            fields=sched.fields.get(t.name, []),
            color=runs_color(t.runs),
            done=t.done, critical=t.critical, blocker=False))
        last_section = t.section

    items = []
    last_section = None
    for e in entries:
        body = wrap(e["desc"], 9.0, col_w - 10) if e["desc"] else []
        # Reads / Does / Tools / Writes, each as its own small block
        field_lines = []
        for label, text in e.get("fields", []):
            field_lines.append((label, wrap(without_code(text), 8.5, col_w - 44)))
        meta_lines = wrap(e["meta"], 8.4, col_w - 10)
        head = (e["tag"] + "  " if e["tag"] else "") + e["name"]
        name_lines = wrap(head, 10.2, col_w, True)
        opens = e["section"] != last_section
        height = (16 if opens else 0) + len(name_lines) * 12.2 + \
            len(meta_lines) * 10.0 + 1.5 + len(body) * 11.3 + 6 + \
            sum(max(1, len(ls)) * 10.2 + 2 for _, ls in field_lines)
        items.append((e, body, meta_lines, head, height, field_lines))
        last_section = e["section"]

    def columns_needed(cap: float) -> int:
        used, col_h = 1, 0.0
        for _, _, _, _, h, _f in items:
            if col_h and col_h + h > cap:
                used, col_h = used + 1, 0.0
            col_h += h
        return used

    total = sum(i[4] for i in items)
    n_cols = columns_needed(usable)
    target = min(usable, total / n_cols * 1.06)
    while columns_needed(target) > n_cols:
        target = min(usable, target * 1.04)

    pages: list[Page] = []
    p, first = None, True
    ci, y, col_h = 0, 0.0, 0.0
    last_section = None

    def new_page():
        nonlocal p, ci, y, col_h, last_section, first
        if p is not None:
            pages.append(p)
        p = Page(w=width)
        header(p, "What each blocker and step is" if first else
               "What each blocker and step is (continued)",
               SUB if first else "", today)
        first = False
        ci, y, col_h, last_section = 0, y0, 0.0, None

    new_page()
    for e, body, meta_lines, head, height, field_lines in items:
        if col_h and (col_h + height > target or y + height > bottom):
            ci += 1
            if ci >= ncol:
                new_page()
            else:
                y, col_h, last_section = y0, 0.0, None
        x, w = cols[ci]
        if e["section"] != last_section:
            p.text(x, y + 8, e["section"], size=8.6, bold=True,
                   fill="#5a4a36" if e["blocker"] else MUTED)
            y += 16
            last_section = e["section"]

        mark = ""                      # see the chart: the glyph does not draw
        name_color = MUTED if e["done"] else INK
        if e["tag"]:
            p.text(x, y + 16, e["tag"], size=10.2, bold=True, fill=e["color"])
            y = p.paragraph(x + 26, y + 16, mark + e["name"], 10.2, w - 26,
                            leading=12.2, fill=name_color, bold=True)
            indent = 26
        else:
            y = p.paragraph(x, y + 16, mark + e["name"], 10.2, w,
                            leading=12.2, fill=name_color, bold=True)
            indent = 0
        for ln in meta_lines:
            p.text(x + indent, y + 1, ln, size=8.4, fill=MUTED)
            y += 10.0
        y += 1.5
        for ln in body:
            p.text(x + indent, y + 2, ln, size=9.0, fill=INK)
            y += 11.3
        for label, lines in field_lines:
            # the label in the left margin of the block, its text beside it
            p.text(x + indent, y + 10, label, size=8.0, bold=True,
                   fill=TOOL if label.lower().startswith("tool") else MUTED)
            yy = y
            for ln in lines:
                p.text(x + indent + 40, yy + 10, ln, size=8.5, fill=INK)
                yy += 10.2
            y = yy + 2 if lines else y + 12.2
        y += 6
        col_h += height
    pages.append(p)
    return pages


def page_raft(sched: Schedule, today: dt.date) -> Page:
    """The one page that answers: what runs through RAFT, and how do I start it."""
    r = sched.raft
    p = Page()
    y = header(p, "What runs through RAFT", r.intro, today)
    cols, col_w = _columns(p, 2)
    (lx, lw), (rx, rw) = cols

    def bullets(x, w, yy, title, items, accent):
        p.rect(x, yy, w, 20, PANEL, rx=3)
        p.text(x + 10, yy + 14, title, size=10.4, bold=True, fill=accent)
        yy += 30
        for name, body in items:
            p.rect(x, yy - 8.6, 3, 11, accent, rx=1.5)
            yy = p.paragraph(x + 11, yy, name, 10.0, w - 11, leading=12.4,
                             bold=True)
            yy = p.paragraph(x + 11, yy + 2, body, 8.9, w - 11, leading=11.4,
                             fill=INK)
            yy += 12
        return yy

    yl = bullets(lx, lw, y, "Through RAFT", r.through, RUNS_COLOR["RAFT"])
    yl = bullets(lx, lw, yl + 8, "Not through RAFT, by decision", r.not_through,
                 OTHER_RUNS)

    # the preconditions, as a table: what has to be true, and whose it is
    yr = rx and y
    p.rect(rx, yr, rw, 20, PANEL, rx=3)
    p.text(rx + 10, yr + 14, "What has to be true before the run can start",
           size=10.4, bold=True, fill=RUNS_COLOR["RAFT"])
    yr += 32

    num_w, whose_w = 20.0, 96.0
    what_w = rw - num_w - whose_w - 16
    p.text(rx + num_w, yr, r.columns[1] if len(r.columns) > 1 else "What",
           size=8.2, bold=True, fill=MUTED)
    p.text(rx + num_w + what_w + 8, yr, "Whose", size=8.2, bold=True, fill=MUTED)
    yr += 6
    p.line(rx, yr, rx + rw, yr, sw=0.8)
    yr += 14

    for row in r.rows:
        num = row[0] if row else ""
        what = row[1] if len(row) > 1 else ""
        whose = row[2] if len(row) > 2 else ""
        stands = row[3] if len(row) > 3 else ""
        yours = whose.strip().lower() in ("you", "the user")
        accent = RUNS_COLOR["You"] if yours else runs_color(whose)

        what_lines = wrap(what, 9.0, what_w)
        whose_lines = wrap(whose, 8.8, whose_w) + wrap(stands, 8.0, whose_w)
        block = max(len(what_lines) * 11.6, len(whose_lines) * 10.6) + 13

        if yours:
            p.rect(rx - 6, yr - 11, rw + 12, block, "#f1f7f3", rx=3)
        p.text(rx, yr, num, size=9.0, bold=True, fill=accent)
        yy = yr
        for ln in what_lines:
            p.text(rx + num_w, yy, ln, size=9.0, fill=INK)
            yy += 11.6
        yy = yr
        p.text(rx + num_w + what_w + 8, yy, whose, size=8.8, bold=True,
               fill=accent)
        yy += 10.6
        for ln in wrap(stands, 8.0, whose_w):
            p.text(rx + num_w + what_w + 8, yy, ln, size=8.0, fill=MUTED)
            yy += 9.6
        yr += block
        p.line(rx, yr - 9, rx + rw, yr - 9, stroke="#eceff2", sw=0.7)

    if r.closing:
        yr += 6
        p.rect(rx, yr, rw, 2, RUNS_COLOR["You"], rx=1)
        p.paragraph(rx, yr + 20, r.closing, 10.0, rw, leading=13.0,
                    fill=RUNS_COLOR["You"], bold=True)

    # the rows of the schedule that actually run through RAFT
    raft_tasks = [t for t in sched.tasks if t.runs == "RAFT"]
    if raft_tasks:
        yl += 10
        p.text(lx, yl, "On the chart", size=10.4, bold=True, fill=INK)
        yl += 16
        for t in raft_tasks:
            p.text(lx, yl, f"{t.name}", size=9.4, bold=True,
                   fill=RUNS_COLOR["RAFT"])
            yl += 12
            when = (f"{t.start.strftime('%d %b')}\u2013"
                    f"{t.end.strftime('%d %b')}, {t.days} working days, "
                    if t.start and t.end else "")
            p.text(lx, yl, when + f"after {t.after}", size=8.6, fill=MUTED)
            yl += 16
    return p


def page_holds(questions: list[Question], sched: Schedule,
               today: dt.date, width: float = PAGE_W) -> list[Page]:
    pages: list[Page] = []
    ncol = max(2, int((width - 88) // 460))
    p = Page(w=width)
    blocking = [q for q in questions if q.blocks and
                not re.match(r"nothing\.?$", q.blocks.split(".")[0].strip(),
                             re.I)]
    y0 = header(p, "What the holds are",
                f"{len(questions)} items are open in docs/QUESTIONS.md. Each is "
                f"shown with where it stands, who was asked, and what it stops. "
                f"An item that stops nothing is listed last.", today)
    cols, col_w = _columns(p, ncol)
    ci, y = 0, y0
    bottom = p.h - 48

    def sort_key(q: Question):
        nothing = bool(re.match(r"nothing", q.blocks.strip(), re.I))
        return (nothing, int(re.sub(r"\D", "", q.qid) or 0))

    for q in sorted(questions, key=sort_key):
        stops_nothing = bool(re.match(r"nothing", q.blocks.strip(), re.I))
        blocks_lines = []
        for label, body in (("Where it stands", q.state),
                            ("Asked of", q.asked_of),
                            ("What it stops", q.blocks)):
            if body:
                blocks_lines.append((label, wrap(body, 8.8, cols[ci][1] - 66)))
        need = 16 + sum(len(b) * 11.4 + 3 for _, b in blocks_lines) + 14
        if y + need > bottom:
            ci += 1
            if ci >= len(cols):
                pages.append(p)
                p = Page(w=width)
                y0 = header(p, "What the holds are (continued)", "", today)
                cols, col_w = _columns(p, ncol)
                ci = 0
            y = y0
        x, w = cols[ci]

        title_color = MUTED if stops_nothing else INK
        p.text(x, y + 10, q.qid, size=10.4, bold=True,
               fill=MUTED if stops_nothing else CHAIN)
        y = p.paragraph(x + 34, y + 10, q.title, 10.2, w - 34, leading=12.4,
                        fill=title_color, bold=True)
        y += 3
        for label, body in blocks_lines:
            p.text(x + 34, y + 1, label, size=8.2, fill=MUTED)
            yy = y
            for ln in body:
                p.text(x + 34 + 62, yy + 1, ln, size=8.8, fill=INK)
                yy += 11.4
            y = yy + 3
        y += 11
        p.line(x, y - 6, x + w, y - 6, stroke="#ebeef1", sw=0.7)
    pages.append(p)
    return pages


# ---------------------------------------------------------------------- main

HTML_HEAD = """<title>{title}</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap">
<style>
/* Layout: a fixed key on the left, a scrolling stage grid on the right. */
:root {{
  --bg: #f7f7f5; --panel: #ffffff; --ink: #16181c; --muted: #6a6f78;
  --rule: #e2e5ea; --grid: #eef0f3; --settled: #1a7a1a; --feed: #9aa3ad;
  --box: #f7efe0; --box-edge: #ddcdb0; --box-in: #efe1c6; --box-edge-in: #d2bd97;
  --tool: #5c6672;
  --trace: #00a6c4;
  --sans: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "SFMono-Regular", monospace;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #14161a; --panel: #1b1e23; --ink: #e9ecf1; --muted: #99a0ab;
    --rule: #2b3038; --grid: #22262c; --settled: #4cc94c; --feed: #7b8694;
    --box: #2a2721; --box-edge: #4a4335; --box-in: #332f26; --box-edge-in: #574e3d;
    --tool: #9aa3ad; --trace: #2ad4f0;
    color-scheme: dark;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #14161a; --panel: #1b1e23; --ink: #e9ecf1; --muted: #99a0ab;
  --rule: #2b3038; --grid: #22262c; --settled: #4cc94c; --feed: #7b8694;
  --box: #2a2721; --box-edge: #4a4335; --box-in: #332f26; --box-edge-in: #574e3d;
  --tool: #9aa3ad; --trace: #2ad4f0; color-scheme: dark;
}}
body {{ background: var(--bg); color: var(--ink); font-family: var(--sans); margin: 0; }}
.wrap {{ padding-inline: 16px; padding-block: 24px 40px; max-width: 1760px; margin: 0 auto; }}
h1 {{ font-size: 1.35rem; font-weight: 700; margin: 0 0 6px; text-wrap: balance; letter-spacing: -.01em; }}
.lede {{ color: var(--muted); margin: 0 0 20px; max-width: 72ch; line-height: 1.5; font-size: .88rem; }}
.cols {{ display: grid; grid-template-columns: 290px minmax(0, 1fr); gap: 26px; align-items: start; }}
@media (max-width: 900px) {{ .cols {{ grid-template-columns: minmax(0, 1fr); }} }}
aside {{ display: flex; flex-direction: column; gap: 20px; min-width: 0; }}
.card {{ background: var(--panel); border: 1px solid var(--rule); border-radius: 8px; padding: 14px 16px; }}
.card h2, .keyhead, .card > summary {{ font-size: .72rem; text-transform: uppercase; letter-spacing: .08em;
  color: var(--muted); margin: 0 0 10px; font-weight: 600; }}
/* Each list folds on its own, and the column folds away entirely, because the
   chart is what the reader came for and the width is its (the reader, 2026-10-17). */
.card > summary {{ cursor: pointer; list-style: none; display: flex; align-items: center;
  justify-content: space-between; gap: 8px; }}
.card > summary::-webkit-details-marker {{ display: none; }}
.card > summary::after {{ content: "\2212"; font-size: .9rem; line-height: 1; opacity: .6; }}
.card:not([open]) > summary {{ margin: 0; }}
.card:not([open]) > summary::after {{ content: "+"; }}
.fold, .unfold {{ font: inherit; font-size: .72rem; font-weight: 600; letter-spacing: .06em;
  text-transform: uppercase; color: var(--muted); background: var(--panel);
  border: 1px solid var(--rule); border-radius: 6px; padding: 6px 10px; cursor: pointer; }}
.fold:hover, .unfold:hover {{ color: var(--ink); }}
.unfold {{ position: sticky; top: 8px; align-self: start; }}
.cols.folded {{ grid-template-columns: auto minmax(0, 1fr); }}
.cols.folded > aside {{ display: none; }}
.note {{ color: var(--muted); font-size: .76rem; margin-top: 8px; line-height: 1.45; }}
.krow {{ display: grid; grid-template-columns: 30px minmax(0,1fr); gap: 8px; align-items: baseline;
  padding: 5px 0; border-top: 1px solid var(--rule); cursor: help; }}
.krow:first-of-type {{ border-top: 0; }}
.kid {{ font-family: var(--mono); font-weight: 600; font-size: .76rem; }}
.kname {{ font-size: .82rem; font-weight: 600; }}
.kwho {{ color: var(--muted); font-size: .72rem; display: block; margin-top: 1px; }}
.done .kid, .done .kname {{ text-decoration: line-through; opacity: .55; }}
.done .kwho {{ opacity: .7; }}
/* Parked by the reader: faded where a hold that is gone is struck through. */
.krow.tabled .kid, .krow.tabled .kname {{ opacity: .55; }}
.scroller {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 8px; background: var(--panel); }}
/* A stage column is wide enough for a bar, the row's own tags beside it, and
   the gap the feed arrows are drawn in; the grid grows past the viewport and
   scrolls rather than squeezing the columns. */
table {{ border-collapse: collapse; width: max-content; min-width: 100%; }}
th.stage {{ font-size: .68rem; color: var(--muted); font-weight: 600; width: 124px;
  padding: 8px 0 6px;
  border-left: 1px solid var(--grid); font-variant-numeric: tabular-nums; }}
th.nm, td.nm {{ position: sticky; left: 0; background: var(--panel); text-align: left;
  min-width: 268px; padding: 0 12px; z-index: 2; }}
th.nm {{ padding-block: 8px 6px; font-size: .68rem; color: var(--muted); letter-spacing: .08em;
  text-transform: uppercase; }}
tr.grp td {{ padding: 16px 12px 5px; font-weight: 700; font-size: .84rem; border-bottom: 1px solid var(--rule); }}
tr.grp {{ cursor: help; }}
tr.grp:hover td {{ background: color-mix(in srgb, var(--ink) 5%, transparent); }}
tr.grp td.nm {{ white-space: nowrap; }}
td.nm .sname {{ font-size: .8rem; }}
td.nm .runs {{ font-size: .68rem; float: right; margin-left: 10px; font-weight: 600; }}
/* Held on purpose: the bar faded and the tag beside the name, as the printed
   chart draws it. The name itself keeps its weight, because the step is work
   still to do. */
td.nm .heldtag {{ font-size: .68rem; float: right; margin-left: 10px; font-weight: 600;
  opacity: .5; }}
tr.step.held .bar {{ opacity: .45; }}
td.nm .tools {{ display: block; font-family: var(--mono); font-size: .64rem;
  color: var(--tool); margin-top: 1px; }}
td.cell {{ border-left: 1px solid var(--grid); height: 34px; padding: 0 3px;
  min-width: 124px; }}
tr.step:hover td {{ background: color-mix(in srgb, var(--ink) 5%, transparent); }}
/* The feeds: one step's output reaching the step that reads it. Drawn under
   the bars, in ink rather than a hue, the same one meaning as on the PDF. */
.grid {{ position: relative; }}
#feeds {{ position: absolute; inset: 0; pointer-events: none; z-index: 0; overflow: visible; }}
/* A box round a group of steps, the same grouping the printed chart draws: the
   arrows that would otherwise run to each of its rows join the box instead. It
   is drawn under the bars, and an inner box a shade deeper than the one that
   holds it. */
#feeds .box {{ fill: var(--box); stroke: var(--box-edge); stroke-width: 1; opacity: .55; }}
#feeds .box.inner {{ fill: var(--box-in); stroke: var(--box-edge-in); }}
#feeds .line {{ fill: none; stroke: var(--feed); stroke-width: 1; pointer-events: none; }}
#feeds polygon {{ fill: var(--feed); pointer-events: none; }}
/* An invisible wide stroke over each arrow, so the thin line can be pointed at.
   Hovering one arrow lights it and dims the rest: at this density the eye
   cannot follow a single line out of a bundle without it. */
#feeds .hit {{ fill: none; stroke: transparent; stroke-width: 14;
  pointer-events: stroke; cursor: crosshair; }}
#feeds:has(.feed:hover) .line, #feeds:has(.feed:hover) polygon {{ opacity: .12; }}
#feeds .feed:hover .line {{ stroke: var(--trace); stroke-width: 2.4; opacity: 1; }}
#feeds .feed:hover polygon {{ fill: var(--trace); opacity: 1; }}
.bar.lit {{ outline: 2px solid var(--trace); outline-offset: 1.5px; }}
.dia {{ display: block; width: 11px; height: 11px; margin: 0 auto;
  transform: rotate(45deg); border: 1.6px solid currentColor; position: relative;
  z-index: 1; }}
.dia.solid {{ background: currentColor; }}
/* An input on the row of the step that reads it: the diamonds sit in a line
   before the bar, with a short arrow into it. */
.cell {{ overflow: visible; }}
/* The bar keeps its own width rather than filling the column: what is left of
   the column is the room the arrows and the row's tags are drawn in. */
.barwrap {{ position: relative; display: block; width: 14px; }}
.rdwrap {{ position: absolute; right: 100%; top: 0; bottom: 0;
  display: flex; align-items: center; gap: 3px; padding-right: 3px;
  white-space: nowrap; }}
/* The words in front of a block every step feeds, where that block's one
   arrow would be if an arrow from every row were drawable. */
.allsteps {{ font-size: 10px; color: var(--muted); white-space: nowrap;
  flex: none; }}
.dia.rd {{ display: block; width: 9px; height: 9px; margin: 0;
  border-width: 1.5px; cursor: help; flex: none; }}
.rdarrow {{ display: block; width: 12px; height: 1px; background: var(--feed);
  position: relative; flex: none; }}
.rdarrow::after {{ content: ""; position: absolute; right: -1px; top: -2.5px;
  border-left: 5px solid var(--feed); border-top: 3px solid transparent;
  border-bottom: 3px solid transparent; }}
/* Thinner than the row: what the bar leaves is the room the arrows between
   rows are drawn in. */
.bar {{ display: block; height: 10px; border-radius: 3px; border: 1.6px solid currentColor;
  position: relative; z-index: 1; }}
.bar.solid {{ background: currentColor; }}
.tags {{ position: sticky; left: 280px; z-index: 1; }}
/* The critical chain: a red rule beside its steps, where a sentence at
   the foot of the page used to describe it. Red is no category's, so
   the rule can mean only this. */
tr.crit > td.nm {{ box-shadow: inset 3px 0 0 0 #d62828; }}
/* What a row produced and what shaped it: the artifact and figure ids it
   writes, the claims that rest on it, the questions and decisions that bear on
   it. Drawn on the row itself, just past its bar, as small tags. The row carries no bar there, so the ids sit in the chart
   beside their own work and the chart keeps the whole width (GAN-T12). */
.rid {{ font-family: var(--mono); font-size: .66rem; font-weight: 600;
  color: var(--muted); cursor: help; margin-left: 5px; white-space: nowrap; }}
.rid:first-child {{ margin-left: 0; }}
.rid:hover {{ color: var(--ink); }}
.ids {{ position: absolute; left: 100%; top: 0; bottom: 0; z-index: 1;
  display: flex; align-items: center; white-space: nowrap;
  margin-left: 8px; padding: 0 4px; border-radius: 3px;
  background: var(--panel); }}
.btag {{ font-family: var(--mono); font-size: .66rem; font-weight: 600; cursor: help; margin-right: 5px; }}
.btag.settled {{ text-decoration: line-through; opacity: .55; }}
/* A hold the reader has parked: still a hold, so it keeps its chip and is not
   struck through; faded, so it does not read as one of today's. */
.btag.tabled {{ opacity: .45; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 8px 18px; margin-top: 14px; font-size: .74rem;
  color: var(--muted); align-items: center; }}
.sw {{ display: inline-block; width: 15px; height: 9px; border-radius: 2px; border: 1.6px solid currentColor;
  margin-right: 6px; vertical-align: -1px; }}
.sw.solid {{ background: currentColor; }}
.chain {{ margin-top: 14px; color: var(--muted); font-size: .76rem; line-height: 1.5; max-width: 110ch; }}
#pop {{ position: fixed; z-index: 50; max-width: 380px; background: var(--panel); color: var(--ink);
  border: 1px solid var(--rule); border-radius: 8px; padding: 12px 14px;
  box-shadow: 0 10px 34px rgba(0,0,0,.20); pointer-events: none; }}
#pop h3 {{ margin: 0 0 3px; font-size: .9rem; font-weight: 700; text-wrap: balance; }}
/* What a traced arrow joins: the step it leaves, then the step it reaches. */
#pop .feedname {{ color: var(--trace); }}
#pop .feedto {{ font-size: .9rem; font-weight: 700; text-wrap: balance; }}
#pop .feedto span {{ display: block; color: var(--muted); font-size: .68rem;
  font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
  margin: 2px 0 1px; }}
#pop .meta {{ color: var(--muted); font-size: .72rem; margin-bottom: 8px; }}
#pop p {{ margin: 0 0 8px; font-size: .8rem; line-height: 1.5; }}
#pop p.part {{ margin: 0 0 6px; padding-left: 10px; border-left: 2px solid var(--rule); }}
#pop p.part b {{ color: var(--muted); font-weight: 600; }}
#pop dl {{ margin: 0; display: grid; grid-template-columns: auto minmax(0,1fr); gap: 3px 10px; font-size: .75rem; }}
#pop dt {{ color: var(--muted); }}
#pop dd {{ margin: 0; }}
[hidden] {{ display: none !important; }}
</style>"""


def _esc(x: str) -> str:
    return esc(str(x))


def input_stage_of(sched: "Schedule", inp: "Input",
                   stage_of: dict[str, int]) -> int:
    """An input sits one column before the first step that reads it."""
    used = [stage_of[u] for u in inp.used_by if u in stage_of]
    return max(1, min(used) - 1) if used else 1


# A step's panel says five things and no more (GAN-T01): its title, the problem
# it solves, what it takes in, what it does, and what it leaves behind. The
# document may still write the older labels, so they are mapped rather than
# rejected, and `Tools:` folds into the transformation it describes, because
# which tool did which part of the work is part of the transformation and not a
# sixth thing.
STEP_LABEL = {
    "reads": "Input", "input": "Input", "inputs": "Input",
    "does": "Transformation", "transformation": "Transformation",
    "writes": "Output", "output": "Output", "outputs": "Output",
}
STEP_ORDER = ["Input", "Transformation", "Output"]


def step_parts(fields: list[tuple[str, str]]) -> list[list[str]]:
    """The three labelled parts of a step's panel, in their fixed order."""
    merged: dict[str, list[str]] = {}
    for label, text in fields or []:
        key = label.strip().rstrip(":").lower()
        name = STEP_LABEL.get(key)
        if name is None and key == "tools":
            name = "Transformation"
        if name is None:
            continue
        merged.setdefault(name, []).append(without_code(text).strip())
    return [[n, " ".join(merged[n]).strip()] for n in STEP_ORDER if merged.get(n)]


def unmapped_step_fields(fields: list[tuple[str, str]]) -> list[str]:
    """Labels a step wrote that its panel cannot show, so the generator warns
    rather than dropping them silently."""
    out = []
    for label, _ in fields or []:
        key = label.strip().rstrip(":").lower()
        if key != "tools" and key not in STEP_LABEL:
            out.append(label)
    return out


def tools_html(sched: "Schedule", t: "Task") -> str:
    """The tools a step runs, under its name on the page."""
    names = tools_of(sched.fields.get(t.name, []), sched.pinned)
    if not names:
        return ""
    return f'<span class="tools">{_esc(tool_label(names))}</span>'


def write_html(sched: Schedule, project: str, today: dt.date,
               out: str,
               refs: dict | None = None) -> str:
    """The same chart as a page, where a step can say more on hover."""
    stage_of = stages(sched.tasks)
    n_stage = max(stage_of.values())
    weight = blocker_weight(sched)
    held_by = {b.bid: [t.name for t in sched.tasks if b.bid in t.blocked_by]
               for b in sched.blockers}

    detail: dict[str, dict] = {}
    reads_from: dict[str, list[str]] = {}
    feeds_into: dict[str, list[str]] = {}
    for _src, _dst in feeds(sched.tasks)[0]:
        reads_from.setdefault(_dst, []).append(_src)
        feeds_into.setdefault(_src, []).append(_dst)
    for t in sched.tasks:
        rows = [("Runs", t.runs), ("Order", f"stage {stage_of[t.name]} of {n_stage}")]
        if t.after and t.after not in ("\u2014", "-"):
            rows.append(("Waits for", t.after))
        for bid in (t.blocked_by if sched.draw_blockers else []):
            b = sched.blocker(bid)
            if b:
                who = ("withdrawn" if b.withdrawn else "taken care of") \
                    if b.done else \
                    f"{b.runs}" + (f", by {b.end.strftime('%d %b')}"
                                    if b.end else "")
                rows.append(("Held by", f"{bid}: {b.name} ({who})"))
        rows.append(("State", "done" if t.done else
                     ("a bonus; nothing waits on it" if t.optional
                      else "not started")))
        # the same feeds the chart draws, said in words
        if reads_from.get(t.name):
            rows.append(("After", ", ".join(reads_from[t.name])))
        if feeds_into.get(t.name):
            rows.append(("Feeds", ", ".join(feeds_into[t.name])))
        names = tools_of(sched.fields.get(t.name, []), sched.pinned)
        if names:
            rows.append(("Versions", version_label(
                names, artifacts_of(sched.fields.get(t.name, [])),
                sched.versions)))
        detail["t" + t.name] = {
            "title": t.name,
            "kind": "step",
            "meta": re.sub(r"^Output\s+([A-Z])\s*\u2014\s*",
                           "\\1. ", t.section),
            "body": sched.descriptions.get(t.name, ""),
            "parts": step_parts(sched.fields.get(t.name, [])),
            "rows": rows,
        }
    for name in sched.sections:
        steps = [t for t in sched.tasks if t.section == name]
        done_n = sum(1 for t in steps if t.done)
        detail["s" + name] = {
            "parts": [],
            "title": re.sub(r"^Output\s+([A-Z])\s*\u2014\s*", "\\1. ", name),
            "meta": "one of the outputs this project delivers",
            "body": plain(sched.section_notes.get(name, "")),
            "rows": [("Steps", f"{len(steps)}, {done_n} done"),
                     ("Runs on", ", ".join(dict.fromkeys(t.runs for t in steps)))],
        }
    for inp in sched.inputs:
        detail["i" + inp.iid] = {
            "title": f"{inp.iid}: {inp.short}",
            "meta": inp.name,
            "body": sched.descriptions.get(inp.name, ""),
            "parts": [],
            "rows": [("From", inp.source),
                     ("State", f"in hand, {inp.arrived}" if inp.here
                      else inp.state),
                     ("Read by", ", ".join(inp.used_by) or "nothing yet")],
        }
    for b in sched.blockers:
        rows = [("Whose", b.runs),
                ("State", ("withdrawn" if b.withdrawn else "taken care of") if b.done
                 else ("open" + (f", by {b.end.strftime('%d %b')}"
                                 if b.end else "")))]
        rows.append(("Holds", ", ".join(held_by[b.bid]) or
                     "nothing on this chart yet"))
        _h, _d, _c = weight[b.bid]
        if _d:
            rows.append(("Waiting on it", f"{_d} unfinished step"
                         f"{'s' if _d != 1 else ''} downstream; the longest "
                         f"chain through it is {_c} steps"))
        detail["b" + b.bid] = {
            "title": f"{b.bid}: {b.short}",
            "meta": b.name,
            "body": sched.descriptions.get(b.name, ""),
            "parts": [[lab, without_code(txt)]
                      for lab, txt in sched.fields.get(b.name, [])],
            "rows": rows,
        }

    # An id on a row says what it is where it is drawn. Anything the project
    # does not know about stays plain text rather than offering an empty panel.
    for key, ref in (refs or {}).items():
        detail["r" + key] = {
            "title": f"{key}: {ref['title']}" if ref.get("title") else key,
            "meta": ref.get("kind", ""),
            "body": "",
            "parts": [],
            "rows": list(ref.get("rows") or []),
        }

    def id_html(key: str) -> str:
        if "r" + key in detail:
            return f'<span class="rid" data-k="r{_esc(key)}">{_esc(key)}</span>'
        return f'<span class="rid">{_esc(key)}</span>' 

    def tag(bid: str) -> str:
        if not sched.draw_blockers:
            return ""
        b = sched.blocker(bid)
        if b is None:
            return ""
        colour = "var(--settled)" if b.done else runs_color(b.runs)
        cls = "btag settled" if b.done else (
            "btag tabled" if b.tabled else "btag")
        return (f'<span class="{cls}" style="color:{colour}" '
                f'data-k="b{_esc(bid)}">{_esc(bid)}</span>')

    head = [f'<th class="nm">{_esc(project)}</th>',
            '<th class="stage" style="border-left:0"></th>']
    head += [f'<th class="stage">{i + 1}</th>' for i in range(n_stage)]
    body: list[str] = []
    last = None
    for t in sched.tasks:
        if not t.drawn:
            continue
        if t.section != last:
            label = re.sub(r"^Output\s+([A-Z])\s*\u2014\s*", r"\1. ", t.section)
            body.append(f'<tr class="grp" data-k="s{_esc(t.section)}">'
                        f'<td class="nm" colspan="2">{_esc(label)}</td>'
                        f'<td colspan="{n_stage}"></td></tr>')
            last = t.section
        colour = runs_color(t.runs)
        cells = ['<td class="cell tags"></td>']
        # What the row is tied to, drawn on the row past its own bar. Every row
        # carries a bar in one column only, so the rest of it is empty and the
        # ids sit in the chart beside the work they belong to rather than in a
        # column of their own at the edge (GAN-T12).
        tied = "".join(id_html(k) for k in ids_of(
            sched.fields.get(t.name, []), sched.descriptions.get(t.name, "")))
        # The inputs this step reads sit on its own row, each in its own
        # colour, with a short arrow into the bar. Drawn from the given-list
        # across the page, they crossed every row between.
        mine = "".join(
            f'<span class="dia {"solid" if inp.here else ""} rd" '
            f'style="color:{input_colour(sched.inputs, inp.iid)}" '
            f'data-k="i{_esc(inp.iid)}"></span>'
            for inp in sched.inputs if t.name in inp.used_by)
        # A step every step feeds takes no arrows, so the words in front of
        # its block say what reaches it (the reader, 2026-10-17).
        allsteps = (f'<span class="allsteps">{_esc(all_steps_label(t))}</span>'
                    if t.after_all else "")
        for i in range(1, n_stage + 1):
            inner = ""
            if i == stage_of[t.name]:
                cls = "bar solid" if t.done else "bar"
                group = (f'<span class="rdwrap">{allsteps}{mine}'
                         f'<i class="rdarrow"></i></span>') \
                    if (mine or allsteps) else ""
                inner = (f'<span class="barwrap">{group}'
                         f'<span class="{cls}" style="color:{colour}" '
                         f'data-step="{_esc(t.name)}"></span>'
                         + (f'<span class="ids">{tied}</span>' if tied else "")
                         + '</span>')
            cells.append(f'<td class="cell">{inner}</td>')
        # A step held on purpose reads the same here as on the printed chart:
        # faded, tagged with what brings it back, not struck through (GAN-W14).
        # The tag is floated before the ids, so it sits rightmost as it does
        # there (the Hess manager, 2026-10-19: three held rows drew as ordinary
        # ones, with nothing in the page to say so).
        heldtag = ('<span class="heldtag">held'
                   + (f', back at {_esc(t.held)}' if t.held else '')
                   + '</span>') if t.on_hold else ''
        body.append(
            f'<tr class="step{" crit" if t.critical else ""}'
            f'{" held" if t.on_hold else ""}" data-k="t{_esc(t.name)}">'
            f'<td class="nm">{heldtag}'
            f'<span class="runs">{"".join(tag(b) for b in t.blocked_by)}</span><span class="sname">'
            f'{_esc(t.name)}</span>{tools_html(sched, t)}</td>'
            + "".join(cells) + '</tr>')

    key = []
    for b in sorted(sched.blockers,
                    key=lambda x: (x.done, x.tabled, -weight[x.bid][1],
                                   -weight[x.bid][2], x.bid)):
        colour = "var(--settled)" if b.done else runs_color(b.runs)
        down = weight[b.bid][1]
        who = ("withdrawn" if b.withdrawn else "taken care of") if b.done else \
            f"{b.runs}" + (f" \u00b7 by {b.end.strftime('%d %b')}"
                            if b.end else "") \
            + (f" \u00b7 {down} step{'s' if down != 1 else ''} wait"
               if down else "")
        if b.tabled:
            who += " \u00b7 tabled" + (f", back at {b.revisit}"
                                       if b.revisit else "")
        key.append(
            f'<div class="krow{" done" if b.done else ""}'
            f'{" tabled" if b.tabled else ""}" data-k="b{_esc(b.bid)}">'
            f'<span class="kid" style="color:{colour}">{_esc(b.bid)}</span>'
            f'<span><span class="kname">{_esc(b.short)}</span>'
            f'<span class="kwho">{_esc(who)}</span></span></div>')

    # What the project was given, where the reader asked for it: beside the
    # chart rather than in rows of its own at the top of it. The diamond wears
    # the input's colour, which is what ties it to every step that reads it.
    given = []
    for inp in sched.inputs:
        colour = input_colour(sched.inputs, inp.iid)
        held = "".join(tag(b) for b in re.findall(r"\bB\d+\b", inp.state))
        when = inp.arrived if inp.arrived not in ("", "\u2014") else (
            "waiting" if held else "not here yet")
        given.append(
            f'<div class="krow" data-k="i{_esc(inp.iid)}">'
            f'<span><span class="dia {"solid" if inp.here else ""}" '
            f'style="color:{colour}"></span>{held}</span>'
            f'<span><span class="kname">{_esc(inp.short)}</span>'
            f'<span class="kwho">{_esc(inp.source)} \u00b7 {_esc(when)}</span>'
            f'</span></div>')
    legend = "".join(
        f'<span><i class="sw solid" style="color:{c}"></i>{_esc(n)}</span>'
        for n, c in (PALETTE or RUNS_COLOR).items()
        if any(t.runs == n for t in sched.tasks)
        or any(b.runs == n for b in sched.blockers))
    if sched.inputs:
        legend += ('<span><i class="dia solid" style="display:inline-block;'
                   'margin-right:10px;vertical-align:-1px"></i>'
                   'diamond: an input, not work</span>')
    legend += ('<span><i class="sw solid"></i>solid: done</span>'
               '<span><i class="sw"></i>open: not done yet</span>')
    # Only where one is drawn, as on the printed chart: a legend line for a
    # state no row is in sends the reader looking for it (GAN-W14).
    if any(t.on_hold for t in sched.tasks):
        legend += ('<span><i class="sw" style="opacity:.45"></i>'
                   'faded: held on purpose, with what brings it back</span>')
    if sched.draw_blockers:
        legend += ('<span style="font-family:var(--mono)">B# held \u00b7 '
                   '<s style="opacity:.55">B#</s> taken care of or withdrawn</span>')

    # The last column has no column to its right for its rows' tags to run
    # into, so it is widened by what they need. Measured from the tags
    # themselves: a column widened for tags no row has is empty space at the
    # right edge, which is what the reader asked out (2026-10-16).
    want = 0.0
    for t in sched.tasks:
        if not t.drawn or stage_of[t.name] != n_stage:
            continue
        tags = ids_of(sched.fields.get(t.name, []),
                      sched.descriptions.get(t.name, ""))
        if tags:                       # the mono tags, about .63em each, and
            want = max(want, sum(len(k) * 6.7 + 5 for k in tags) + 16)
    last_px = int(min(360.0, 124.0 + max(0.0, want - 58.0)))
    last_col = (f'<style>th.stage:last-of-type, td.cell:last-of-type '
                f'{{ min-width: {last_px}px; }}</style>') if last_px > 124 else ''

    pairs = [list(pair) for pair in feeds(sched.tasks)[0]]
    feeds_json = json.dumps(pairs)
    # The boxes the printed chart draws, and which boxes each step sits in,
    # outermost first. The page draws the same boxes and lets one arrow stand
    # for every feed between a step outside a box and what the box holds
    # (`GAN-F16`), so the two drawings of one schedule say the same thing.
    html_chain = {t.name: list(t.boxes_in(sched.boxes))
                  for t in sched.tasks if t.drawn}
    html_boxes: dict[str, dict] = {}
    for name, chain in html_chain.items():
        for d, b in enumerate(chain):
            html_boxes.setdefault(b, {"name": b, "depth": 0, "members": []})
            html_boxes[b]["members"].append(name)
            html_boxes[b]["depth"] = max(html_boxes[b]["depth"], d)
    boxes_json = json.dumps(list(html_boxes.values()))
    chain_json = json.dumps(html_chain)
    page = HTML_HEAD.format(title=f"{project.replace('_', ' ')} schedule") \
        + last_col + f"""
<div class="wrap">
  <h1>{_esc(project.replace('_', ' '))} : {_esc(sched.heading[:1].lower() + sched.heading[1:])}</h1>
  <p class="lede">Each block is one output this project delivers, and the columns
  are the order of the work, not dates. Hover a section heading for why that
  output exists, or any step{" , any B#" if sched.draw_blockers else ""} for what it is and what
  it waits on.{"" if sched.draw_blockers else (" What the work waits on is in the schedule document rather than on this chart." if sched.blockers else "")}</p>
  <div class="cols" id="cols">
    <button type="button" class="unfold" id="unfold" hidden>Lists</button>
    <aside>
      {f'<details class="card" id="given"><summary>What we were given</summary>{"".join(given)}</details>' if given else ''}
      {f'<details class="card" id="blocking"><summary>What is blocking us</summary>{"".join(key)}</details>' if sched.draw_blockers else ''}
      <button type="button" class="fold" id="fold">Hide these lists</button>
    </aside>
    <main>
      <div class="scroller"><div class="grid"><svg id="feeds" aria-hidden="true"></svg>
      <table><thead><tr>{"".join(head)}</tr></thead>
      <tbody>{"".join(body)}</tbody></table></div></div>
      <div class="legend">{legend}</div>
    </main>
  </div>
</div>
<div id="pop" hidden></div>
<script>
const DETAIL = {json.dumps(detail)};
const pop = document.getElementById('pop');
function show(key, x, y) {{
  const d = DETAIL[key];
  if (!d) return;
  const parts = (d.parts || []).map(r =>
    '<p class="part"><b>' + r[0] + '</b> ' + r[1] + '</p>').join('');
  // A step says five things: its title, the problem it solves, what it takes
  // in, what it does to it, and what it leaves behind. Everything else the
  // reader can want is on the chart itself, so the panel does not repeat it.
  if (d.kind === 'step') {{
    pop.innerHTML = '<h3>' + d.title + '</h3>' +
      (d.body ? '<p class="context">' + d.body + '</p>' : '') + parts;
  }} else {{
    const rows = (d.rows || []).map(r =>
      '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>').join('');
    pop.innerHTML = '<h3>' + d.title + '</h3><div class="meta">' + d.meta +
      '</div>' + (d.body ? '<p>' + d.body + '</p>' : '') + parts +
      '<dl>' + rows + '</dl>';
  }}
  pop.hidden = false;
  const w = pop.offsetWidth, h = pop.offsetHeight;
  let left = x + 16, top = y + 16;
  if (left + w > innerWidth - 8) left = Math.max(8, x - w - 16);
  if (top + h > innerHeight - 8) top = Math.max(8, innerHeight - h - 8);
  pop.style.left = left + 'px';
  pop.style.top = top + 'px';
}}
function keyFor(el) {{
  const t = el.closest('[data-k]');
  return t ? t.dataset.k : null;
}}
// A traced arrow says which two steps it joins, in the same panel every other
// mark uses: the reader asked for the names where the highlight is, not a
// second place to look.
function showFeed(g, x, y) {{
  pop.innerHTML = '<h3 class="feedname">' + g.dataset.from + '</h3>' +
    '<div class="feedto"><span>feeds</span>' + g.dataset.to + '</div>';
  pop.hidden = false;
  const w = pop.offsetWidth, h = pop.offsetHeight;
  let left = x + 16, top = y + 16;
  if (left + w > innerWidth - 8) left = Math.max(8, x - w - 16);
  if (top + h > innerHeight - 8) top = Math.max(8, innerHeight - h - 8);
  pop.style.left = left + 'px';
  pop.style.top = top + 'px';
}}
function feedAt(el) {{
  return el && el.closest ? el.closest('.feed') : null;
}}
addEventListener('pointermove', e => {{
  const f = feedAt(e.target);
  if (f) {{ showFeed(f, e.clientX, e.clientY); return; }}
  const k = keyFor(e.target);
  if (k) show(k, e.clientX, e.clientY); else pop.hidden = true;
}});
addEventListener('pointerdown', e => {{
  const f = feedAt(e.target);
  if (f) {{ showFeed(f, e.clientX, e.clientY); return; }}
  const k = keyFor(e.target);
  if (k) show(k, e.clientX, e.clientY); else pop.hidden = true;
}});
addEventListener('scroll', () => {{ pop.hidden = true; }}, true);

// The feed arrows. The pairs are the document's own `After` column; the
// geometry is measured from the rendered bars, so the drawing cannot drift
// from the table it sits on.
const FEEDS = {feeds_json};
// The boxes of the printed chart, and the boxes each step sits in, outermost
// first. A box is drawn round what it holds and a feed that crosses its edge
// joins the box itself (GAN-F16, GAN-F18).
const BOXES = {boxes_json};
const CHAIN = {chain_json};
const svg = document.getElementById('feeds');
const SVGNS = 'http://www.w3.org/2000/svg';
function drawFeeds() {{
  const grid = svg.parentElement;
  const box = grid.getBoundingClientRect();
  svg.setAttribute('width', grid.scrollWidth);
  svg.setAttribute('height', grid.scrollHeight);
  svg.setAttribute('viewBox', '0 0 ' + grid.scrollWidth + ' ' + grid.scrollHeight);
  while (svg.firstChild) svg.removeChild(svg.firstChild);
  // The span of one step, measured from the column headings themselves, which
  // is how far an arrow may climb or drop before it runs level (GAN-A16). The
  // widest heading, because a column holding nothing can be narrower than the
  // rest and would shorten every arrow's turn.
  let stepSpan = 0;
  for (const th of grid.querySelectorAll('th.stage')) {{
    stepSpan = Math.max(stepSpan, th.getBoundingClientRect().width);
  }}
  if (!(stepSpan > 1)) stepSpan = Infinity;   // no headings: fall back to the whole run
  const at = {{}};
  for (const bar of grid.querySelectorAll('[data-step]')) {{
    const r = bar.getBoundingClientRect();
    at[bar.dataset.step] = {{
      x1: r.left - box.left, x2: r.right - box.left,
      y: r.top - box.top + r.height / 2,
      top: r.top - box.top, bot: r.bottom - box.top,
    }};
  }}
  // Each box round the marks it holds, just big enough, with an inner box a
  // shade deeper and drawn after the box that holds it (GAN-F18).
  const boxAt = {{}};
  for (const bx of BOXES) {{
    const ms = bx.members.map(n => at[n]).filter(Boolean);
    if (!ms.length) continue;
    const pad = bx.depth ? 5 : 9;
    const r = {{
      x1: Math.min(...ms.map(m => m.x1)) - pad,
      x2: Math.max(...ms.map(m => m.x2)) + pad,
      top: Math.min(...ms.map(m => m.top)) - pad,
      bot: Math.max(...ms.map(m => m.bot)) + pad,
    }};
    r.y = (r.top + r.bot) / 2;
    boxAt[bx.name] = r;
  }}
  for (const bx of [...BOXES].sort((u, v) => u.depth - v.depth)) {{
    const r = boxAt[bx.name];
    if (!r) continue;
    const rect = document.createElementNS(SVGNS, 'rect');
    rect.setAttribute('class', bx.depth ? 'box inner' : 'box');
    rect.setAttribute('x', r.x1); rect.setAttribute('y', r.top);
    rect.setAttribute('width', r.x2 - r.x1);
    rect.setAttribute('height', r.bot - r.top);
    rect.setAttribute('rx', 7);
    svg.appendChild(rect);
  }}
  // Which box a feed crosses: the innermost box of one end that the other end
  // is outside of. One arrow then stands for every feed between that step and
  // that box, because what the step outside deals with is the whole of what
  // the box holds (GAN-F16).
  function crossed(u, v) {{
    const cu = CHAIN[u] || [], cv = CHAIN[v] || [];
    let i = 0;
    while (i < Math.min(cu.length, cv.length) && cu[i] === cv[i]) i++;
    return (cu.length > i && boxAt[cu[i]]) ? cu[i] : null;
  }}
  const drawnFeeds = new Set();
  for (const [from, to] of FEEDS) {{
    const bs = crossed(from, to), bd = crossed(to, from);
    const fromKey = bs || from, toKey = bd || to;
    const key = fromKey + '\u0000' + toKey;
    if (drawnFeeds.has(key)) continue;
    drawnFeeds.add(key);
    const a = bs ? boxAt[bs] : at[from], b = bd ? boxAt[bd] : at[to];
    if (!a || !b) continue;
    const g = document.createElementNS(SVGNS, 'g');
    g.setAttribute('class', 'feed');
    g.dataset.from = fromKey; g.dataset.to = toKey;
    g.setAttribute('aria-label', fromKey + ' feeds ' + toKey);
    const p = document.createElementNS(SVGNS, 'path');
    p.setAttribute('class', 'line');
    const head = document.createElementNS(SVGNS, 'polygon');
    const x1 = a.x2, x2 = b.x1 - 4.5;
    if (x2 > x1) {{
      // All of the climb or the drop inside the span of one step, then a level
      // run into the target, as the printed chart draws it (GAN-A16). Arrows
      // still changing height in the middle of the chart cross every other
      // arrow crossing the same ground.
      const span = Math.max(1, Math.min(stepSpan, x2 - x1));
      const k = span * 0.45, xt = x1 + span;
      p.setAttribute('d', 'M ' + x1 + ' ' + a.y + ' C ' + (x1 + k) + ' ' + a.y +
                     ', ' + (xt - k) + ' ' + b.y + ', ' + xt + ' ' + b.y +
                     ' L ' + x2 + ' ' + b.y);
      head.setAttribute('points', (x2 + 4.5) + ',' + b.y + ' ' + x2 + ',' +
                        (b.y - 2.8) + ' ' + x2 + ',' + (b.y + 2.8));
    }} else {{
      // A feed that runs backwards: whoever reads it does not wait for it.
      // It joins the top or the bottom of each block, whichever faces the
      // other, so that it is told apart from the forward arrows, which all
      // enter a block from the left.
      const xs = (a.x1 + a.x2) / 2, xd = (b.x1 + b.x2) / 2;
      const sameRow = Math.abs(b.y - a.y) < 1;
      const up = b.y < a.y;
      // Both ends take an edge, never a side. Two blocks on one row both use
      // their bottom, and the curve dips under the row between them.
      const y0 = (sameRow || !up) ? a.bot : a.top;
      const edge = (sameRow || up) ? b.bot : b.top;
      const y1 = (sameRow || up) ? edge + 4.5 : edge - 4.5;
      const mid = sameRow ? y0 + 17 : (y0 + y1) / 2;
      p.setAttribute('d', 'M ' + xs + ' ' + y0 + ' C ' + xs + ' ' + mid +
                     ', ' + xd + ' ' + mid + ', ' + xd + ' ' + y1);
      p.setAttribute('opacity', '0.68');
      head.setAttribute('points', xd + ',' + edge + ' ' + (xd - 2.8) + ',' +
                        y1 + ' ' + (xd + 2.8) + ',' + y1);
      head.setAttribute('opacity', '0.68');
    }}
    // the wide invisible stroke that catches the pointer, under the line
    const hit = document.createElementNS(SVGNS, 'path');
    hit.setAttribute('class', 'hit');
    hit.setAttribute('d', p.getAttribute('d'));
    g.appendChild(hit);
    g.appendChild(p);
    g.appendChild(head);
    svg.appendChild(g);
  }}
}}
// Tracing an arrow lights the two steps it joins as well as the line itself,
// so a reader following it out of a bundle sees where it lands.
function lit(g, on) {{
  // A box's name stands for every step inside it, so tracing an arrow that
  // joins a box lights what the box holds rather than nothing at all.
  const names = [];
  for (const nm of [g.dataset.from, g.dataset.to]) {{
    const bx = BOXES.find(b => b.name === nm);
    if (bx) names.push(...bx.members); else names.push(nm);
  }}
  for (const nm of names) {{
    const bar = svg.parentElement.querySelector(
      '[data-step="' + (window.CSS && CSS.escape ? CSS.escape(nm) : nm) + '"]');
    if (bar) bar.classList.toggle('lit', on);
  }}
}}
svg.addEventListener('pointerover', e => {{
  const g = e.target.closest('.feed');
  if (g) lit(g, true);
}});
svg.addEventListener('pointerout', e => {{
  const g = e.target.closest('.feed');
  if (g) lit(g, false);
}});
drawFeeds();
addEventListener('resize', drawFeeds);

// The lists fold so the chart can have the width. Folding moves the grid, and
// the arrows are measured from the rendered bars, so each change redraws them.
const cols = document.getElementById('cols');
const foldBtn = document.getElementById('fold');
const unfoldBtn = document.getElementById('unfold');
function setFolded(on) {{
  cols.classList.toggle('folded', on);
  unfoldBtn.hidden = !on;
  try {{ localStorage.setItem('gantt.lists.folded', on ? '1' : '0'); }} catch (e) {{}}
  drawFeeds();
}}
foldBtn.addEventListener('click', () => setFolded(true));
unfoldBtn.addEventListener('click', () => setFolded(false));
// A list folded on its own moves the column's height, not the grid, but the
// arrows are cheap to redraw and a stale one is a wrong picture. Both lists
// start closed, because the chart is what the reader opened the page for (the
// reader, 2026-10-17), and each remembers being opened.
for (const d of document.querySelectorAll('details.card')) {{
  if (d.id) {{
    try {{
      if (localStorage.getItem('gantt.card.' + d.id) === '1') d.open = true;
    }} catch (e) {{}}
    d.addEventListener('toggle', () => {{
      try {{ localStorage.setItem('gantt.card.' + d.id, d.open ? '1' : '0'); }}
      catch (e) {{}}
    }});
  }}
  d.addEventListener('toggle', drawFeeds);
}}
try {{
  if (localStorage.getItem('gantt.lists.folded') === '1') setFolded(true);
}} catch (e) {{}}
if (document.fonts && document.fonts.ready) document.fonts.ready.then(drawFeeds);
</script>
"""
    pathlib.Path(out).write_text(page, encoding="utf-8")
    return out


def schedule_path(ws: str, schedule: str | None = None) -> str:
    """The schedule document: the one named, else its own folder where a project
    manager keeps it, else `docs/` where a project kept it before one existed
    (D-241). The chart is written beside whichever file this returns.

    `schedule` is for a project whose manager keeps the schedule outside the
    analysis tree, which is every project with one folder per agent: there the
    schedule is the manager's `output/SCHEDULE.yaml` and the analysis tree is the
    analysis agent's `output/`, so no one folder holds both."""
    if schedule:
        if not os.path.exists(schedule):
            raise SystemExit(f"schedule_gantt: no schedule document at {schedule}")
        return os.path.abspath(schedule)
    for folder in ("schedule", "docs"):
        for name in ("SCHEDULE.yaml", "SCHEDULE.yml", "SCHEDULE.md"):
            p_ = os.path.join(ws, folder, name)
            if os.path.exists(p_):
                return p_
    return os.path.join(ws, "docs", "SCHEDULE.md")


def project_name_of(ws: str) -> str:
    """The project's name, from the workspace's place inside it.

    A project holds its analysis tree in `workspace/`, or, with one folder per
    agent, in `analysis/output/`; either way the project's own directory is the
    one holding `contract.lock.yaml`, and its name is the chart's title."""
    ws = os.path.abspath(ws)
    here = ws
    for _ in range(3):
        parent = os.path.dirname(here)
        if os.path.exists(os.path.join(parent, "contract.lock.yaml")):
            return os.path.basename(parent)
        here = parent
    return os.path.basename(os.path.dirname(ws)) if os.path.basename(ws) in (
        "workspace", "output") else os.path.basename(ws)


def due(ws: str, year: int, schedule: str | None = None) -> list[str]:
    """What this schedule says has come due, without drawing anything.

    A hold the reader parked, a question he tabled and a step held on purpose
    each name what brings them back, and the step they name is reached at a
    moment when nobody is editing the schedule: the chart that would warn is
    rebuilt when a manager edits it, which is exactly what is not happening
    (the Hess manager, 2026-10-17; D-281). This is the same comparison the
    chart warns by, with no page written, so something periodic can run it.
    """
    doc_path = schedule_path(ws, schedule)
    sched = (parse_schedule_yaml(doc_path, year)
             if doc_path.endswith((".yaml", ".yml"))
             else parse_schedule(doc_path, year))
    questions = read_questions(ws)
    step_names = {t.name for t in sched.tasks}
    done_names = {t.name for t in sched.tasks if t.done}
    out = []
    for b in sched.blockers:
        if b.tabled and b.waits_for_step(step_names) and b.revisit in done_names:
            out.append(f"hold {b.bid} ({b.short}) was tabled until "
                       f"{b.revisit!r}, which is done")
    for q in questions:
        if q.waits_for_step(step_names) and q.revisit in done_names:
            out.append(f"question {q.qid} ({q.short}) was tabled until "
                       f"{q.revisit!r}, which is done")
    for t in sched.tasks:
        if t.on_hold and t.held_step(step_names) and t.held in done_names:
            out.append(f"step {t.name!r} was held until {t.held!r}, "
                       f"which is done")
    return out


def build(ws: str, out: str, year: int, today: dt.date,
          html_out: str | None = None, project_name: str | None = None,
          schedule: str | None = None) -> str:
    doc_path = schedule_path(ws, schedule)
    sched = (parse_schedule_yaml(doc_path, year)
             if doc_path.endswith((".yaml", ".yml"))
             else parse_schedule(doc_path, year))
    sched.versions = tool_versions(ws)
    # The programs the project pins; a name outside this set is the language or
    # one of its libraries and stays off the chart's rows.
    sched.pinned = {k.lower() for k in sched.versions.get("lock", {})}
    questions = read_questions(ws)
    project = project_name or sched.project or project_name_of(ws)
    if project == "project":
        print("warning: the chart's title would read \"project\"; the directory "
              "above the workspace carries no project name here, so pass "
              "--project <name>", file=sys.stderr)

    # Every artifact the project has produced belongs to a step. One that no
    # step names is a row the schedule is missing, which is GAN-K04 made
    # checkable rather than remembered.
    named = set()
    for t in sched.tasks:
        named.update(ids_of(sched.fields.get(t.name, []),
                            sched.descriptions.get(t.name, "")))
    art_dir = os.path.join(ws, "artifacts")
    if os.path.isdir(art_dir):
        orphan = [a for a in artifact_dir_ids(art_dir) if a not in named]
        if orphan:
            print("warning: the project has artifacts that no step on the "
                  "chart names, so each is a row the schedule is missing: "
                  + ", ".join(sorted(set(orphan))), file=sys.stderr)

    seen, twice = set(), []
    for r in list(sched.tasks) + list(sched.blockers) + list(sched.inputs):
        nm = getattr(r, "name", "")
        if nm in seen:
            twice.append(nm)
        seen.add(nm)
    if twice:
        print("warning: two rows share one name, so their descriptions and "
              "parts are merged into one: " + "; ".join(sorted(set(twice))),
              file=sys.stderr)

    missing = [r.name for r in list(sched.tasks) + list(sched.blockers)
               if r.name not in sched.descriptions]
    if missing:
        print("warning: no description in SCHEDULE.md for: "
              + "; ".join(missing), file=sys.stderr)

    # A step's panel is fixed at five parts (GAN-T01). A missing part is a gap
    # in the schedule document, and a label the panel cannot show would be
    # dropped without a word, so both are named here.
    incomplete, stray = [], []
    for t in sched.tasks:
        got = {n for n, _ in step_parts(sched.fields.get(t.name, []))}
        short = [n for n in STEP_ORDER if n not in got]
        if short:
            incomplete.append(f"{t.name} (no {', no '.join(n.lower() for n in short)})")
        extra = unmapped_step_fields(sched.fields.get(t.name, []))
        if extra:
            stray.append(f"{t.name}: {', '.join(sorted(set(extra)))}")
    if incomplete:
        print("warning: a step's panel says its context, input, transformation "
              "and output; these are short: " + "; ".join(incomplete),
              file=sys.stderr)
    if stray:
        print("warning: a label the step panel does not show, so it is left "
              "off the chart: " + "; ".join(stray), file=sys.stderr)

    # A question can be open in QUESTIONS.md and invisible on the chart, which
    # is how the cancer-testis calling rule held a step for a day unseen
    # (2026-10-15). Every open question must have a blocker naming it.
    _, unresolved = feeds(sched.tasks)
    if unresolved:
        print("warning: `After` names a step that does not exist, so no feed "
              "arrow is drawn into it: "
              + "; ".join(f"{t} <- {n!r}" for t, n in unresolved),
              file=sys.stderr)

    named = " ".join(b.name for b in sched.blockers)
    step_names = {t.name for t in sched.tasks}
    done_names = {t.name for t in sched.tasks if t.done}

    for line in chain_faults(sched):
        print("warning: " + line, file=sys.stderr)

    # The counts panel is gone at the reader's word, so the line the document
    # wrote under it has nowhere to be drawn. Said rather than dropped: a field
    # that reaches no part of the output is the silence this tool has been
    # caught in twice (2026-10-16).
    if sched.counts_note.strip():
        print("warning: `counts_note` is no longer drawn: the panel of counts "
              "it annotated is off the chart. Move the line into a `prose` "
              "section, where the whole document is carried, or delete it.",
              file=sys.stderr)

    # `practice` is read into the schedule and drawn nowhere, which is the same
    # silence as `counts_note`: the paragraph about how the chart is used has not
    # reached a page since the document became YAML, and a sentence added to it
    # was lost without a word (2026-10-18).
    if getattr(sched, "practice", "").strip():
        print("warning: `practice` is not drawn on the chart, and neither is a `prose` "
              "section: both are read, and only a step's or a blocker's own prose reaches "
              "the page. Put the sentence in the row it belongs to, or in the document "
              "that owns it, rather than here.", file=sys.stderr)
    if getattr(sched, "prose", None):
        print("warning: " + str(len(sched.prose)) + " `prose` section(s) are read for the "
              "off-chart check and drawn nowhere, so text kept only there is invisible. "
              "The same is true of `practice` (2026-10-18).", file=sys.stderr)

    # A row the document keeps off the chart has to say so where a reader
    # looks for what is missing, or the chart is quietly short of a step.
    off = [t.name for t in sched.tasks if not t.drawn]
    said = " ".join(b.get("body", "") + " " + b.get("heading", "")
                    for b in (getattr(sched, "prose", None) or []))
    silent = [n for n in off if n not in said]
    if silent:
        print("warning: kept off the chart by `drawn: false` and named in no "
              "prose section, so the absence reads as an omission rather than "
              "a decision (GAN-K03): " + ", ".join(silent), file=sys.stderr)
    unshown = [q.qid for q in questions
               if not q.tabled
               and not re.search(rf"\b{re.escape(q.qid)}\b", named)]
    if unshown:
        print("warning: open and on no blocker, so it will not appear on the "
              "chart: " + ", ".join(unshown), file=sys.stderr)
    due = [f"{q.qid} (at {q.revisit!r})" for q in questions
           if q.waits_for_step(step_names) and q.revisit in done_names]
    if due:
        print("warning: tabled until a step that has now been reached, so it "
              "is due: " + "; ".join(due), file=sys.stderr)
    nowhere = [f"{q.qid} (-> {q.revisit!r})" for q in questions
               if q.revisit and q.revisit not in step_names
               and not re.fullmatch(r"later|\d{4}-\d{2}-\d{2}|\d{1,2} [A-Za-z]{3}",
                                    q.revisit)]
    if nowhere:
        print("warning: tabled until something that is not a step on the chart "
              "and not a date, so nothing will ever bring it back: "
              + "; ".join(nowhere), file=sys.stderr)
    # The same two holes, for a hold the reader has parked. A tabled blocker
    # is off the head of the list until its trigger arrives, so a trigger that
    # has arrived, or one that nothing can ever satisfy, leaves a hold parked
    # for good (the Hess manager, 2026-10-17).
    b_due = [f"{b.bid} ({b.short}, at {b.revisit!r})" for b in sched.blockers
             if b.tabled and b.waits_for_step(step_names)
             and b.revisit in done_names]
    if b_due:
        print("warning: tabled until a step that has now been reached, so this "
              "hold is due again: " + "; ".join(b_due), file=sys.stderr)
    b_nowhere = [f"{b.bid} ({b.short})" for b in sched.blockers
                 if b.tabled and not b.revisit]
    b_nowhere += [f"{b.bid} ({b.short} -> {b.revisit!r})"
                  for b in sched.blockers
                  if b.tabled and b.revisit and b.revisit not in step_names
                  and not re.fullmatch(
                      r"later|\d{4}-\d{2}-\d{2}|\d{1,2} [A-Za-z]{3}",
                      b.revisit)]
    if b_nowhere:
        print("warning: tabled with no `revisit` the chart can act on, so "
              "nothing brings this hold back: give it a date, a step on the "
              "chart, or `later`: " + "; ".join(b_nowhere), file=sys.stderr)
    # The same two holes one level up, for a step the project has put off on
    # purpose (GAN-W15). A held step is drawn faded rather than as the next
    # thing ready to start, so a hold with nothing to bring it back is a step
    # that quietly leaves the work.
    t_due = [f"{t.name!r} (at {t.held!r})" for t in sched.tasks
             if t.on_hold and t.held_step(step_names) and t.held in done_names]
    if t_due:
        print("warning: held until a step that has now been reached, so this "
              "step is due to start: " + "; ".join(t_due), file=sys.stderr)
    t_nowhere = [f"{t.name!r}" for t in sched.tasks if t.on_hold and not t.held]
    t_nowhere += [f"{t.name!r} (-> {t.held!r})" for t in sched.tasks
                  if t.on_hold and t.held and t.held not in step_names
                  and not re.fullmatch(
                      r"later|\d{4}-\d{2}-\d{2}|\d{1,2} [A-Za-z]{3}", t.held)]
    if t_nowhere:
        print("warning: held with no `held` the chart can act on, so nothing "
              "brings this step back: give it a date, a step on the chart, or "
              "`later`: " + "; ".join(t_nowhere), file=sys.stderr)

    html_out = html_out or os.path.splitext(out)[0] + ".html"
    write_html(sched, project, today, html_out,
               references(ws, questions))

    # The RAFT page is not in the PDF: the reader asked for it out, and the run
    # it described is now nine named steps on the chart, each with its own
    # entry. Its content stays in SCHEDULE.md, and page_raft still builds it
    # for anyone who wants that sheet back.
    # Every page is as wide as the chart needs, so the document does not change
    # size as the reader scrolls through it.
    chart = page_gantt(sched, project, today)
    pages = [chart]
    pages += pages_descriptions(sched, today, chart.w)
    pages += page_holds(questions, sched, today, chart.w)

    import cairosvg
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for i, page in enumerate(pages):
            part = os.path.join(tmp, f"p{i:02d}.pdf")
            cairosvg.svg2pdf(bytestring=page.svg().encode("utf-8"),
                             write_to=part)
            parts.append(part)
        if len(parts) == 1:
            os.replace(parts[0], out)
        else:
            subprocess.run(["gs", "-dBATCH", "-dNOPAUSE", "-q",
                            "-sDEVICE=pdfwrite", f"-sOutputFile={out}"] + parts,
                           check=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("workspace",
                    help="the project's analysis tree: its claims/, artifacts/, "
                         "figures/ and docs/QUESTIONS.md. In a project with one "
                         "folder per agent that is the analysis agent's output/")
    ap.add_argument("--schedule", default=None,
                    help="the schedule document, where the manager keeps it "
                         "outside the analysis tree (project_manager/output/"
                         "SCHEDULE.yaml); the chart is written beside it")
    ap.add_argument("-o", "--out", default=None,
                    help="output PDF (default: beside the schedule document)")
    ap.add_argument("--project", default=None,
                    help="the project's name for the chart's title; by default "
                         "the directory above the workspace, which is literally "
                         "'project' in a project manager's mounts")
    ap.add_argument("--html", default=None,
                    help="also write the page a reader can hover, which carries "
                         "each row's description and what it waits on")
    ap.add_argument("--year", type=int, default=None,
                    help="year the schedule's day-month dates fall in")
    ap.add_argument("--due", action="store_true",
                    help="print what this schedule says has come due (a hold, "
                         "a question or a step held until a step that is now "
                         "done) and write no chart")
    args = ap.parse_args(argv)

    ws = os.path.abspath(args.workspace)
    if args.due:
        for line in due(ws, args.year or dt.date.today().year, args.schedule):
            print(line)
        return
    out = args.out or os.path.join(
        os.path.dirname(schedule_path(ws, args.schedule)), "SCHEDULE_GANTT.pdf")
    today = dt.date.today()
    path = build(ws, out, args.year or today.year, today, args.html,
                 args.project, args.schedule)
    print(path)
    if args.html:
        print(args.html)


if __name__ == "__main__":
    main()
