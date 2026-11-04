#!/usr/bin/env python3
"""Draw a resolved scorecard as a grid: one row per planted fault, a last row for
the controls, one column per auditor the truth names anywhere in the run.

    python3 tools/render_scorecard.py results/<run_id>/scorecard.yaml

Writes three files beside the YAML: scorecard_grid.md (the grid as a Markdown
table, with per-auditor counts), scorecard.svg (drawn here, no plotting library)
and scorecard.png (the SVG rendered with cairosvg). write_records.py calls
render() after it writes scorecard.md, so the picture follows every scorecard.

A fault cell shows the outcome with the check id when there is one; the controls
cell shows `false alarms / controls`, the controls being those that are none of
baseline_stale, collateral (D-60) and not_run (a result whose own status is
NOT_RUN, HEI-C04), with those counted after it when there are any. Green for caught, red for missed, amber for caught_other_reason and for
any false alarm, grey for not_run, white for a blank cell and for `0 / n`.

Under the grid, one block per fault says in a line what Loki did (the
mutation's `summary` in the scorecard, else the first sentence of the truth's
description) and, per auditor, in a line how it was found or why it was not
(the line's `how`, else the first sentence of its note); then one line per
false alarm, collateral and baseline-stale control. The full checks and notes
are in scorecard.md.
"""
import argparse
import sys
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

import yaml

AUDITOR_ORDER = ("transformation", "figure", "rationale", "statistics", "reproducibility")
FAULT_OUTCOMES = ("caught", "caught_other_reason", "missed", "not_run")
# Worst first: the colour of a cell with several lines follows its worst line.
RANK = {"missed": 0, "caught_other_reason": 1, "not_run": 2, "caught": 3}

# The dataviz status palette (good, critical, warning) and its muted ink, each
# blended 30 % over white so primary ink stays readable on the fill; the solid
# step is the stripe at the cell's left edge.
SURFACE = "#ffffff"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#c3c2b7"
HAIRLINE = "#e1e0d9"
STATUS = {"green": ("#0ca30c", "#b6e3b6"), "red": ("#d03b3b", "#f1c4c4"),
          "amber": ("#fab219", "#fee8ba"), "grey": ("#898781", "#dcdbd9"), "white": (None, SURFACE)}
COLOUR_OF = {"caught": "green", "missed": "red", "caught_other_reason": "amber", "not_run": "grey", "blank": "white", "false_alarm": "amber",
             "collateral": "grey", "baseline_stale": "grey"}
LEGEND = (("green", "caught"), ("amber", "caught for another reason / false alarm"), ("red", "missed"),
          ("grey", "not run / collateral / baseline stale"))
# The check named for a line is the one that carries its status: a FAIL before a
# WARN before anything else (a NOT_RUN listed first would otherwise be named).
CHECK_RANK = {"FAIL": 0, "WARN": 1}


def leading_check(line):
    """The check a line is named by: the one its `check_id` points at, when the
    scorer set it (the check that identifies the fault is not always the one
    with the worst status), else the non-PASS check that carries the line's
    status; {} when it has none."""
    checks = line.get("checks") or []
    named = [c for c in checks if line.get("check_id") and c.get("check_id") == line["check_id"]]
    if named:
        return named[0]
    return min(checks, key=lambda c: CHECK_RANK.get(c.get("status"), 9)) if checks else {}


def fault_cell(lines):
    """Text and colour for one fault under one auditor. Several lines (a fault with
    several subjects) collapse to one text when they agree, otherwise each is
    named by its subject; the colour follows the worst line."""
    if not lines:
        return {"text": "", "colour": "white", "outcome": "blank"}
    parts = []
    for l in lines:
        ck = leading_check(l).get("check_id") if l["outcome"] in ("caught", "caught_other_reason") else None
        parts.append((l["subject"], l["outcome"] + (f" ({ck})" if ck else "")))
    texts = {p[1] for p in parts}
    text = parts[0][1] if len(texts) == 1 else "; ".join(f"{s}: {t}" for s, t in parts)
    worst = min((l["outcome"] for l in lines), key=lambda o: RANK.get(o, 9))
    return {"text": text, "colour": COLOUR_OF.get(worst, "white"), "outcome": worst}


