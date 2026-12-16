#!/usr/bin/env python3
"""Render a project's cheatsheet to one web page the reader keeps open.

    python3 /skills/core/project-cheatsheet/cheatsheet.py <cheatsheet dir>
    python3 /skills/core/project-cheatsheet/cheatsheet.py --init <cheatsheet dir>
    python3 /skills/core/project-cheatsheet/cheatsheet.py --check <cheatsheet dir>

The folder holds two Markdown sources and the pictures they name:

    cheatsheet/
    |-- what_the_project_is.md     what the project is, and everything about
    |                              it that changes rarely
    |-- where_the_work_stands.md   what the last session did and what is next
    |-- images/                    the pictures the first file names
    `-- PROJECT_CHEATSHEET.html    generated; the one file the reader opens

Each source holds whatever `## ` sections the project writes, in the order it
writes them, and the page draws them in that order. The page holds the title
and the portraits at the top of the window while the reader scrolls, makes
every section collapsible and remembers which ones this reader left closed,
and draws a list of key terms as words that open their own meaning.

It carries its pictures as data, so the one file is the whole page and the
reader can open it from disk, through the cluster's file viewer, or over any
web server. Nothing but python3 is needed to build it; PyYAML is read where it
is installed and the front matter is read without it where it is not.

The output path never changes: PROJECT_CHEATSHEET.html beside the sources.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import os
import pathlib
import re
import sys
import urllib.parse
import zoneinfo

# ------------------------------------------------------------------ the files

STABLE_FILE = "what_the_project_is.md"
CURRENT_FILE = "where_the_work_stands.md"
PAGE_NAME = "PROJECT_CHEATSHEET.html"

# The sections `--init` writes. A project adds, renames and reorders its own;
# these are the ones a project that has said nothing else starts from.
TEMPLATE_STABLE_SECTIONS = ["Background", "Project summary", "Quick reference",
                            "Key concepts and workflow", "Pipeline and tools"]
TEMPLATE_CURRENT_SECTIONS = ["Recent work", "Next steps"]

# The sections the caps below are keyed to, by the names `--init` gives them.
RECENT_SECTION = "Recent work"
NEXT_SECTION = "Next steps"
SUMMARY_SECTION = "Project summary"

# A bullet list under one of these labels, every bullet of it reading
# `**the word**: what it means`, is drawn as a row of words that open their
# own meaning.
TERM_LABELS = ("Key terms", "Terms")

CAP_RECENT = 5
CAP_NEXT = 6
CAP_WORDS = 1600     # the whole page; it is read in under a minute or not read
SUMMARY_WORDS = 90
PASTE_COLS = 72      # what the reader's terminal takes from a pasted block
MAX_FACES = 3        # the portraits sit in one row beside the title
MAX_TERMS = 8        # the words the title bar holds and the reader scans

EASTERN = zoneinfo.ZoneInfo("America/New_York")

# What a browser is told a picture is.
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".webp": "image/webp", ".avif": "image/avif",
               ".svg": "image/svg+xml"}
FACE_PX = 40

# The cluster's file viewer, which carries the file it is showing as a query.
VIEWER = "file_show?path="


class Refused(Exception):
    """The sources say something the generator will not draw."""


_TERM = re.compile(r"\*\*(?P<word>[^*]+)\*\*\s*:?\s*(?P<meaning>.+)",
                   re.S)

# A bullet reading ``**What it is**: `the command``` is drawn as one line the
# reader clicks to put that command on the clipboard.
_COPY = re.compile(r"\*\*(?P<what>[^*]+)\*\*\s*:\s*`(?P<command>[^`]+)`")

# The same line with the label left unbolded, which draws as an ordinary
# bullet and loses the click silently.
_NEAR_COPY = re.compile(r"[^*`]{1,48}:\s*`[^`]+`")

_INLINE = re.compile(
    r"(?P<code>`[^`]+`)"
    r"|(?P<link>\[[^\]]+\]\([^)\s]+\))"
    r"|(?P<bold>\*\*[^*]+\*\*)"
    r"|(?P<italic>(?<![*\w])\*[^*\n]+\*(?!\*))")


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


# ------------------------------------------------------------- front matter

def split_front_matter(text: str,
                       warnings: list[str] | None = None) -> tuple[dict, str]:
    """The `---` block at the top of a source, and everything under it.

    PyYAML reads it where it is installed. The reader rebuilds this page from
    their own shell as often as an agent does, and a login node's python often
    carries no PyYAML, so a missing library is not a reason to refuse. Neither
    is an unquoted colon in the title, which is the first thing anyone writes:
    the loose reader below takes it and the build says to quote it.
    """
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        raise Refused("the front matter at the top of the file is opened with "
                      "--- and never closed")
    head, rest = text[3:end], text[end + 4:].lstrip("\n")
    try:
        import yaml
    except ImportError:
        return loose_front_matter(head), rest
    try:
        data = yaml.safe_load(head) or {}
    except yaml.YAMLError as exc:
        if warnings is not None:
            warnings.append(
                f"the front matter is not readable as YAML and was read line "
                f"by line instead, which an unquoted colon inside a value is "
                f"the usual cause of: put quotes round that value. What the "
                f"reader said: {exc}")
        return loose_front_matter(head), rest
    if not isinstance(data, dict):
        raise Refused("the front matter at the top of the file is not a mapping")
    return data, rest


def loose_front_matter(head: str) -> dict:
    """What a cheatsheet's front matter holds, read a line at a time.

    Comments, `key: value` with or without quotes, and a list of mappings such
    as `images:` with its `- file:` and `caption:` lines under it.
    """
    meta: dict = {}
    current_list: list | None = None
    for line in head.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        item = re.match(r"^\s*-\s*(\w+):\s*(.*)$", line)
        if item and current_list is not None:
            current_list.append({item.group(1): _scalar(item.group(2))})
            continue
        pair = re.match(r"^(\s*)(\w+):\s*(.*)$", line)
        if not pair:
            continue
        indent, key, value = pair.group(1), pair.group(2), pair.group(3)
        if indent and current_list:
            current_list[-1][key] = _scalar(value)
            continue
        if value.strip() in ("", "[]"):
            current_list = [] if value.strip() == "" else None
            meta[key] = current_list if current_list is not None else []
            continue
        meta[key] = _scalar(value)
        current_list = None
    return meta


def _scalar(value: str):
    value = value.strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


# --------------------------------------------------------- the page's parts

def data_uri(path: pathlib.Path) -> str:
    """One picture as a data URI, so the one file is the whole page."""
    path = pathlib.Path(path)
    if not path.exists():
        raise Refused(f"the picture {path} is named in the cheatsheet and "
                         f"is not on disk")
    kind = IMAGE_TYPES.get(path.suffix.lower())
    if not kind:
        raise Refused(
            f"the picture {path.name} is a {path.suffix} file, which a browser "
            f"may not draw. Use one of: "
            f"{', '.join(sorted(IMAGE_TYPES))}")
    return (f"data:{kind};base64,"
            + base64.b64encode(path.read_bytes()).decode("ascii"))

def code_html(command: str) -> str:
    """A command written in a line, which the reader clicks to copy it.

    Every command on the page is clickable, wherever it is written, so the
    reader never selects one with the mouse: the words beside it are clickable
    too, where the line carries one command (`copy_attrs`).
    """
    return (f'<code class="snip" role="button" tabindex="0"'
            f' title="click to copy"'
            f' data-copy="{html.escape(command, quote=True)}">'
            f"{html.escape(command)}</code>")


def one_command(text) -> str:
    """The command a line carries, where it carries exactly one.

    A line with two commands in it is not clickable as a whole, because a
    click on its words could mean either; each command stays clickable on its
    own.
    """
    found = re.findall(r"`([^`]+)`", str(text or ""))
    return found[0].strip() if len(found) == 1 else ""


def copy_attrs(command: str, css: str = "") -> str:
    """What a clickable line carries: its classes and the command it copies."""
    classes = " ".join(part for part in (css, "copyline" if command else "")
                       if part)
    out = f' class="{classes}"' if classes else ""
    if command:
        out += (f' title="click to copy"'
                f' data-copy="{html.escape(command, quote=True)}"')
    return out


def block_html(lines) -> str:
    """A fenced block, which the reader clicks anywhere in to copy it whole."""
    body = "\n".join(html.escape(line) for line in lines)
    return (f'<div class="block"'
            f' data-copy="{html.escape(chr(10).join(lines), quote=True)}">'
            f"<pre><code>{body}</code></pre>"
            f'<span class="hint">click to copy</span></div>')


def inline_html(s: str) -> str:
    """One line of Markdown as HTML, with every other character escaped."""
    out, pos = [], 0
    for m in _INLINE.finditer(s):
        if m.start() > pos:
            out.append(html.escape(s[pos:m.start()]))
        kind, text = m.lastgroup, m.group()
        if kind == "code":
            out.append(code_html(text[1:-1]))
        elif kind == "link":
            label, url = re.match(r"\[([^\]]+)\]\(([^)\s]+)\)", text).groups()
            out.append(f'<a href="{html.escape(url, quote=True)}">'
                       f'{html.escape(label)}</a>')
        elif kind == "bold":
            out.append(f"<strong>{html.escape(text[2:-2])}</strong>")
        else:
            out.append(f"<em>{html.escape(text[1:-1])}</em>")
        pos = m.end()
    out.append(html.escape(s[pos:]))
    return "".join(out).replace("\\*", "*")


def label_text(block):
    """The words of a bold label, or None where the block is not one."""
    if block.kind == "heading":
        return str(block.text).strip()
    if block.kind in ("bullet", "code", "image"):
        return None
    whole = re.fullmatch(r"\*\*([^*]+)\*\*", str(block.text or "").strip())
    return whole.group(1).strip() if whole else None


def terms_html(bullets) -> str:
    """A row of words, each opening its meaning below the row.

    Every bullet has to read `**the word**: what it means`. Where one does not,
    this returns nothing and the group is drawn as the ordinary list it is,
    rather than losing a line the author wrote.
    """
    rows = []
    for block in bullets:
        found = _TERM.fullmatch(str(block.text).strip())
        if not found or not found.group("meaning").strip():
            return ""
        word = found.group("word").strip()
        slug = re.sub(r"[^a-z0-9]+", "-", word.lower()).strip("-")
        rows.append((word, found.group("meaning").strip(), f"term-{slug}"))
    if not rows:
        return ""
    words = "".join(
        f'<button type="button" class="term" aria-expanded="false"'
        f' aria-controls="{html.escape(key, quote=True)}">'
        f"{html.escape(word)}</button>"
        for word, _, key in rows)
    meanings = "".join(
        f'<p class="meaning" id="{html.escape(key, quote=True)}" hidden>'
        f"<b>{html.escape(word)}</b>: {inline_html(meaning)}</p>"
        for word, meaning, key in rows)
    return f'<div class="terms"><div class="words">{words}</div>{meanings}</div>'


def copies_html(bullets) -> str:
    """One line each, which the reader clicks to copy the command.

    Every bullet has to read ``**What it is**: `the command```, at the top
    level of the list. Where one does not, this returns nothing and the group
    is drawn as the ordinary list it is, rather than losing a line the author
    wrote.
    """
    rows = []
    for block in bullets:
        if block.kind != "bullet" or block.depth:
            return ""
        found = _COPY.fullmatch(str(block.text).strip())
        if not found:
            return ""
        rows.append((found.group("what").strip(),
                     found.group("command").strip()))
    if not rows:
        return ""
    items = "".join(
        f'<li><button type="button" class="copy"'
        f' data-copy="{html.escape(command, quote=True)}">'
        f'<span class="what">{html.escape(what)}</span>'
        f"<code>{html.escape(command)}</code>"
        f"</button></li>"
        for what, command in rows)
    return f'<ul class="copies">{items}</ul>'


def blocks_html(blocks, root: pathlib.Path, lifted=None) -> str:
    """The blocks of one section as HTML.

    A row of key terms is drawn in the title bar rather than in the section it
    is written in, so the words stay in front of the reader wherever they have
    scrolled to: where `lifted` is a list, the row goes into it and neither the
    label nor the words are drawn here.
    """
    blocks = list(blocks)
    out, run, i = [], [], 0
    while i < len(blocks):
        label = label_text(blocks[i])
        if label in TERM_LABELS:
            group, j = [], i + 1
            while j < len(blocks) and blocks[j].kind == "bullet":
                group.append(blocks[j])
                j += 1
            widget = terms_html(group)
            if widget:
                out.append(plain_html(run, root))
                run = []
                if lifted is None:
                    out.append(f'<p class="label">{html.escape(label)}</p>')
                    out.append(widget)
                else:
                    lifted.append(widget)
                i = j
                continue
        if blocks[i].kind == "bullet":
            group, j = [], i
            while j < len(blocks) and blocks[j].kind == "bullet":
                group.append(blocks[j])
                j += 1
            widget = copies_html(group)
            if widget:
                out.append(plain_html(run, root))
                run = []
                out.append(widget)
                i = j
                continue
        run.append(blocks[i])
        i += 1
    out.append(plain_html(run, root))
    return "\n".join(part for part in out if part)


def plain_html(blocks, root: pathlib.Path) -> str:
    """The blocks of one section as HTML, with bullets nested as written.

    A line that names one command is clickable as a whole, and so is the line
    of words above a fenced block, which is where the reader reads what the
    block does.
    """
    blocks = list(blocks)
    out: list[str] = []
    stack: list[str] = []          # the list tags still open, outermost first

    def close_to(depth: int):
        while len(stack) > depth:
            out.append(f"</li></{stack.pop()}>")

    for i, block in enumerate(blocks):
        after = blocks[i + 1] if i + 1 < len(blocks) else None
        command = one_command(getattr(block, "text", ""))
        if block.kind != "bullet" and after is not None \
                and after.kind == "code":
            command = "\n".join(after.lines)       # the block it introduces
        if block.kind == "bullet":
            tag = "ol" if block.ordered else "ul"
            depth = block.depth + 1
            if len(stack) >= depth and stack[depth - 1] != tag:
                close_to(depth - 1)
            if len(stack) < depth:
                while len(stack) < depth - 1:          # a skipped level
                    out.append(f"<{tag}><li>")
                    stack.append(tag)
                out.append(f"<{tag}>")
                stack.append(tag)
            else:
                close_to(depth)
                out.append("</li>")
            # A bullet with bullets under it keeps no click of its own: a
            # click on one of its children would copy the parent's command.
            if after is not None and after.kind == "bullet" \
                    and after.depth > block.depth:
                command = ""
            out.append(f"<li{copy_attrs(command)}>{inline_html(block.text)}")
            continue
        close_to(0)
        if block.kind == "heading":
            out.append(f"<p{copy_attrs(command, 'label')}>"
                       f"{inline_html(block.text)}</p>")
        elif block.kind == "code":
            out.append(block_html(block.lines))
        elif block.kind == "image":
            uri = data_uri((root / str(block.file)).resolve())
            out.append(f'<figure><img src="{uri}" alt="'
                       f'{html.escape(block.caption, quote=True)}">'
                       f"<figcaption>{inline_html(block.caption)}"
                       f"</figcaption></figure>")
        else:
            text = block.text
            whole = re.fullmatch(r"\*\*([^*]+)\*\*", text.strip())
            if whole:
                out.append(f"<p{copy_attrs(command, 'label')}>"
                           f"{html.escape(whole.group(1))}</p>")
            else:
                out.append(f"<p{copy_attrs(command)}>{inline_html(text)}</p>")
    close_to(0)
    return "\n".join(out)


def sections_in_order(body: str, where: str):
    """Every `## ` section of one source, in the order the source writes it."""
    found: list[tuple[str, list]] = []
    for block in parse_blocks(body):
        if block.kind == "heading" and block.level == 2:
            found.append((block.text, []))
            continue
        if not found:
            raise Refused(
                f"{where} has text before its first \"## \" heading")
        found[-1][1].append(block)
    return found

STYLE = """
:root {
  --bg: #ffffff; --ink: #1a1d21; --muted: #626b76; --rule: #dfe3e8;
  --accent: #1f5fa8; --code-bg: #f1f3f6; --code-ink: #27405c;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #15181c; --ink: #e7eaee; --muted: #9aa4b1; --rule: #2d333b;
    --accent: #7fb2ec; --code-bg: #1e232a; --code-ink: #b8cde6;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.52 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
        Helvetica, Arial, sans-serif;
}
header.top {
  position: sticky; top: 0; z-index: 20; background: var(--bg);
  display: block; padding: 9px 16px; border-bottom: 1px solid var(--rule);
}
header.top .row { display: flex; align-items: center; gap: 10px; }
header.top .terms {
  border-top: 1px solid var(--rule); margin-top: 8px; padding-top: 7px;
}
header.top .terms .words { margin: 0; }
header.top p.meaning {
  font-size: 12.5px; max-height: 5.2em; overflow-y: auto; margin: 7px 0 1px;
}
header.top .faces { display: flex; gap: 6px; flex: none; }
header.top .faces img {
  width: FACEpx; height: FACEpx; object-fit: cover; object-position: center top;
  border-radius: 6px; display: block; background: var(--code-bg);
}
header.top h1 { font-size: 17px; line-height: 1.2; margin: 0; }
header.top .stamp { margin: 3px 0 0; font-size: 11.5px; color: var(--muted); }
header.top .stamp a { color: var(--accent); }
main { max-width: 780px; padding: 0 16px 48px; }
details { border-bottom: 1px solid var(--rule); }
details > summary {
  display: flex; align-items: baseline; gap: 7px; cursor: pointer;
  font-size: 15px; font-weight: 700; padding: 11px 0; list-style: none;
}
details > summary::-webkit-details-marker { display: none; }
details > summary::before { content: "\\25B8"; color: var(--accent); }
details[open] > summary::before { content: "\\25BE"; }
details > summary .note {
  margin-left: auto; font-weight: 400; font-size: 11.5px; color: var(--muted);
}
.body { padding: 0 0 12px 18px; }
.body > :first-child { margin-top: 0; }
p { margin: 8px 0; }
p.label { font-size: 13.5px; font-weight: 700; margin: 14px 0 4px; }
ul, ol { margin: 6px 0 10px; padding-left: 20px; }
li { margin: 4px 0; }
li > ul, li > ol { margin: 4px 0; }
a { color: var(--accent); }
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px; background: var(--code-bg); color: var(--code-ink);
  padding: 1px 4px; border-radius: 3px;
}
pre {
  background: var(--code-bg); border-radius: 5px; padding: 9px 11px;
  overflow-x: auto; margin: 8px 0;
}
pre code { background: none; padding: 0; }
code.snip { cursor: pointer; }
code.snip:hover, code.snip:focus-visible {
  outline: 1px solid var(--accent); outline-offset: 1px;
}
.copyline { cursor: pointer; border-radius: 4px; }
li.copyline { padding: 1px 4px; margin-left: -4px; }
p.copyline { padding: 2px 5px; margin-left: -5px; }
.copyline:hover { background: var(--code-bg); }
.copyline:hover > code.snip { outline: 1px solid var(--accent); }
.block { position: relative; cursor: pointer; }
.block .hint {
  position: absolute; top: 5px; right: 7px; font-size: 10.5px;
  color: var(--muted); background: var(--bg); border: 1px solid var(--rule);
  border-radius: 10px; padding: 0 7px; opacity: 0;
}
.block:hover .hint { opacity: 1; }
.block:hover pre { outline: 1px solid var(--accent); }
#said {
  position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%);
  z-index: 40; background: var(--accent); color: var(--bg);
  font-size: 12.5px; border-radius: 13px; padding: 4px 13px;
  opacity: 0; pointer-events: none; transition: opacity 120ms;
}
#said.on { opacity: 1; }
.terms .words { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0; }
button.term {
  font: inherit; font-size: 13.5px; color: var(--accent); cursor: pointer;
  background: var(--code-bg); border: 1px solid var(--rule);
  border-radius: 12px; padding: 2px 11px;
}
button.term:hover { border-color: var(--accent); }
button.term[aria-expanded="true"] {
  background: var(--accent); color: var(--bg); border-color: var(--accent);
}
ul.copies { list-style: none; margin: 6px 0 10px; padding-left: 0; }
ul.copies li { margin: 2px 0; }
button.copy {
  font: inherit; width: 100%; text-align: left; cursor: pointer;
  display: flex; gap: 8px; align-items: baseline; flex-wrap: wrap;
  background: none; color: var(--ink); padding: 3px 6px;
  border: 1px solid transparent; border-radius: 5px;
}
button.copy:hover, button.copy:focus-visible {
  border-color: var(--accent); background: var(--code-bg);
}
button.copy .what { font-size: 13.5px; font-weight: 700; color: var(--accent); }
button.copy code { background: none; padding: 0; font-size: 11.5px; }
p.meaning {
  margin: 8px 0 2px; padding-left: 10px;
  border-left: 2px solid var(--accent);
}
figure { margin: 10px 0; }
figure img { max-width: 100%; border-radius: 5px; }
figcaption { font-size: 11.5px; color: var(--muted); margin-top: 3px; }
""".replace("FACE", str(FACE_PX))

SCRIPT = """
// Remember which sections this reader left closed. Storage can be blocked or
// empty, which is no reason for the page not to render, so every touch of it
// is guarded and the page is correct with none of it.
(function () {
  var KEY = "cheatsheet-closed";
  var closed = {};
  try { closed = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; }
  catch (e) { closed = {}; }
  var all = document.querySelectorAll("details[data-key]");
  all.forEach(function (d) { if (closed[d.dataset.key]) d.open = false; });
  all.forEach(function (d) {
    d.addEventListener("toggle", function () {
      try {
        var now = {};
        all.forEach(function (o) { if (!o.open) now[o.dataset.key] = 1; });
        localStorage.setItem(KEY, JSON.stringify(now));
      } catch (e) { /* a reader with storage off still gets the page */ }
    });
  });
})();

