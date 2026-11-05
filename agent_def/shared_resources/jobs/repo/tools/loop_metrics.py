#!/usr/bin/env python3
"""Render a static dashboard of the analysis loops and the trust loops from their own
records. No model, no agent, no tokens: it reads each analysis loop's passes.yaml
(and the analysis session's status.yaml for wall-clock) and each trust loop's
runs.yaml and trust_outcome.yaml, and writes a self-contained HTML file.

    python3 tools/loop_metrics.py            # regenerate loop_dashboard.html, print a text summary
    python3 tools/loop_metrics.py --json     # print the metrics as JSON instead

The adversarial section reads Heimdall's scorecards (every scored held-out run,
a loop's or one scored by hand), Loki's copies (a run audited but not yet
scored) and Heimdall's trust table (its evaluation_status.py over the auditors'
records), so it answers, run by run and auditor by auditor, how many runs there
have been and how the auditors are doing.

The host program (broker.py) calls write_dashboard() once per pass, so the file
stays current on its own. Open loop_dashboard.html in a browser to check in on
speed and the WARN/FAIL count per pass.
"""
import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
import registry  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import finding_rounds  # noqa: E402
ROOT = registry.default_jobs_dir(CODE)    # the job system's state: spool/ and this dashboard
OUT = ROOT / "loop_dashboard.html"
AUDITORS = ["rationale", "transformation_fidelity", "figure_fidelity", "statistics", "reproducibility"]
SHORT = {"rationale": "rationale", "transformation_fidelity": "transform", "figure_fidelity": "figure",
         "statistics": "statistics", "reproducibility": "reproduce", "transformation": "transform", "stale": "stale",
         "transforms": "transform", "figures": "figure"}


def _read(p):
    try:
        return yaml.safe_load(Path(p).read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}


def _mins(a, b):
    try:
        f = dt.datetime.fromisoformat
        return round((f(b) - f(a)).total_seconds() / 60)
    except (TypeError, ValueError):
        return None


def collect():
    """Every loop under spool/, newest first, with a row per completed pass."""
    loops = []
    for pf in sorted(ROOT.glob("spool/*/*_loop/passes.yaml"), reverse=True):
        jobdir = pf.parent
        project = jobdir.parent.name
        oc = _read(jobdir / "loop_outcome.yaml")
        outcome = oc.get("outcome")
        status, signal = _classify(oc)
        spool = jobdir.parent
        rows = []
        for p in _read(pf).get("passes") or []:
            if not p.get("pass"):
                continue
            dur = _mins(p.get("started_at"), p.get("ended"))
            # analysis-session wall-clock, if the session recorded it
            asess = p.get("analysis_session")
            elapsed = _read(spool / asess / "status.yaml").get("elapsed") if asess else None
            rows.append({
                "pass": p["pass"],
                "duration_min": dur,
                "analysis_elapsed": elapsed,
                "open_findings": p.get("open_findings"),
                "open_by": p.get("open_findings_by") or {},
                "claims": p.get("claims_by_overall") or {},
                "started_at": p.get("started_at"),
                "ended": p.get("ended"),
            })
        loops.append({"id": jobdir.name, "project": project, "outcome": outcome,
                      "status": status, "signal": signal, "passes": rows})
    return loops


def local(host_path):
    """A setup's host path as this process can read it (registry.Registry.local)."""
    try:
        return registry.Registry(CODE, ROOT).local(host_path)
    except registry.RegistryError:
        return Path(host_path)


def setup_of(agent):
    try:
        reg = registry.Registry(CODE, ROOT)
        return reg.local(reg.setup(agent))
    except registry.RegistryError:
        return None


_UNCOUNTED = ("baseline_stale", "collateral")


def _run_from_card(card):
    """One adversarial run from Heimdall's scorecard: per auditor the faults caught and missed
    and the false alarms over the controls that count (D-60), and per fault who caught it."""
    per = {}
    for line in card.get("lines") or []:
        a = line.get("auditor")
        o = per.setdefault(a, {"caught": 0, "missed": 0, "false_alarms": 0, "controls": 0, "uncounted": 0, "variance": 0})
        if line.get("role") == "control":
            if line.get("outcome") in _UNCOUNTED:
                o["uncounted"] += 1
            else:
                o["controls"] += 1
                o["false_alarms"] += line.get("outcome") == "false_alarm"
            o["variance"] += bool(line.get("variance"))
        elif line.get("outcome") in ("caught", "caught_other_reason"):
            o["caught"] += 1
        elif line.get("outcome") == "missed":
            o["missed"] += 1
    faults = {}
    for line in card.get("lines") or []:
        if line.get("role") == "control" or not line.get("mutation_id"):
            continue
        f = faults.setdefault(line["mutation_id"], {"id": line["mutation_id"], "class": line.get("class"), "severity": line.get("severity"),
                                                    "caught_by": [], "missed_by": []})
        key = ("caught_by" if line.get("outcome") in ("caught", "caught_other_reason") else
               "missed_by" if line.get("outcome") == "missed" else None)
        if key:
            f[key].append({"auditor": line.get("auditor"), "subject": line.get("subject")})
    changed = {a: i["code_changed_during_run"] for a, i in (card.get("auditors") or {}).items() if i.get("code_changed_during_run")}
    return {"run_id": card.get("run_id"), "created_at": card.get("created_at"), "scored_at": card.get("scored_at"),
            "set": card.get("set"), "auditors": per, "faults": [faults[k] for k in sorted(faults)], "code_changed": changed}


def collect_convergence(cap=None):
    """Per project: the findings that have survived the round cap, and how many rounds
    findings and whole steps take to close. Read from each project's own audit history
    by tools/finding_rounds.py, and cached against it, because parsing one project's
    history is a minute of file reads and this runs every pass (D-298)."""
    cap = cap or finding_rounds.CAP
    out = []
    try:
        reg = registry.Registry(CODE, ROOT)
    except Exception:
        return out
    for name in sorted(reg.projects or {}):
        try:
            project = local((reg.projects[name] or {}).get("path", ""))
        except Exception:
            continue
        try:
            if not finding_rounds.result_files(finding_rounds.audit_folders(project)[1]):
                continue
            out.append({"project": name,
                        **finding_rounds.summary_cached(project, ROOT / "state" / "finding_rounds.yaml", cap)})
        except Exception:
            continue
    return out


