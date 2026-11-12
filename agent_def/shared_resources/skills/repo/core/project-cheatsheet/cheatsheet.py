#!/usr/bin/env python3
"""Render a project's cheatsheet to one narrow PDF the reader keeps open.

    python3 /skills/core/project-cheatsheet/cheatsheet.py <cheatsheet dir>
    python3 /skills/core/project-cheatsheet/cheatsheet.py --init <cheatsheet dir>
    python3 /skills/core/project-cheatsheet/cheatsheet.py --check <cheatsheet dir>

The folder holds two Markdown sources and the pictures they name:

    cheatsheet/
    |-- what_the_project_is.md     name, pictures, summary, quick reference,
    |                              key concepts and workflow
    |-- where_the_work_stands.md   recent work, next steps
    |-- images/                    the pictures the first file names
    `-- PROJECT_CHEATSHEET.pdf     generated; the one file the reader opens

The page is 500 px wide, which is the narrowest a Chrome window goes, and one
page however long it runs, so the reader scrolls rather than turning pages.
Text is wrapped with the same font engine that draws it, cairo, so a line that
fits here fits in the PDF.

The output path never changes: PROJECT_CHEATSHEET.pdf beside the sources.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import io
import os
import pathlib
import re
import sys
import xml.sax.saxutils as saxutils
import zoneinfo

# ------------------------------------------------------------------ the page

PAGE_W = 500.0
MARGIN_X = 18.0
COL = PAGE_W - 2 * MARGIN_X
MARGIN_TOP = 20.0
MARGIN_BOTTOM = 22.0

SANS = "DejaVu Sans"
MONO = "DejaVu Sans Mono"

INK = "#1c1b19"
DIM = "#6e6b66"
RULE = "#d7d3cc"
ACCENT = "#1a5fb4"
CODE_INK = "#23428a"
CODE_BG = "#f0eee9"
PAPER = "#ffffff"

TITLE_SIZE = 17.0
SUBTITLE_SIZE = 9.6
STAMP_SIZE = 8.0
SECTION_SIZE = 12.0
SUBHEAD_SIZE = 10.2
BODY_SIZE = 9.6
MONO_SIZE = 8.8
CAPTION_SIZE = 7.4
CODE_PAD = 1.8      # the tint behind a code span, each side of its text

LINE = 1.34          # line height, as a multiple of the font size
PARA_GAP = 5.0
BULLET_GAP = 2.6
SECTION_GAP_ABOVE = 11.0      # above the hairline that opens a section
SECTION_GAP_UNDER_RULE = 15.0  # that hairline to the heading's baseline
SECTION_GAP_BELOW = 6.0
INDENT = 11.0
IMAGE_H = 82.0

# The five sections, in the order the reader reads them, and which file writes
# each. The headings are fixed: a cheatsheet whose sections move is one the
# reader has to search rather than glance at.
STABLE_FILE = "what_the_project_is.md"
CURRENT_FILE = "where_the_work_stands.md"
PDF_NAME = "PROJECT_CHEATSHEET.pdf"

STABLE_SECTIONS = ["Project summary", "Quick reference", "Key concepts and workflow"]
CURRENT_SECTIONS = ["Recent work", "Next steps"]

# What keeps the document from growing without end. Each is the number of
# top-level bullets the section may carry.
CAP_RECENT = 8
CAP_NEXT = 6
CAP_HEIGHT = 3200.0
SUMMARY_WORDS = 90

EASTERN = zoneinfo.ZoneInfo("America/New_York")


class Refused(Exception):
    """The sources say something the generator will not draw."""


# ------------------------------------------------------------- text measuring

_measure_ctx = None


def _ctx():
    global _measure_ctx
    if _measure_ctx is None:
        import cairocffi
        surface = cairocffi.PDFSurface(io.BytesIO(), 10, 10)
        _measure_ctx = (cairocffi, cairocffi.Context(surface))
    return _measure_ctx


def text_width(s: str, size: float, family: str = SANS,
               bold: bool = False, italic: bool = False) -> float:
    """The advance cairo gives this string, which is what cairosvg will draw."""
    if not s:
        return 0.0
    cairocffi, ctx = _ctx()
    ctx.select_font_face(
        family,
        cairocffi.FONT_SLANT_ITALIC if italic else cairocffi.FONT_SLANT_NORMAL,
        cairocffi.FONT_WEIGHT_BOLD if bold else cairocffi.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    return ctx.text_extents(s)[4]


# ------------------------------------------------------- inline Markdown runs

# A run is (text, style). The styles are the only ones the page draws.
BODY, BOLD, ITALIC, CODE, LINK = "body", "bold", "italic", "code", "link"

_INLINE = re.compile(
    r"(?P<code>`[^`]+`)"
    r"|(?P<link>\[[^\]]+\]\([^)\s]+\))"
    r"|(?P<bold>\*\*[^*]+\*\*)"
    r"|(?P<italic>(?<![*\w])\*[^*\n]+\*(?!\*))")


def inline_runs(s: str) -> list[tuple[str, str]]:
    """Split one line of Markdown into styled runs."""
    runs: list[tuple[str, str]] = []
    pos = 0
    for m in _INLINE.finditer(s):
        if m.start() > pos:
            runs.append((s[pos:m.start()], BODY))
        if m.lastgroup == "code":
            runs.append((m.group()[1:-1], CODE))
        elif m.lastgroup == "link":
            text, url = re.match(r"\[([^\]]+)\]\(([^)\s]+)\)", m.group()).groups()
            runs.append((text, LINK))
            runs.append((" ", BODY))
            runs.append((url, CODE))
        elif m.lastgroup == "bold":
            runs.append((m.group()[2:-2], BOLD))
        else:
            runs.append((m.group()[1:-1], ITALIC))
        pos = m.end()
    if pos < len(s):
        runs.append((s[pos:], BODY))
    return [(t.replace("\\*", "*"), st) for t, st in runs if t]


def run_font(style: str, size: float) -> tuple[str, float, bool, bool, str]:
    """family, size, bold, italic, colour for one run style."""
    if style == CODE:
        return MONO, size * 0.92, False, False, CODE_INK
    if style == BOLD:
        return SANS, size, True, False, INK
    if style == ITALIC:
        return SANS, size, False, True, INK
    if style == LINK:
        return SANS, size, False, False, ACCENT
    return SANS, size, False, False, INK


def tokenize(runs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Words and single spaces, each carrying its style."""
    out: list[tuple[str, str]] = []
    for text, style in runs:
        for piece in re.split(r"(\s+)", text):
            if not piece:
                continue
            out.append((" " if piece.isspace() else piece, style))
    return out