// A key term opens its meaning under the row of words, and closes it when the
// word is clicked again. One meaning is open at a time, so the row stays where
// it is and the reader can read a word and check whether they still know it.
(function () {
  document.querySelectorAll(".terms").forEach(function (box) {
    box.querySelectorAll("button.term").forEach(function (word) {
      word.addEventListener("click", function () {
        var was = word.getAttribute("aria-expanded") === "true";
        var meaning = document.getElementById(
          word.getAttribute("aria-controls"));
        box.querySelectorAll("button.term").forEach(function (other) {
          other.setAttribute("aria-expanded", "false");
        });
        box.querySelectorAll("p.meaning").forEach(function (other) {
          other.hidden = true;
        });
        if (!was && meaning) {
          word.setAttribute("aria-expanded", "true");
          meaning.hidden = false;
        }
      });
    });
  });
})();

// Everything the reader can click to copy carries the command in a data-copy
// attribute: a line of the quick reference, a line whose words sit beside one
// command, the words above a fenced block, the block itself, and every command
// written inside a line of prose. One handler on the page serves them all, so
// a line the project writes tomorrow is clickable with no listener of its own.
//
// The modern clipboard call works where the browser calls the page secure,
// which it does for a page served over https and, in some browsers, for one
// opened from the disk; where it refuses, a hidden textarea copied inside the
// click itself works in every browser this reader has. Where both refuse, the
// command is selected and the reader presses the copy key.
(function () {
  var note = document.getElementById("said");
  var holding;
  function say(words) {
    if (!note) { return; }
    note.textContent = words;
    note.className = "on";
    clearTimeout(holding);
    holding = setTimeout(function () {
      note.className = "";
      note.textContent = "";
    }, 1800);
  }
  function fallback(text) {
    var box = document.createElement("textarea");
    box.value = text;
    box.setAttribute("readonly", "");
    box.style.position = "fixed";
    box.style.top = "-1000px";
    document.body.appendChild(box);
    box.select();
    box.setSelectionRange(0, text.length);
    var done = false;
    try { done = document.execCommand("copy"); } catch (e) { done = false; }
    document.body.removeChild(box);
    return done;
  }
  function offer(line) {
    var code = line.querySelector ? line.querySelector("code") : null;
    if (!code) { code = line; }
    if (!window.getSelection || !document.createRange) { return; }
    var range = document.createRange();
    range.selectNodeContents(code);
    var picked = window.getSelection();
    picked.removeAllRanges();
    picked.addRange(range);
  }
  function tried(line, text) {
    if (fallback(text)) { say("copied"); }
    else { offer(line); say("selected: press the copy key"); }
  }
  function copy(line) {
    var text = line.getAttribute("data-copy") || "";
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () { say("copied"); },
        function () { tried(line, text); });
      return;
    }
    tried(line, text);
  }
  function asked(event) {
    var at = event.target;
    if (!at || !at.closest) { return null; }
    if (at.closest("a")) { return null; }   // a link is still a link
    return at.closest("[data-copy]");
  }
  document.addEventListener("click", function (event) {
    var line = asked(event);
    if (!line) { return; }
    // The reader is allowed to select words with the mouse as they always
    // could: a click that ends a selection copies nothing.
    var picked = window.getSelection ? String(window.getSelection()) : "";
    if (picked && !event.target.closest("code")) { return; }
    copy(line);
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Enter" && event.key !== " ") { return; }
    var line = asked(event);
    if (!line || line.tagName === "BUTTON") { return; }
    event.preventDefault();
    copy(line);
  });
})();