# audit folder in a copy with one folder per agent -> the subtree name the dashboard shows
FOLDER_SUBTREE = {"rationale": "rationale", "reproducibility": "reproducibility",
                  "transformation_fidelity": "transforms", "statistics": "statistics", "figure_fidelity": "figures"}


def layout_root():
    """agent_work/ as this process reads it, or None where the job system names none."""
    try:
        reg = registry.Registry(CODE, ROOT)
        return reg.local(reg.paths["layout_root"]) if reg.paths.get("layout_root") else None
    except registry.RegistryError:
        return None


def adversarial_places():
    """Where the runs and their records are. In the one-folder-per-agent layout (layout.md):
    every run in agent_work/adversarial_runs/, its scorecard in its scores/, each auditor's
    records in Heimdall's trust/, Heimdall's and Loki's code in their type folders. The older
    Loki's mutated_data/ and Heimdall's results/ until the layout holds Heimdall's trust/; the
    runs scored there were brought over with their scores, so one place is read, not both."""
    root = layout_root()
    shared = root / "meta" / "shared_resources" if root else None
    if shared and (shared / "heimdall" / "trust").is_dir():
        runs = root / "adversarial_runs"
        return {"truths": runs.glob("*/truth.yaml"), "cards": runs.glob("*/scores/scorecard.yaml"),
                "tools": shared / "heimdall" / "tools", "schema": shared / "loki" / "schemas" / "mutation-truth.schema.yaml",
                "records": shared / "heimdall" / "trust", "results": runs}
    heimdall, loki = setup_of("heimdall"), setup_of("loki")
    if not heimdall or not loki:
        return None
    return {"truths": (loki / "mutated_data").glob("*/truth.yaml"), "cards": (heimdall / "results").glob("*/scorecard.yaml"),
            "tools": heimdall / "tools", "schema": loki / "schemas" / "mutation-truth.schema.yaml",
            "records": heimdall.parent, "results": heimdall / "results"}


def audited_trees(copy):
    """{subtree name: folder of results} in a run's copy, in either project shape."""
    if (copy / "analysis" / "output").is_dir():
        return {sub: copy / folder / "output" for folder, sub in FOLDER_SUBTREE.items()}
    audit = copy / "workspace" / "audit"
    return {d.name: d for d in audit.glob("*") if d.is_dir()}


def collect_adversarial():
    """Every held-out run Loki wrote, newest first: scored ones from Heimdall's scorecards, the
    rest from the copy's truth (audited or still being audited), each with the loop that
    requested it or `by hand`; and Heimdall's trust table as data."""
    where = adversarial_places()
    if not where:
        return {"runs": [], "trust": None}
    by_loop = {}
    for rf in ROOT.glob("spool/*/*_trust/runs.yaml"):
        for r in _read(rf).get("runs") or []:
            if r.get("run_id"):
                by_loop[r["run_id"]] = rf.parent.name
    runs = {}
    for t in where["truths"]:
        d = _read(t)
        if d.get("set") != "held_out" or not d.get("run_id"):
            continue
        rid = d["run_id"]
        # which auditors have written into the copy since the run was made (a result per subtree)
        since = str(d.get("created_at") or "")
        audited = sorted(name for name, sub in audited_trees(t.parent / "project").items() if sub.is_dir()
                         and any(str(_read(r).get("evaluated_at") or "") >= since for r in sub.glob("*/audit.yaml")))
        runs[rid] = {"run_id": rid, "created_at": d.get("created_at"), "set": "held_out", "scored": False,
                     "n_faults": len(d.get("mutations") or []), "n_controls": len(d.get("controls") or []),
                     "audited_by": audited,
                     "auditors": {}, "faults": [], "code_changed": {}, "project": (d.get("source_project") or {}).get("name")}
    for card_path in where["cards"]:
        card = _read(card_path)
        if card.get("set") != "held_out":
            continue
        r = _run_from_card(card)
        r.update({"scored": True, "n_faults": len(r["faults"]), "project": card.get("source_project"),
                  "n_controls": runs.get(r["run_id"], {}).get("n_controls")})
        runs[r["run_id"]] = r
    for rid, r in runs.items():
        r["loop"] = by_loop.get(rid)
    trust = None
    try:
        sys.path.insert(0, str(where["tools"]))
        import evaluation_status  # noqa: E402  Heimdall's own reading of the records
        schema = where["schema"]
        classes = evaluation_status.load_classes(schema) if schema.exists() else None
        trust = evaluation_status.trust_table(where["records"], where["results"], classes)
    except Exception as e:  # the dashboard still renders the runs
        trust = {"error": str(e)}
    return {"runs": sorted(runs.values(), key=lambda r: r["run_id"], reverse=True), "trust": trust}


_RECORD_KEEPING = re.compile(r"Heimdall's (second |third |fourth |fifth )?(record|rescored|held-out|scorecard)|Keep Heimdall's", re.I)


def collect_changes(since_iso):
    """Every commit to each auditor's repository since the first held-out run, newest first,
    without the record-keeping commits (Heimdall's records and scorecards): what changed in the
    auditors over the course of the adversarial runs, read from Git and nothing else."""
    out = []
    for agent in AUDITORS:
        setup = setup_of(agent)
        if not setup or not (setup / ".git").exists():
            continue
        r = subprocess.run(["git", "-C", str(setup), "log", f"--since={since_iso}", "--format=%H%x1f%aI%x1f%s"],
                           capture_output=True, text=True)
        for line in r.stdout.splitlines():
            sha, at, subject = (line.split("\x1f") + ["", ""])[:3]
            if subject and not _RECORD_KEEPING.search(subject):
                out.append({"auditor": agent, "sha": sha[:7], "at": at, "subject": subject})
    # In the one-folder-per-agent layout an auditor's code is its type folder in the
    # Meta-Agent's repository, which every project reads (MQ3, MQ5).
    root = layout_root()
    meta = root / "meta" if root else None
    if meta and (meta / ".git").exists():
        for agent in AUDITORS:
            r = subprocess.run(["git", "-C", str(meta), "log", f"--since={since_iso}", "--format=%H%x1f%aI%x1f%s",
                                "--", f"shared_resources/{agent}/lib", f"shared_resources/{agent}/tools",
                                f"shared_resources/{agent}/rules"], capture_output=True, text=True)
            for line in r.stdout.splitlines():
                sha, at, subject = (line.split("\x1f") + ["", ""])[:3]
                if subject and not _RECORD_KEEPING.search(subject):
                    out.append({"auditor": agent, "sha": sha[:7], "at": at, "subject": subject})
    return sorted(out, key=lambda c: c["at"], reverse=True)


