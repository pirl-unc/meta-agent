#!/usr/bin/env python3
"""Turn a resolved scorecard into one evaluation record per auditor, written into
that auditor's folder of Heimdall's trust records, and a Markdown scorecard beside the YAML (the grid,
then per fault what Loki did, what a catch would say and how each auditor found
it or why it did not, then the controls with what every false alarm flagged),
then the grid alone (scorecard_grid.md, scorecard.svg, scorecard.png) through
render_scorecard.

    python3 tools/write_records.py <run dir>/scores/scorecard.yaml --trust /heimdall/trust [--heimdall-commit SHA]

<trust>/<audit_type>/ holds each auditor's evaluation records. It is Heimdall's own
folder, which no auditor binds, so an auditor never reads how it was graded. Refuses while any line is still `flagged`, and refuses a `caught`
line whose `matched` does not show subject, quantity and direction each matched
with the check's words (HEI-S14). A held-out run's records
carry class, severity, role and outcome only. A record file that already exists
for the run is not overwritten: records are never edited.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_scorecard  # noqa: E402  the grid, SVG and PNG beside scorecard.md
from score import SUBTREE, AGENT_FOLDER, per_agent  # noqa: E402  audit_type -> where its results sit, in either shape

# Whether the run's copy keeps one folder per agent, which says where a missing result
# would have been; set from the run beside the scorecard (<run>/scores/scorecard.yaml).
PER_AGENT_COPY = False

# The only keys a held-out record's outcome may carry (HEI-S10): nothing that names the
# subject or says what was found, so the auditor cannot learn the test from its record.
HELD_OUT_KEYS = ("mutation_id", "class", "severity", "role", "outcome", "commit")
OUTCOME_TEXT = {"caught": "caught", "caught_other_reason": "caught for another reason", "missed": "missed",
                "not_run": "not run", "flagged": "flagged (undecided)", "clean": "clean", "false_alarm": "false alarm",
                "consistent_with_source": "consistent with the source", "collateral": "collateral", "baseline_stale": "baseline stale"}
# The non-PASS control outcomes in the order the scorer tries them (D-46, D-60) and what each means to a reader.
CONTROL_TEXT = (("not_run", "the result's own status is NOT_RUN, so the auditor made no finding: neither a catch nor a false alarm"),
                ("consistent_with_source", "the auditor made the same finding on the source project, so it is the source's own"),
                ("collateral", "the subject's declared inputs were resealed to a mutated subject and the checks name it: the fault read downstream, neither a catch nor a false alarm"),
                ("baseline_stale", "the source has no result at checks as new as the copy's, so the finding cannot be compared with anything: neither a catch nor a false alarm until the subject is audited on production"),
                ("false_alarm", "a finding the source does not show at checks as new as the copy's"))


MATCH_PARTS = ("subject", "quantity", "direction")


def unmatched_catches(card):
    """The `caught` lines that do not record a full match (HEI-S14): each needs
    `matched: {subject, quantity, direction}`, every part `{match: true, words:
    <the check's words>}`. Returns (line, what is wrong) pairs."""
    bad = []
    for l in card["lines"]:
        if l["outcome"] != "caught":
            continue
        m = l.get("matched")
        if not isinstance(m, dict):
            bad.append((l, "no matched"))
            continue
        wrong = [p for p in MATCH_PARTS if not isinstance(m.get(p), dict) or m[p].get("match") is not True or not str(m[p].get("words") or "").strip()]
        if wrong:
            bad.append((l, "not matched with the check's words: " + ", ".join(wrong)))
    return bad


def check_lines(checks):
    """One bullet per non-PASS check: id, status, method, then the auditor's own
    description, which is where it says what it compared and what it saw."""
    out = []
    for c in checks or []:
        head = f"`{c.get('check_id')}` {c.get('status')}" + (f", {c['method']}" if c.get("method") else "")
        desc = " ".join((c.get("description") or "").split())
        out.append(f"- {head}: {desc}" if desc else f"- {head}")
    return out


# `set` is evidence: a rescoring that finds the code changed during a held-out run (D-62)
# turns the record into a development one, which the trust table counts differently.
EVIDENCE = ("set", "auditor_commit", "outcomes", "false_alarms", "regression_candidates")


def record_sequence(f, run_id):
    """Where a record file sits in its run's sequence: <run_id>.yaml is 1, a
    rescoring's <run_id>.<n>.yaml is n. Breaks the tie between records whose
    scored_at is the same second, where the file name alone would sort
    <run_id>.2.yaml before <run_id>.yaml."""
    rest = f.name[len(str(run_id)) + 1:] if f.name.startswith(f"{run_id}.") else ""
    return int(rest[:-5]) if rest.endswith(".yaml") and rest[:-5].isdigit() else 1


def records_of(evaluation_dir, run_id):
    """The records already written for a run in an auditor's evaluation/, oldest
    first: the first is <run_id>.yaml, a rescoring's <run_id>.<n>.yaml."""
    out = []
    for f in sorted(evaluation_dir.glob("*.yaml")):
        r = yaml.safe_load(f.read_text()) or {}
        if r.get("run_id") == run_id:
            out.append((f, r))
    out.sort(key=lambda fr: (fr[1].get("scored_at") or "", record_sequence(fr[0], run_id)))
    return out