// The chart link is written for the cluster's file viewer, which carries the
// file it is showing as a query. Where this page was opened some other way,
// from the disk or over a plain web server, the path beside the page is the
// one that resolves.
(function () {
  var link = document.querySelector("a[data-file]");
  if (link && location.pathname.indexOf("file_show") === -1) {
    link.setAttribute("href", link.getAttribute("data-file"));
  }
})();
"""


def page(meta: dict, sections, root: pathlib.Path, stamp: str,
         note: str, warnings: list[str], left_off=None) -> str:
    entries = list(meta.get("images") or [])
    if len(entries) > MAX_FACES:
        raise Refused(
            f"the cheatsheet names {len(entries)} pictures and {MAX_FACES} sit "
            f"beside the title. Keep the faces the reader recognises the "
            f"project by.")
    faces = []
    for entry in entries:
        caption = str(entry.get("caption", "") or "")
        uri = data_uri((root / str(entry["file"])).resolve())
        faces.append(f'<img src="{uri}" alt="{html.escape(caption, quote=True)}"'
                     f' title="{html.escape(caption, quote=True)}">')
    links = links_html(meta, root, warnings)
    title = str(meta.get("project", "") or "").strip()
    if not title:
        raise Refused("the cheatsheet has no project name; put one in "
                      "`project:` at the top of what_the_project_is.md")
    subtitle = str(meta.get("subtitle", "") or "").strip()
    head = [f"<h1>{html.escape(title)}</h1>"]
    if subtitle:
        head.append(f'<p class="stamp">{inline_html(subtitle)}</p>')
    head.append('<p class="stamp">' + " &middot; ".join([stamp] + links)
                + "</p>")

    body, lifted = [], []
    for name, blocks in sections:
        if not blocks:
            continue
        drawn = blocks_html(blocks, root, lifted)
        if not drawn.strip():
            if left_off is not None and name not in left_off:
                left_off.append(name)
            continue
        tag = (f'<span class="note">{html.escape(note)}</span>'
               if note and name == RECENT_SECTION else "")
        body.append(
            f'<details open data-key="{html.escape(name, quote=True)}">'
            f"<summary>{html.escape(name)}{tag}</summary>"
            f'<div class="body">{drawn}</div></details>')
    words = sum(part.count('class="term"') for part in lifted)
    if words > MAX_TERMS:
        warnings.append(
            f"{words} key terms sit in the title bar, past the {MAX_TERMS} "
            f"that leave the first section on the screen; the row is there to "
            f"be read at a glance")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{STYLE}</style>
</head>
<body>
<header class="top">
<div class="row">
<div class="faces">{"".join(faces)}</div>
<div class="who">{"".join(head)}</div>
</div>
{"".join(lifted)}
</header>
<main>
{chr(10).join(body)}
</main>
<div id="said" role="status" aria-live="polite"></div>
<script>{SCRIPT}</script>
</body>
</html>
"""


