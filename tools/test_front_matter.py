#!/usr/bin/env python3
"""Checks for tools/front_matter.py: that it reads what PyYAML reads.

What this pins:

* a plain `key: value` line, a quoted value, and a key whose value is an
  indented list all read as PyYAML reads them;
* a key written with an empty value and a list under it reads as that list, not
  as nothing, which is how `supersedes:` is written;
* a file with no front matter, and one whose front matter is never closed, both
  give an empty mapping and leave the text alone;
* the body after the front matter is returned whole.

The one difference from PyYAML is deliberate: a value of digits stays a string
here, because every caller compares these as text, so the comparisons below read
PyYAML's values as text too.

    python3 /workspace/tools/test_front_matter.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import front_matter  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


SAMPLES = [
    "---\nproject: Hess_DH82_Neoantigen_2026\ngenerated: 20261218\n---\n# A title\n",
    "---\nproject: \"A name: with a colon\"\nas_of: 20261218\n---\nbody\n",
    "---\ngenerated_by: exporter/update_archive.js\nsupersedes:\n  - notes/old.md\n"
    "  - notes/older.md\n---\nbody\n",
    "# No front matter at all\n",
    "---\nnever: closed\n",
]

try:
    import yaml
except ImportError:
    yaml = None

for sample in SAMPLES:
    matter, body = front_matter.read(sample)
    if yaml and sample.startswith("---") and "\n---" in sample[3:]:
        end = sample.find("\n---", 3)
        theirs = yaml.safe_load(sample[3:end]) or {}
        as_text = {k: (v if isinstance(v, list) else str(v))
                   for k, v in theirs.items()}
        expect(f"reads {list(theirs)[0]} as PyYAML does", matter, as_text)
        expect("and returns the body whole", body, sample[end + 4:])
    elif not sample.startswith("---"):
        expect("a file with no front matter gives nothing and keeps its text",
               (matter, body), ({}, sample))
    else:
        expect("front matter that is never closed gives nothing",
               (matter, body), ({}, sample))

matter, _ = front_matter.read(SAMPLES[2])
expect("a list under an empty key reads as that list",
       matter["supersedes"], ["notes/old.md", "notes/older.md"])

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
