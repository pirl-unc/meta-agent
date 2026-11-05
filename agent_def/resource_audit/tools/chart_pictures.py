#!/usr/bin/env python3
"""Write a PNG beside each chart this agent draws, because an SVG cannot be opened.

The charts are drawn in R as SVG, which is text and which this repository tracks. The
user reads them in RStudio, which displays a PNG, a PDF or an HTML page and shows an SVG
as its markup, so a chart written only as SVG cannot be looked at where it is read. Each
chart is therefore written twice: the SVG the R script draws, and a PNG rendered from it
here, with the same name. It is the way Heimdall's scorecard is rendered, and `CairoSVG`
is pinned in both agent images, so no image changes and nothing else has to be installed.

    from chart_pictures import write_pictures
    pngs = write_pictures(svgs)      # [Path, ...], one per chart, beside each SVG

`SCALE` is what keeps the axis labels sharp: the R scripts draw 11 to 13 inches wide at
96 pixels to the inch, which is soft on a high-resolution screen at full width.
"""
from pathlib import Path

import cairosvg

SCALE = 2


def write_pictures(svgs, scale=SCALE):
    """Render each SVG as a PNG of the same name beside it, and return the PNG paths.

    A missing chart raises rather than being skipped: the R script is supposed to have
    written it, so a gap here is that script having failed quietly, and a pass that says
    it wrote a chart it did not write is worse than one that stops.
    """
    out = []
    for svg in svgs:
        svg = Path(svg)
        if not svg.is_file():
            raise FileNotFoundError(f"no chart to render: {svg}")
        png = svg.with_suffix(".png")
        cairosvg.svg2png(url=str(svg), write_to=str(png), scale=scale)
        out.append(png)
    return out