# ------------------------------------------------------- the links by the name

def links_html(meta: dict, root: pathlib.Path, warnings: list[str]) -> list[str]:
    """The links the front matter names, drawn beside the project's name.

    Each entry is a `label:` with either a `url:` or a `file:` beside the page.
    A `file:` that is not on disk is left off and named in a warning, because a
    chart that has not been built yet is no reason to refuse the whole page.

    A `host:` beside a `file:` is that file's path on the machine the reader
    works on. The reader opens this page through the cluster's file viewer,
    whose own URL carries the file it is showing as a query
    (`.../file_show?path=%2Fproj%2F...`), so a link written as `../chart.pdf`
    resolves against the viewer's folder and lands nowhere. Where `host:` is
    given, the link keeps the viewer and swaps only the file, and the page's
    own script puts the path beside the page back when the page was opened
    some other way.
    """
    out = []
    for entry in meta.get("links") or []:
        if not isinstance(entry, dict):
            raise Refused("every entry under `links:` is a mapping with a "
                          "`label:` and a `url:` or a `file:`")
        label = str(entry.get("label", "") or "").strip()
        url = str(entry.get("url", "") or "").strip()
        rel = str(entry.get("file", "") or "").strip()
        host = str(entry.get("host", "") or "").strip()
        if not label:
            raise Refused("a link under `links:` has no `label:`, so the "
                          "reader would see nothing to click")
        if url:
            out.append(f'<a href="{html.escape(url, quote=True)}">'
                       f"{html.escape(label)}</a>")
            continue
        if not rel:
            raise Refused(f"the link \"{label}\" names neither a `url:` nor a "
                          f"`file:`")
        if not (root / rel).exists():
            warnings.append(
                f"the link \"{label}\" points at {rel}, which is not on disk, "
                f"so it is left off the page")
            continue
        href = rel
        if host:
            href = VIEWER + urllib.parse.quote(host, safe="")
        out.append(f'<a href="{html.escape(href, quote=True)}" '
                   f'data-file="{html.escape(rel, quote=True)}">'
                   f"{html.escape(label)}</a>")
    return out