def _tok_metrics(style: str, size: float):
    family, fsize, bold, italic, _ = run_font(style, size)
    return fsize, family, bold, italic


def wrap_tokens(tokens: list[tuple[str, str]], size: float,
                limit: float) -> list[list[tuple[str, str]]]:
    """Greedy wrap, breaking a token too long for a line of its own."""
    lines: list[list[tuple[str, str]]] = []
    cur: list[tuple[str, str]] = []
    used = 0.0

    def drop_trailing_space():
        nonlocal used
        while cur and cur[-1][0] == " ":
            fsize, family, bold, italic = _tok_metrics(cur[-1][1], size)
            used -= text_width(" ", fsize, family, bold, italic)
            cur.pop()

    for token, style in tokens:
        fsize, family, bold, italic = _tok_metrics(style, size)
        width = text_width(token, fsize, family, bold, italic)
        if style == CODE:
            # The tint reaches past the text on both sides, and a code span
            # measured without it runs over the right margin.
            width += 2 * CODE_PAD
        if token == " ":
            if cur:
                cur.append((token, style))
                used += width
            continue
        if cur and used + width > limit:
            drop_trailing_space()
            lines.append(cur)
            cur, used = [], 0.0
        while width > limit - used and len(token) > 1:
            cut = len(token)
            while cut > 1 and text_width(token[:cut], fsize, family, bold,
                                         italic) > limit - used:
                cut -= 1
            if cut <= 1 and cur:
                drop_trailing_space()
                lines.append(cur)
                cur, used = [], 0.0
                continue
            cur.append((token[:cut], style))
            lines.append(cur)
            cur, used = [], 0.0
            token = token[cut:]
            width = text_width(token, fsize, family, bold, italic)
        if token:
            cur.append((token, style))
            used += width
    if cur:
        drop_trailing_space()
        lines.append(cur)
    return lines or [[]]