def collect_trust():
    """Every trust loop under spool/, newest first, with a row per scored run: the faults
    planted, who caught and missed each, and per auditor the false alarms over controls."""
    loops = []
    for rf in sorted(ROOT.glob("spool/*/*_trust/runs.yaml"), reverse=True):
        jobdir = rf.parent
        oc = _read(jobdir / "trust_outcome.yaml")
        job = _read(jobdir / "job.yaml")
        rows = []
        for r in _read(rf).get("runs") or []:
            if not r.get("run"):
                continue
            rows.append({"run": r["run"], "run_id": r.get("run_id"), "started_at": r.get("started_at"), "duration_min": _mins(r.get("started_at"), r.get("ended")),
                         "scope": r.get("scope"), "auditors": r.get("auditors") or [],
                         "scores": r.get("scores") or {}, "faults": r.get("faults") or []})
        status = oc.get("status") or "running"
        loops.append({"id": jobdir.name, "project": jobdir.parent.name, "status": status, "signal": oc.get("signal") or "",
                      "outcome": oc.get("outcome"), "max_runs": job.get("max_runs"), "runs": rows,
                      "trust": oc.get("trust") if isinstance(oc.get("trust"), str) else ""})
    return loops


def _classify(oc):
    """(status, signal) for a loop from its loop_outcome.yaml. New loops record both;
    for an older loop, or one still running, infer from the outcome string."""
    if not oc:
        return "running", ""
    status = oc.get("status")
    signal = oc.get("signal")
    if status and signal:
        return status, signal
    o = (oc.get("outcome") or "").lower()
    if o.startswith("clean"):
        return "clean", "Clean: every audited claim and subject is PASS."
    if "no progress" in o or "made no change" in o or "max passes" in o:
        return "impasse", "We are at an impasse. The findings stopped falling; they need a decision (see the analysis agent's report and docs/QUESTIONS.md)."
    if "did not complete" in o or o.startswith("error") or "failed" in o:
        return "failed", "Shutting down: a session did not complete or the loop errored."
    return "ended", oc.get("outcome") or ""


# ---- HTML rendering (static; no external assets) ----
_CSS = """
:root{--bg:#f5f7fa;--surface:#fff;--surface2:#eef1f6;--ink:#18212f;--muted:#5a6678;--faint:#8a95a6;
--line:#e0e5ec;--accent:#3f5bd9;--pass:#1f9d6b;--warn:#c9820a;--fail:#d23f57;}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0e131b;--surface:#151c27;--surface2:#1b2431;
--ink:#e7ecf4;--muted:#97a3b6;--faint:#6a778c;--line:#26313f;--accent:#7f93f2;--pass:#37b985;--warn:#e0a43a;--fail:#ec6178;}}
*{box-sizing:border-box}body{margin:0;padding:28px 18px;background:var(--bg);color:var(--ink);
font:14px/1.5 "IBM Plex Sans",system-ui,sans-serif}.wrap{max-width:940px;margin:0 auto}
.num{font-family:"IBM Plex Mono",ui-monospace,monospace;font-variant-numeric:tabular-nums}
h1{font-size:22px;margin:0 0 2px}.sub{color:var(--muted);font-size:13px;margin:0 0 22px}
.loop{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin-bottom:18px}
.lh{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline;margin-bottom:14px}
.lh b{font-size:15px}.tag{font-size:12px;color:var(--muted)}.tag.done{color:var(--pass)}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:right;padding:6px 8px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}th{color:var(--muted);font-weight:600;font-size:12px}
.bar{display:inline-block;height:9px;border-radius:3px;vertical-align:middle}
.of{font-family:"IBM Plex Mono",monospace;font-weight:600}
.ok{color:var(--pass)}.wn{color:var(--warn)}.fl{color:var(--fail)}
.mut{color:var(--faint)}.foot{color:var(--faint);font-size:12px;margin-top:8px}
.banner{border-radius:10px;padding:12px 14px;margin:6px 0 14px;font-weight:600;font-size:14px;
display:flex;gap:10px;align-items:baseline}
.banner .icon{font-size:16px}
.b-impasse{background:var(--fail-soft,#f8dbe1);color:var(--fail);border:1px solid var(--fail)}
.b-clean{background:var(--pass-soft,#d9f0e6);color:var(--pass);border:1px solid var(--pass)}
.b-failed{background:var(--warn-soft,#f6ebd2);color:var(--warn);border:1px solid var(--warn)}
.b-running{background:var(--surface2);color:var(--muted);border:1px solid var(--line)}
.banner .msg{font-weight:400;color:var(--ink)}
h2{font-size:17px;margin:30px 0 4px}
.rid{font-size:11.5px;color:var(--faint)}
.rh{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline;margin:16px 0 6px}.rh b{font-size:14px}
.tw{overflow-x:auto}table.grid{font-size:12.5px}table.grid th{text-align:center}table.grid td.st{text-align:center;white-space:nowrap;font-weight:600}
table.grid td.lft,table.grid th.lft{text-align:left}table.grid tr.fa td{border-top:2px solid var(--line);background:var(--surface2)}
.cls{font-family:"IBM Plex Mono",ui-monospace,monospace;color:var(--muted)}.sev{font-size:11px;color:var(--faint)}
pre.trust{font:11.5px/1.35 "IBM Plex Mono",ui-monospace,monospace;background:var(--surface2);border-radius:8px;padding:10px 12px;overflow-x:auto;margin:10px 0 0}
details summary{cursor:pointer;color:var(--muted);font-size:12.5px;margin-top:8px}
"""
_BANNER = {"impasse": ("b-impasse", "⛔", "IMPASSE — shutting down"),
           "clean": ("b-clean", "✓", "CLEAN — done"),
           "failed": ("b-failed", "✕", "STOPPED — a session failed"),
           "running": ("b-running", "●", "RUNNING"),
           "done": ("b-clean", "✓", "DONE"),
           "ended": ("b-running", "●", "ended")}
