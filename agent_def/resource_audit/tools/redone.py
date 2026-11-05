#!/usr/bin/env python3
"""Count the work the system did twice (RES-R01 to RES-R06) and draw it as SVG.

Three parts:
  replies  redone_work/replies.jsonl, one row per reply a Stop hook refused,
           costed in the characters written again.
  jobs     every spool/<agent>/<job>/status.yaml whose state is not COMPLETED and
           that a later request of the same agent and name repeated, costed in the
           elapsed time it held and the CPUs it held for that time.
  skills   /measured/skill_loads.jsonl, one row per skill a session loaded; a row
           whose nth_in_session is 2 or more is a second load of a skill the session
           already held (RES-R08), costed in the characters of its SKILL.md. A
           session listed under two agent names (an agent's older and tree names)
           is counted once, under both names joined.

A job's cause is what its record names: the state (OUT_OF_MEMORY, TIMEOUT) or the
reason it holds. A record that names neither is counted as "the record does not
say why", never classified by guess. Names are matched with a trailing ".R"
dropped, because agents submit one script under both forms.

Writes <out>/<date>_redone_over_time.svg and <out>/<date>_redone_causes.svg, drawn
in R with ggplot2 by tools/redone_charts.R from two tables this script writes, each
with a PNG of the same name beside it (RES-R04), and prints the tables the report
quotes.

  python3 tools/redone.py --since 2026-10-16 --until 2026-10-29 [--skills-since 2026-09-22] --out /resource_audit/output/tuning/reports
"""
import argparse
import datetime as dt
import json
import re
import csv
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from tune import time_s

from chart_pictures import write_pictures

DONE = {"COMPLETED"}
LIVE = {"RUNNING", "PENDING", None}


def parse_at(s):
    s = str(s).replace("Z", "+00:00")
    if re.search(r"[+-]\d{4}$", s):
        s = s[:-2] + ":" + s[-2:]
    return dt.datetime.fromisoformat(s)


def job_key(name):
    return re.sub(r"\.R$", "", name)


def job_cause(r):
    """The cause the record names, or None when it names none."""
    st, reason = r.get("state"), r.get("reason")
    if st == "OUT_OF_MEMORY":
        return "ran out of memory"
    if st == "TIMEOUT":
        return "hit its time limit"
    if reason:
        m = re.match(r"dependency \S+ ended (\w+)", reason)
        if m:
            return f"cancelled: a job it waited for ended {m.group(1)}"
        if reason == "cancelled by the agent":
            return "cancelled by the agent"
        m = re.search(r"\(site\.yaml: (\w+)\)", reason)
        if m:
            # the job system's refusals name the setting that refused them; one label per setting
            return f"refused before it ran by site.yaml {m.group(1)}"
        return f"refused before it ran: {reason}"
    return None