# ------------------------------------------------------------- block Markdown

class Block:
    def __init__(self, kind: str, **kw):
        self.kind = kind
        self.__dict__.update(kw)

    def __repr__(self):
        return f"Block({self.kind}, {self.__dict__})"


_BULLET = re.compile(r"^(?P<indent>\s*)(?P<marker>[-*]|\d+[.)])\s+(?P<text>.*)$")


def parse_blocks(text: str) -> list[Block]:
    """Headings, paragraphs, bullets, fenced code and pictures."""
    blocks: list[Block] = []
    lines = text.split("\n")
    i = 0
    para: list[str] = []

    def flush():
        nonlocal para
        if para:
            blocks.append(Block("para", text=" ".join(s.strip() for s in para)))
            para = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            flush()
            i += 1
            body: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i].rstrip())
                i += 1
            i += 1
            while body and not body[0].strip():
                body.pop(0)
            while body and not body[-1].strip():
                body.pop()
            dedent = min((len(b) - len(b.lstrip()) for b in body if b.strip()),
                         default=0)
            blocks.append(Block("code", lines=[b[dedent:] for b in body]))
            continue
        if not stripped:
            flush()
            i += 1
            continue
        m = re.match(r"^(#{2,4})\s+(.*)$", stripped)
        if m:
            flush()
            blocks.append(Block("heading", level=len(m.group(1)),
                                text=m.group(2).strip()))
            i += 1
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", stripped)
        if m:
            flush()
            blocks.append(Block("image", caption=m.group(1), file=m.group(2)))
            i += 1
            continue
        m = _BULLET.match(line)
        if m:
            flush()
            depth = min(len(m.group("indent")) // 2, 2)
            ordered = m.group("marker") not in ("-", "*")
            item = [m.group("text").strip()]
            i += 1
            # A bullet's continuation lines, indented further and carrying no
            # marker of their own, belong to that bullet.
            while i < len(lines):
                nxt = lines[i]
                if not nxt.strip() or _BULLET.match(nxt):
                    break
                if len(nxt) - len(nxt.lstrip()) <= len(m.group("indent")):
                    break
                item.append(nxt.strip())
                i += 1
            blocks.append(Block("bullet", depth=depth, ordered=ordered,
                                marker=m.group("marker"),
                                text=" ".join(item)))
            continue
        para.append(line)
        i += 1
    flush()
    return blocks


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    head = text[3:end]
    rest = text[end + 4:].lstrip("\n")
    import yaml
    try:
        data = yaml.safe_load(head) or {}
    except yaml.YAMLError as exc:
        raise Refused(
            "the front matter at the top of the file is not readable as YAML, "
            "which a colon inside an unquoted value is the usual cause of: put "
            f"quotes round that value. What the reader said: {exc}") from exc
    if not isinstance(data, dict):
        raise Refused("the front matter at the top of the file is not a mapping")
    return data, rest


def split_sections(blocks: list[Block], wanted: list[str],
                   where: str) -> dict[str, list[Block]]:
    """Group blocks under their `## ` headings, and refuse an unexpected one."""
    found: dict[str, list[Block]] = {}
    order: list[str] = []
    current = None
    for block in blocks:
        if block.kind == "heading" and block.level == 2:
            current = block.text
            if current in found:
                raise Refused(f"{where} names the section \"{current}\" twice")
            found[current] = []
            order.append(current)
            continue
        if current is None:
            raise Refused(
                f"{where} has text before its first \"## \" heading; every line "
                f"belongs under one of: {', '.join(wanted)}")
        found[current].append(block)
    unknown = [s for s in order if s not in wanted]
    if unknown:
        raise Refused(
            f"{where} has the section(s) {', '.join(repr(u) for u in unknown)}, "
            f"which this cheatsheet does not draw. The sections it draws, in "
            f"order, are: {', '.join(wanted)}")
    missing = [s for s in wanted if s not in found]
    if missing:
        raise Refused(
            f"{where} is missing the section(s) "
            f"{', '.join(repr(m) for m in missing)}")
    if order != wanted:
        raise Refused(
            f"{where} puts its sections in the order {', '.join(order)}; the "
            f"reader reads them in the order {', '.join(wanted)}")
    return found


# ----------------------------------------------------------------- the canvas

class Canvas:
    def __init__(self):
        self.body: list[str] = []
        self.y = MARGIN_TOP
        self.warnings: list[str] = []
        self.left_off: list[str] = []
        self.height = 0.0
        self.built: pathlib.Path | None = None

    def add(self, markup: str):
        self.body.append(markup)

    def text(self, x: float, y: float, s: str, size: float, family: str = SANS,
             bold: bool = False, italic: bool = False, fill: str = INK,
             anchor: str = "start"):
        if not s:
            return
        attrs = [f'x="{x:.2f}"', f'y="{y:.2f}"',
                 f'font-family="{family}"', f'font-size="{size:.2f}"',
                 f'fill="{fill}"', 'xml:space="preserve"']
        if bold:
            attrs.append('font-weight="bold"')
        if italic:
            attrs.append('font-style="italic"')
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        self.add(f'<text {" ".join(attrs)}>{saxutils.escape(s)}</text>')

    def rect(self, x: float, y: float, w: float, h: float, fill: str,
             rx: float = 0.0):
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" '
                 f'height="{h:.2f}" rx="{rx:.2f}" fill="{fill}"/>')

    def line(self, x1: float, y1: float, x2: float, y2: float,
             stroke: str = RULE, width: float = 0.7):
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" '
                 f'y2="{y2:.2f}" stroke="{stroke}" stroke-width="{width}"/>')

    def svg(self, height: float) -> str:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{PAGE_W:.0f}" height="{height:.0f}" '
            f'viewBox="0 0 {PAGE_W:.0f} {height:.0f}">'
            f'<rect width="{PAGE_W:.0f}" height="{height:.0f}" fill="{PAPER}"/>'
            + "".join(self.body) + "</svg>")

    # ----------------------------------------------------------- drawing text

    def flow(self, tokens: list[tuple[str, str]], x: float, width: float,
             size: float, colour: str = INK, bold: bool = False):
        """Draw wrapped styled tokens from the current y, and advance it.

        A space between two runs of different styles is drawn as a gap in the
        cursor rather than as a character, because a leading space inside an
        SVG `<text>` is collapsed away and the words either side of a code span
        then touch.
        """
        for line in wrap_tokens(tokens, size, width):
            self.y += size * LINE
            cursor = x
            run_text, run_style, run_x = "", None, cursor
            pending_space = False
            for token, style in line:
                if token == " ":
                    pending_space = True
                    continue
                if run_text and style == run_style and pending_space:
                    run_text += " "
                elif run_text and style != run_style:
                    cursor = self._emit(run_text, run_style, run_x, colour,
                                        size, bold)
                    run_text = ""
                if not run_text:
                    if pending_space:
                        # A code span is drawn on a tint that reaches past its
                        # text, so the space before one has to clear the tint
                        # as well or the word and the box touch.
                        cursor += text_width(" ", size)
                        if style == CODE:
                            cursor += CODE_PAD
                    run_x, run_style = cursor, style
                pending_space = False
                run_text += token
            if run_text:
                self._emit(run_text, run_style, run_x, colour, size, bold)

    def _emit(self, text: str, style: str, x: float, colour: str,
              size: float | None = None, force_bold: bool = False) -> float:
        fsize, family, bold, italic = _tok_metrics(style, size or BODY_SIZE)
        fill = run_font(style, fsize)[4]
        if style == BODY:
            fill = colour
            bold = bold or force_bold
        width = text_width(text, fsize, family, bold, italic)
        if style == CODE:
            self.rect(x - CODE_PAD, self.y - fsize * 0.94,
                      width + 2 * CODE_PAD, fsize * 1.26, CODE_BG, rx=1.8)
            self.text(x, self.y, text, fsize, family, bold, italic, fill)
            return x + width + CODE_PAD
        self.text(x, self.y, text, fsize, family, bold, italic, fill)
        return x + width


