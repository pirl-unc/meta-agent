#!/usr/bin/env python3
"""What tool_index.py must accept and must refuse.

The store lists what an analysis executes, so a record that does not say where a
file came from, or whose checksum or size is missing, must not reach the index: an
index that lists a malformed record asserts that the record is usable. Run it with
`python3 tools/test_tool_index.py`; it prints a line per case and exits non-zero on
the first failure.
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tool_index  # noqa: E402

GOOD = """\
tool: picard
version: v2.27.5
date: 2026-10-02
requested_by: someone@example.invalid
requested_for:
  project: A_Project
  step: the step that needs it
source: https://example.invalid/picard.jar
files:
  - name: lib/picard.jar
    sha256: aaaa
    size_bytes: 30
total_size_bytes: 30
"""


def check(label, ok):
    print(f"{'ok  ' if ok else 'FAIL'} {label}")
    return 0 if ok else 1


def store(td, where="picard/versions/v2.27.5", text=GOOD):
    d = Path(td) / where
    d.mkdir(parents=True)
    (d / "BUILD.yaml").write_text(text)
    return Path(td)


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as td:
        root = store(td)
        text, rows, faults = tool_index.build(root)
        bad += check("a complete record gives one row and no fault",
                     len(rows) == 1 and faults == [] and "picard/versions/v2.27.5" in text)
        bad += check("the row carries the project that asked for the tool",
                     rows[0]["project"] == "A_Project" and rows[0]["files"] == 1)

    with tempfile.TemporaryDirectory() as td:
        root = store(td, text=GOOD.replace("source: https://example.invalid/picard.jar\n", ""))
        bad += check("a record with no source is a fault, so nothing is written",
                     any("no source" in f for f in tool_index.build(root)[2]))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, text=GOOD.replace("    sha256: aaaa\n", ""))
        bad += check("a file with no checksum is a fault",
                     any("has no sha256" in f for f in tool_index.build(root)[2]))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, text=GOOD.replace("total_size_bytes: 30", "total_size_bytes: 31"))
        bad += check("a total that is not the sum of the files' sizes is a fault",
                     any("is not the sum" in f for f in tool_index.build(root)[2]))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, where="picard/versions/2.27.5",
                     text=GOOD.replace("version: v2.27.5", "version: 2.27.5"))
        bad += check("a version directory without a leading v is a fault",
                     any("does not start with v" in f for f in tool_index.build(root)[2]))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, text=GOOD.replace("tool: picard", "tool: bcftools"))
        bad += check("a record that disagrees with its own directory is a fault",
                     any("disagrees with the directory" in f for f in tool_index.build(root)[2]))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, text=GOOD + "built_in: /path/to/agent_r.sif\n")
        rows = tool_index.build(root)[1]
        bad += check("the image a compiled tool was built in is carried into the index",
                     rows[0]["built_in"].endswith("agent_r.sif"))

    with tempfile.TemporaryDirectory() as td:
        root = store(td)
        bad += check("a jar needs no built_in, so the column is empty rather than a fault",
                     tool_index.build(root)[1][0]["built_in"] == ""
                     and tool_index.build(root)[2] == [])

    # A release of data a tool downloads: listed, and held to its own shape.
    DATA = """\
tool: mhcflurry
release: models_class1_presentation.20200611
date: 2026-10-17
requested_by: someone@example.invalid
requested_for:
  project: A_Project
  step: which alleles that release holds
source:
  url: https://example.invalid/models.tar.bz2
  sha256: bbbb
contents:
  - name: supported_alleles.txt
    sha256: cccc
    size_bytes: 12
total_size_bytes: 12
"""
    with tempfile.TemporaryDirectory() as td:
        root = store(td, where="mhcflurry/data/models_class1_presentation.20200611",
                     text=DATA)
        text, rows, faults = tool_index.build(root)
        bad += check("a data release is listed, under the release that names it",
                     faults == [] and len(rows) == 1
                     and rows[0]["kind"] == "data"
                     and rows[0]["version"] == "models_class1_presentation.20200611"
                     and rows[0]["source"].endswith("models.tar.bz2"))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, where="mhcflurry/data/models_class1_presentation.20200611",
                     text=DATA.replace("  sha256: bbbb\n", ""))
        bad += check("a data release with no checksum on its source is a fault",
                     any("source has no sha256" in f
                         for f in tool_index.build(root)[2]))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, where="mhcflurry/data/another_release", text=DATA)
        bad += check("a data release that disagrees with its own directory is a fault",
                     any("disagrees with the directory" in f
                         for f in tool_index.build(root)[2]))

    with tempfile.TemporaryDirectory() as td:
        root = store(td, where="picard/repo")
        bad += check("a tool's repo/ is not read as a built version",
                     tool_index.build(root)[1] == [] and tool_index.build(root)[2] == [])

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "bcftools" / "repo").mkdir(parents=True)
        bad += check("a tool requested but not yet built is no fault",
                     tool_index.build(root)[1] == [] and tool_index.build(root)[2] == [])

    print()
    print("all cases pass" if not bad else f"{bad} case(s) failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
