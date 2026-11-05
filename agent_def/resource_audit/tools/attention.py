#!/usr/bin/env python3
"""Count what the system asked of the user (RES-R10 to RES-R14) and draw it as SVG.

Reads /measured/attention_calls.jsonl, one row per occasion an agent handed the user a
command, sent a push to the phone, or took a turn from them. A call is a command or a
push; a turn the user took is the attention there was to ask for, counted beside the
calls and never among them. The rows hold no question put in prose, so every count of
calls is a lower bound (RES-R14). Writes <out>/<until>_attention_over_time.svg, drawn in
R with ggplot2 by tools/attention_charts.R, with a PNG of the same name beside it
(RES-R13), and prints the tables the report quotes.

  python3 tools/attention.py --since 2026-11-03 --until 2026-11-05 --after 2026-11-03T14:51:46 --out /resource_audit/output/tuning/reports
"""
import argparse
import csv
import datetime as dt
import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from redone import parse_at

from chart_pictures import write_pictures

CMD, PUSH, TURN = "a command to run", "a push to the phone", "a turn the user took"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="/measured/attention_calls.jsonl")
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--after", default=None, help="UTC time, ISO form: drop what is earlier")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    since, until = dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until)
    after = dt.datetime.fromisoformat(a.after) if a.after else dt.datetime.min
    rows = [json.loads(l) for l in Path(a.rows).read_text().splitlines() if l.strip()]
    newest = max(r["at"] for r in rows)
    for r in rows:
        r["t"] = parse_at(r["at"]).replace(tzinfo=None)
        r["day"] = dt.date.fromisoformat(r["at_eastern"][:10])
    rows = [r for r in rows if since <= r["day"] <= until and r["t"] >= after]
    span_days = (max(r["t"] for r in rows) - (after if a.after else min(r["t"] for r in rows))).total_seconds() / 86400
    by = Counter(r["kind"] for r in rows)
    print(f"## Rows: {len(rows)} in the window, newest row in the file {newest}, {span_days:.2f} days")
    print(f"commands {by[CMD]}, pushes {by[PUSH]}, turns {by[TURN]}; calls a day {(by[CMD] + by[PUSH]) / span_days:.1f}, turns a day {by[TURN] / span_days:.1f}")
    sessions = len({r["session"] for r in rows})
    print(f"sessions {sessions}; {sum(not r.get('at_exact', True) for r in rows)} rows carry no time of their own")

    print("\n| agent | commands | pushes | calls | calls a day | turns the user took |\n|---|---:|---:|---:|---:|---:|")
    agents = Counter((r["agent"], r["kind"]) for r in rows)
    names = {r["agent"] for r in rows}
    calls = {n: agents[(n, CMD)] + agents[(n, PUSH)] for n in names}
    for n in sorted(names, key=lambda n: (-calls[n], -agents[(n, TURN)], n)):
        print(f"| {n} | {agents[(n, CMD)]} | {agents[(n, PUSH)]} | {calls[n]} | {calls[n] / span_days:.1f} | {agents[(n, TURN)]} |")

    print("\n| agent | where the command runs | commands |\n|---|---|---:|")
    places = Counter((r["agent"], r["place"]) for r in rows if r["kind"] == CMD)
    for (n, p), v in sorted(places.items(), key=lambda kv: (-calls[kv[0][0]], -kv[1])):
        print(f"| {n} | {p} | {v} |")
    print("\n| where the command runs | commands |\n|---|---:|")
    for p, v in Counter(r["place"] for r in rows if r["kind"] == CMD).most_common():
        print(f"| {p} | {v} |")

    print("\n| day (Eastern) | commands | pushes | turns the user took |\n|---|---:|---:|---:|")
    days = [since + dt.timedelta(n) for n in range((until - since).days + 1)]
    daily = Counter((r["day"], r["kind"]) for r in rows)
    for d in days:
        print(f"| {d} | {daily[(d, CMD)]} | {daily[(d, PUSH)]} | {daily[(d, TURN)]} |")

    print("\n| session | agent | pushes |\n|---|---|---:|")
    for (s, n), v in Counter((r["session"], r["agent"]) for r in rows if r["kind"] == PUSH).most_common(8):
        print(f"| {s[:8]} | {n} | {v} |")

    svg = Path(a.out) / f"{until}_attention_over_time.svg"
    with tempfile.TemporaryDirectory() as tmp:
        f1 = Path(tmp) / "days.csv"
        with f1.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["day", "kind", "n"])
            for d in days:
                for k in (CMD, PUSH, TURN):
                    w.writerow([d.isoformat(), k, daily[(d, k)]])
        subprocess.run(["Rscript", str(Path(__file__).with_name("attention_charts.R")), str(f1), str(svg),
                        f"{since} to {until}"], check=True)
    png, = write_pictures([svg])
    print(f"\nwrote {svg}\nwrote {png}")


if __name__ == "__main__":
    main()