# ---------------------------------------------------------------- the picture

def load_image(path: pathlib.Path) -> tuple[str, int, int]:
    """A data URI and the pixel size of a picture the sources name."""
    if not path.exists():
        raise Refused(f"the picture {path.name} is named but no file is at {path}")
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
    suffix = path.suffix.lower()
    kinds = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
             ".gif": "image/gif"}
    if suffix not in kinds:
        raise Refused(f"{path.name} is a {suffix} picture; the page draws "
                      f"{', '.join(sorted(kinds))}")
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{kinds[suffix]};base64,{data}", w, h


def draw_image_row(canvas: Canvas, entries: list, root: pathlib.Path):
    """A row of pictures across the column, each with its caption beneath."""
    if not entries:
        return
    count = len(entries)
    gap = 9.0
    cell = (COL - gap * (count - 1)) / count
    top = canvas.y + 4.0
    caption_top = top + IMAGE_H + 3.0
    deepest = caption_top
    for index, entry in enumerate(entries):
        file = entry.get("file") if isinstance(entry, dict) else entry
        caption = entry.get("caption", "") if isinstance(entry, dict) else ""
        if not file:
            raise Refused("a picture is listed with no `file:`")
        uri, pw, ph = load_image((root / str(file)).resolve())
        scale = min(cell / pw, IMAGE_H / ph)
        dw, dh = pw * scale, ph * scale
        x = MARGIN_X + index * (cell + gap) + (cell - dw) / 2
        y = top + (IMAGE_H - dh) / 2
        canvas.add(f'<image x="{x:.2f}" y="{y:.2f}" width="{dw:.2f}" '
                   f'height="{dh:.2f}" preserveAspectRatio="xMidYMid meet" '
                   f'xlink:href="{uri}"/>')
        if caption:
            lines = wrap_tokens(tokenize([(str(caption), BODY)]),
                                CAPTION_SIZE, cell)
            cy = caption_top
            for line in lines[:3]:
                cy += CAPTION_SIZE * 1.25
                canvas.text(MARGIN_X + index * (cell + gap) + cell / 2, cy,
                            "".join(t for t, _ in line), CAPTION_SIZE,
                            fill=DIM, anchor="middle")
            deepest = max(deepest, cy)
    canvas.y = deepest + 4.0