# ------------------------------------------------------------------- the caps

def top_bullets(blocks) -> int:
    return sum(1 for b in blocks if b.kind == "bullet" and b.depth == 0)


def section_words(blocks) -> int:
    total = 0
    for block in blocks:
        if block.kind in ("para", "bullet", "heading"):
            total += len(str(block.text).split())
        elif block.kind == "code":
            total += sum(len(line.split()) for line in block.lines)
    return total


def check_caps(sections, sheet) -> None:
    """Refuse a page that has grown past what is read in under a minute."""
    named = {name: blocks for name, blocks in sections}
    recent = top_bullets(named.get(RECENT_SECTION, []))
    if recent > CAP_RECENT:
        raise Refused(
            f"\"{RECENT_SECTION}\" has {recent} bullets and the page holds "
            f"{CAP_RECENT}. Drop the oldest: this section is what the last "
            f"session did, not the project's history.")
    nxt = top_bullets(named.get(NEXT_SECTION, []))
    if nxt > CAP_NEXT:
        raise Refused(
            f"\"{NEXT_SECTION}\" has {nxt} bullets and the page holds "
            f"{CAP_NEXT}. Keep the ones that are actually next; the rest "
            f"belong in the project's schedule.")
    words = sum(section_words(blocks) for _name, blocks in sections)
    sheet.words = words
    if words > CAP_WORDS:
        raise Refused(
            f"the page comes to {words} words, past the {CAP_WORDS} this "
            f"document is allowed. The reader loads a project from it in under "
            f"a minute, so cut the longest section rather than raising the cap.")
    summary = section_words(named.get(SUMMARY_SECTION, []))
    if summary > SUMMARY_WORDS:
        sheet.warnings.append(
            f"\"{SUMMARY_SECTION}\" runs to {summary} words; two or three "
            f"sentences, about {SUMMARY_WORDS} words, is what the reader takes "
            f"in at a glance")
    for name, blocks in sections:
        for block in blocks:
            if block.kind == "bullet":
                line = str(block.text).strip()
                if not _COPY.fullmatch(line) and _NEAR_COPY.fullmatch(line):
                    sheet.warnings.append(
                        f"a line under \"{name}\" is a label and a path and "
                        f"is drawn as an ordinary bullet rather than a "
                        f"quick-reference row; put the label in **bold** and "
                        f"it is drawn as the row it reads as: {line[:48]}")
            if block.kind != "code":
                continue
            for line in block.lines:
                if len(line) > PASTE_COLS:
                    sheet.warnings.append(
                        f"a command under \"{name}\" runs to {len(line)} "
                        f"characters, past the {PASTE_COLS} a pasted block "
                        f"keeps on one line: {line[:52]}")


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


