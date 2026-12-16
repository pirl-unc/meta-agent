#!/usr/bin/env python3
"""Gather what the system used against its caps (RES-U01 to RES-U08) and draw it.

Four charts, each drawn in R with ggplot2 by tools/caps_charts.R from the tables this
script writes, and each written twice (RES-U06): the SVG the script draws and a PNG
beside it, because an SVG cannot be opened where the report is read.
  memory   max RSS against the memory requested, one mark per completed run,
           grouped by job name; a run within 0.5% of its request is marked as at its
           ceiling (RES-U02, RES-C18), as tools/tune.py counts it.
  cpu      cpu_time / elapsed against the CPUs requested, one mark per completed
           run, grouped by kind (RES-U03).
  time     elapsed against the time limit, one mark per run that ran, grouped by
           kind; a TIMEOUT run is marked (RES-U04).
  skills   the characters each skill cost over every load in the rows, ranked
           (RES-U05). Rows are counted as written: a session listed under two agent
           names counts twice.

Spools named in --skip are left out (the frozen older layout's agents). A resource with
fewer than MIN_MARKS marks in the window gets a line saying so in place of its chart
(RES-U08), and the same holds for skill rows.

  python3 tools/caps.py --since 2026-10-17 --until 2026-10-31 --out /resource_audit/output/tuning/reports --skip NAME ...
"""
import argparse
import csv
import datetime as dt
import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from tune import mem_mb, time_s, cpu_use, at_ceiling
from redone import load_jobs

from chart_pictures import write_pictures