# ------------------------------------------------------------------- the page

def draw_header(canvas: Canvas, meta: dict, root: pathlib.Path, stamp: str):
    name = str(meta.get("project", "")).strip()
    if not name:
        raise Refused(f"{STABLE_FILE} has no `project:` in its front matter, so "
                      f"the page has no name to put at the top")
    for line in wrap_tokens(tokenize([(name, BODY)]), TITLE_SIZE, COL):
        canvas.y += TITLE_SIZE * 1.22
        canvas.text(MARGIN_X, canvas.y, "".join(t for t, _ in line),
                    TITLE_SIZE, bold=True)
    subtitle = str(meta.get("subtitle", "") or "").strip()
    if subtitle:
        canvas.y += 2.0
        canvas.flow(tokenize(inline_runs(subtitle)), MARGIN_X, COL,
                    SUBTITLE_SIZE, colour=DIM)
    canvas.y += 3.0
    canvas.text(MARGIN_X, canvas.y + STAMP_SIZE, stamp, STAMP_SIZE, fill=DIM)
    canvas.y += STAMP_SIZE + 4.0
    draw_image_row(canvas, meta.get("images") or [], root)
    canvas.y += 2.0
    canvas.line(MARGIN_X, canvas.y, PAGE_W - MARGIN_X, canvas.y)