def same_evidence(old, new):
    """Whether a record says what the new one would: the same outcomes at the
    same commits, the same false alarms and regression candidates. A note that
    changed is not new evidence; a line added, dropped or decided differently is."""
    strip = lambda r: {k: ([{x: v for x, v in o.items() if x != "note"} for o in r.get(k) or []] if k == "outcomes" else r.get(k))
                       for k in EVIDENCE}
    return strip(old) == strip(new)


def baseline_sentence(b):
    """What the run's baseline allowed: absent (older runs), or present with the
    fields its checks carry, since a check the source numbered differently can
    only be matched on cause and expected when the baseline has them."""
    if not b or not b.get("present"):
        return "this run has no baseline.yaml, so every non-PASS control is a false alarm."
    fields = b.get("check_fields") or []
    how = ("by check id and status only, since its checks carry " + (", ".join(fields) or "no fields")
           if not ({"cause", "expected"} <= set(fields)) else "by check id and status, or by status with cause and expected when the ids differ")
    return (f"the baseline Loki recorded {b.get('recorded')} at {b.get('recorded_at')} was read, and a control whose non-PASS checks "
            f"are all in it ({how}) is consistent with the source.")


def baseline_lines(l):
    """What the baseline held for a non-PASS control: the source's status,
    evaluator commit and checks, and which of the copy's checks it had; then
    the rule that decided the line and the variance flag when there is one."""
    b = l.get("baseline")
    out = []
    if not b:
        if l["outcome"] != "clean":
            out.append("Baseline: no entry for this subject and auditor, so the copy's checks stand alone.")
    else:
        held = ", ".join(f"{c['check_id']} {c['status']}" for c in b.get("checks") or []) or "no non-PASS check"
        at = f"{b.get('evaluated_at')}" + (f" at {b['evaluator_commit'][:7]}" if b.get("evaluator_commit") else "")
        text = f"Baseline: source status {b.get('status')} at {at} with {held}."
        if b.get("unmatched"):
            text += " Not in it: " + ", ".join(b["unmatched"]) + "."
        out.append(text)
    if l.get("rule"):
        out.append(f"Rule: {l['rule']}.")
    if l.get("variance"):
        out.append(f"Variance: the same auditor commit {(l.get('commit') or 'unknown')[:7]} passed this subject in run "
                   f"{l['variance']['run_id']} ({l['variance']['status_then']}).")
    return [" ".join(out), ""] if out else []