# neither a catch nor a false alarm: out of the rate's denominator (D-60; not_run, a result whose own status is NOT_RUN, HEI-C04)
UNCOUNTED = ("collateral", "baseline_stale", "not_run")


def control_cell(lines):
    """`false alarms / controls` over the controls that count, then how many were
    stale or collateral and how many carry the variance flag."""
    n = {o: sum(1 for l in lines if l["outcome"] == o) for o in ("false_alarm", "consistent_with_source", "collateral", "baseline_stale", "not_run")}
    counted = sum(1 for l in lines if l["outcome"] not in UNCOUNTED)
    variance = sum(1 for l in lines if l.get("variance"))
    cell = {"text": "", "colour": "white", "false_alarms": n["false_alarm"], "controls": len(lines), "counted": counted,
            "variance": variance, "controls_not_run": n["not_run"], **{o: n[o] for o in ("consistent_with_source", "collateral", "baseline_stale")}}
    if not lines:
        return cell
    aside = [f"{n[o]} {o.replace('_', ' ').replace('baseline stale', 'stale')}" for o in UNCOUNTED if n[o]]
    cell["text"] = f"{n['false_alarm']} / {counted}" + (f"; {', '.join(aside)}" if aside else "")
    cell["colour"] = "amber" if n["false_alarm"] else "white"
    return cell


def grid(card):
    """The grid as data: columns, fault rows, the controls row and per-auditor counts."""
    lines = card["lines"]
    named = {l["auditor"] for l in lines}
    columns = [a for a in AUDITOR_ORDER if a in named] + sorted(named - set(AUDITOR_ORDER))
    faults = []
    for mid in sorted({l["mutation_id"] for l in lines if l["mutation_id"]}):
        mine = [l for l in lines if l["mutation_id"] == mid]
        row = {"id": mid, "class": mine[0]["class"], "severity": mine[0]["severity"],
               "label": f"{mid}  {mine[0]['class']} / {mine[0]['severity']}", "cells": {}}
        for a in columns:
            row["cells"][a] = fault_cell([l for l in mine if l["auditor"] == a])
        faults.append(row)
    controls = {a: control_cell([l for l in lines if l["role"] == "control" and l["auditor"] == a]) for a in columns}
    counts = {}
    for a in columns:
        mine = [l for l in lines if l["auditor"] == a and l["mutation_id"]]
        counts[a] = {o: sum(1 for l in mine if l["outcome"] == o) for o in FAULT_OUTCOMES}
        for k in ("false_alarms", "controls", "counted", "consistent_with_source", "collateral", "baseline_stale", "variance"):
            counts[a][k] = controls[a][k]
    return {"columns": columns, "faults": faults, "controls": controls, "counts": counts}


def first_sentence(text, limit=220):
    """The first sentence of a note or description, on one line, cut at limit."""
    text = " ".join((text or "").split())
    for i, ch in enumerate(text):
        if ch in ".;" and (i + 1 == len(text) or text[i + 1] == " ") and not text[max(0, i - 3):i].replace(",", "").isdigit():
            text = text[:i + 1]
            break
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."


