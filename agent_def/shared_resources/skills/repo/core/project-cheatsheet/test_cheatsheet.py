#!/usr/bin/env python3
"""Self-test for cheatsheet.py.

What it pins are the ways the page can quietly say something the sources do
not. A section the author renamed must stop the build rather than vanish from
the page. A bullet that wraps must keep every word. A command too wide for the
column must be reported, because the reader pastes it. A picture named but not
present must stop the build rather than leave a hole. And the document must
refuse to grow without end, which is the one thing that makes it readable in
under a minute.

    python3 /skills/core/project-cheatsheet/test_cheatsheet.py
"""
import datetime as dt
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cheatsheet as cs

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


STABLE = """---
project: A test project
subtitle: whose data it is
images: []
---

## Project summary

One sentence about the question. A second about the approach.

## Quick reference

* The project: `/some/host/path`

```bash
cd /some/host/path
```

## Key concepts and workflow

* **Arm**: one dosing route.

1. Count the molecules.
2. Cluster them.
"""

CURRENT = """---
updated: 11 Nov 2026
---

## Recent work

* The clustering ran.

## Next steps

* Run the audit round.
"""


def make(stable=STABLE, current=CURRENT):
    root = pathlib.Path(tempfile.mkdtemp())
    (root / cs.STABLE_FILE).write_text(stable, encoding="utf-8")
    (root / cs.CURRENT_FILE).write_text(current, encoding="utf-8")
    (root / "images").mkdir(exist_ok=True)
    return root


def refusal(stable=STABLE, current=CURRENT):
    try:
        cs.build(make(stable, current), check_only=True)
    except cs.Refused as exc:
        return str(exc)
    return ""


def png(path: pathlib.Path, size=(40, 30)):
    from PIL import Image
    Image.new("RGB", size, (200, 200, 200)).save(path)


# ------------------------------------------------------- the sources are read

canvas = cs.build(make(), check_only=True)
expect(canvas.height > 200, "a cheatsheet with every section renders")
expect(not canvas.warnings,
       "a cheatsheet inside its caps raises no warning")

text = canvas.svg(canvas.height)
for word in ("Project summary", "Quick reference", "Key concepts and workflow",
             "Recent work", "Next steps"):
    expect(word in text, f"the page carries the section {word!r}")
expect("A test project" in text, "the page carries the project's name")
expect("11 Nov 2026" in text,
       "the page carries the day the current sections were written")

# ------------------------------------------------- a renamed section is caught

renamed = STABLE.replace("## Quick reference", "## Paths and commands")
message = refusal(stable=renamed)
expect("Paths and commands" in message and "Quick reference" in message,
       "a renamed section stops the build and names what it should be")

missing = STABLE.replace("## Key concepts and workflow\n", "")
expect("Key concepts and workflow" in refusal(stable=missing),
       "a missing section stops the build and names it")

reordered = """---
project: A test project
---

## Quick reference

* a path: `/x`

## Project summary

One sentence.

## Key concepts and workflow

* a term.
"""
expect("order" in refusal(stable=reordered),
       "sections out of order stop the build")

stray = STABLE.replace("---\n\n## Project summary", "---\n\nA stray line.\n\n## Project summary")
expect("before its first" in refusal(stable=stray),
       "a line that belongs to no section stops the build")

nameless = STABLE.replace("project: A test project", "subtitle_only: x")
expect("project:" in refusal(stable=nameless),
       "a cheatsheet with no project name stops the build")

# ------------------------------------------------------- the caps are enforced

many = CURRENT.replace("* The clustering ran.",
                       "\n".join(f"* Thing {i} happened."
                                 for i in range(cs.CAP_RECENT + 1)))
message = refusal(current=many)
expect(str(cs.CAP_RECENT) in message and "Recent work" in message,
       "more recent work than the page holds stops the build")

nexts = CURRENT.replace("* Run the audit round.",
                        "\n".join(f"* Step {i}." for i in range(cs.CAP_NEXT + 1)))
expect("Next steps" in refusal(current=nexts),
       "more next steps than the page holds stops the build")

long_summary = STABLE.replace(
    "One sentence about the question. A second about the approach.",
    " ".join(["word"] * (cs.SUMMARY_WORDS + 20)))
warned = cs.build(make(stable=long_summary), check_only=True)
expect(any("Project summary" in w for w in warned.warnings),
       "a summary past two or three sentences is reported")

# Quick reference carries no bullet cap of its own, so the height is the only
# thing that stops a section from growing without end.
tall = STABLE.replace("* The project: `/some/host/path`",
                      "\n".join(f"* A path called `/some/host/path/{i}`"
                                for i in range(260)))
expect("px" in refusal(stable=tall),
       "a page past the height it is allowed stops the build")

# ----------------------------------------------------- every word reaches the page

long_bullet = CURRENT.replace(
    "* The clustering ran.",
    "* " + " ".join(f"word{i}" for i in range(60)))
drawn = cs.build(make(current=long_bullet), check_only=True)
svg = drawn.svg(drawn.height)
expect(all(f"word{i}" in svg for i in range(60)),
       "every word of a bullet that wraps over several lines reaches the page")

mixed = STABLE.replace("* The project: `/some/host/path`",
                       "* The project is at `/some/host/path` and is read-only")
drawn = cs.build(make(stable=mixed), check_only=True)
svg = drawn.svg(drawn.height)
expect("and is read-only" in svg,
       "the words after an inline code span reach the page")