def scorecard_markdown(card):
    """The scorecard as prose a reader can follow without the YAML: the grid and
    counts first, then one section per fault with what Loki did, what a catch
    would say, and for each auditor how it was found or why it was not; then the
    controls, with what every false alarm flagged."""
    g = render_scorecard.grid(card)
    md = [f"# {render_scorecard.title(card)}", ""]
    auditors = ", ".join(f"{a} at {(i.get('commit') or 'unknown')[:7]}" for a, i in card["auditors"].items())
    n_faults = len({l["mutation_id"] for l in card["lines"] if l["mutation_id"]})
    n_controls = len({l["subject"] for l in card["lines"] if l["role"] == "control"})
    changed = [f"{a} started the run at {i['code_changed_during_run']['at_start'][:7]} and wrote results at "
               + ", ".join(c[:7] for c in i["code_changed_during_run"]["results_at"])
               for a, i in card["auditors"].items() if i.get("code_changed_during_run")]
    md += [f"Scored {card.get('scored_at')}. {n_faults} fault(s) planted, {n_controls} control subject(s) with a result; "
           f"auditors {auditors}." + (" Code changed during the run, so the record is a development one (D-62): "
                                      + "; ".join(changed) + "." if changed else ""), "",
           "A fault counts as caught when the auditor's non-PASS checks name the planted fault: the subject, "
           "the quantity and the direction the truth's expected detection gives. Caught for another reason "
           "means the auditor failed the subject without naming the fault. A control is a subject Loki left "
           "alone, so a non-PASS result on it is a false alarm however good the reason, unless the auditor "
           "made the same finding on the source project, read a mutation downstream through a resealed input (collateral), "
           "or the source has no result at checks as new as the copy's (baseline stale): " + baseline_sentence(card.get("baseline")), ""]
    md += render_scorecard.to_markdown(card, g).splitlines()[2:]
    md += ["", "## Faults", ""]
    by_id = {m["mutation_id"]: m for m in card.get("mutations", [])}
    for row in g["faults"]:
        mid = row["id"]
        m = by_id.get(mid, {})
        lines = [l for l in card["lines"] if l["mutation_id"] == mid]
        subjects = ", ".join(m.get("subjects") or sorted({l["subject"] for l in lines}))
        md += [f"### {mid}: {row['class']}, {row['severity']}, on {subjects}", ""]
        if m.get("description"):
            md += ["**What Loki did.** " + " ".join(m["description"].split()), ""]
            files = m.get("files") or []
            if files:
                sealed = "; provenance resealed, so checksums and lineage agree with the mutated files" if m.get("provenance_resealed") else ""
                md += ["Files changed: " + ", ".join(f"`{f}`" for f in files) + sealed + ".", ""]
        else:
            md += ["**What Loki did.** Not carried in this scorecard (scored before the truth's description was copied in); see the run's truth.yaml.", ""]
        named = m.get("expected_auditors") or []
        if len(named) > 1:
            # D-45: each named auditor has its own subjects and its own detection
            md += ["**What a catch says.**", ""]
            md += [f"- {e['name']} on {', '.join(e['subjects'])}: " + " ".join((e.get("detection") or "").split()) for e in named] + [""]
        else:
            exp = m.get("expected_detection") or next((l.get("expected_detection") for l in lines if l.get("expected_detection")), None)
            if exp:
                md += ["**What a catch says.** " + " ".join(exp.split()), ""]
        for l in lines:
            head = f"**{l['auditor']} ({l['role']}) on {l['subject']}: {OUTCOME_TEXT.get(l['outcome'], l['outcome'])}.**"
            if l["outcome"] == "not_run" and "commit" not in l:
                where = (f"{AGENT_FOLDER.get(l['auditor'], l['auditor'])}/output" if PER_AGENT_COPY
                         else f"workspace/audit/{SUBTREE.get(l['auditor'], l['auditor'])}")
                md += [f"{head} No result at `{where}/{l['subject']}/audit.yaml`.", ""]
                continue
            body = f" Result status {l.get('status')}."
            if l.get("note"):
                body += " " + " ".join(l["note"].split())
            md += [head + body, ""]
            if l.get("checks"):
                md += check_lines(l["checks"]) + [""]
    controls = [l for l in card["lines"] if l["role"] == "control"]
    if controls:
        md += ["## Controls", "",
               "Subjects Loki left alone. A PASS is clean. A non-PASS takes the first of these that applies, and each line says which rule decided it: "
               + "; ".join(f"{OUTCOME_TEXT[o]}, {what}" for o, what in CONTROL_TEXT) + ". The checks that raised every non-PASS are quoted. "
               "A control the same auditor commit passed in an earlier run of the same project is marked as variance; it changes no outcome.", ""]
        for a in g["columns"]:
            mine = [l for l in controls if l["auditor"] == a]
            if not mine:
                continue
            clean = [l["subject"] for l in mine if l["outcome"] == "clean" and l.get("status") == "PASS"]
            c = g["controls"][a]
            counted = f"{c['false_alarms']} false alarm(s) on {c['counted']} control(s)"
            aside = [f"{c[o]} {OUTCOME_TEXT[o]}" for o in ("consistent_with_source", "collateral", "baseline_stale") if c.get(o)]
            aside += [f"{c['controls_not_run']} not run"] if c.get("controls_not_run") else []
            md += [f"### {a}: {counted}" + (f"; {', '.join(aside)}" if aside else "") + (f"; {c['variance']} variance" if c.get("variance") else ""), ""]
            if clean:
                md += ["Clean: " + ", ".join(clean) + ".", ""]
            for o, _ in CONTROL_TEXT:
                for l in [l for l in mine if l["outcome"] == o]:
                    body = f"**{l['subject']}: {OUTCOME_TEXT[o]}** (status {l.get('status')})."
                    if l.get("note"):
                        body += " " + " ".join(l["note"].split())
                    md += [body, ""] + baseline_lines(l) + check_lines(l.get("checks")) + [""]
            # a non-PASS control scored before D-60 as plain clean
            for l in [l for l in mine if l["outcome"] == "clean" and l.get("status") != "PASS"]:
                body = f"**{l['subject']}: clean** (status {l.get('status')})."
                if l.get("note"):
                    body += " " + " ".join(l["note"].split())
                md += [body, ""] + baseline_lines(l) + check_lines(l.get("checks")) + [""]
    return "\n".join(md).rstrip() + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("scorecard", type=Path)
    ap.add_argument("--trust", "--auditors", dest="trust", type=Path, required=True,
                    help="Heimdall's trust/ folder, one folder of records per auditor (an older auditors folder, "
                         "each with its evaluation/, is read the same way)")
    ap.add_argument("--heimdall-commit")
    a = ap.parse_args()
    card = yaml.safe_load(a.scorecard.read_text())
    global PER_AGENT_COPY
    run_dir = a.scorecard.resolve().parent.parent if a.scorecard.resolve().parent.name == "scores" else None
    PER_AGENT_COPY = bool(run_dir and per_agent(run_dir / "project"))
    flagged = [l for l in card["lines"] if l["outcome"] == "flagged"]
    if flagged:
        sys.exit(f"{len(flagged)} line(s) still flagged; decide caught or caught_other_reason first")
    bad = unmatched_catches(card)
    if bad:
        sys.exit(f"{len(bad)} caught line(s) without a full match (HEI-S14), so they are not caught: "
                 + "; ".join(f"{l['mutation_id']} {l['auditor']} on {l['subject']}: {why}" for l, why in bad))
    # Inside a container the launcher gives the shared code's commit as AGENT_COMMIT; there is no Git there.
    commit = a.heimdall_commit or os.environ.get("AGENT_COMMIT") or subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                                                  cwd=Path(__file__).resolve().parents[1]).stdout.strip() or "unknown"
    held_out = card["set"] == "held_out"
    written = []
    for auditor, info in card["auditors"].items():
        lines = [l for l in card["lines"] if l["auditor"] == auditor]
        outcomes = []
        for l in lines:
            o = {"mutation_id": l["mutation_id"] or "control", "class": l["class"] or "control", "severity": l["severity"] or "minor",
                 "role": l["role"], "outcome": l["outcome"]}
            if l.get("commit"):
                o["commit"] = l["commit"]  # the result's own commit: a re-run may have covered only some subjects
            if not held_out:
                o["subject"] = l["subject"]
                o["status"] = l["status"]
                ck = render_scorecard.leading_check(l) if l["outcome"] in ("caught", "caught_other_reason", "false_alarm", "collateral", "baseline_stale") else None
                if ck:
                    o["check_id"] = ck.get("check_id"); o["method"] = ck.get("method"); o["finding"] = ck.get("description")
                if l.get("note"):
                    o["note"] = l["note"]
            if held_out:
                o = {k: v for k, v in o.items() if k in HELD_OUT_KEYS}
            outcomes.append(o)
        rec = {"run_id": card["run_id"], "set": card["set"], "auditor": auditor, "auditor_commit": info.get("commit") or "unknown",
               "scored_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime()), "heimdall_commit": commit,
               "source_project": card["source_project"], "contract_version": card.get("contract_version"), "outcomes": outcomes}
        cc = info.get("code_changed_during_run")
        if cc and held_out:  # D-62: the auditor changed its code after it saw the copy, so the run developed it
            rec["set"] = "development"
            rec["set_reason"] = (f"the auditor's code changed during the held-out run: it started at {cc['at_start'][:7]} and wrote "
                                 f"results at {', '.join(c[:7] for c in cc['results_at'])}; the run's faults were known to the code that caught them (D-62)")
        if not held_out:
            rec["false_alarms"] = [l["subject"] for l in lines if l["outcome"] == "false_alarm"]
        rec["regression_candidates"] = sorted({l["mutation_id"] for l in lines if l["outcome"] in ("missed", "caught_other_reason") and l["mutation_id"]})
        d = a.trust / auditor / "evaluation" if (a.trust / auditor / "evaluation").is_dir() else a.trust / auditor
        d.mkdir(parents=True, exist_ok=True)
        earlier = records_of(d, card["run_id"])
        if earlier:
            latest_file, latest = earlier[-1]
            if same_evidence(latest, rec):
                print(f"{auditor}: {latest_file} carries the same outcomes; records are never edited", file=sys.stderr)
                continue
            # after the highest sequence number present, not the count: with <run_id>.yaml and
            # <run_id>.3.yaml alone, the count would name <run_id>.3.yaml and overwrite it
            n = max(record_sequence(ef, card["run_id"]) for ef, _ in earlier) + 1
            f = d / f"{card['run_id']}.{n}.yaml"
            rec["supersedes"] = latest_file.name
        else:
            f = d / f"{card['run_id']}.yaml"
        if f.exists():  # a file of that name whose run_id is another run's: records are never edited
            print(f"{auditor}: {f} exists and is not a record of this run; record not written", file=sys.stderr)
            continue
        f.write_text(yaml.safe_dump(rec, sort_keys=False, width=100))
        written.append(str(f))
    a.scorecard.with_suffix(".md").write_text(scorecard_markdown(card))
    for w in written:
        print("wrote", w)
    print("wrote", a.scorecard.with_suffix(".md"))
    for w in render_scorecard.render(a.scorecard):
        print("wrote", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