MIN_MARKS = 2
RUN_FIELDS = ["agent", "job", "name", "kind", "state", "mem_req_gb", "rss_gb", "ceiling", "cpus", "cpu_used", "elapsed_h", "limit_h"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", default="/jobs")
    ap.add_argument("--skill-loads", default="/measured/skill_loads.jsonl")
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--after", default=None, help="UTC time, ISO form: drop runs requested earlier, for a window that starts inside --since's day")
    a = ap.parse_args()
    since, until = dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until)
    after = dt.datetime.fromisoformat(a.after) if a.after else dt.datetime.min
    span = f"{since} to {until}"

    recs = [r for r in load_jobs(a.jobs) if r["agent"] not in a.skip and since <= r["t"].date() <= until and r["t"] >= after
            and r.get("elapsed") and r.get("state") in ("COMPLETED", "FAILED", "TIMEOUT", "OUT_OF_MEMORY", "CANCELLED")]
    rows = []
    for r in recs:
        req = r.get("requested") or {}
        rows.append(dict(agent=r["agent"], job=r["job"], name=r["name"], kind=r["kind"], state=r["state"],
                         mem_req_gb=(mem_mb(req.get("mem")) or 0) / 1024 or "",
                         rss_gb=(mem_mb(r.get("max_rss")) or 0) / 1024 if r.get("max_rss") else "",
                         ceiling=r["state"] == "COMPLETED" and at_ceiling(r),
                         cpus=req.get("cpus") or "", cpu_used=cpu_use(r) if cpu_use(r) is not None else "",
                         elapsed_h=time_s(r["elapsed"]) / 3600,
                         limit_h=time_s(req["time"]) / 3600 if req.get("time") else ""))

    done = [x for x in rows if x["state"] == "COMPLETED"]
    print(f"## Runs that ran, {span}: {len(rows)} ({len(done)} completed) in {len({x['agent'] for x in rows})} spools")
    print("\n### Memory: completed runs at their ceiling\n\n| spool | job | kind | requested | max RSS |\n|---|---|---|---:|---:|")
    for x in sorted((x for x in done if x["ceiling"]), key=lambda x: x["job"]):
        print(f"| {x['agent']} | {x['job']} | {x['kind']} | {x['mem_req_gb']:.0f}G | {x['rss_gb']:.2f}G |")
    print("\n### Memory: runs killed for memory\n")
    for x in rows:
        if x["state"] == "OUT_OF_MEMORY":
            print(f"| {x['agent']} | {x['job']} | {x['kind']} | {x['mem_req_gb']:.0f}G | {x['rss_gb'] or ''} |")
    print("\n### Memory: completed runs per kind, median and largest share of the request\n")
    for k in sorted({x["kind"] for x in done}):
        s = sorted(x["rss_gb"] / x["mem_req_gb"] for x in done if x["kind"] == k and x["rss_gb"] != "" and x["mem_req_gb"])
        if s:
            print(f"| {k} | {len(s)} | {s[len(s)//2]:.0%} | {s[-1]:.0%} |")
    print("\n### CPU: completed runs above 80% of their CPUs\n\n| spool | job | kind | CPUs | used |\n|---|---|---|---:|---:|")
    for x in sorted((x for x in done if x["cpu_used"] != "" and x["cpus"] and x["cpu_used"] > 0.8 * x["cpus"]),
                    key=lambda x: -x["cpu_used"] / x["cpus"]):
        print(f"| {x['agent']} | {x['job']} | {x['kind']} | {x['cpus']} | {x['cpu_used']:.2f} |")
    print("\n### CPU per kind: completed runs, median and largest use per CPU requested\n")
    for k in sorted({x["kind"] for x in done}):
        s = sorted(x["cpu_used"] / x["cpus"] for x in done if x["kind"] == k and x["cpu_used"] != "" and x["cpus"])
        if s:
            print(f"| {k} | {len(s)} | {s[len(s)//2]:.0%} | {s[-1]:.0%} |")
    print("\n### Time: runs that timed out or used over 80% of their limit\n\n| spool | job | kind | state | limit h | elapsed h |\n|---|---|---|---|---:|---:|")
    for x in sorted((x for x in rows if x["limit_h"] and (x["state"] == "TIMEOUT" or x["elapsed_h"] > 0.8 * x["limit_h"])),
                    key=lambda x: x["job"]):
        print(f"| {x['agent']} | {x['job']} | {x['kind']} | {x['state']} | {x['limit_h']:.2f} | {x['elapsed_h']:.2f} |")

    sk = [json.loads(l) for l in Path(a.skill_loads).read_text().splitlines() if l.strip()]
    chars, n, sess, sized = Counter(), Counter(), {}, {}
    for r in sk:
        chars[r["skill"]] += r.get("chars") or 0
        n[r["skill"]] += 1
        sess.setdefault(r["skill"], set()).add((r["agent"], r["session"]))
        sized[r["skill"]] = sized.get(r["skill"], False) or bool(r.get("chars"))
    first, last = min((r["at"] for r in sk), default=""), max((r["at"] for r in sk), default="")
    print(f"\n## Skill loads: {len(sk)} rows, {first} to {last}, {sum(chars.values()):,} characters\n")
    print("| skill | loads | sessions (agent, session pairs) | characters |\n|---|---:|---:|---:|")
    for k in sorted(n, key=lambda k: (-chars[k], -n[k])):
        print(f"| {k} | {n[k]} | {len(sess[k])} | {chars[k]:,}{'' if sized[k] else ' (size not in the rows)'} |")

    out = Path(a.out)
    marks = {"memory": sum(x["rss_gb"] != "" and x["mem_req_gb"] != "" for x in done),
             "cpu": sum(x["cpu_used"] != "" and x["cpus"] != "" for x in done),
             "time": sum(x["limit_h"] != "" for x in rows),
             "skills": sum(sized.values())}
    # An empty path tells the R script to leave that chart out (RES-U08)
    svgs = {p: out / f"{until}_caps_{p}.svg" if m >= MIN_MARKS else "" for p, m in marks.items()}
    for p, m in marks.items():
        if m < MIN_MARKS:
            print(f"too few records for the {p} chart: {m} mark(s), {span}; none drawn")
    drawn = [Path(v) for v in svgs.values() if v]
    if not drawn:
        return
    with tempfile.TemporaryDirectory() as tmp:
        f1, f2 = Path(tmp) / "runs.csv", Path(tmp) / "skills.csv"
        with f1.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=RUN_FIELDS)
            w.writeheader()
            w.writerows(rows)
        with f2.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["skill", "chars", "loads", "sized"])
            for k in sorted(n, key=lambda k: (-chars[k], -n[k])):
                w.writerow([k, chars[k], n[k], sized[k]])
        skill_span = f"{first[:10]} to {last[:10]}"
        subprocess.run(["Rscript", str(Path(__file__).with_name("caps_charts.R")), str(f1), str(f2),
                        *map(str, svgs.values()), span, skill_span], check=True)
    for s, p in zip(drawn, write_pictures(drawn)):
        print(f"wrote {s}\nwrote {p}")


if __name__ == "__main__":
    main()