_ORDER = ["transformation", "figure", "rationale", "statistics", "reproducibility"]


def _loop_summary(l):
    """One sentence on how a trust loop went, from its runs' records."""
    faults = [f for r in l["runs"] for f in r["faults"]]
    found = sum(1 for f in faults if f.get("caught_by"))
    fa = sum(s.get("false_alarms") or 0 for r in l["runs"] for s in r["scores"].values())
    ctl = sum(s.get("controls") or 0 for r in l["runs"] for s in r["scores"].values())
    rate = f" ({fa / ctl:.0%})" if ctl else ""
    untrusted = l["trust"].count("NO TRUSTED OWNER")
    classes = sum(1 for line in l["trust"].splitlines() if re.match(r"^[a-z_]+ ", line) and not line.startswith("class "))
    trust = (f"No auditor is trusted for any of the {classes} fault classes seen" if classes and untrusted == classes
             else f"{classes - untrusted} of {classes} fault classes have a trusted auditor" if classes else "")
    return (f"{len(l['runs'])} run(s), {len(faults)} faults planted: {found} found by at least one auditor, "
            f"{len(faults) - found} found by nobody. False alarms: {fa} on {ctl} control checks{rate}. {trust}.")


def _cell(mark):
    """A status cell: a word with its mark, never colour alone. `mark` is caught, missed, None, or
    (caught_subjects, missed_subjects) when one auditor caught the fault on one subject and missed it on another."""
    if isinstance(mark, tuple):
        c, m = mark
        return (f'<td class="st wn">&#10003; caught {html.escape(", ".join(c))}<br>&#10007; missed {html.escape(", ".join(m))}</td>')
    if mark == "caught":
        return '<td class="st ok">&#10003; caught</td>'
    if mark == "missed":
        return '<td class="st fl">&#10007; missed</td>'
    return '<td class="st mut">&ndash;</td>'


def _run_html(r):
    sc = r["scores"]
    auds = [a for a in _ORDER if a in sc] + sorted(a for a in sc if a not in _ORDER)
    found = sum(1 for f in r["faults"] if f.get("caught_by"))
    dur = f'{r["duration_min"]} min' if r["duration_min"] is not None else ""
    head = (f'<div class="rh"><b>Run {r["run"]}</b> <span class="tag">{_when(r.get("started_at"))}</span><span class="rid num">{html.escape(r.get("run_id") or "")}</span>'
            f'<span class="tag">{dur}</span><span class="tag">{len(r["faults"])} faults planted, {found} found by someone, '
            f'{len(r["faults"]) - found} by nobody</span></div>')
    rows = [f'<tr><th class="lft">planted fault</th>' + "".join(f'<th>{SHORT.get(a, a)}</th>' for a in auds) + '</tr>']
    for f in r["faults"]:
        caught, missed = {}, {}
        for e in f.get("caught_by") or []:
            caught.setdefault(e.get("auditor"), []).append(e.get("subject") or "")
        for e in f.get("missed_by") or []:
            missed.setdefault(e.get("auditor"), []).append(e.get("subject") or "")
        marks = {a: (caught[a], missed[a]) if a in caught and a in missed else "caught" if a in caught else "missed"
                 for a in set(caught) | set(missed)}
        subs = sorted({e.get("subject") for e in (f.get("caught_by") or []) + (f.get("missed_by") or []) if e.get("subject")})
        where = f' <span class="mut">on {", ".join(html.escape(x) for x in subs)}</span>' if subs else ""
        rows.append(f'<tr><td class="lft"><span class="cls">{html.escape(f.get("id") or "")}</span> '
                    f'{html.escape((f.get("class") or "").replace("_", " "))} <span class="sev">{html.escape(f.get("severity") or "")}</span>{where}</td>'
                    + "".join(_cell(marks.get(a)) for a in auds) + '</tr>')
    def fa_cell(a):
        n, c = sc[a].get("false_alarms") or 0, sc[a].get("controls") or 0
        cls = "mut" if not c else "ok" if n <= c / 20 else "wn"
        return f'<td class="st {cls}">{n} of {c}</td>'
    rows.append('<tr class="fa"><td class="lft">false alarms <span class="mut">(flagged an untouched subject)</span></td>' + "".join(fa_cell(a) for a in auds) + '</tr>')
    return head + '<div class="tw"><table class="grid">' + "".join(rows) + '</table></div>'


_ET = None
try:
    import zoneinfo
    _ET = zoneinfo.ZoneInfo("America/New_York")
except Exception:  # no tz database: times stay UTC and say so
    pass


def _when(iso, with_year=False):
    """A time the reader uses: `Sat Sep 20, 12:46 pm ET` from an ISO timestamp (UTC when no
    zone database is at hand), else the text as given."""
    try:
        t = dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return html.escape(str(iso or ""))
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    if _ET:
        t = t.astimezone(_ET); zone = "ET"
    else:
        t = t.astimezone(dt.timezone.utc); zone = "UTC"
    day = f"{t:%a %b} {t.day}" + (f", {t.year}" if with_year else "")
    clock = f"{t:%I:%M %p}".lstrip("0").lower() if _ET else f"{t:%H:%M}"
    return f"{day}, {clock} {zone}"


def _run_time(run_id):
    """A Loki run id's time (`..._2026-09-20_164622` is 2026-09-20 16:46:22 UTC)."""
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})(\d{2})$", run_id or "")
    return f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}+00:00" if m else run_id