# A space between two runs of different styles is drawn as a gap in the
# cursor, so the two words must not be emitted as one.
expect("/some/host/pathand" not in svg.replace("</text><text", ""),
       "a code span and the word after it are separate runs")

# ------------------------------------- a code span stays inside the margins

import cheatsheet as _cs
_width = 200.0
_tokens = _cs.tokenize(_cs.inline_runs("a path `/proj/bgvincentlab/users/x/agent_work/meta` here"))
for _line in _cs.wrap_tokens(_tokens, 9.6, _width):
    _used = 0.0
    for _tok, _style in _line:
        _f, _fam, _b, _i = _cs._tok_metrics(_style, 9.6)
        _used += _cs.text_width(_tok, _f, _fam, _b, _i)
        if _style == _cs.CODE:
            _used += 2 * _cs.CODE_PAD
    expect(_used <= _width + 0.5,
           f"a wrapped line with a code span measures {_used:.0f} px, inside {_width:.0f}")

# ---------------------------------------- unreadable front matter is reported

bad = STABLE.replace("subtitle: whose data it is",
                     "subtitle: a thing: with a colon in it")
message = refusal(stable=bad)
expect("front matter" in message and "quotes" in message,
       "front matter that is not YAML stops the build and says what to do")

# ------------------------------------------- an empty section leaves the page

empty = CURRENT.replace("* Run the audit round.\n", "")
drawn = cs.build(make(current=empty), check_only=True)
expect(drawn.left_off == ["Next steps"],
       "a section with its heading and nothing under it is named as left off")
expect("Next steps" not in drawn.svg(drawn.height),
       "that section's heading is not drawn over nothing")
expect("Recent work" in drawn.svg(drawn.height),
       "the sections that have something to say are still drawn")

hollow = """---
project: A test project
---

## Project summary

## Quick reference

## Key concepts and workflow
"""
expect("every section is empty" in refusal(stable=hollow,
                                           current="## Recent work\n\n## Next steps\n"),
       "a cheatsheet whose every section is empty stops the build")

# ---------------------------------------------- a command too wide is reported

wide = STABLE.replace("cd /some/host/path", "cd " + "/verylongdirectory" * 12)
drawn = cs.build(make(stable=wide), check_only=True)
expect(any("paste" in w for w in drawn.warnings),
       "a command wider than the column is reported, not silently wrapped")

narrow = cs.build(make(), check_only=True)
expect(not any("paste" in w for w in narrow.warnings),
       "a command that fits the column raises no warning")

# ---------------------------------------------------------------- the pictures

root = make(stable=STABLE.replace("images: []",
                                  "images:\n  - file: images/p.png\n"
                                  "    caption: a caption"))
try:
    cs.build(root, check_only=True)
    missing_picture = ""
except cs.Refused as exc:
    missing_picture = str(exc)
expect("no file is at" in missing_picture,
       "a picture named but not on disk stops the build")

png(root / "images" / "p.png")
drawn = cs.build(root, check_only=True)
expect("<image" in drawn.svg(drawn.height) and "base64" in drawn.svg(drawn.height),
       "a picture that is on disk is embedded in the page")
expect("a caption" in drawn.svg(drawn.height), "a picture's caption is drawn")

# ------------------------------------------------------------------- the page

drawn = cs.build(make(), check_only=True)
svg = drawn.svg(drawn.height)
expect(f'width="{int(cs.PAGE_W)}"' in svg,
       f"the page is {int(cs.PAGE_W)} px wide, which is Chrome's narrowest window")
expect(svg.count("<svg") == 1,
       "the whole cheatsheet is one page, so the reader scrolls and never turns one")

for line in re.findall(r'<text[^>]*x="([\d.]+)"', svg):
    if float(line) > cs.PAGE_W - cs.MARGIN_X:
        expect(False, f"a line starts past the right margin, at x={line}")
        break
else:
    expect(True, "no line starts past the right margin")

# ---------------------------------------------------------------- the time

stamp = cs.eastern_stamp(dt.datetime(2026, 11, 12, 19, 5,
                                     tzinfo=dt.timezone.utc))
expect("2:05 pm Eastern" in stamp,
       "a UTC time is written as the reader's own Eastern clock with am or pm")
expect("19:05" not in stamp and "7:05" not in stamp,
       "the reader is never given a time to convert")

# ------------------------------------------------------------------ the writing

source = pathlib.Path(__file__).resolve().parent
for path in sorted(source.glob("*.py")) + sorted(source.glob("*.md")):
    body = path.read_text(encoding="utf-8")
    expect(chr(8212) not in body,
           f"{path.name} writes no em dash (COM-F11)")

# --------------------------------------------------------------- what it wrote

out = make()
built = cs.build(out)
expect(built.built.name == cs.PDF_NAME,
       f"the file the reader opens is always called {cs.PDF_NAME}")
expect(built.built.exists() and built.built.read_bytes()[:4] == b"%PDF",
       "the generator writes a PDF")
expect(not list(out.glob("*.tmp")),
       "the half-written file is moved into place, never left beside it")

written = cs.init(pathlib.Path(tempfile.mkdtemp()))
expect(len(written) == 2, "--init writes both sources")
again = cs.init(written[0].parent)
expect(again == [], "--init leaves a source that is already there alone")
expect(cs.build(written[0].parent, check_only=True).height > 100,
       "what --init writes renders as it stands")

print(f"\n{len(FAILED)} expectation(s) failed")
sys.exit(1 if FAILED else 0)
