#!/usr/bin/env python3
"""Self-test for chart_pictures.py: every chart gets a picture, and a gap stops the pass.

The hazard is a pass that reports a chart it did not write. A chart the R script failed
to draw must raise here rather than be skipped, and the SVG the script did draw must be
left exactly as it is, because this repository tracks it.

    python3 tools/test_chart_pictures.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chart_pictures  # noqa: E402

FAILED = []

SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100" viewBox="0 0 200 100">
  <rect x="0" y="0" width="200" height="100" fill="#f7f7f7"/>
  <rect x="10" y="40" width="120" height="20" fill="#1f77b4"/>
  <text x="10" y="30" font-size="12">communication-style</text>
</svg>
"""


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)
        if detail:
            print("      " + str(detail).strip().replace("\n", " | ")[:300])


def png_size(path):
    """(width, height) from the PNG header, so the test reads the file rather than a library."""
    b = path.read_bytes()
    expect(b[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is a PNG")
    return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")


def main():
    d = pathlib.Path(tempfile.mkdtemp())
    one, two = d / "2026-01-01_caps_memory.svg", d / "2026-01-01_caps_cpu.svg"
    one.write_text(SVG)
    two.write_text(SVG)
    before = one.read_text()

    print("every chart gets a picture of the same name")
    made = chart_pictures.write_pictures([one, two])
    expect([p.name for p in made] == ["2026-01-01_caps_memory.png", "2026-01-01_caps_cpu.png"],
           "one PNG per chart, named for the chart", [p.name for p in made])
    expect(all(p.parent == d for p in made), "each written beside its own chart")
    expect(all(p.is_file() and p.stat().st_size > 0 for p in made), "each has content")

    print("\nthe picture is drawn above the chart's own size")
    w, h = png_size(made[0])
    expect((w, h) == (400, 200), f"a 200 by 100 chart renders at twice that, not {w} by {h}")
    w1, h1 = png_size(chart_pictures.write_pictures([one], scale=1)[0])
    expect((w1, h1) == (200, 100), f"and the scale is what sets it, not {w1} by {h1}")

    print("\nthe chart itself is untouched")
    expect(one.read_text() == before, "the SVG is left exactly as the R script wrote it")

    print("\na chart the R script did not write stops the pass")
    missing = d / "2026-01-01_caps_time.svg"
    try:
        chart_pictures.write_pictures([one, missing])
        expect(False, "a missing chart raises")
    except FileNotFoundError as e:
        expect("2026-01-01_caps_time.svg" in str(e), "a missing chart raises, naming it", str(e))
    expect(not (d / "2026-01-01_caps_time.png").exists(),
           "and no picture is left behind for the chart that is not there")

    print()
    print(f"{len(FAILED)} expectation(s) failed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