def _loop_started(loop_id):
    """The loop's request time from its id (`20260919_181200_loop` is 2026-09-19 18:12:00 UTC)."""
    m = re.match(r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})_", loop_id or "")
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}T{m.group(4)}:{m.group(5)}:{m.group(6)}+00:00" if m else None


def render_adversarial(adv):
    runs, trust = adv["runs"], adv["trust"]
    parts = ['<h2 id="adversarial">Adversarial runs</h2>',
             '<p class="sub">Every held-out run so far: Loki plants faults in a copy of the project, the five auditors audit the copy '
             'without knowing, Heimdall scores them against the truth. Numbers per auditor are faults caught / missed and false alarms '
             'over the controls that count (a control scored collateral or baseline-stale is out of the rate, D-60).</p>']
    scored = [r for r in runs if r["scored"]]
    if not runs:
        parts.append('<p class="sub">No held-out run yet.</p>')
        return parts
    faults = [f for r in scored for f in r["faults"]]
    found = sum(1 for f in faults if f["caught_by"])
    fa = sum(a["false_alarms"] for r in scored for a in r["auditors"].values())
    ctl = sum(a["controls"] for r in scored for a in r["auditors"].values())
    cells = (trust or {}).get("cells") or {}
    n_classes = len(cells)
    owned = sum(1 for c in cells.values() if any(x.get("trusted") for x in c.values()))
    first, last = _when(scored[-1]["created_at"]) if scored else "", _when(scored[0]["created_at"]) if scored else ""
    unscored = len(runs) - len(scored)
    parts.append(f'<div class="loop"><p style="margin:0 0 10px"><b>{len(scored)} run(s) scored</b>'
                 + (f' ({first} to {last})' if scored else "") + (f', {unscored} audited and not yet scored' if unscored else "")
                 + f'. {len(faults)} faults planted: {found} found by at least one auditor, {len(faults) - found} by nobody. '
                 f'False alarms {fa} on {ctl} counted controls' + (f' ({fa / ctl:.1%})' if ctl else "") + '. '
                 + (f'<b>{owned} of {n_classes} fault classes</b> have a trusted auditor (two held-out catches on different subjects, '
                    f'false alarms at or below 1 in 20; D-45).' if n_classes else "") + '</p>')
    # per auditor across every scored run
    auds = [a for a in _ORDER if any(a in r["auditors"] for r in scored)]
    tf = (trust or {}).get("false_alarms") or {}
    tname = {"transformation": "transformation_fidelity", "figure": "figure_fidelity"}
    rows = ['<tr><th class="lft">auditor</th><th>runs</th><th>caught</th><th>missed</th><th>false alarms</th><th>variance</th><th>classes trusted</th></tr>']
    for a in auds:
        rs = [r for r in scored if a in r["auditors"]]
        c = sum(r["auditors"][a]["caught"] for r in rs); m = sum(r["auditors"][a]["missed"] for r in rs)
        f = tf.get(tname.get(a, a)) or {"false_alarm": sum(r["auditors"][a]["false_alarms"] for r in rs),
                                          "controls": sum(r["auditors"][a]["controls"] for r in rs),
                                          "variance": sum(r["auditors"][a]["variance"] for r in rs)}
        tr = sorted(cls for cls, row in cells.items() if (row.get(tname.get(a, a)) or {}).get("trusted"))
        rate = f["false_alarm"] / f["controls"] if f["controls"] else None
        rcls = "mut" if rate is None else "ok" if rate <= 0.05 else "wn"
        rows.append(f'<tr><td class="lft">{SHORT.get(a, a)}</td><td class="num">{len(rs)}</td><td class="num ok">{c}</td>'
                    f'<td class="num {"fl" if m else "mut"}">{m}</td>'
                    f'<td class="num {rcls}">{f["false_alarm"]} of {f["controls"]}' + (f' ({rate:.1%})' if rate is not None else "") + '</td>'
                    f'<td class="num {"wn" if f.get("variance") else "mut"}">{f.get("variance") or 0}</td>'
                    f'<td class="lft">{len(tr)}' + (': <span class="cls">' + html.escape(", ".join(t.replace("_", " ") for t in tr)) + '</span>' if tr else "") + '</td></tr>')
    parts.append('<div class="tw"><table class="grid">' + "".join(rows) + '</table></div>')
    # one row per run, newest first
    rows = ['<tr><th class="lft">run</th><th>loop</th><th>faults</th><th>found</th>' + "".join(f'<th>{SHORT.get(a, a)}</th>' for a in auds) + '</tr>']
    for r in runs:
        loop = r["loop"] or "by hand"
        if not r["scored"]:
            rows.append(f'<tr><td class="lft num">{_when(r["created_at"])}<br><span class="rid">{html.escape(r["run_id"])}</span></td>'
                        f'<td class="num">{html.escape(loop)}</td><td class="num">{r["n_faults"]}</td>'
                        f'<td class="mut" colspan="{len(auds) + 1}">not scored; audited by {len(r.get("audited_by") or [])} of 5'
                        + (f' ({", ".join(SHORT.get(x, x) for x in r["audited_by"])})' if r.get("audited_by") else "") + '</td></tr>')
            continue
        fnd = sum(1 for f in r["faults"] if f["caught_by"])
        def acell(a):
            x = r["auditors"].get(a)
            if not x:
                return '<td class="st mut">&ndash;</td>'
            cls = "fl" if x["missed"] else "wn" if x["false_alarms"] else "ok"
            note = ' <span class="wn" title="code changed during the run: development record (D-62)">&#9888;</span>' if a in r["code_changed"] else ""
            return f'<td class="st {cls}">{x["caught"]}/{x["missed"]} <span class="mut">fa {x["false_alarms"]}/{x["controls"]}</span>{note}</td>'
        rows.append(f'<tr><td class="lft num">{_when(r["created_at"])}<br><span class="rid">{html.escape(r["run_id"])}</span></td>'
                    f'<td class="num">{html.escape(loop)}</td><td class="num">{r["n_faults"]}</td>'
                    f'<td class="num {"ok" if fnd == r["n_faults"] else "wn"}">{fnd} of {r["n_faults"]}</td>' + "".join(acell(a) for a in auds) + '</tr>')
    parts.append('<div class="tw"><table class="grid">' + "".join(rows) + '</table></div>'
                 '<p class="foot">Per auditor: faults caught/missed, then false alarms over counted controls. &#9888;: the auditor changed its code during the run, so its record is a development one.</p>')
    # what was found wrong and what was done: the curated record beside this file
    # What the held-out runs found wrong in an auditor and what was done about it
    # (META-M07). It is Heimdall's, beside its trust records, in the analysis domain's
    # agent definitions; the job system's own source folder and then this released copy
    # are the fallbacks, from before it moved there. It is data, escaped when shown.
    root = layout_root()
    moved = root / "analysis_agent_def" / "heimdall" / "auditor_improvements.yaml" if root else None
    imp_file = next((f for f in (moved, ROOT / "source" / "auditor_improvements.yaml",
                                 ROOT / "repo" / "auditor_improvements.yaml") if f and f.exists()),
                    CODE / "auditor_improvements.yaml")
    imp = _read(imp_file).get("entries") or []
    if imp:
        rows = ['<tr><th class="lft">auditor</th><th class="lft">what the runs found wrong</th><th class="lft">what was done</th><th class="lft">status</th></tr>']
        for e in sorted(imp, key=lambda e: (str(e.get("found_on")), e.get("auditor") or "")):
            runs_txt = ", ".join(_when(_run_time(r)) for r in e.get("runs") or [])
            found = f'<span class="mut">{html.escape(str(e.get("found_on") or ""))}' + (f', run {runs_txt}' if runs_txt else "") + '.</span> ' + html.escape(" ".join(str(e.get("found") or "").split()))
            fix = html.escape(" ".join(str(e.get("fix") or "").split())) + (f' <span class="cls">{html.escape(str(e.get("decision")))}</span>' if e.get("decision") else "")
            st = str(e.get("status") or "")
            scls = "ok" if st == "fixed" else "wn"
            when = f' <span class="mut">{html.escape(str(e.get("fixed_on")))}</span>' if e.get("fixed_on") else ""
            rows.append(f'<tr><td class="lft"><b>{html.escape(str(SHORT.get(e.get("auditor"), e.get("auditor"))))}</b></td><td class="lft" style="white-space:normal;min-width:260px">{found}</td>'
                        f'<td class="lft" style="white-space:normal;min-width:260px">{fix}</td><td class="lft {scls}">{html.escape(st)}{when}</td></tr>')
        parts.append('<h3 style="font-size:15px;margin:22px 0 4px">What was found wrong, and what was done</h3>'
                     '<p class="sub" style="margin-bottom:8px">One row per finding, oldest first, from <span class="num">auditor_improvements.yaml</span> beside this file; '
                     '"scoring" rows are Heimdall\'s and Loki\'s own corrections. The timeline below shows the same fixes as commits between the runs.</p>'
                     '<div class="tw"><table class="grid">' + "".join(rows) + '</table></div>')
    # what changed in the auditors, interleaved with the runs: a miss, then the fix, then the next run
    since = min((r["created_at"] for r in runs if r.get("created_at")), default=None)
    changes = collect_changes(since) if since else []
    if changes:
        events = [{"at": c["at"], "kind": "commit", "auditor": c["auditor"], "text": c["subject"], "sha": c["sha"]} for c in changes]
        for r in runs:
            if r["scored"]:
                fnd = sum(1 for f in r["faults"] if f["caught_by"])
                missed = sorted({e["auditor"] for f in r["faults"] for e in f["missed_by"]})
                fa = sum(a["false_alarms"] for a in r["auditors"].values())
                text = (f'run scored: {fnd} of {r["n_faults"]} faults found' + (f'; missed by {", ".join(SHORT.get(a, a) for a in missed)}' if missed else "")
                        + (f'; {fa} false alarm(s)' if fa else "; no false alarm"))
            else:
                text = f'run written: {r["n_faults"]} faults; not scored'
            events.append({"at": r["created_at"], "kind": "run", "auditor": "", "text": text, "sha": r["run_id"]})
        events.sort(key=lambda e: str(e["at"]), reverse=True)
        rows = ['<tr><th class="lft">when</th><th class="lft">who</th><th class="lft">what</th></tr>']
        for e in events:
            if e["kind"] == "run":
                rows.append(f'<tr style="background:var(--surface2)"><td class="lft num">{_when(e["at"])}</td><td class="lft"><b>Loki run</b></td>'
                            f'<td class="lft">{html.escape(e["text"])} <span class="rid num">{html.escape(e["sha"])}</span></td></tr>')
            else:
                rows.append(f'<tr><td class="lft num">{_when(e["at"])}</td><td class="lft">{SHORT.get(e["auditor"], e["auditor"])}</td>'
                            f'<td class="lft">{html.escape(e["text"])} <span class="rid num">{e["sha"]}</span></td></tr>')
        parts.append(f'<details open><summary>What changed in the auditors over the runs ({len(changes)} commits since the first held-out run, '
                     'newest first, from each auditor\'s Git history; record-keeping commits left out)</summary>'
                     '<div class="tw"><table class="grid">' + "".join(rows) + '</table></div></details>')
    # the trust grid: class by auditor
    if cells:
        tauds = (trust.get("auditors") or [])
        rows = ['<tr><th class="lft">fault class</th>' + "".join(f'<th>{SHORT.get(a, a)}</th>' for a in tauds) + '</tr>']
        for cls, row in cells.items():
            tds = []
            for a in tauds:
                c = row.get(a) or {}
                n = len(c.get("catches") or []); miss = len(c.get("misses") or [])
                if not n and not miss and not c.get("total_caught") and not c.get("total_missed"):
                    tds.append('<td class="st mut">&ndash;</td>'); continue
                k = "ok" if c.get("trusted") else "fl" if miss else "wn"
                txt = ("trusted" if c.get("trusted") else f"{n} caught" + (f", {miss} missed" if miss else ""))
                tds.append(f'<td class="st {k}">{txt}</td>')
            rows.append(f'<tr><td class="lft">{html.escape(cls.replace("_", " "))}</td>' + "".join(tds) + '</tr>')
        parts.append('<details open><summary>Trust by fault class (Heimdall\'s evaluation_status.py --trust): trusted, or held-out catches since the last miss</summary>'
                     '<div class="tw"><table class="grid">' + "".join(rows) + '</table></div></details>')
    elif trust and trust.get("error"):
        parts.append(f'<p class="sub">Trust table unavailable: {html.escape(trust["error"])}</p>')
    parts.append('</div>')
    return parts