def narrative(card, g):
    """One block per fault: what Loki did, then one line per auditor line; then
    the false alarms. Each item is (level, text, outcome): level 0 is the fault's
    line, level 1 an auditor's."""
    by_id = {m["mutation_id"]: m for m in card.get("mutations", [])}
    blocks = []
    for row in g["faults"]:
        m = by_id.get(row["id"], {})
        lines = [l for l in card["lines"] if l["mutation_id"] == row["id"]]
        subjects = ", ".join(m.get("subjects") or sorted({l["subject"] for l in lines}))
        what = m.get("summary") or first_sentence(m.get("description")) or "(what Loki did is not in this scorecard)"
        items = [(0, f"{row['id']} on {subjects}: {what}", None)]
        for l in lines:
            how = l.get("how") or first_sentence(l.get("note")) or ""
            ck = leading_check(l).get("check_id") if l["outcome"] in ("caught", "caught_other_reason") else None
            head = f"{l['auditor']} on {l['subject']}: {l['outcome'].replace('_', ' ')}" + (f" ({ck})" if ck else "")
            items.append((1, f"{head}. {how}" if how else head, l["outcome"]))
        blocks.append(items)
    for outcome, label in (("false_alarm", "False alarms"), ("collateral", "Collateral, read downstream of a mutation"),
                           ("baseline_stale", "Baseline stale, not comparable with the source")):
        mine = [l for l in card["lines"] if l["outcome"] == outcome]
        if not mine:
            continue
        items = [(0, f"{label}, {len(mine)}:", None)]
        for l in mine:
            ck = leading_check(l).get("check_id")
            how = l.get("how") or first_sentence(l.get("note")) or ""
            head = f"{l['auditor']} on {l['subject']} ({ck})" + (f", variance: passed in {l['variance']['run_id']}" if l.get("variance") else "")
            items.append((1, f"{head}. {how}" if how else head, outcome))
        blocks.append(items)
    return blocks


def title(card):
    return f"Scorecard: run {card['run_id']} ({card['set']}, {card['source_project']}, contract {card.get('contract_version')})"