def draw_section(canvas: Canvas, title: str, blocks: list[Block],
                 root: pathlib.Path, note: str = "", rule: bool = True):
    if rule:
        canvas.y += SECTION_GAP_ABOVE
        canvas.line(MARGIN_X, canvas.y, PAGE_W - MARGIN_X, canvas.y)
    canvas.y += SECTION_GAP_UNDER_RULE
    canvas.rect(MARGIN_X, canvas.y - SECTION_SIZE + 2.0, 2.4,
                SECTION_SIZE, ACCENT, rx=1.2)
    canvas.text(MARGIN_X + 7.0, canvas.y, title, SECTION_SIZE, bold=True)
    if note:
        canvas.text(PAGE_W - MARGIN_X, canvas.y, note, STAMP_SIZE,
                    fill=DIM, anchor="end")
    canvas.y += SECTION_GAP_BELOW
    draw_blocks(canvas, blocks, root)


def draw_blocks(canvas: Canvas, blocks: list[Block], root: pathlib.Path):
    previous = None
    for block in blocks:
        if block.kind == "heading":
            canvas.y += 7.0 if previous else 2.0
            canvas.flow(tokenize(inline_runs(block.text)), MARGIN_X, COL,
                        SUBHEAD_SIZE, bold=True)
            canvas.y += 1.5
        elif block.kind == "para":
            canvas.y += PARA_GAP if previous else 0.0
            canvas.flow(tokenize(inline_runs(block.text)), MARGIN_X, COL,
                        BODY_SIZE)
        elif block.kind == "bullet":
            canvas.y += BULLET_GAP if previous == "bullet" else PARA_GAP
            indent = block.depth * INDENT
            marker = (block.marker if block.ordered
                      else ("•", "–", "·")[block.depth])
            gutter = max(text_width(marker, BODY_SIZE) + 4.0, 10.0)
            start = canvas.y
            canvas.flow(tokenize(inline_runs(block.text)),
                        MARGIN_X + indent + gutter, COL - indent - gutter,
                        BODY_SIZE)
            canvas.text(MARGIN_X + indent, start + BODY_SIZE * LINE, marker,
                        BODY_SIZE, fill=INK if block.ordered else DIM)
        elif block.kind == "code":
            canvas.y += PARA_GAP
            draw_code(canvas, block.lines)
        elif block.kind == "image":
            canvas.y += PARA_GAP
            draw_image_row(canvas, [{"file": block.file,
                                     "caption": block.caption}], root)
        previous = block.kind


def draw_code(canvas: Canvas, lines: list[str]):
    """A command block: monospace on a tint, wrapped with a hanging indent."""
    pad = 5.0
    inner = COL - 2 * pad
    char = text_width("0", MONO_SIZE, MONO)
    drawn: list[str] = []
    for raw in lines:
        if text_width(raw, MONO_SIZE, MONO) <= inner:
            drawn.append(raw)
            continue
        canvas.warnings.append(
            f"this command runs past the page and was wrapped, which is a "
            f"command the reader cannot paste whole: {raw[:52]}")
        room = max(int(inner / char), 8)
        drawn.append(raw[:room])
        rest, hang = raw[room:], "  "
        while rest:
            drawn.append(hang + rest[:room - len(hang)])
            rest = rest[room - len(hang):]
    height = len(drawn) * MONO_SIZE * 1.42 + 2 * pad
    canvas.rect(MARGIN_X, canvas.y, COL, height, CODE_BG, rx=2.5)
    y = canvas.y + pad
    for line in drawn:
        y += MONO_SIZE * 1.42
        canvas.text(MARGIN_X + pad, y - 2.0, line, MONO_SIZE, MONO,
                    fill=CODE_INK)
    canvas.y += height