def _pct(x):
    return "-" if x is None else f"{round(x * 100)}%"


def render_convergence(rows):
    """Whether the audits converge: what has stopped converging, and how fast the rest closes."""
    parts = ['<h2 id="convergence">Convergence</h2>',
             '<p class="sub">A finding is one check on one subject, counted across every loop and every audit run outside one. '
             'A finding still open after three rounds is a question about the approach rather than another fix: the loop stops and the '
             'project manager raises it with you. <b>Rounds to close</b> counts the evaluations a finding was open for; '
             '<b>per step</b> counts the evaluations a subject took until every check on it passed, which is the figure comparable '
             'to a pull request, since one passes only when all of its findings close.</p>']
    capped = [(r["project"], c) for r in rows for c in r.get("escalate") or []]
    if capped:
        parts.append('<table><tr><th>at the cap</th><th>project</th><th>subject</th><th>check</th><th>rounds</th></tr>')
        for project, c in sorted(capped, key=lambda t: -t[1]["rounds"]):
            parts.append(f'<tr><td><span class="tag fl">escalate</span></td><td>{html.escape(project)}</td>'
                         f'<td>{html.escape(c["audit"])}/{html.escape(str(c["subject"]))}</td>'
                         f'<td class="num">{html.escape(str(c["check_id"]))}</td>'
                         f'<td class="num">{c["rounds"]}</td></tr>')
        parts.append('</table>')
    else:
        parts.append('<p class="sub">No finding has reached the cap. Nothing is waiting on a decision about the approach.</p>')
    if rows:
        parts.append('<table><tr><th>project</th><th>what</th><th>closed</th><th>mean rounds</th>'
                     '<th>one round</th><th>three or more</th><th>five or more</th><th>open now</th></tr>')
        for r in rows:
            for what, key in (("per finding", "per_finding"), ("per step", "per_step")):
                f = r.get(key) or {}
                open_now = len(r.get("open") or []) if what == "per finding" else ""
                parts.append(f'<tr><td>{html.escape(r["project"])}</td><td>{what}</td>'
                             f'<td class="num">{f.get("closed", 0)}</td><td class="num">{f.get("mean")}</td>'
                             f'<td class="num">{_pct(f.get("one_round"))}</td>'
                             f'<td class="num">{_pct(f.get("three_or_more"))}</td>'
                             f'<td class="num">{_pct(f.get("five_or_more"))}</td>'
                             f'<td class="num">{open_now}</td></tr>')
        parts.append('</table>')
    else:
        parts.append('<p class="sub">No project audit history to read yet.</p>')
    return parts