# ------------------------------------------------------------------- building

class Sheet:
    """What one build found, for the report the session prints."""

    def __init__(self):
        self.warnings: list[str] = []
        self.left_off: list[str] = []
        self.sections: list[str] = []
        self.words = 0
        self.title = ""
        self.html = ""
        self.built: pathlib.Path | None = None


def build(root: pathlib.Path, out: pathlib.Path | None = None,
          check_only: bool = False, now: dt.datetime | None = None) -> Sheet:
    root = pathlib.Path(root)
    stable_path = root / STABLE_FILE
    current_path = root / CURRENT_FILE
    for path in (stable_path, current_path):
        if not path.exists():
            raise Refused(f"{path} is missing; `--init {root}` writes both "
                          f"sources with their sections in place")

    sheet = Sheet()
    stable_meta, stable_body = split_front_matter(
        stable_path.read_text(encoding="utf-8"), sheet.warnings)
    current_meta, current_body = split_front_matter(
        current_path.read_text(encoding="utf-8"), sheet.warnings)

    sections = (sections_in_order(stable_body, STABLE_FILE)
                + sections_in_order(current_body, CURRENT_FILE))
    seen: set[str] = set()
    for name, _blocks in sections:
        if name in seen:
            raise Refused(f"the section \"{name}\" is written twice, so the "
                          f"reader would meet the same heading twice")
        seen.add(name)
    if not sections:
        raise Refused("neither source has a \"## \" section, so the page would "
                      "be a title and nothing else")

    check_caps(sections, sheet)
    sheet.sections = [name for name, blocks in sections if blocks]
    sheet.left_off = [name for name, blocks in sections if not blocks]
    if not sheet.sections:
        raise Refused("every section is empty, so the page would be a title "
                      "and nothing else")

    stamp = eastern_stamp(now or dt.datetime.now(dt.timezone.utc))
    note = source_date(current_path, current_meta)
    sheet.html = page(stable_meta, sections, root, stamp, note,
                      sheet.warnings, sheet.left_off)
    sheet.sections = [name for name in sheet.sections
                      if name not in sheet.left_off]
    sheet.title = str(stable_meta.get("project", "") or "").strip()

    if not check_only:
        target = pathlib.Path(out) if out else (root / PAGE_NAME)
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_text(sheet.html, encoding="utf-8")
        os.replace(tmp, target)
        sheet.built = target
    return sheet