# ------------------------------------------------------------------- the caps

def top_bullets(blocks: list[Block]) -> int:
    return sum(1 for b in blocks if b.kind == "bullet" and b.depth == 0)


def check_caps(sections: dict[str, list[Block]], canvas: Canvas):
    recent = top_bullets(sections.get("Recent work", []))
    if recent > CAP_RECENT:
        raise Refused(
            f"\"Recent work\" has {recent} bullets and the page holds "
            f"{CAP_RECENT}. Drop the oldest: this section is what the last "
            f"session did, not the project's history.")
    nxt = top_bullets(sections.get("Next steps", []))
    if nxt > CAP_NEXT:
        raise Refused(
            f"\"Next steps\" has {nxt} bullets and the page holds {CAP_NEXT}. "
            f"Keep the ones that are actually next; the rest belong in the "
            f"project's schedule.")
    words = sum(len(b.text.split()) for b in sections.get("Project summary", [])
                if b.kind in ("para", "bullet"))
    if words > SUMMARY_WORDS:
        canvas.warnings.append(
            f"\"Project summary\" runs to {words} words; two or three sentences, "
            f"about {SUMMARY_WORDS} words, is what the reader takes in at a "
            f"glance")


# ------------------------------------------------------------------- building

def eastern_stamp(when: dt.datetime) -> str:
    local = when.astimezone(EASTERN)
    hour = local.strftime("%I").lstrip("0") or "12"
    return (f"Updated {hour}:{local.strftime('%M')} "
            f"{local.strftime('%p').lower()} Eastern, "
            f"{local.strftime('%a')} {local.day} {local.strftime('%b %Y')}")


def source_date(path: pathlib.Path, meta: dict) -> str:
    written = meta.get("updated")
    if written:
        return f"written {written}"
    stamp = dt.datetime.fromtimestamp(path.stat().st_mtime, tz=dt.timezone.utc)
    local = stamp.astimezone(EASTERN)
    return f"written {local.day} {local.strftime('%b')}"


def build(root: pathlib.Path, out: pathlib.Path | None = None,
          check_only: bool = False, now: dt.datetime | None = None) -> Canvas:
    stable_path = root / STABLE_FILE
    current_path = root / CURRENT_FILE
    for path in (stable_path, current_path):
        if not path.exists():
            raise Refused(f"{path} is missing; `--init {root}` writes both "
                          f"sources with their sections in place")

    stable_meta, stable_body = split_front_matter(
        stable_path.read_text(encoding="utf-8"))
    current_meta, current_body = split_front_matter(
        current_path.read_text(encoding="utf-8"))

    stable = split_sections(parse_blocks(stable_body), STABLE_SECTIONS,
                            STABLE_FILE)
    current = split_sections(parse_blocks(current_body), CURRENT_SECTIONS,
                             CURRENT_FILE)
    sections = {**stable, **current}

    canvas = Canvas()
    check_caps(sections, canvas)

    stamp = eastern_stamp(now or dt.datetime.now(dt.timezone.utc))
    draw_header(canvas, stable_meta, root, stamp)
    note = source_date(current_path, current_meta)
    # A section whose heading is in the source with nothing under it is left
    # off the page. An agent that keeps no project has less to say under some
    # of these headings, and a heading over nothing is noise the reader reads.
    drawn = 0
    for title in STABLE_SECTIONS + CURRENT_SECTIONS:
        if not sections[title]:
            canvas.left_off.append(title)
            continue
        draw_section(canvas, title, sections[title], root,
                     note=note if title == "Recent work" else "",
                     rule=drawn > 0)
        drawn += 1
    if not drawn:
        raise Refused("every section is empty, so the page would be a title "
                      "and nothing else")

    height = canvas.y + MARGIN_BOTTOM
    canvas.height = height
    if height > CAP_HEIGHT:
        raise Refused(
            f"the page comes to {height:.0f} px, past the {CAP_HEIGHT:.0f} px "
            f"this document is allowed. The reader loads a project from it in "
            f"under a minute, so cut the longest section rather than raising "
            f"the cap.")

    if not check_only:
        import cairosvg
        target = out or (root / PDF_NAME)
        tmp = target.with_name(target.name + ".tmp")
        cairosvg.svg2pdf(bytestring=canvas.svg(height).encode("utf-8"),
                         write_to=str(tmp))
        os.replace(tmp, target)
        canvas.built = target
    return canvas