def render_trust(loops):
    parts = ['<h2>Trust loop records</h2>',
             '<p class="sub">Loki plants faults in a copy of the project; the auditors audit the copy without knowing; Heimdall scores them. '
             '<b>caught</b>: the auditor named the planted fault. <b>missed</b>: the fault was in its reads and it passed the subject. '
             '<b>&ndash;</b>: not that auditor\'s to find. <b>false alarm</b>: a non-PASS on a subject Loki left alone that the source project, '
             'audited by the same checks, does not carry; an auditor is trusted for a class only below 1 in 20.</p>']
    shown = [l for l in loops if l["runs"]]
    order = {l["id"]: i + 1 for i, l in enumerate(sorted(shown, key=lambda l: l["id"]))}
    if shown:
        parts.append(f'<p class="sub">{len(shown)} trust loop(s), <b>newest first</b>; loop 1 is the earliest. Within a loop the runs go top to bottom.</p>')
    for l in loops:
        if not l["runs"]:
            continue
        n = order[l["id"]]
        label = f'Trust loop {n} of {len(shown)}' + (' (newest)' if n == len(shown) else ' (earliest)' if n == 1 else '')
        started = _when(_loop_started(l["id"]))
        parts.append(f'<div class="loop"><div class="lh"><b>{label}</b><span class="tag">{html.escape(l["project"])}</span>'
                     f'<span class="tag">started {started}</span>'
                     f'<span class="tag num" style="margin-left:auto">{len(l["runs"])} of {l.get("max_runs") or "?"} run(s)</span></div>'
                     f'<div class="rid num" style="margin:-8px 0 10px">request {html.escape(l["id"])}</div>')
        bcls, bicon, blabel = _BANNER.get(l["status"], _BANNER["ended"])
        parts.append(f'<div class="banner {bcls}"><span class="icon">{bicon}</span><span>{blabel}</span>'
                     f'<span class="msg">{html.escape(_loop_summary(l))}</span></div>')
        parts.extend(_run_html(r) for r in l["runs"])
        if l["trust"]:
            parts.append(f'<details><summary>Heimdall\'s trust table (fault class by auditor, over every held-out run)</summary>'
                         f'<pre class="trust">{html.escape(l["trust"])}</pre></details>')
        parts.append('</div>')
    if not any(l["runs"] for l in loops):
        parts.append('<p class="sub">No trust loop runs recorded yet.</p>')
    return parts