# --------------------------------------------------------------------- --init

TEMPLATE_STABLE = """---
project: "<the project, in the words the reader uses for it>"
subtitle: "<whose data it is and who is doing what, in one line>"
# Put each picture in images/ and name it here, up to three beside the title.
# images:
#   - file: images/<a picture>.jpg
#     caption: <who or what this is>
images: []
# A link beside the title. `file:` is read beside this page; `host:` is that
# file's path on the machine the reader works on, which the cluster's file
# viewer needs.
# links:
#   - label: Schedule chart
#     file: ../SCHEDULE_GANTT.html
#     host: /proj/<...>/project_manager/output/SCHEDULE_GANTT.html
---

## Background

<The context this project starts from: what is already known, or the
collaborator's own result it is built on. One or two short bullets.>

## Project summary

<Two or three sentences: what question the project answers, whose data it runs
on, and what the current approach is.>

## Quick reference

**Where things are**

* **<what it is>**: `<host path>`

**What to run**

```bash
<one command, under 72 columns>
```

**Where to read more**

* **<what it is>**: `<path or URL>`

## Key concepts and workflow

**Key terms**

* **<term>**: <what it means here>

**What we were given**

* <the delivery, in a line>

**The steps**

1. <step>

**What counts as done**

* <the goal, stated so it can be checked>

## Pipeline and tools

* **<the step>**: <the tool that does it, as it is published, and what it does
  here. A version only where another version would answer differently.>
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
        description=f"Render a project's cheatsheet to {PAGE_NAME}")
    parser.add_argument("directory", help="the project's cheatsheet/ folder")
    parser.add_argument("-o", "--output",
                        help=f"where to write it (default: {PAGE_NAME} in that "
                             f"folder, which is the path the reader opens)")
    parser.add_argument("--check", action="store_true",
                        help="read the sources and report, writing no page")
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
        sheet = build(root, pathlib.Path(args.output) if args.output else None,
                      check_only=args.check)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2

    for warning in sheet.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if sheet.left_off:
        print("left off the page, empty in the source: "
              + ", ".join(sheet.left_off))
    print("sections, in the order the page draws them: "
          + ", ".join(sheet.sections))
    if args.check:
        print(f"the sources read; the page would be {sheet.words} words")
    else:
        size = sheet.built.stat().st_size / 1024
        print(f"wrote {sheet.built} ({sheet.words} words, {size:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