def load_replies(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            detail = r.get("detail") or []
            r["cause_full"] = ("style check: " + " + ".join(detail)) if detail else r["cause"]
            r["day"] = parse_at(r["at"]).date()
            rows.append(r)
    return rows


def load_skill_loads(path):
    """Distinct loads, one per (session, time, skill, how, nth); agent is every name the session is listed under."""
    rows = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    names = defaultdict(set)
    for r in rows:
        names[r["session"]].add(r["agent"])
    out = {}
    for r in rows:
        k = (r["session"], r["at"], r["skill"], r["how"], r["nth_in_session"])
        if k not in out:
            out[k] = dict(r, agent=" / ".join(sorted(names[r["session"]])), chars=r.get("chars") or 0,
                          day=parse_at(r["at"]).date())
    return rows, list(out.values())


def load_jobs(jobs_root):
    recs = []
    for sf in Path(jobs_root, "spool").glob("*/*/status.yaml"):
        st = yaml.safe_load(sf.read_text()) or {}
        jf = sf.parent / "job.yaml"
        job = (yaml.safe_load(jf.read_text()) or {}) if jf.exists() else {}
        name = st.get("name") or job.get("name")
        m = re.match(r"(\d{8}_\d{6})_", sf.parent.name)
        if not name or not m:
            continue
        st.update(agent=sf.parent.parent.name, job=sf.parent.name, name=name,
                  kind=job.get("kind") or "default",
                  t=dt.datetime.strptime(m.group(1), "%Y%m%d_%H%M%S"))
        recs.append(st)
    return recs


def redone_jobs(recs, since, until):
    """(failed record, the later request that repeated it), and the unrepeated failures."""
    by = defaultdict(list)
    for r in recs:
        by[(r["agent"], job_key(r["name"]))].append(r)
    pairs, alone = [], []
    for rs in by.values():
        rs.sort(key=lambda r: r["t"])
        for i, r in enumerate(rs):
            if r.get("state") in DONE | LIVE or not since <= r["t"].date() <= until:
                continue
            later = rs[i + 1] if i + 1 < len(rs) else None
            (pairs if later else alone).append((r, later))
    return pairs, alone


def held(r):
    """Elapsed hours, and CPU-hours held (requested CPUs x elapsed)."""
    h = time_s(r["elapsed"]) / 3600 if r.get("elapsed") else 0.0
    return h, h * int((r.get("requested") or {}).get("cpus") or 0)


def top_series(totals, n):
    keep = [k for k, _ in totals.most_common()][:n]
    return keep, (lambda k: k if k in keep else "other")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replies", default="/resource_audit/redone_work/replies.jsonl")
    ap.add_argument("--jobs", default="/jobs")
    ap.add_argument("--skill-loads", default="/measured/skill_loads.jsonl")
    ap.add_argument("--skills-since", default=None, help="first day of the skill loads counted (default: --since)")
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--after", default=None, help="UTC time, ISO form: drop what is earlier, for a window that starts inside --since's day")
    ap.add_argument("--before", default=None, help="UTC time, ISO form: drop what is this late or later")
    a = ap.parse_args()
    since, until = dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until)
    after = dt.datetime.fromisoformat(a.after) if a.after else dt.datetime.min
    before = dt.datetime.fromisoformat(a.before) if a.before else dt.datetime.max
    inside = lambda t: after <= t.replace(tzinfo=None) < before
    days = [since + dt.timedelta(n) for n in range((until - since).days + 1)]
    s_since = dt.date.fromisoformat(a.skills_since) if a.skills_since else since
    s_days = [s_since + dt.timedelta(n) for n in range((until - s_since).days + 1)]

    replies = [r for r in load_replies(a.replies) if since <= r["day"] <= until and inside(parse_at(r["at"]))]
    print(f"## Replies: {len(replies)} refused, {sum(r['characters'] for r in replies):,} characters, "
          f"{len({r['agent'] for r in replies})} agents, {len({r['session'] for r in replies})} sessions")
    for field in ("cause", "cause_full", "agent"):
        n, c = Counter(), Counter()
        for r in replies:
            n[r[field]] += 1
            c[r[field]] += r["characters"]
        print(f"\n| {field} | replies | characters |\n|---|---:|---:|")
        for k, v in c.most_common():
            print(f"| {k} | {n[k]} | {v:,} |")

    pairs, alone = redone_jobs(load_jobs(a.jobs), since, until)
    pairs = [(r, later) for r, later in pairs if inside(r["t"])]
    alone = [(r, later) for r, later in alone if inside(r["t"])]
    rows = []
    for r, later in pairs:
        h, ch = held(r)
        cause = job_cause(r)
        if not cause:
            rc = (r.get("context") or {}).get("remote_control", "default") != "default"
            cause = "the record does not say why" + (" (remote-control session)" if rc else "")
        rows.append(dict(r=r, later=later, cause=cause, h=h, ch=ch))
    print(f"\n## Jobs: {len(rows)} redone, {sum(x['h'] for x in rows):.1f} h elapsed, "
          f"{sum(x['ch'] for x in rows):.1f} CPU-hours held; {len(alone)} more ended without completing and were not requested again")
    for field in ("cause", "agent", "kind"):
        n, h, ch = Counter(), Counter(), Counter()
        for x in rows:
            k = x["cause"] if field == "cause" else x["r"][field]
            n[k] += 1
            h[k] += x["h"]
            ch[k] += x["ch"]
        print(f"\n| {field} | jobs | hours elapsed | CPU-hours held |\n|---|---:|---:|---:|")
        for k, v in sorted(ch.items(), key=lambda kv: (-kv[1], -n[kv[0]])):
            print(f"| {k} | {n[k]} | {h[k]:.1f} | {v:.1f} |")
    print("\n| agent | redone job | state | reason | elapsed | CPUs | repeated by | its state |\n|---|---|---|---|---|---:|---|---|")
    for x in sorted(rows, key=lambda x: -x["ch"]):
        r, l = x["r"], x["later"]
        print(f"| {r['agent']} | {r['job']} | {r.get('state')} | {r.get('reason') or ''} | {r.get('elapsed') or ''} | "
              f"{(r.get('requested') or {}).get('cpus', '')} | {l['job']} | {l.get('state')} |")

    raw, loads = load_skill_loads(a.skill_loads)
    loads = [r for r in loads if s_since <= r["day"] <= until and inside(parse_at(r["at"]))]
    again = [r for r in loads if r["nth_in_session"] >= 2]
    print(f"\n## Skill loads: {len(raw)} rows, {len(loads)} distinct loads from {s_since} in "
          f"{len({r['session'] for r in loads})} sessions; {len(again)} loaded a skill the session already held, "
          f"{sum(r['chars'] for r in again):,} characters, in {len({r['session'] for r in again})} sessions; "
          f"{sum(not r.get('at_exact', True) for r in again)} of those carry no time of their own; "
          f"{sum(not r.get('chars') for r in again)} name a skill whose size the rows do not give")
    for field in ("skill", "agent", "how"):
        n, c = Counter(), Counter()
        for r in again:
            n[r[field]] += 1
            c[r[field]] += r["chars"]
        print(f"\n| {field} | second loads | characters |\n|---|---:|---:|")
        for k in sorted(n, key=lambda k: (-c[k], -n[k])):
            print(f"| {k} | {n[k]} | {c[k]:,} |")
    print("\n| time (Eastern) | agent | skill | how | own time | characters | session |\n|---|---|---|---|---|---:|---|")
    for r in sorted(again, key=lambda r: r["at"]):
        print(f"| {r['at_eastern']} | {r['agent']} | {r['skill']} | {r['how']} | {'yes' if r.get('at_exact', True) else 'no'} | "
              f"{r['chars']:,} | {r['session'][:8]} |")

    # Charts.
    rep_tot = Counter()
    for r in replies:
        rep_tot[r["cause"]] += r["characters"]
    rep_series, rep_of = top_series(rep_tot, 7)
    rep_vals = defaultdict(Counter)
    for r in replies:
        rep_vals[r["day"]][rep_of(r["cause"])] += r["characters"]
    job_tot = Counter()
    for x in rows:
        job_tot[x["cause"]] += x["ch"]
    job_series, job_of = top_series(job_tot, 6)
    if any(job_of(x["cause"]) == "other" for x in rows):
        job_series.append("other")
    job_vals = defaultdict(Counter)
    for x in rows:
        job_vals[x["r"]["t"].date()][job_of(x["cause"])] += x["ch"]
    sk_tot = Counter()
    for r in again:
        sk_tot[r["skill"]] += r["chars"]
    sk_series, sk_of = top_series(sk_tot, 6)
    if any(sk_of(r["skill"]) == "other" for r in again):
        sk_series.append("other")
    sk_vals = defaultdict(Counter)
    for r in again:
        sk_vals[r["day"]][sk_of(r["skill"])] += r["chars"]
    n_sk = Counter(r["skill"] for r in again)
    out = Path(a.out)
    t1 = out / f"{until}_redone_over_time.svg"
    t2 = out / f"{until}_redone_causes.svg"
    span = f"{since:%Y-%m-%d} to {until:%Y-%m-%d}"
    n_rep = Counter(r["cause_full"] for r in replies)
    c_rep = Counter()
    for r in replies:
        c_rep[r["cause_full"]] += r["characters"]
    n_job, c_job = Counter(x["cause"] for x in rows), Counter()
    for x in rows:
        c_job[x["cause"]] += x["ch"]
    with tempfile.TemporaryDirectory() as tmp:
        f1, f2 = Path(tmp) / "over_time.csv", Path(tmp) / "causes.csv"
        with f1.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["panel", "day", "series", "value"])
            for panel, series, vals, ds in (("replies", rep_series, rep_vals, days), ("jobs", job_series, job_vals, days),
                                            ("skills", sk_series, sk_vals, s_days)):
                for d in ds:
                    for k in series:
                        w.writerow([panel, d.isoformat(), k, vals[d].get(k, 0)])
        with f2.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["panel", "label", "value", "n"])
            for k, v in c_rep.most_common():
                w.writerow(["replies", k, v, n_rep[k]])
            for k, v in sorted(c_job.items(), key=lambda kv: (-kv[1], -n_job[kv[0]])):
                w.writerow(["jobs", k, v, n_job[k]])
            for k in sorted(n_sk, key=lambda k: (-sk_tot[k], -n_sk[k])):
                w.writerow(["skills", f"loaded {k} again", sk_tot[k], n_sk[k]])
        subprocess.run(["Rscript", str(Path(__file__).with_name("redone_charts.R")),
                        str(f1), str(f2), str(t1), str(t2), span, f"{s_since:%Y-%m-%d} to {until:%Y-%m-%d}"], check=True)
    for s, p in zip((t1, t2), write_pictures((t1, t2))):
        print(f"wrote {s}\nwrote {p}")


if __name__ == "__main__":
    main()