def _row_html(r, maxopen):
    of = r["open_findings"]
    ofc = "ok" if of == 0 else "fl" if (r["open_by"].get("stale") is None and any(k for k in r["open_by"])) and False else "wn"
    ofc = "ok" if of == 0 else "wn"
    w = 0 if not maxopen or of is None else round(of / maxopen * 120)
    bar = f'<span class="bar" style="width:{w}px;background:var(--warn)"></span>' if of else ''
    by = " ".join(f'{SHORT.get(k,k)}&nbsp;{v}' for k, v in sorted(r["open_by"].items())) or '<span class="mut">none</span>'
    dur = f'{r["duration_min"]}m' if r["duration_min"] is not None else "&ndash;"
    an = f' <span class="mut">(analysis {r["analysis_elapsed"]})</span>' if r["analysis_elapsed"] else ""
    cl = r["claims"]
    claim = f'<span class="ok">{cl.get("PASS",0)}P</span> <span class="wn">{cl.get("WARN",0)}W</span> <span class="fl">{cl.get("FAIL",0)}F</span>'
    return (f'<tr><td class="num">{r["pass"]} <span class="mut">{_when(r.get("started_at"))}</span></td><td class="num">{dur}{an}</td>'
            f'<td><span class="of {ofc}">{"&#10003;" if of==0 else of}</span> {bar}</td>'
            f'<td style="text-align:left" class="num">{by}</td><td>{claim}</td></tr>')


def render(loops, trust=None):
    parts = ['<!doctype html><html><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Loop Monitor</title>',
             '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&family=IBM+Plex+Mono:wght@400;600&display=swap">',
             f'<style>{_CSS}</style></head><body><div class="wrap">',
             '<h1>Loop Monitor</h1>',
             '<p class="sub"><a href="#convergence">Convergence</a>, then <a href="#adversarial">adversarial runs and auditor trust</a>, are below the analysis loops.</p>',
             f'<p class="sub">Generated {_when(dt.datetime.now(dt.timezone.utc).isoformat(), with_year=True)} by tools/loop_metrics.py from the loops\' own records. '
             'Open findings = WARN + FAIL checks plus stale cells; the loop stops when it stops falling.</p>']
    shown = [l for l in loops if l["passes"]]
    # loops arrive newest first; number them from the oldest so "loop 1" is the first ever run
    order = {l["id"]: i + 1 for i, l in enumerate(sorted(shown, key=lambda l: l["id"]))}
    if shown:
        parts.append(f'<h2>Analysis loops</h2><p class="sub">{len(shown)} loop(s), <b>newest first</b>; loop 1 is the earliest. '
                     'Within a loop the passes run top to bottom.</p>')
    for l in loops:
        rows = l["passes"]
        if not rows:
            continue
        maxopen = max((r["open_findings"] or 0) for r in rows) or 1
        first = next((r["open_findings"] for r in rows if r["open_findings"] is not None), None)
        last = next((r["open_findings"] for r in reversed(rows) if r["open_findings"] is not None), None)
        delta = f'{first}&rarr;{last} open' if first is not None and last is not None else ""
        n = order[l["id"]]
        label = f'Loop {n} of {len(shown)}' + (' (newest)' if n == len(shown) else ' (earliest)' if n == 1 else '')
        started = _when(_loop_started(l["id"]) or rows[0].get("started_at"))
        ended = _when(rows[-1].get("ended")) if rows[-1].get("ended") else None
        span = f'started {started}' + (f', ended {ended}' if ended else ', running')
        state = f'<span class="tag done">ended: {html.escape(l["outcome"])}</span>' if l["outcome"] else '<span class="tag">running</span>'
        parts.append(f'<div class="loop"><div class="lh"><b>{label}</b><span class="tag">{html.escape(l["project"])}</span>'
                     f'<span class="tag">{span}</span>{state}'
                     f'<span class="tag num" style="margin-left:auto">{len(rows)} pass(es), {delta}</span></div>'
                     f'<div class="rid num" style="margin:-8px 0 10px">request {html.escape(l["id"])}</div>')
        bstatus = l.get("status") or ("running" if not l["outcome"] else "ended")
        bcls, bicon, blabel = _BANNER.get(bstatus, _BANNER["ended"])
        bsig = html.escape(l.get("signal") or "")
        if bstatus != "running" or bsig:
            parts.append(f'<div class="banner {bcls}"><span class="icon">{bicon}</span>'
                         f'<span>{blabel}</span><span class="msg">{bsig}</span></div>')
        parts.append('<table><tr><th>pass</th><th>duration</th><th>open findings</th>'
                     '<th>by auditor</th><th>claims</th></tr>')
        parts.extend(_row_html(r, maxopen) for r in rows)
        parts.append('</table></div>')
    if not any(l["passes"] for l in loops):
        parts.append('<p class="sub">No loop passes recorded yet.</p>')
    parts.extend(render_convergence(collect_convergence()))
    parts.extend(render_adversarial(collect_adversarial()))
    parts.extend(render_trust(trust if trust is not None else collect_trust()))
    parts.append('<p class="foot">Static file, no live connection. Re-run tools/loop_metrics.py or reload after the next pass.</p>')
    parts.append('</div></body></html>')
    return "\n".join(parts)


def write_dashboard():
    try:
        OUT.write_text(render(collect()))
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    loops = collect()
    trust = collect_trust()
    if a.json:
        print(json.dumps({"analysis": loops, "trust": trust}, indent=1)); return
    OUT.write_text(render(loops, trust))
    for l in loops:
        if not l["passes"]:
            continue
        print(f"\n{l['project']} {l['id']} {'· ' + l['outcome'] if l['outcome'] else '· running'}")
        for r in l["passes"]:
            d = f"{r['duration_min']}m" if r["duration_min"] is not None else "-"
            print(f"  pass {r['pass']}: {d:>6}  open={r['open_findings']}  {r['open_by']}")
    for l in trust:
        if not l["runs"]:
            continue
        print(f"\n{l['project']} {l['id']} (trust) {'· ' + l['outcome'] if l['outcome'] else '· running'}")
        for r in l["runs"]:
            d = f"{r['duration_min']}m" if r["duration_min"] is not None else "-"
            sc = r["scores"]
            print(f"  run {r['run']}: {d:>6}  " + "  ".join(f"{SHORT.get(a,a)} {s.get('caught',0)}/{s.get('missed',0)} fa {s.get('false_alarms')}/{s.get('controls')}" for a, s in sc.items()))
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
