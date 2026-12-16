#!/usr/bin/env python3
"""Self-test for cheatsheet.py.

What it pins are the ways the page can quietly say something the sources do
not. A section the author wrote must reach the page, under its own name and in
its own place. A command too wide to paste must be reported, because the reader
pastes it. A picture named but not present must stop the build rather than
leave a hole. A term's meaning must stay with its word. And the document must
refuse to grow without end, which is the one thing that makes it readable in
under a minute.

    python3 /skills/core/project-cheatsheet/test_cheatsheet.py
"""
import datetime as dt
import ast
import pathlib
import shutil
import subprocess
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

* **The project**: `/some/host/path`

```bash
cd /some/host/path
```

## Key concepts and workflow

**Key terms**

* **Arm**: one dosing route.
* **Clone**: one expanded cell.

**The steps**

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


def picture(path: pathlib.Path):
    """A file a browser would take for a PNG. Nothing here decodes it."""
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 64)


# ------------------------------------------------------- the sources are read

sheet = cs.build(make(), check_only=True)
expect(sheet.words > 30, "a cheatsheet with every section is read")
expect(not sheet.warnings, "a cheatsheet inside its caps raises no warning")

text = sheet.html
for word in ("Project summary", "Quick reference", "Key concepts and workflow",
             "Recent work", "Next steps"):
    expect(word in text, f"the page carries the section {word!r}")
expect("A test project" in text, "the page carries the project's name")
expect("whose data it is" in text, "the page carries the subtitle")
expect("11 Nov 2026" in text,
       "the page says when the current source was written")
expect(sheet.built is None, "--check writes no page")

# --------------------------------------------- the project writes its own sections

own = STABLE.replace("## Quick reference",
                     "## Collaborator findings\n\n"
                     "* Their arm survives better.\n\n## Quick reference")
drawn = cs.build(make(stable=own), check_only=True)
expect("Collaborator findings" in drawn.html,
       "a section the skill does not name is drawn")
expect(drawn.sections.index("Collaborator findings")
       < drawn.sections.index("Quick reference"),
       "sections are drawn in the order the source writes them")
expect(drawn.sections[-1] == "Next steps",
       "the current source's sections come after the stable source's")

twice = STABLE + "\n## Project summary\n\n* Again.\n"
expect("twice" in refusal(stable=twice),
       "a section written twice is refused")

stray = "---\nproject: A test project\n---\n\nA line before any heading.\n"
expect("before its first" in refusal(stable=stray),
       "text before the first section is refused")

nameless = STABLE.replace("project: A test project", "images: []")
expect("project:" in refusal(stable=nameless),
       "a cheatsheet with no project name is refused")

# ------------------------------------------------------------------- the caps

many = CURRENT.replace("* The clustering ran.",
                       "\n".join(f"* Thing {i}." for i in range(cs.CAP_RECENT + 1)))
message = refusal(current=many)
expect(str(cs.CAP_RECENT) in message and "Recent work" in message,
       "more recent work than the cap is refused, and the cap is named")

nexts = CURRENT.replace("* Run the audit round.",
                        "\n".join(f"* Then {i}." for i in range(cs.CAP_NEXT + 1)))
expect("Next steps" in refusal(current=nexts),
       "more next steps than the cap is refused")

long_summary = STABLE.replace(
    "One sentence about the question. A second about the approach.",
    " ".join(f"word{i}" for i in range(cs.SUMMARY_WORDS + 10)))
warned = cs.build(make(stable=long_summary), check_only=True)
expect(any("Project summary" in w for w in warned.warnings),
       "a summary too long to take in at a glance is warned about")