# --------------------------------------------------------------------- --init

TEMPLATE_STABLE = """---
project: <the project, in the words the reader uses for it>
subtitle: <whose data it is and who is doing what, in one line>
# Put each picture in images/ and name it here, up to three across the page.
# images:
#   - file: images/<a picture>.jpg
#     caption: <who or what this is>
images: []
---

## Project summary

<Two or three sentences: what question the project answers, whose data it runs
on, and what the current approach is.>

## Quick reference

**Where things are**

* <what it is>: `<host path>`

**What to run**

```bash
<one command, under 80 columns>
```

**Where to read more**

* <what it is>: `<path or URL>`

## Key concepts and workflow

**Terms**

* **<term>**: <what it means here>

**What we were given**

* <the delivery, in a line>

**The steps**

1. <step>

**What counts as done**

* <the goal, stated so it can be checked>
"""

TEMPLATE_CURRENT = """---
updated: <the day this was written, as the reader reads a date>
---

## Recent work

* <what the last session finished, and what it means for the science>

## Next steps

* <what happens next, and whose it is>
"""


def init(root: pathlib.Path) -> list[pathlib.Path]:
    root.mkdir(parents=True, exist_ok=True)
    (root / "images").mkdir(exist_ok=True)
    written = []
    for name, body in ((STABLE_FILE, TEMPLATE_STABLE),
                       (CURRENT_FILE, TEMPLATE_CURRENT)):
        path = root / name
        if path.exists():
            continue
        path.write_text(body, encoding="utf-8")
        written.append(path)
    return written


# ----------------------------------------------------------------------- main

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a project's cheatsheet to PROJECT_CHEATSHEET.pdf")
    parser.add_argument("directory", help="the project's cheatsheet/ folder")
    parser.add_argument("-o", "--output",
                        help=f"where to write it (default: {PDF_NAME} in that "
                             f"folder, which is the path the reader opens)")
    parser.add_argument("--check", action="store_true",
                        help="read the sources and report, writing no PDF")
    parser.add_argument("--init", action="store_true",
                        help="write the two sources with their sections in "
                             "place, leaving an existing one alone")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.directory).resolve()
    if args.init:
        written = init(root)
        for path in written:
            print(f"wrote {path}")
        if not written:
            print(f"both sources are already in {root}")
        return 0

    try:
        canvas = build(root, pathlib.Path(args.output) if args.output else None,
                       check_only=args.check)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2

    for warning in canvas.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if canvas.left_off:
        print("left off the page, empty in the source: "
              + ", ".join(canvas.left_off))
    screens = canvas.height / 900.0
    if args.check:
        print(f"the sources read; the page would be {canvas.height:.0f} px "
              f"({screens:.1f} screens)")
    else:
        print(f"wrote {canvas.built} ({canvas.height:.0f} px tall, "
              f"{screens:.1f} screens)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