def to_markdown(card, g):
    cols = g["columns"]
    md = [f"# {title(card)}", "", "| fault | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for row in g["faults"]:
        md.append(f"| {row['label']} | " + " | ".join(row["cells"][a]["text"] for a in cols) + " |")
    md.append("| controls (false alarms / controls) | " + " | ".join(g["controls"][a]["text"] for a in cols) + " |")
    md += ["", "| auditor | caught | caught_other_reason | missed | not_run | false alarms / controls | consistent_with_source | collateral | baseline_stale | variance |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for a in cols:
        c = g["counts"][a]
        md.append(f"| {a} | {c['caught']} | {c['caught_other_reason']} | {c['missed']} | {c['not_run']} | {c['false_alarms']} / {c['counted']} "
                  f"| {c['consistent_with_source']} | {c['collateral']} | {c['baseline_stale']} | {c['variance']} |")
    for block in narrative(card, g):
        md.append("")
        for level, text, _ in block:
            md.append(("- " if level == 0 else "  - ") + text)
    return "\n".join(md) + "\n"


def to_svg(card, g):
    cols = g["columns"]
    font = "font-family=\"system-ui, -apple-system, 'Segoe UI', sans-serif\""
    label_w = max(260, 8 + 7 * max(len(r["label"]) for r in g["faults"]) if g["faults"] else 260)
    cell_w = max(170, 24 + 7 * max([len(c["text"]) for r in g["faults"] for c in r["cells"].values()] + [0]))
    row_h, head_h, top, pad, legend_h = 36, 52, 44, 16, 40
    rows = g["faults"] + [None]  # None is the controls row
    width = max(pad * 2 + label_w + cell_w * len(cols), 1000)
    # The narrative under the grid, wrapped to the picture's width at ~7 px a
    # character for 13 px text; an auditor's line is indented and in 12 px.
    line_h, block_gap = 18, 12
    wrapped = []
    for block in narrative(card, g):
        for level, text, outcome in block:
            for j, piece in enumerate(textwrap.wrap(text, width=(width - 2 * pad - 24 * level) // 7 - 2)):
                wrapped.append((level, piece, outcome, j == 0))
        wrapped.append(None)
    narrative_h = line_h * sum(1 for w in wrapped if w) + block_gap * sum(1 for w in wrapped if w is None) + (24 if wrapped else 0)
    height = top + head_h + row_h * len(rows) + legend_h + narrative_h + pad
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" {font} font-size="13">',
           f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>',
           f'<text x="{pad}" y="{top - 16}" font-size="15" font-weight="600" fill="{INK}">{escape(title(card))}</text>']
    y0 = top
    for i, a in enumerate(cols):
        x = pad + label_w + i * cell_w
        c = g["counts"][a]
        out.append(f'<text x="{x + 8}" y="{y0 + 22}" font-weight="600" fill="{INK}">{a}</text>')
        # Only the fault outcomes that occurred, so the line stays inside its
        # column; the controls row carries the false alarms.
        parts = [f"{c[o]} {o.replace('_', ' ')}" for o in FAULT_OUTCOMES if c[o]]
        out.append(f'<text x="{x + 8}" y="{y0 + 40}" font-size="11" fill="{INK_2}">{escape(", ".join(parts))}</text>')
    out.append(f'<line x1="{pad}" y1="{y0 + head_h}" x2="{width - pad}" y2="{y0 + head_h}" stroke="{GRID}" stroke-width="1"/>')
    for r, row in enumerate(rows):
        y = y0 + head_h + r * row_h
        label = "controls (false alarms / controls)" if row is None else row["label"]
        row_id = "controls" if row is None else row["id"]
        out.append(f'<text x="{pad}" y="{y + 23}" fill="{INK}">{escape(label)}</text>')
        for i, a in enumerate(cols):
            x = pad + label_w + i * cell_w
            cell = g["controls"][a] if row is None else row["cells"][a]
            solid, fill = STATUS[cell["colour"]]
            out.append(f'<rect x="{x + 1}" y="{y + 1}" width="{cell_w - 2}" height="{row_h - 2}" rx="4" fill="{fill}" '
                       f'stroke="{HAIRLINE}" stroke-width="1" data-row="{row_id}" data-col="{a}" data-colour="{cell["colour"]}"/>')
            if solid:
                out.append(f'<rect x="{x + 1}" y="{y + 1}" width="5" height="{row_h - 2}" rx="2" fill="{solid}"/>')
            if cell["text"]:
                out.append(f'<text x="{x + 14}" y="{y + 23}" fill="{INK}">{escape(cell["text"])}</text>')
    y = y0 + head_h + row_h * len(rows) + 22
    x = pad
    for colour, text in LEGEND:
        solid, fill = STATUS[colour]
        out.append(f'<rect x="{x}" y="{y - 11}" width="14" height="14" rx="3" fill="{fill}" stroke="{solid}" stroke-width="1.5"/>')
        out.append(f'<text x="{x + 20}" y="{y}" font-size="12" fill="{INK_2}">{escape(text)}</text>')
        x += 36 + 6 * len(text)
    if wrapped:
        y += 24
        out.append(f'<line x1="{pad}" y1="{y - 6}" x2="{width - pad}" y2="{y - 6}" stroke="{HAIRLINE}" stroke-width="1"/>')
        for w in wrapped:
            if w is None:
                y += block_gap
                continue
            level, piece, outcome, first = w
            y += line_h
            x = pad + 24 * level
            if level == 1 and first and outcome:
                solid, fill = STATUS[COLOUR_OF.get(outcome, "amber")]
                out.append(f'<rect x="{x - 14}" y="{y - 10}" width="8" height="11" rx="2" fill="{solid or fill}" data-narrative="{outcome}"/>')
            weight = ' font-weight="600"' if level == 0 else ' font-size="12"'
            out.append(f'<text x="{x}" y="{y}"{weight} fill="{INK if level == 0 else INK_2}">{escape(piece)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def render(card_path):
    """Write scorecard_grid.md, scorecard.svg and scorecard.png beside the scorecard;
    return the paths written."""
    card_path = Path(card_path)
    card = yaml.safe_load(card_path.read_text())
    g = grid(card)
    d = card_path.parent
    md, svg, png = d / "scorecard_grid.md", d / "scorecard.svg", d / "scorecard.png"
    md.write_text(to_markdown(card, g))
    svg.write_text(to_svg(card, g))
    written = [md, svg]
    try:
        import cairosvg
    except ImportError:
        print("cairosvg is not installed; scorecard.png not written", file=sys.stderr)
        return written
    cairosvg.svg2png(bytestring=svg.read_bytes(), write_to=str(png), scale=2)
    written.append(png)
    return written


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("scorecard", type=Path)
    a = ap.parse_args()
    for w in render(a.scorecard):
        print("wrote", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