fat = STABLE.replace("* **The project**: `/some/host/path`",
                     "\n".join(f"* {' '.join(['word'] * 20)}"
                               for _ in range(cs.CAP_WORDS // 20)))
expect("words" in refusal(stable=fat),
       "a page past its word cap is refused")

wide = STABLE.replace("cd /some/host/path", "cd " + "/dir" * 30)
expect(any("paste" in w for w in cs.build(make(stable=wide),
                                          check_only=True).warnings),
       "a command too wide to paste is warned about")
expect(not any("paste" in w for w in sheet.warnings),
       "a command inside the width raises no warning")

# ----------------------------------------------------------- the front matter

coloned = STABLE.replace("project: A test project",
                         "project: A test project: the second half")
built = cs.build(make(stable=coloned), check_only=True)
expect("A test project: the second half" in built.html,
       "a title with an unquoted colon in it still reaches the page")
expect(any("quotes" in w for w in built.warnings),
       "a title with an unquoted colon is warned about")

unclosed = "---\nproject: A test project\n\n## Project summary\n\nWords.\n"
expect("never closed" in refusal(stable=unclosed),
       "front matter that is never closed is refused")

# ------------------------------------------------------------ empty sections

hollow = STABLE.replace("* **The project**: `/some/host/path`\n", "").replace(
    "```bash\ncd /some/host/path\n```\n", "")
drawn = cs.build(make(stable=hollow), check_only=True)
expect(drawn.left_off == ["Quick reference"],
       "a section with nothing under it is named as left off")
expect("Quick reference" not in drawn.html,
       "a section with nothing under it is left off the page")
expect("Recent work" in drawn.html, "the sections that have words are drawn")

empty_stable = "---\nproject: A test project\n---\n\n## Project summary\n"
empty_current = "---\nupdated: 11 Nov 2026\n---\n\n## Recent work\n"
expect("every section is empty" in refusal(stable=empty_stable,
                                           current=empty_current),
       "a cheatsheet with nothing under any heading is refused")

# ----------------------------------------------------------------- the terms

expect("button" in sheet.html and "Arm" in sheet.html,
       "a key term is drawn as a word the reader can open")
expect("one dosing route" in sheet.html,
       "a key term's meaning is on the page with it")
mixed = STABLE.replace("* **Clone**: one expanded cell.",
                       "* Not a term at all.")
plain = cs.build(make(stable=mixed), check_only=True)
expect("Not a term at all." in plain.html,
       "a group that is not all terms keeps every line it was written with")
alias = STABLE.replace("**Key terms**", "**Terms**")
expect("button" in cs.build(make(stable=alias), check_only=True).html,
       "the label \"Terms\" opens the same row of words")

# The reader rebuilds the page from their own shell, and the login node they
# run it on carries python 3.9.

generator = pathlib.Path(cs.__file__).read_text(encoding="utf-8")
expect("from __future__ import annotations" in generator,
       "the generator carries the import that lets 3.9 read a 3.10 annotation")
try:
    ast.parse(generator, feature_version=(3, 9))
    reads = True
except SyntaxError:
    reads = False
expect(reads, "python 3.9 reads the generator, which is what the login node "
              "the reader rebuilds from runs")

# ------------------------------------------------- the lines that are copied

commands = STABLE.replace(
    "* **The project**: `/some/host/path`",
    "* **The project**: `cd /some/host/path`\n"
    "* **The data**: `cd /some/host/data`")
copied = cs.build(make(stable=commands), check_only=True)
expect('data-copy="cd /some/host/path"' in copied.html,
       "a quick-reference line carries the command it puts on the clipboard")
expect("The data" in copied.html and "cd /some/host/data" in copied.html,
       "every line of the group is drawn, with its own command")
expect("navigator.clipboard" in copied.html
       and "execCommand" in copied.html,
       "the page copies where the browser allows the modern call and where "
       "it does not")
half = commands.replace("* **The data**: `cd /some/host/data`",
                        "* The data is somewhere else.")
loose = cs.build(make(stable=half), check_only=True)
expect("The data is somewhere else." in loose.html
       and 'class="copy"' not in loose.html,
       "a group that is not all commands keeps every line it was written with")
code_terms = STABLE.replace("* **Arm**: one dosing route.",
                            "* **Arm**: `one dosing route`")
expect('class="term"' in cs.build(make(stable=code_terms),
                                  check_only=True).html,
       "a key term whose meaning is written as code is still a term")
held, _, under = sheet.html.partition("</header>")
expect('class="terms"' in held,
       "the row of key terms is held in the title bar, with the portraits")
expect('class="terms"' not in under,
       "and is not drawn a second time in the section it was written in")
expect("header.top .terms {" in sheet.html
       and "border-top" in sheet.html,
       "a line separates the words from the portraits above them")
many = STABLE.replace("* **Arm**: one dosing route.",
                      "\n".join(f"* **Term {n}**: what it means."
                                for n in range(cs.MAX_TERMS + 2)))
expect(any("key terms sit in the title bar" in line
           for line in cs.build(make(stable=many),
                                check_only=True).warnings),
       "a row too long to scan at a glance is reported")
expect(not any("key terms sit in the title bar" in line
               for line in sheet.warnings),
       "a row inside the cap is not reported, however much markup each word takes")
near = STABLE.replace("* **The project**: `/some/host/path`",
                      "* The project: `/some/host/path`")
expect(any("quick-reference row" in line for line
           in cs.build(make(stable=near), check_only=True).warnings),
       "a label and a path with the bold left off is reported, since it reads "
       "as a quick-reference row and is not drawn as one")

# ------------------------------------- every command on the page is clickable

runs = STABLE.replace(
    "## Key concepts and workflow",
    "## Where the work runs\n\n"
    "**On a login node:** it prints the queue.\n\n"
    "```bash\nsqueue -u $USER\n```\n\n"
    "* The lock is at `meta_data/contract.lock.yaml`, which is read each time.\n"
    "* Either `sacct -j JOBID` or `scontrol show job JOBID` says why it ended.\n\n"
    "## Key concepts and workflow")
every = cs.build(make(stable=runs), check_only=True).html
expect('<div class="block" data-copy="squeue -u $USER">' in every,
       "a fenced block is clickable, and copies every line it holds")
expect('<p class="copyline" title="click to copy"'
       ' data-copy="squeue -u $USER">' in every,
       "the words above a block copy that block, which is where the reader "
       "reads what it does")
expect('<li class="copyline" title="click to copy"'
       ' data-copy="meta_data/contract.lock.yaml">' in every,
       "a bullet naming one path is clickable along its whole line")
expect('class="copyline"' not in every.split("Either")[1].split("</li>")[0],
       "a line naming two commands is not clickable as a whole, since a click "
       "on its words could mean either")
expect(every.count('data-copy="sacct -j JOBID"') == 1
       and every.count('data-copy="scontrol show job JOBID"') == 1,
       "each of those two commands is still clickable on its own")
nested = STABLE.replace(
    "* **The project**: `/some/host/path`",
    "* The project is `/some/host/path`\n  * and this sits under it")
expect('class="copyline"' not in cs.build(make(stable=nested),
                                          check_only=True).html,
       "a bullet with bullets under it keeps no click of its own, so a click "
       "on a child copies nothing the child does not say")
expect('<div id="said"' in every and "#said.on" in every,
       "one note at the foot of the page says what was copied")

# -------------------------------------------- the tools behind the key steps

tools = STABLE.replace(
    "## Key concepts and workflow",
    "## Pipeline and tools\n\n"
    "* **Binding calls**: MHCflurry, at 500 nM for both alleles.\n\n"
    "## Key concepts and workflow")
built = cs.build(make(stable=tools), check_only=True)
expect("Pipeline and tools" in built.html and "MHCflurry" in built.html,
       "a section naming the tool behind each key step is drawn")
expect("## Pipeline and tools" in cs.TEMPLATE_STABLE
       and "Pipeline and tools" in cs.TEMPLATE_STABLE_SECTIONS,
       "--init writes that section, so a new sheet starts with it")
expect("Pipeline and tools" in cs.build(make(), check_only=True).left_off
       or "Pipeline and tools" not in sheet.html,
       "a project with no pipeline writes nothing there and the page leaves "
       "the heading off")

# What the line does when it is clicked is the browser's, so it is driven in
# one, which this image has and another may not.
beside = pathlib.Path(__file__).resolve().parent / "test_copy_line.js"
node = shutil.which("node") or shutil.which("nodejs")
if node and beside.exists():
    built = make(stable=commands)
    cs.build(built)
    ran = subprocess.run([node, str(beside), str(built / cs.PAGE_NAME)],
                         capture_output=True, text=True)
    last = (ran.stdout.strip().splitlines() or ["nothing was printed"])[-1]
    expect(ran.returncode == 0 and "0 expectation(s) failed" in ran.stdout,
           f"the clicked line copies, falls back and offers the command: "
           f"{last}")
else:
    print("skip  what a clicked line does is driven in node, which this "
          "image does not carry")

# ---------------------------------------------------------------- the picture

missing = refusal(stable=STABLE.replace(
    "images: []",
    "images:\n  - file: images/none.png\n    caption: a caption"))
expect("not on disk" in missing, "a picture named but not there is refused")

root = make(stable=STABLE.replace(
    "images: []",
    "images:\n  - file: images/face.png\n    caption: a caption"))
picture(root / "images" / "face.png")
drawn = cs.build(root, check_only=True)
expect("data:image/png;base64," in drawn.html,
       "a picture is carried by the page as data")
expect("a caption" in drawn.html, "a picture's caption travels with it")

odd = make(stable=STABLE.replace(
    "images: []",
    "images:\n  - file: images/face.tiff\n    caption: a caption"))
(odd / "images" / "face.tiff").write_bytes(b"\0" * 8)
try:
    cs.build(odd, check_only=True)
    expect(False, "a picture a browser may not draw is refused")
except cs.Refused as exc:
    expect("tiff" in str(exc),
           "a picture a browser may not draw is refused")

crowd = make(stable=STABLE.replace(
    "images: []",
    "images:\n" + "".join(
        f"  - file: images/face{i}.png\n    caption: face {i}\n"
        for i in range(cs.MAX_FACES + 1))))
for i in range(cs.MAX_FACES + 1):
    picture(crowd / "images" / f"face{i}.png")
try:
    cs.build(crowd, check_only=True)
    expect(False, "more pictures than sit beside the title is refused")
except cs.Refused as exc:
    expect(str(cs.MAX_FACES) in str(exc),
           "more pictures than sit beside the title is refused")

# ------------------------------------------------------------------ the links

linked = make(stable=STABLE.replace(
    "images: []",
    "images: []\nlinks:\n  - label: Schedule chart\n"
    "    file: chart.pdf\n    host: /proj/here/chart.pdf"))
(linked / "chart.pdf").write_bytes(b"%PDF-1.4\n")
drawn = cs.build(linked, check_only=True)
expect("Schedule chart" in drawn.html, "a link beside the title is drawn")
expect("file_show?path=%2Fproj%2Fhere%2Fchart.pdf" in drawn.html,
       "a link with a host path is written for the cluster's file viewer")
expect('data-file="chart.pdf"' in drawn.html,
       "the page keeps the path beside it, for a reader who opened it another way")

gone = cs.build(make(stable=STABLE.replace(
    "images: []",
    "images: []\nlinks:\n  - label: Schedule chart\n    file: chart.pdf")),
    check_only=True)
expect(any("not on disk" in w for w in gone.warnings),
       "a link to a file that is not built yet is left off and warned about")
expect("Schedule chart" not in gone.html,
       "a link to a file that is not built yet is not drawn")

unlabelled = refusal(stable=STABLE.replace(
    "images: []", "images: []\nlinks:\n  - url: https://example.org"))
expect("label" in unlabelled, "a link with nothing to click is refused")

# ------------------------------------------------------------- the page itself

expect("position: sticky" in sheet.html,
       "the title stays at the top of the window while the page scrolls")
expect(sheet.html.count("<details open") == len(sheet.sections),
       "every section the page draws can be collapsed")
expect("localStorage" in sheet.html and "catch" in sheet.html,
       "the closed sections are remembered, and storage that is off is caught")
expect("prefers-color-scheme: dark" in sheet.html,
       "the page is drawn for a dark window as well as a light one")

escaped = cs.build(make(stable=STABLE.replace(
    "* **The project**: `/some/host/path`",
    "* Keep <angles> & ampersands.")), check_only=True)
expect("&lt;angles&gt; &amp; ampersands" in escaped.html,
       "characters a browser would read as markup are escaped")
expect("<code>/some/host/path</code>" in sheet.html,
       "a path in backticks is drawn as code")

nested = cs.build(make(stable=STABLE.replace(
    "* **The project**: `/some/host/path`",
    "* The project\n  * Its folder\n")), check_only=True)
expect(nested.html.count("<ul>") >= 2, "a nested bullet stays nested")

stamp = cs.eastern_stamp(dt.datetime(2026, 11, 11, 19, 5,
                                     tzinfo=dt.timezone.utc))
expect("2:05 pm Eastern" in stamp,
       "the time the page was built is Eastern, with am or pm")
expect("19:05" not in stamp and "7:05" not in stamp,
       "no 24-hour clock and no unconverted UTC reaches the page")

expect(chr(8212) not in sheet.html,
       "no em dash reaches the page")

# ---------------------------------------------------------------- the writing

out = make()
built = cs.build(out)
expect(built.built.name == cs.PAGE_NAME,
       f"the page is written to {cs.PAGE_NAME}, the path the reader opens")
expect(built.built.read_text(encoding="utf-8").startswith("<!doctype html>"),
       "what was written is a web page")
expect(not list(out.glob("*.tmp")),
       "the half-written page is not left beside the real one")

fresh = pathlib.Path(tempfile.mkdtemp()) / "cheatsheet"
written = cs.init(fresh)
expect(len(written) == 2, "--init writes both sources")
again = cs.init(fresh)
expect(again == [], "--init leaves a source that is already there alone")
expect(cs.build(fresh, check_only=True).words > 20,
       "what --init writes builds as it stands")

print()
print(f"{len(FAILED)} expectation(s) failed")
sys.exit(1 if FAILED else 0)
