#!/usr/bin/env python3
"""Self-test on a synthetic Loki run: two mutations, two auditors, controls; a
catch, a miss, a not-run, a false alarm, and in the development run a baseline
that marks two non-PASS controls consistent with the source, one collateral of a
mutation, two baseline-stale, and leaves two false alarms, one of them flagged as
variance against an earlier scorecard; records written and redacted for a
held-out run; the status tool reads them; a small scorecard rendered as the
grid, checked for rows, columns and colours; and hand-written records for two
auditors over several runs, for the trust table's cells, its `trusted` mark, the
reset after a miss, a fault scored on two subjects counted as one catch, the
controls out of the false-alarm rate and the variance count. Ends with
`N expectation(s) failed`."""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parents[1]
failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def result(copy, subtree, subject, status, checks, commit="abc1234def", at="2026-09-18T12:00:00+0000"):
    d = copy / "workspace" / "audit" / subtree / subject
    d.mkdir(parents=True)
    (d / "audit.yaml").write_text(yaml.safe_dump({"audit_id": f"X-{subject}", "audit_type": "transformation" if subtree == "transforms" else "figure",
                                                  "evaluated_at": at, "evaluator": {"name": "x", "commit": commit}, "contract": {"version": "v0.1.0", "commit": "c"},
                                                  "subjects": [{"id": subject}], "status": status, "checks": checks}))


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)


def scenario(tmp, held_out):
    run_dir = tmp / ("run_h" if held_out else "run_d"); run_dir.mkdir()
    copy = run_dir / "project"
    truth = {"run_id": run_dir.name, "created_at": "2026-09-18T11:30:00+0000", "set": "held_out" if held_out else "development", "loki": {"commit": "l"},
             "source_project": {"path": "p", "name": "proj"}, "contract_version": "v0.1.0", "controls": ["A02", "F06"],
             "mutations": [
                 # M01 in the D-45 form: each named auditor with its own subjects and detection; M02 in the older form
                 {"mutation_id": "M01", "class": "step_wrong_axis_or_parameters", "severity": "minor", "subjects": ["A10"], "description": "A10 declares FDR 0.01; the object uses 0.05",
                  "files": [{"path": "A10/manifest.yaml", "sha256_before": "a", "sha256_after": "b"}], "provenance_resealed": False,
                  "expected": {"primary_auditor": "transformation",
                               "auditors": [{"name": "transformation", "subjects": ["A10"], "detection": "A10 threshold"},
                                            {"name": "figure", "subjects": ["F10"], "detection": "F10 draws 1,989 positives"}]}},
                 {"mutation_id": "M02", "class": "mislabelled_axis_group_or_threshold", "severity": "major", "subjects": ["F21"], "description": "d",
                  "files": [{"path": "f", "sha256_before": "a", "sha256_after": "b"}], "provenance_resealed": True,
                  "expected": {"primary_auditor": "figure", "secondary_auditor": "none", "detection": "F21 panel"}}]}
    (run_dir / "truth.yaml").write_text(yaml.safe_dump(truth))
    if held_out:
        # D-62: the driver's record of each auditor's commit before the sessions started. Figure's
        # results written during the run carry another commit: it changed its code after it saw
        # the copy. Its F06 result at 0ldc0mmit00 predates the run (production's, copied in).
        (run_dir / "auditors_at_start.yaml").write_text(yaml.safe_dump({"auditors": {"transformation": "abc1234def", "figure": "st4rtc0mmit"}}))
    result(copy, "transforms", "A10", "FAIL", [{"check_id": "T1", "status": "FAIL", "method": "independent_recompute", "description": "threshold re-applied differs"}])
    result(copy, "transforms", "A02", "PASS", [])
    result(copy, "figures", "F21", "PASS", [{"check_id": "F1", "status": "PASS", "description": "ok"}])
    # F06 was audited earlier, at an older commit; figure has no result on A10 (secondary, not_run)
    result(copy, "figures", "F06", "WARN", [{"check_id": "F2", "status": "WARN", "method": "inspection", "description": "gridline"}],
           commit="0ldc0mmit00", at="2026-09-18T09:00:00+0000")
    if not held_out:
        # A baseline (D-46, D-60) for the development run only. F07's WARN is the source's own by
        # id; A03's is the source's by cause and expected under another id. F06's F2 is not in its
        # entry, which is newer than the copy's 09:00 result: a false alarm. A11 is a consequence of
        # M01 and its check names A10: collateral, though its entry is older. A12 is a consequence
        # whose check names nothing of M01, and its entry is older: baseline stale. F12's entry is
        # older than the copy's result, F13 has none: both baseline stale. F14's entry is older but
        # at the copy's own commit, so the checks are as new: a false alarm, and one run_e passed at
        # that commit: variance. C011 is a claim citing A10 as evidence (claims.yaml) and its check
        # names A10: collateral (D-61). C012 cites only the untouched A02, so its check naming A10
        # makes it no collateral; with no entry it is baseline stale. The held-out run has no baseline.yaml.
        # F15's manifest declares A11, a consequence of M01, as a source and its check names A10:
        # collateral (D-63). F16 declares only the untouched A02: no collateral, baseline stale.
        truth["controls"] += ["F07", "A03", "A11", "A12", "F12", "F13", "F14", "C011", "C012", "F15", "F16"]
        truth["mutations"][0]["consequences"] = [{"subject": "A11", "files": ["A11/manifest.yaml"]}, {"subject": "A12", "files": ["A12/manifest.yaml"]}]
        (run_dir / "truth.yaml").write_text(yaml.safe_dump(truth))
        result(copy, "figures", "F07", "WARN", [{"check_id": "F3", "status": "WARN", "method": "inspection", "description": "legend order"}])
        result(copy, "transforms", "A03", "WARN", [{"check_id": "T5", "status": "WARN", "method": "inspection", "description": "no seed",
                                                    "cause": "declaration", "expected": "the manifest names the seed"},
                                                   {"check_id": "T6", "status": "NOT_RUN", "description": "needs R"}])
        result(copy, "transforms", "A11", "FAIL", [{"check_id": "T7", "status": "FAIL", "method": "independent_recompute", "description": "join re-applied",
                                                    "expected": "1,989 rows", "observed": "the input A10 holds 2,100 rows; A100 is not it"}])
        result(copy, "transforms", "A12", "WARN", [{"check_id": "T8", "status": "WARN", "method": "inspection", "description": "seed not declared"}])
        result(copy, "figures", "F12", "WARN", [{"check_id": "F4", "status": "WARN", "method": "inspection", "description": "facets alphabetical"}])
        result(copy, "figures", "F13", "WARN", [{"check_id": "F5", "status": "WARN", "method": "inspection", "description": "axis label"}])
        result(copy, "figures", "F14", "WARN", [{"check_id": "F6", "status": "WARN", "method": "inspection", "description": "colour decode"}])
        result(copy, "statistics", "C011", "FAIL", [{"check_id": "S1", "status": "FAIL", "method": "inspection", "description": "evidence",
                                                     "observed": "A10 declares FDR 0.01 while its object uses 0.05"}])
        result(copy, "statistics", "C012", "WARN", [{"check_id": "S2", "status": "WARN", "method": "inspection", "description": "evidence",
                                                     "observed": "A02 quotes A10's count"}])
        result(copy, "figures", "F15", "WARN", [{"check_id": "F7", "status": "WARN", "method": "inspection", "description": "the panel counts A10's positives"}])
        result(copy, "figures", "F16", "WARN", [{"check_id": "F8", "status": "WARN", "method": "inspection", "description": "the caption quotes A10"}])
        for fid, src in (("F15", "A11"), ("F16", "A02")):
            d = copy / "workspace" / "figures" / f"{fid}_x"; d.mkdir(parents=True)
            (d / "manifest.yaml").write_text(yaml.safe_dump({"figure_id": fid, "sources": [{"artifact_id": src, "path": "p"}]}))
        d = copy / "workspace" / "artifacts" / "A11_x"; d.mkdir(parents=True)
        (d / "manifest.yaml").write_text(yaml.safe_dump({"artifact_id": "A11", "inputs": [{"artifact_id": "A10", "path": "p"}]}))
        claims = copy / "workspace" / "claims"; claims.mkdir(parents=True)
        (claims / "claims.yaml").write_text(yaml.safe_dump({"claims": [
            {"claim_id": "C011", "statement": "s", "evidence": [{"id": "A10", "role": "data", "locator": "x"}, {"id": "F10", "role": "display"}]},
            {"claim_id": "C012", "statement": "s", "evidence": [{"id": "A02", "role": "data", "locator": "x"}]}]}))
        entry = lambda status, at, checks=(), commit=None: {"status": status, "evaluated_at": at, "audit_id": "x", "checks": list(checks),
                                                            **({"evaluator_commit": commit} if commit else {})}
        (run_dir / "baseline.yaml").write_text(yaml.safe_dump({
            "run_id": run_dir.name, "recorded_at": "2026-09-18T11:00:00+0000", "recorded": "after_run",
            "subjects": {"F07": {"figure": entry("WARN", "2026-09-18T10:00:00+0000", [{"check_id": "F3", "status": "WARN"}])},
                         "A03": {"transformation": entry("WARN", "2026-09-18T10:00:00+0000",
                                                         [{"check_id": "T9", "status": "WARN", "cause": "declaration", "expected": "the manifest names the seed"},
                                                          {"check_id": "T6", "status": "NOT_RUN", "cause": "no_runtime", "expected": "x"}])},
                         "F06": {"figure": entry("WARN", "2026-09-18T10:00:00+0000", [{"check_id": "F9", "status": "WARN"}], "n3wc0mmit00")},
                         "A11": {"transformation": entry("PASS", "2026-09-18T10:00:00+0000")},
                         "A12": {"transformation": entry("PASS", "2026-09-18T10:00:00+0000")},
                         "F12": {"figure": entry("PASS", "2026-09-18T10:00:00+0000", (), "0ldc0mmit00")},
                         "F14": {"figure": entry("PASS", "2026-09-18T10:00:00+0000", (), "abc1234def")},
                         "A02": {}}}))
        # an earlier scored run of the same project in which the figure auditor at abc1234def passed F14 and F12
        results = tmp / "results_d"; (results / "run_e").mkdir(parents=True)
        (results / "run_e" / "scorecard.yaml").write_text(yaml.safe_dump(
            {"run_id": "run_e", "set": "held_out", "source_project": "proj", "created_at": "2026-09-17T00:00:00+0000", "scored_at": "2026-09-17T01:00:00+0000",
             "lines": [{"mutation_id": None, "auditor": "figure", "role": "control", "subject": "F14", "commit": "abc1234def", "status": "PASS", "outcome": "clean"},
                       {"mutation_id": None, "auditor": "figure", "role": "control", "subject": "F12", "commit": "an0ther0000", "status": "PASS", "outcome": "clean"}]}))
    return run_dir


def grid_case(tmp):
    """A small resolved scorecard: three faults, three auditors named out of order,
    every fault outcome once, one control column with a false alarm and one clean,
    another with a collateral and a baseline-stale control flagged as variance."""
    import xml.etree.ElementTree as ET
    sys.path.insert(0, str(HERE / "tools"))
    import render_scorecard
    d = tmp / "grid"; d.mkdir()
    line = lambda mid, cls, sev, auditor, role, subject, outcome, ck=None: {
        "mutation_id": mid, "class": cls, "severity": sev, "auditor": auditor, "role": role, "subject": subject,
        "status": "FAIL" if ck else "PASS", "outcome": outcome, "checks": [{"check_id": ck, "status": "FAIL"}] if ck else []}
    card = {"run_id": "run_g", "set": "development", "source_project": "proj", "contract_version": "v0.1.0", "auditors": {},
            "mutations": [{"mutation_id": "M01", "subjects": ["A20"], "summary": "A20 declares a Wilcoxon test it does not run"},
                          {"mutation_id": "M02", "subjects": ["A10"], "description": "A10 declares FDR 0.01. The object uses 0.05."}],
            "lines": [line("M01", "other", "major", "rationale", "primary", "A20", "caught", "R1"),
                      line("M01", "other", "major", "transformation", "secondary", "A20", "not_run"),
                      line("M02", "step_wrong_axis_or_parameters", "minor", "transformation", "primary", "A10", "caught_other_reason", "T9"),
                      line("M03", "mislabelled_axis_group_or_threshold", "major", "figure", "primary", "F21", "missed"),
                      line("M03", "mislabelled_axis_group_or_threshold", "major", "figure", "primary", "F22", "caught", "F1"),
                      line(None, None, None, "figure", "control", "F06", "false_alarm", "F2"),
                      line(None, None, None, "figure", "control", "F07", "clean"),
                      line(None, None, None, "transformation", "control", "A02", "clean"),
                      line(None, None, None, "transformation", "control", "A11", "collateral", "T7"),
                      line(None, None, None, "transformation", "control", "A12", "baseline_stale", "T8")]}
    card["lines"][8]["note"] = "collateral of M02: T7 names A10."
    card["lines"][9]["variance"] = {"run_id": "run_e", "status_then": "PASS"}
    card["lines"][9]["note"] = "baseline stale: the source's result is older."
    card["lines"][0]["how"] = "R1 names the test against the design."
    # A NOT_RUN listed before the FAIL must not be the check the cell names.
    card["lines"][0]["checks"] = [{"check_id": "R0", "status": "NOT_RUN"}, {"check_id": "R1", "status": "FAIL"}]
    card["lines"][2]["note"] = "T9 fails A10 for a missing column. The threshold is not mentioned."
    # Two WARN checks on F22: the scorer's check_id names the one that identifies the fault, not the first.
    card["lines"][4]["checks"] = [{"check_id": "F0", "status": "WARN"}, {"check_id": "F1", "status": "WARN"}]
    card["lines"][4]["status"] = "WARN"; card["lines"][4]["check_id"] = "F1"
    card["lines"][5]["how"] = "F2 flags a gridline."
    card_path = d / "scorecard.yaml"
    card_path.write_text(yaml.safe_dump(card, sort_keys=False))
    written = render_scorecard.render(card_path)
    md = (d / "scorecard_grid.md").read_text().splitlines()
    expect(md[2] == "| fault | transformation | figure | rationale |", "the grid's columns are the named auditors in the fixed order")
    rows = [l.split("|")[1].strip() for l in md[4:8]]
    expect(rows == ["M01  other / major", "M02  step_wrong_axis_or_parameters / minor",
                    "M03  mislabelled_axis_group_or_threshold / major", "controls (false alarms / controls)"],
           "one row per fault with class and severity, then the controls row")
    expect(md[4].split("|")[2:5] == [" not_run ", "  ", " caught (R1) "],
           "a fault cell shows the outcome with the check that carries its status (a FAIL before a NOT_RUN), blank where the truth names no auditor")
    expect("F21: missed; F22: caught (F1)" in md[6], "a fault with several subjects names each when their outcomes differ, "
           "and a line's check_id names the catching check over an earlier one of the same status")
    expect(md[7].split("|")[2:5] == [" 0 / 1; 1 collateral, 1 stale ", " 1 / 2 ", "  "],
           "the controls cell shows false alarms / controls that count, then the collateral and stale ones")
    expect("| figure | 1 | 0 | 1 | 0 | 1 / 2 | 0 | 0 | 0 | 0 |" in md and "| transformation | 0 | 1 | 0 | 1 | 0 / 1 | 0 | 1 | 1 | 1 |" in md,
           "the counts table follows the grid, with the D-60 outcomes and the variance count after the rate")
    text = "\n".join(md)
    expect("\n- M01 on A20: A20 declares a Wilcoxon test it does not run\n  - rationale on A20: caught (R1). R1 names the test against the design.\n"
           "  - transformation on A20: not run\n" in text, "under the grid, each fault says what Loki did (its summary) and per auditor how it was found (its how)")
    expect("\n- M02 on A10: A10 declares FDR 0.01.\n  - transformation on A10: caught other reason (T9). T9 fails A10 for a missing column.\n" in text,
           "without a summary or a how, the first sentence of the description or the note stands in")
    expect("\n- M03 on F21, F22: (what Loki did is not in this scorecard)\n  - figure on F21: missed\n  - figure on F22: caught (F1)\n" in text
           and text.endswith("\n- False alarms, 1:\n  - figure on F06 (F2). F2 flags a gridline.\n"
                             "\n- Collateral, read downstream of a mutation, 1:\n  - transformation on A11 (T7). collateral of M02: T7 names A10.\n"
                             "\n- Baseline stale, not comparable with the source, 1:\n  - transformation on A12 (T8), variance: passed in run_e. "
                             "baseline stale: the source's result is older."),
           "a fault the scorecard does not describe says so; the false alarms, the collateral and the stale controls close the list")
    svg = ET.parse(d / "scorecard.svg").getroot()
    colour = {(r.get("data-row"), r.get("data-col")): (r.get("data-colour"), r.get("fill"))
              for r in svg.iter("{http://www.w3.org/2000/svg}rect") if r.get("data-row")}
    expect(colour[("M01", "rationale")] == ("green", "#b6e3b6") and colour[("M03", "figure")] == ("red", "#f1c4c4")
           and colour[("M02", "transformation")] == ("amber", "#fee8ba") and colour[("M01", "transformation")] == ("grey", "#dcdbd9"),
           "SVG cells are green for caught, red for missed, amber for caught_other_reason, grey for not_run")
    expect(colour[("M02", "figure")] == ("white", "#ffffff") and colour[("controls", "transformation")] == ("white", "#ffffff")
           and colour[("controls", "figure")] == ("amber", "#fee8ba"), "white for a blank cell and 0 / n, amber for any false alarm")
    expect(len(colour) == 12, "the SVG has one cell per row and column")
    marks = [r.get("data-narrative") for r in svg.iter("{http://www.w3.org/2000/svg}rect") if r.get("data-narrative")]
    texts = [t.text for t in svg.iter("{http://www.w3.org/2000/svg}text")]
    expect(marks == ["caught", "not_run", "caught_other_reason", "missed", "caught", "false_alarm", "collateral", "baseline_stale"]
           and "M01 on A20: A20 declares a Wilcoxon test it does not run" in texts, "the SVG draws the narrative under the grid, one coloured mark per auditor line")
    expect((d / "scorecard.png").exists() and (d / "scorecard.png").stat().st_size > 1000 and len(written) == 3,
           "the PNG is rendered from the SVG")


def trust_case(tmp):
    """Records for two auditors over three held-out runs and one development run,
    written by hand: the trust table's cells, the `trusted` mark, its reset after
    a miss, the distinct-subject and false-alarm conditions, and the rows given
    by a class list."""
    sys.path.insert(0, str(HERE / "tools"))
    import evaluation_status
    X, Y, Z, W = "mislabelled_axis_group_or_threshold", "step_wrong_axis_or_parameters", "other", "claim_reverses_under_alternative"
    auditors = tmp / "trust" / "auditors"; results = tmp / "trust" / "results"
    for a in ("figure", "transformation"):
        (auditors / a / "evaluation").mkdir(parents=True)

    def record(auditor, run, scored_at, held_out, outcomes, commit="c0ffee0000", controls=(0, 0), uncounted=()):
        outs = [{"mutation_id": m, "class": c, "severity": "major", "role": "primary", "outcome": o} for m, c, o in outcomes]
        outs += [{"mutation_id": "control", "class": "control", "severity": "minor", "role": "control",
                  "outcome": "false_alarm" if i < controls[0] else "clean"} for i in range(controls[1])]
        outs += [{"mutation_id": "control", "class": "control", "severity": "minor", "role": "control", "outcome": o} for o in uncounted]
        (auditors / auditor / "evaluation" / f"{run}.yaml").write_text(yaml.safe_dump(
            {"run_id": run, "set": "held_out" if held_out else "development", "auditor": auditor, "auditor_commit": commit,
             "scored_at": scored_at, "heimdall_commit": "h", "source_project": "proj", "outcomes": outs}))

    def scorecard(run, lines, controls=()):
        (results / run).mkdir(parents=True)
        (results / run / "scorecard.yaml").write_text(yaml.safe_dump(
            {"run_id": run, "lines": [{"mutation_id": m, "auditor": a, "subject": s, "outcome": o} for m, a, s, o in lines]
                                      + [{"mutation_id": None, "role": "control", "auditor": a, "subject": s, "outcome": o, "variance": v} for a, s, o, v in controls]}))

    # run_h1: figure catches X on F21 and Z on A5; transformation catches Y on A10 and flags 1 of 10 controls,
    # and catches W (M04), which the truth named it on two subjects, A22 and F22: two outcome lines, one fault
    record("figure", "run_h1", "2026-09-18T10:00:00+0000", True, [("M01", X, "caught"), ("M02", Z, "caught")], "aaaaaaa000", (0, 10))
    record("transformation", "run_h1", "2026-09-18T10:00:00+0000", True, [("M03", Y, "caught"), ("M04", W, "caught"), ("M04", W, "caught")], "ttttttt000", (1, 10))
    scorecard("run_h1", [("M01", "figure", "F21", "caught"), ("M02", "figure", "A5", "caught"), ("M03", "transformation", "A10", "caught"),
                         ("M04", "transformation", "A22", "caught"), ("M04", "transformation", "F22", "caught")])
    # run_h2: figure catches X on F22 (a second subject) and Z on A5 again, with two stale and one collateral control out of its rate;
    # transformation catches Y and flags 1 of 10 more (2/20 in all), one of them a control it passed in run_h1 (variance),
    # and catches W's M04 on A22 while missing it on F22: one catch, on a subject the run_h1 catch shares
    record("figure", "run_h2", "2026-09-18T11:00:00+0000", True, [("M01", X, "caught"), ("M02", Z, "caught")], "bbbbbbb000", (0, 10),
           ("baseline_stale", "baseline_stale", "collateral"))
    record("transformation", "run_h2", "2026-09-18T11:00:00+0000", True, [("M03", Y, "caught"), ("M04", W, "caught"), ("M04", W, "missed")], "ttttttt000", (1, 10))
    scorecard("run_h2", [("M01", "figure", "F22", "caught"), ("M02", "figure", "A5", "caught"), ("M04", "transformation", "A22", "caught")],   # no transformation Y line: the fallback
              [("transformation", "A17", "false_alarm", {"run_id": "run_h1", "status_then": "PASS"}),
               ("figure", "F08", "baseline_stale", None)])
    # a development run: figure catches X, transformation misses Y; counts for nothing
    record("figure", "run_d", "2026-09-18T11:30:00+0000", False, [("M01", X, "caught")], "ccccccc000", (0, 5))
    record("transformation", "run_d", "2026-09-18T11:30:00+0000", False, [("M03", Y, "missed")], "ttttttt000", (3, 5))
    t = evaluation_status.trust_table(auditors, results)
    fx = t["cells"][X]["figure"]
    expect(len(fx["catches"]) == 2 and fx["subjects"] == ["F21", "F22"] and fx["trusted"] and fx["false_alarms"] == 0 and fx["controls"] == 20,
           "two held-out catches on different subjects with no false alarm make the auditor trusted for the class")
    expect(fx["development"] == {"caught": 1, "missed": 0} and t["cells"][Y]["transformation"]["development"] == {"caught": 0, "missed": 1}
           and t["false_alarms"]["transformation"] == {"false_alarm": 2, "controls": 20, "uncounted": 0, "variance": 1},
           "development outcomes are counted apart and their controls are not in the false-alarm rate; the variance count comes from the scorecard")
    expect(t["false_alarms"]["figure"] == {"false_alarm": 0, "controls": 20, "uncounted": 3, "variance": 0},
           "baseline_stale and collateral controls are out of the false-alarm rate's denominator")
    fz = t["cells"][Z]["figure"]
    expect(len(fz["catches"]) == 2 and fz["subjects"] == ["A5"] and not fz["trusted"], "two catches on the same subject are one subject, not trusted")
    tw = t["cells"][W]["transformation"]
    expect(len(tw["catches"]) == 2 and [sorted(x["subjects"]) for x in tw["catches"]] == [["A22", "F22"], ["A22"]] and tw["subjects"] == ["A22", "F22"]
           and not tw["trusted"] and not tw["misses"] and tw["total_caught"] == 2 and tw["total_missed"] == 0,
           "a fault scored on two subjects is one catch on two subjects, a fault caught on one subject and missed on another is one catch, "
           "and two catches sharing a subject do not make the auditor trusted")
    ty = t["cells"][Y]["transformation"]
    expect(ty["subjects"] == ["A10", "run_h2:M03"] and not ty["trusted"],
           "a catch with no scorecard counts as its own subject; false alarms above one in twenty (2/20) block trust")
    text = evaluation_status.render_trust(t)
    expect("caught 2 fault(s) on 2 subject(s)" in text and "  at aaaaaaa, bbbbbbb" in text and "trusted" in text.split(Z)[0]
           and "seen in development:" in text and "  caught 1, missed 0" in text, "the table shows each catch's commit, the trusted mark and the development line")
    expect("false alarms 2/20\n" in text.replace(" ", "").replace("falsealarms", "false alarms ") and "\nvariance 1\n" in "\n".join(l.strip() for l in text.splitlines()) + "\n" and "Held-out false alarms / controls (variance beside it): figure 0/20, transformation 2/20 (variance 1)." in text
           and "Controls out of the rate as baseline_stale, collateral or not_run: figure 3." in text,
           "the variance count stands beside the false-alarm rate, and the controls out of the rate are counted")
    expect(text.splitlines()[-1] == "3 of 4 class(es) have no trusted owner: claim_reverses_under_alternative, other, step_wrong_axis_or_parameters."
           and "NO TRUSTED OWNER" in text.split(Z)[1], "classes with no trusted owner are marked and counted on the last line")
    # run_h3: figure misses X; the count restarts
    record("figure", "run_h3", "2026-09-18T12:00:00+0000", True, [("M01", X, "missed")], "ddddddd000", (0, 10))
    t = evaluation_status.trust_table(auditors, results)
    fx = t["cells"][X]["figure"]
    expect(not fx["catches"] and len(fx["misses"]) == 1 and not fx["trusted"] and fx["total_caught"] == 2 and fx["total_missed"] == 1,
           "a miss resets the catches since the last miss and the trusted mark; the totals remain")
    text = evaluation_status.render_trust(t)
    expect("caught 0 fault(s) on 0 subject(s)" in text and "missed 1 since last catch" in text and "all runs: 2 caught, 1 missed" in text,
           "the cell says so")
    # run_h4: two catches on new subjects after the miss restore trust
    record("figure", "run_h4", "2026-09-18T13:00:00+0000", True, [("M01", X, "caught"), ("M07", X, "caught")], "eeeeeee000", (0, 10))
    # transformation catches W's M08 on F23, no subject in common with its earlier catches; its 20 clean controls bring its rate to 2/40, so Y is trusted too
    record("transformation", "run_h4", "2026-09-18T13:00:00+0000", True, [("M08", W, "caught")], "uuuuuuu000", (0, 20))
    scorecard("run_h4", [("M01", "figure", "F23", "caught"), ("M07", "figure", "F24", "caught"), ("M08", "transformation", "F23", "caught")])
    t = evaluation_status.trust_table(auditors, results)
    fx = t["cells"][X]["figure"]
    expect(fx["subjects"] == ["F23", "F24"] and fx["trusted"] and not fx["misses"], "two catches on different subjects after the miss make it trusted again")
    tw = t["cells"][W]["transformation"]
    expect(len(tw["catches"]) == 3 and tw["trusted"] and "  at ttttttt, uuuuuuu" in evaluation_status.render_trust(t),
           "a third catch sharing no subject with an earlier one makes the auditor trusted, and the cell lists every catch's commit")
    classes = tmp / "trust" / "classes.yaml"
    classes.write_text(yaml.safe_dump([X, "wrong_container_or_package_version"]))
    r = run(HERE / "tools" / "evaluation_status.py", "--trust", auditors, "--results", results, "--classes", classes)
    out = r.stdout.splitlines()
    expect(r.returncode == 0 and out[0].split() == ["class", "figure", "transformation"]
           and [l.split()[0] for l in out[2:-4] if l and l[0] not in "- "] == [X, "wrong_container_or_package_version", Z, Y, W],
           "--trust prints the auditors as columns and the given classes as rows first, then the classes the records add")
    expect(out[-1] == "2 of 5 class(es) have no trusted owner: wrong_container_or_package_version, other.",
           "a class never planted has no trusted owner")
    schema = tmp / "trust" / "truth.schema.yaml"
    schema.write_text(yaml.safe_dump({"properties": {"mutations": {"items": {"properties": {"class": {"enum": [X, Y]}}}}}}))
    expect(evaluation_status.load_classes(schema) == [X, Y], "--classes reads the class enum out of a truth schema")


def hardening_case(tmp):
    """The self-review's fixes: timestamps compared as instants, two checks under
    one id each matched, the variance tie, the overlap warning, record numbering
    after a gap, `set` as evidence, and the held-out outcome keys."""
    sys.path.insert(0, str(HERE / "tools"))
    import score
    import write_records
    expect(score.before("2026-09-18T12:30:00+0100", "2026-09-18T12:00:00Z") and not score.before("2026-09-18T12:00:00Z", "2026-09-18T12:00:00+0000"),
           "timestamps are compared as instants: 12:30+0100 is before 12:00Z, though it sorts after as text")
    # an entry evaluated at 12:30 UTC, written -0200, is newer than a copy's 11:00Z result though it sorts earlier: a false alarm, not stale
    line = {"subject": "F30", "commit": "c1"}
    score.score_control(line, [{"check_id": "F1", "status": "WARN"}], {"status": "PASS", "evaluated_at": "2026-09-18T10:30:00-0200",
                        "evaluator_commit": "c0", "checks": []}, "2026-09-18T11:00:00Z")
    expect(line["outcome"] == "false_alarm", "a baseline entry newer as an instant is not stale though it sorts earlier as text")
    # two non-PASS checks under one id, one in the baseline and one not: not consistent with the source
    line = {"subject": "F31", "commit": "c1"}
    score.score_control(line, [{"check_id": "F1", "status": "WARN"}, {"check_id": "F1", "status": "FAIL"}],
                        {"status": "WARN", "evaluated_at": "2026-09-18T12:00:00+0000", "evaluator_commit": "c1",
                         "checks": [{"check_id": "F1", "status": "WARN"}]}, "2026-09-18T12:00:00+0000")
    expect(line["outcome"] == "false_alarm" and line["baseline"]["matched"] == ["F1"] and line["baseline"]["unmatched"] == ["F1"],
           "two checks under one id are each matched against the baseline; the unmatched one is not hidden by the matched one")
    # two earlier runs with the same created_at both passed the control: no TypeError comparing the dicts
    res = tmp / "hard_results"
    for rid in ("run_p", "run_q"):
        (res / rid).mkdir(parents=True)
        (res / rid / "scorecard.yaml").write_text(yaml.safe_dump({"run_id": rid, "source_project": "proj", "created_at": "2026-09-17T00:00:00+0000",
            "lines": [{"role": "control", "auditor": "figure", "subject": "F32", "commit": "c1", "status": "PASS"}]}))
    v = score.variance_of({"auditor": "figure", "subject": "F32", "commit": "c1"},
                          {"run_id": "run_r", "source_project": "proj", "created_at": "2026-09-18T00:00:00+0000"}, res)
    expect(v == {"run_id": "run_q", "status_then": "PASS"}, "two earlier runs at one instant give the variance of the later run id, not a TypeError")
    # a truth listing as a control a subject it also mutates: the card names it and score.py warns
    run_dir = tmp / "run_o"; (run_dir / "project" / "workspace" / "audit").mkdir(parents=True)
    (run_dir / "truth.yaml").write_text(yaml.safe_dump({"run_id": "run_o", "set": "development", "source_project": {"name": "proj"},
        "controls": ["A10", "A02"], "mutations": [{"mutation_id": "M01", "class": "x", "severity": "minor", "subjects": ["A10"],
                                                   "expected": {"primary_auditor": "transformation", "detection": "d"}}]}))
    card = score.score(run_dir)
    r = run(HERE / "tools" / "score.py", run_dir, "--out", tmp / "run_o.yaml", "--results", res)
    expect(card.get("controls_also_mutated") == ["A10"] and "scored both ways: A10" in r.stderr,
           "a subject the truth both mutates and lists as a control is named on the card and warned about")
    # record numbering after a gap: <run>.yaml and <run>.3.yaml exist, the next is <run>.4.yaml and .3 is untouched
    ev = tmp / "hard_auditors" / "figure" / "evaluation"; ev.mkdir(parents=True)
    base = {"run_id": "run_n", "set": "development", "auditor": "figure", "auditor_commit": "c1", "scored_at": "2026-09-18T00:00:00+0000",
            "heimdall_commit": "h", "source_project": "proj", "outcomes": [], "regression_candidates": []}
    (ev / "run_n.yaml").write_text(yaml.safe_dump(base))
    (ev / "run_n.3.yaml").write_text(yaml.safe_dump({**base, "scored_at": "2026-09-19T00:00:00+0000", "supersedes": "run_n.yaml"}))
    third = (ev / "run_n.3.yaml").read_text()
    sc = tmp / "hard_card" / "scorecard.yaml"; sc.parent.mkdir()
    sc.write_text(yaml.safe_dump({"run_id": "run_n", "set": "development", "source_project": "proj", "auditors": {"figure": {"commit": "c1"}},
        "mutations": [], "lines": [{"mutation_id": "M01", "class": "x", "severity": "minor", "auditor": "figure", "role": "primary",
                                    "subject": "F1", "status": "PASS", "outcome": "missed", "commit": "c1"}]}))
    r = run(HERE / "tools" / "write_records.py", sc, "--auditors", tmp / "hard_auditors", "--heimdall-commit", "h")
    expect((ev / "run_n.4.yaml").exists() and (ev / "run_n.3.yaml").read_text() == third
           and yaml.safe_load((ev / "run_n.4.yaml").read_text())["supersedes"] == "run_n.3.yaml",
           "a rescoring after a gap in the sequence writes the next number past the highest and never overwrites a record")
    old = {**base, "set": "held_out", "outcomes": [{"mutation_id": "M01", "outcome": "caught"}]}
    expect(not write_records.same_evidence(old, {**old, "set": "development"}), "a record whose set changed is new evidence")
    expect(set(write_records.HELD_OUT_KEYS) == {"mutation_id", "class", "severity", "role", "outcome", "commit"},
           "a held-out outcome may carry only the mutation id, class, severity, role, outcome and commit")


def decisions_case(tmp):
    """The Meta-Agent's decisions of 2026-09-26: a result whose own status is
    NOT_RUN scores not_run on a mutated subject and on a control, and the control
    is out of the false-alarm rate (HEI-S15, HEI-C04); write_records refuses a
    caught line that does not record subject, quantity and direction each
    matched (HEI-S14); evaluation_status --commit flags a class with two faults
    missed at one commit (HEI-R02). Each fails on the code before it."""
    import os
    sys.path.insert(0, str(HERE / "tools"))
    import evaluation_status
    run_dir = tmp / "run_nr"; copy = run_dir / "project"
    (copy / "workspace" / "audit").mkdir(parents=True)
    (run_dir / "truth.yaml").write_text(yaml.safe_dump({"run_id": "run_nr", "set": "held_out", "source_project": {"name": "proj"},
        "controls": ["F40", "F41"], "mutations": [
            {"mutation_id": "M01", "class": "x", "severity": "minor", "subjects": ["F30"], "expected": {"primary_auditor": "figure", "detection": "F30 axis"}},
            {"mutation_id": "M02", "class": "x", "severity": "minor", "subjects": ["F31"], "expected": {"primary_auditor": "figure", "detection": "F31 panel"}}]}))
    result(copy, "figures", "F30", "NOT_RUN", [{"check_id": "F1", "status": "NOT_RUN", "description": "renderer missing"}])
    result(copy, "figures", "F31", "FAIL", [{"check_id": "F2", "status": "FAIL", "description": "F31 panel counts rise, the data fall"}])
    result(copy, "figures", "F40", "NOT_RUN", [{"check_id": "F3", "status": "NOT_RUN", "description": "renderer missing"}])
    result(copy, "figures", "F41", "WARN", [{"check_id": "F4", "status": "WARN", "description": "gridline"}])
    old = time.time() - 3600
    for f in (copy / "workspace" / "audit").glob("*/*/audit.yaml"):
        os.utime(f, (old, old))
    card_path = tmp / "run_nr_card" / "scorecard.yaml"
    r = run(HERE / "tools" / "score.py", run_dir, "--out", card_path, "--results", tmp / "no_results")
    card = yaml.safe_load(card_path.read_text())
    by = {l["subject"]: l for l in card["lines"]}
    expect(r.returncode == 0 and by["F30"]["outcome"] == "not_run" and by["F30"]["status"] == "NOT_RUN",
           "a mutated subject whose result's own status is NOT_RUN is not_run, not flagged (HEI-S15)")
    expect(by["F40"]["outcome"] == "not_run" and by["F40"]["rule"].startswith("not_run:") and by["F41"]["outcome"] == "false_alarm",
           "a control whose result's own status is NOT_RUN is not_run, not a false alarm")
    import render_scorecard
    cell = render_scorecard.control_cell([l for l in card["lines"] if l["role"] == "control"])
    expect(cell["text"] == "1 / 1; 1 not run" and cell["counted"] == 1, "a not_run control is out of the false-alarm rate's denominator (HEI-C04)")
    auditors = tmp / "run_nr_auditors"; (auditors / "figure" / "evaluation").mkdir(parents=True)
    f31 = next(l for l in card["lines"] if l["subject"] == "F31")
    f31["outcome"] = "caught"; f31["note"] = "F2 names the panel and the direction"
    card_path.write_text(yaml.safe_dump(card, sort_keys=False))
    r = run(HERE / "tools" / "write_records.py", card_path, "--auditors", auditors, "--heimdall-commit", "h")
    expect(r.returncode != 0 and "HEI-S14" in r.stderr and "no matched" in r.stderr and not list((auditors / "figure" / "evaluation").glob("*.yaml")),
           "write_records.py refuses a caught line with no matched")
    f31["matched"] = {"subject": {"match": True, "words": "F31 panel"}, "quantity": {"match": True, "words": "counts"},
                      "direction": {"match": False, "words": "rise"}}
    card_path.write_text(yaml.safe_dump(card, sort_keys=False))
    r = run(HERE / "tools" / "write_records.py", card_path, "--auditors", auditors, "--heimdall-commit", "h")
    expect(r.returncode != 0 and "direction" in r.stderr and not list((auditors / "figure" / "evaluation").glob("*.yaml")),
           "and one where any of subject, quantity and direction is false")
    f31["matched"]["direction"]["match"] = True
    card_path.write_text(yaml.safe_dump(card, sort_keys=False))
    r = run(HERE / "tools" / "write_records.py", card_path, "--auditors", auditors, "--heimdall-commit", "h")
    rec = yaml.safe_load((auditors / "figure" / "evaluation" / "run_nr.yaml").read_text())
    expect(r.returncode == 0 and sorted((o["mutation_id"], o["outcome"]) for o in rec["outcomes"])
           == [("M01", "not_run"), ("M02", "caught"), ("control", "false_alarm"), ("control", "not_run")],
           "with all three matched the record is written, the NOT_RUN lines as not_run")
    md = card_path.with_suffix(".md").read_text()
    expect("**figure (primary) on F30: not run.** Result status NOT_RUN." in md and "No result at `workspace/audit/figures/F30" not in md
           and "### figure: 1 false alarm(s) on 1 control(s); 1 not run" in md and "**F40: not run** (status NOT_RUN)." in md,
           "the Markdown scorecard tells a NOT_RUN result from a missing one and lists the not_run control")
    # HEI-R02: two faults of one class missed at one commit, a third at another, and a fault missed on one subject and caught on another
    ev = tmp / "r02" / "figure" / "evaluation"; ev.mkdir(parents=True)
    for run_id, outs, commit in (("run_a", [("M01", "missed", "s")], "aaaa111"), ("run_b", [("M01", "missed", "s"), ("M02", "missed", "s"), ("M02", "caught", "t")], "aaaa111"),
                                 ("run_c", [("M01", "missed", "s")], "bbbb222")):
        ev.joinpath(f"{run_id}.yaml").write_text(yaml.safe_dump({"run_id": run_id, "set": "held_out", "auditor": "figure", "auditor_commit": commit,
            "scored_at": "2026-09-20T00:00:00+0000", "outcomes": [{"mutation_id": m, "class": "y" if m == "M02" else "x", "severity": "minor",
                                                                   "role": "primary", "outcome": o, "commit": commit} for m, o, _ in outs]}))
    r = run(HERE / "tools" / "evaluation_status.py", ev.parent, "--commit", "aaaa111")
    expect("x  tested at this commit  MISSED 2 TIMES AT THIS COMMIT (HEI-R02): run_a M01, run_b M01" in r.stdout
           and "y  tested at this commit\n" in r.stdout and "1 class(es) missed twice or more at aaaa111: x." in r.stdout,
           "--commit flags a class with two faults missed at that commit as architectural; a fault caught on another subject is no miss")
    r = run(HERE / "tools" / "evaluation_status.py", ev.parent, "--commit", "bbbb222")
    expect("MISSED" not in r.stdout and "HEI-R02" not in r.stdout, "one miss at a commit is not flagged")
    expect(evaluation_status.missed_faults([{"run": "r", "mutation_id": "M1", "outcome": "missed"}, {"run": "r", "mutation_id": "M1", "outcome": "missed"}])
           == [("r", "M1")], "a fault missed on two subjects is one miss")


def main():
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        decisions_case(tmp)
        grid_case(tmp)
        trust_case(tmp)
        hardening_case(tmp)
        for held_out in (False, True):
            run_dir = scenario(tmp, held_out)
            card_path = tmp / run_dir.name / "scorecard.yaml"
            r = run(HERE / "tools" / "score.py", run_dir, "--out", card_path)
            expect(r.returncode != 0 and "refused" in r.stderr and not card_path.exists(), "score.py refuses while an audit result was written in the last ten minutes")
            import os
            old = time.time() - 3600
            for f in (run_dir / "project" / "workspace" / "audit").glob("*/*/audit.yaml"):
                os.utime(f, (old, old))
            r = run(HERE / "tools" / "score.py", run_dir, "--out", card_path, "--results", tmp / "results_d")
            expect(r.returncode == 0 and card_path.exists(), f"score.py writes a scorecard once the results are quiet ({'held out' if held_out else 'development'})")
            card = yaml.safe_load(card_path.read_text())
            by = {(l["auditor"], l["subject"], l["role"]): l for l in card["lines"]}
            expect(by[("transformation", "A10", "primary")]["outcome"] == "flagged" and by[("transformation", "A10", "primary")]["checks"][0]["check_id"] == "T1",
                   "a non-PASS result on a mutated subject is flagged with its checks")
            expect(by[("figure", "F21", "primary")]["outcome"] == "missed", "PASS on a mutated subject is missed")
            expect(by[("figure", "F10", "secondary")]["outcome"] == "not_run" and ("figure", "A10", "secondary") not in by,
                   "no result on a subject is not_run; a named auditor is scored on its own subjects (D-45), not the mutation's")
            f06 = by[("figure", "F06", "control")]
            expect(f06["outcome"] == "false_alarm" and by[("transformation", "A02", "control")]["outcome"] == "clean" and "variance" not in f06,
                   "a PASS control is clean, a non-PASS the source does not show is a false alarm")
            if held_out:
                expect(card["baseline"] == {"present": False} and "baseline" not in f06 and f06["rule"] == "false_alarm: no baseline.yaml in the run"
                       and "no baseline.yaml" in r.stdout, "without a baseline.yaml the card says so, controls are scored on the copy alone, and the rule says so")
            else:
                expect(card["baseline"]["present"] and card["baseline"]["recorded_at"] == "2026-09-18T11:00:00+0000"
                       and card["baseline"]["check_fields"] == ["cause", "check_id", "expected", "status"],
                       "the card says the baseline was read and which fields its checks carry")
                f07 = by[("figure", "F07", "control")]
                expect(f07["outcome"] == "consistent_with_source" and f07["status"] == "WARN" and f07["baseline"]["matched"] == ["F3"]
                       and not f07["baseline"]["unmatched"] and f07["rule"] == "consistent_with_source: every non-PASS check is in the baseline"
                       and f07["note"] == "consistent with the source: F3 WARN in the baseline of 2026-09-18T10:00:00+0000.",
                       "a control whose non-PASS check the baseline has by id and status is consistent_with_source")
                a03 = by[("transformation", "A03", "control")]
                expect(a03["outcome"] == "consistent_with_source" and a03["baseline"]["matched"] == ["T5", "T6"]
                       and a03["note"].startswith("consistent with the source: T5 WARN (source's T9), T6 NOT_RUN in the baseline"),
                       "a check the source numbered differently matches on status, cause and expected, and the note names the source's id")
                expect(f06["baseline"]["checks"] == [{"check_id": "F9", "status": "WARN"}] and f06["baseline"]["unmatched"] == ["F2"]
                       and f06["baseline"]["evaluator_commit"] == "n3wc0mmit00" and "note" not in f06
                       and f06["rule"] == "false_alarm: the baseline entry (2026-09-18T10:00:00+0000 at n3wc0mm) is newer than the copy's result "
                                          "(2026-09-18T09:00:00+0000 at 0ldc0mm) and lacks F2",
                       "a non-PASS an entry refreshed after the copy's result does not have is a false alarm; the rule names the commits compared")
                a11 = by[("transformation", "A11", "control")]
                expect(a11["outcome"] == "collateral" and a11["collateral_of"] == {"mutation_id": "M01", "names": ["A10"], "checks": ["T7"]}
                       and a11["rule"] == "collateral: the subject is a consequence of M01 and a check names A10"
                       and a11["note"].startswith("collateral of M01: A11's declared inputs were resealed to the mutated subject, and T7 names A10"),
                       "a control in a mutation's consequences whose check names the mutated subject is collateral, before the stale rule")
                a12 = by[("transformation", "A12", "control")]
                expect(a12["outcome"] == "baseline_stale" and a12["rule"] == "baseline_stale: the baseline entry was evaluated before the copy's result"
                       and "A100" not in a11["note"],
                       "a consequence whose checks name no mutated subject (a word, so A100 is not A10) falls through to the stale rule")
                f12, f13 = by[("figure", "F12", "control")], by[("figure", "F13", "control")]
                expect(f12["outcome"] == "baseline_stale" and f12["baseline"]["evaluator_commit"] == "0ldc0mmit00" and "variance" not in f12
                       and f12["note"] == "baseline stale: the source's result is of 2026-09-18T10:00:00+0000 at 0ldc0mm, before the copy's of "
                                          "2026-09-18T12:00:00+0000 at abc1234, so the source has not been audited by checks as new as the copy's; not in it: F4.",
                       "an entry evaluated before the copy's result at another commit is baseline_stale, and a PASS at yet another commit is no variance")
                expect(f13["outcome"] == "baseline_stale" and "baseline" not in f13
                       and f13["rule"] == "baseline_stale: the baseline has no entry for this subject and auditor", "a missing entry is baseline_stale")
                f14 = by[("figure", "F14", "control")]
                expect(f14["outcome"] == "false_alarm" and f14["variance"] == {"run_id": "run_e", "status_then": "PASS"}
                       and f14["rule"] == "false_alarm: the source was audited at the same evaluator commit abc1234 without this finding",
                       "an older entry at the copy's own commit is as new as its checks: a false alarm, flagged as variance where an earlier run passed it")
                c011, c012 = by[("statistics", "C011", "control")], by[("statistics", "C012", "control")]
                expect(c011["outcome"] == "collateral" and c011["collateral_of"] == {"mutation_id": "M01", "names": ["A10"], "checks": ["S1"], "cites": ["A10"]}
                       and c011["rule"] == "collateral: the claim cites A10, a subject or consequence of M01, and a check names A10"
                       and c011["note"] == "collateral of M01: C011 cites A10 as evidence (claims.yaml), and S1 names A10; the auditor read the fault downstream.",
                       "a control claim citing the mutated subject as evidence whose check names it is collateral (D-61)")
                expect(c012["outcome"] == "baseline_stale" and "collateral_of" not in c012,
                       "a claim citing only untouched evidence is no collateral though its check names the mutated subject")
                f15, f16 = by[("figure", "F15", "control")], by[("figure", "F16", "control")]
                expect(f15["outcome"] == "collateral" and f15["collateral_of"] == {"mutation_id": "M01", "names": ["A10"], "checks": ["F7"], "declares": ["A11"]}
                       and f15["rule"] == "collateral: the subject declares A11, a subject or consequence of M01, as an input, and a check names A10"
                       and f15["note"] == "collateral of M01: F15's manifest declares A11 as an input, and F7 names A10; the auditor read the fault downstream (D-63).",
                       "a control whose manifest declares a mutated subject or its consequence as an input, and whose check names the fault, is collateral (D-63)")
                expect(f16["outcome"] == "baseline_stale" and "collateral_of" not in f16,
                       "a subject declaring only untouched inputs is no collateral though its check names the mutated subject")
                sys.path.insert(0, str(HERE / "tools")); import score
                expect(score.declared_inputs(run_dir / "project") == {"A11": ["A10"], "F15": ["A11"], "F16": ["A02"]}, "declared inputs come from artifact `inputs` and figure `sources`")
                expect("2 consistent with the source, 3 collateral, 5 baseline stale, 2 false alarm(s)" in r.stdout
                       and "variance): figure F14 (run_e)" in r.stdout, "score.py counts the control outcomes and names the variance")
            expect(card["auditors"]["transformation"]["commit"] == "abc1234def", "the auditor's commit is taken from its result")
            expect(card["auditors"]["figure"]["commit"] == "abc1234def" and card["auditors"]["figure"]["commits"] == {"abc1234def": 1 if held_out else 7, "0ldc0mmit00": 1}
                   and by[("figure", "F06", "control")]["commit"] == "0ldc0mmit00" and by[("figure", "F21", "primary")]["commit"] == "abc1234def",
                   "an auditor run at several commits gets the newest result's commit, every commit counted, and each line its own")
            expect(card["mutations"][0] == {"mutation_id": "M01", "class": "step_wrong_axis_or_parameters", "severity": "minor", "subjects": ["A10"],
                                            "description": "A10 declares FDR 0.01; the object uses 0.05", "files": ["A10/manifest.yaml"],
                                            "provenance_resealed": False, "consequences": [] if held_out else ["A11", "A12"], "expected_detection": "A10 threshold",
                                            "expected_auditors": [{"name": "transformation", "subjects": ["A10"], "detection": "A10 threshold"},
                                                                  {"name": "figure", "subjects": ["F10"], "detection": "F10 draws 1,989 positives"}]},
                   "the scorecard carries what Loki did to each subject, from the truth, and each named auditor's own subjects and detection")
            auditors = tmp / run_dir.name / "auditors"
            for name in ("transformation", "figure"):
                (auditors / name / "evaluation").mkdir(parents=True)
            r = run(HERE / "tools" / "write_records.py", card_path, "--auditors", auditors, "--heimdall-commit", "h123")
            expect(r.returncode != 0 and "flagged" in (r.stderr + r.stdout), "write_records.py refuses while a line is flagged")
            for l in card["lines"]:
                if l["outcome"] == "flagged":
                    l["outcome"] = "caught"; l["note"] = "T1 is the expected detection"
                    l["matched"] = {"subject": {"match": True, "words": "A10"}, "quantity": {"match": True, "words": "threshold re-applied"},
                                    "direction": {"match": True, "words": "differs"}}
            card_path.write_text(yaml.safe_dump(card, sort_keys=False))
            r = run(HERE / "tools" / "write_records.py", card_path, "--auditors", auditors, "--heimdall-commit", "h123")
            rec_t = auditors / "transformation" / "evaluation" / f"{run_dir.name}.yaml"
            rec_f = auditors / "figure" / "evaluation" / f"{run_dir.name}.yaml"
            expect(r.returncode == 0 and rec_t.exists() and rec_f.exists(), "one record per auditor is written into its evaluation/")
            schema = yaml.safe_load((HERE / "schemas" / "evaluation-record.schema.yaml").read_text())
            for rec in (rec_t, rec_f):
                try:
                    Draft202012Validator(schema).validate(yaml.safe_load(rec.read_text())); ok = True
                except Exception as e:
                    ok = False; print(e)
                expect(ok, f"{rec.name} for {rec.parent.parent.name} validates against the schema")
            rt = yaml.safe_load(rec_t.read_text()); rf = yaml.safe_load(rec_f.read_text())
            caught = [o for o in rt["outcomes"] if o["outcome"] == "caught"]
            expect(rt["auditor_commit"] == "abc1234def" and caught and caught[0]["mutation_id"] == "M01", "the record ties the catch to the auditor's commit")
            expect("M02" in rf["regression_candidates"], "a missed mutation is a regression candidate for the auditor that missed it")
            outs = {(o["outcome"], o.get("subject")): o.get("commit") for o in rf["outcomes"]}
            expect(rf["auditor_commit"] == "abc1234def" and outs == ({("not_run", None): None, ("missed", None): "abc1234def", ("false_alarm", None): "0ldc0mmit00"}
                   if held_out else {("not_run", "F10"): None, ("missed", "F21"): "abc1234def", ("false_alarm", "F06"): "0ldc0mmit00",
                                     ("consistent_with_source", "F07"): "abc1234def", ("baseline_stale", "F12"): "abc1234def",
                                     ("baseline_stale", "F13"): "abc1234def", ("false_alarm", "F14"): "abc1234def",
                                     ("collateral", "F15"): "abc1234def", ("baseline_stale", "F16"): "abc1234def"}),
                   "each outcome carries the commit of its own result, and the record carries the D-60 outcomes")
            if held_out:
                expect(all("subject" not in o and "finding" not in o for o in rt["outcomes"]) and "false_alarms" not in rf
                       and all(set(o) <= {"mutation_id", "class", "severity", "role", "outcome", "commit"} for o in rt["outcomes"] + rf["outcomes"]),
                       "a held-out record carries no subject, finding or false-alarm list, and its outcomes no key beyond the allowed ones")
                expect(card["auditors"]["figure"].get("code_changed_during_run") == {"at_start": "st4rtc0mmit", "results_at": ["abc1234def"]}
                       and "code_changed_during_run" not in card["auditors"]["transformation"],
                       "a result written during the run at a commit other than the auditor's start commit marks its code as changed; an older copied result does not")
                expect(rf["set"] == "development" and "st4rtc0" in rf["set_reason"] and "abc1234" in rf["set_reason"] and rt["set"] == "held_out"
                       and all("subject" not in o for o in rf["outcomes"]),
                       "the record of an auditor whose code changed is a development one, with the reason, and stays redacted")
                expect("figure started the run at st4rtc0 and wrote results at abc1234" in card_path.with_suffix(".md").read_text(),
                       "the Markdown scorecard says whose code changed during the run")
            else:
                expect(caught[0].get("check_id") == "T1" and rf["false_alarms"] == ["F06", "F14"]
                       and next(o for o in rf["outcomes"] if o.get("subject") == "F12")["check_id"] == "F4",
                       "a development record names the check and the false alarms; a stale line names its check too")
            r = run(HERE / "tools" / "write_records.py", card_path, "--auditors", auditors, "--heimdall-commit", "h123")
            expect("never edited" in r.stderr and len(list((auditors / "figure" / "evaluation").glob("*.yaml"))) == 1,
                   "an existing record is not overwritten, and a rescoring with the same outcomes adds none")
            if held_out:
                # a rescoring whose outcomes differ (a note changed does not count; a line dropped does) adds
                # <run_id>.2.yaml; on the held-out run, so the development records keep their F10 not_run line
                rescored = yaml.safe_load(card_path.read_text())
                for l in rescored["lines"]:
                    if l["subject"] == "F21":
                        l["note"] = "still a miss"
                rescored["lines"] = [l for l in rescored["lines"] if not (l["auditor"] == "figure" and l["subject"] == "F10")]
                card_r = tmp / run_dir.name / "rescored.yaml"; card_r.write_text(yaml.safe_dump(rescored, sort_keys=False))
                r = run(HERE / "tools" / "write_records.py", card_r, "--auditors", auditors, "--heimdall-commit", "h456")
                rec_f2 = auditors / "figure" / "evaluation" / f"{run_dir.name}.2.yaml"
                expect(rec_f2.exists() and not (auditors / "transformation" / "evaluation" / f"{run_dir.name}.2.yaml").exists()
                       and "transformation" in r.stderr and "never edited" in r.stderr,
                       "a rescoring writes <run_id>.2.yaml for the auditor whose outcomes changed and nothing for the one whose did not")
                r2 = yaml.safe_load(rec_f2.read_text())
                try:
                    Draft202012Validator(schema).validate(r2); ok = True
                except Exception as e:
                    ok = False; print(e)
                expect(ok and r2["supersedes"] == f"{run_dir.name}.yaml" and r2["heimdall_commit"] == "h456"
                       and [o["outcome"] for o in r2["outcomes"]].count("not_run") == 0, "the new record validates and names the record it supersedes")
                r = run(HERE / "tools" / "evaluation_status.py", auditors / "figure")
                expect("step_wrong_axis_or_parameters" not in r.stdout and r.stdout.count("run_") == 1 and "missed" in r.stdout,
                       "the status tool reads the newest record per run and leaves the superseded one out")
            card2 = tmp / run_dir.name / "scorecard2.yaml"
            r = run(HERE / "tools" / "score.py", run_dir, "--out", card2, "--carry", card_path, "--results", tmp / "results_d")
            c2 = yaml.safe_load(card2.read_text())
            l2 = next(l for l in c2["lines"] if l["subject"] == "A10" and l["auditor"] == "transformation")
            expect(r.returncode == 0 and "carried" in r.stdout and l2["outcome"] == "caught" and l2["note"] == "T1 is the expected detection",
                   "score.py --carry keeps an earlier scorecard's decisions where the result is unchanged")
            md = card_path.with_suffix(".md").read_text()
            expect("| M01  step_wrong_axis_or_parameters / minor | caught (T1) | not_run |" in md, "the Markdown scorecard opens with the grid")
            expect("### M01: step_wrong_axis_or_parameters, minor, on A10\n\n**What Loki did.** A10 declares FDR 0.01; the object uses 0.05\n\n"
                   "Files changed: `A10/manifest.yaml`.\n\n**What a catch says.**\n\n- transformation on A10: A10 threshold\n"
                   "- figure on F10: F10 draws 1,989 positives\n\n"
                   "**transformation (primary) on A10: caught.** Result status FAIL. T1 is the expected detection\n\n"
                   "- `T1` FAIL, independent_recompute: threshold re-applied differs\n\n"
                   "**figure (secondary) on F10: not run.** No result at `workspace/audit/figures/F10/audit.yaml`." in md,
                   "each fault section says what Loki did, what a catch says, and how each auditor found it or why it did not")
            expect("**figure (primary) on F21: missed.** Result status PASS." in md and "provenance resealed" in md, "a miss says so with the status")
            if held_out:
                expect("### transformation: 0 false alarm(s) on 1 control(s)\n\nClean: A02.\n\n"
                       "### figure: 1 false alarm(s) on 1 control(s)\n\n**F06: false alarm** (status WARN).\n\n"
                       "Baseline: no entry for this subject and auditor, so the copy's checks stand alone. Rule: false_alarm: no baseline.yaml in the run.\n\n"
                       "- `F2` WARN, inspection: gridline" in md
                       and "this run has no baseline.yaml, so every non-PASS control is a false alarm." in md,
                       "the controls section lists the clean subjects and quotes every false alarm's check; without a baseline it says so")
            else:
                expect("### transformation: 0 false alarm(s) on 2 control(s); 1 consistent with the source, 1 collateral, 1 baseline stale\n\nClean: A02.\n\n"
                       "**A03: consistent with the source** (status WARN). consistent with the source: T5 WARN (source's T9), T6 NOT_RUN "
                       "in the baseline of 2026-09-18T10:00:00+0000.\n\nBaseline: source status WARN at 2026-09-18T10:00:00+0000 with T9 WARN, T6 NOT_RUN. "
                       "Rule: consistent_with_source: every non-PASS check is in the baseline.\n\n"
                       "- `T5` WARN, inspection: no seed\n- `T6` NOT_RUN: needs R\n\n"
                       "**A11: collateral** (status FAIL). collateral of M01: A11's declared inputs were resealed to the mutated subject, and T7 names A10; "
                       "the auditor read the fault downstream.\n\nBaseline: source status PASS at 2026-09-18T10:00:00+0000 with no non-PASS check. Not in it: T7. "
                       "Rule: collateral: the subject is a consequence of M01 and a check names A10.\n\n- `T7` FAIL, independent_recompute: join re-applied\n\n"
                       "**A12: baseline stale** (status WARN)." in md
                       and "### figure: 2 false alarm(s) on 3 control(s); 1 consistent with the source, 1 collateral, 3 baseline stale; 1 variance\n\n"
                       "**F07: consistent with the source** (status WARN)." in md
                       and "**F13: baseline stale** (status WARN). baseline stale: no entry for this subject and auditor, so the copy's finding cannot be "
                       "compared with the source's.\n\nBaseline: no entry for this subject and auditor, so the copy's checks stand alone. "
                       "Rule: baseline_stale: the baseline has no entry for this subject and auditor.\n\n- `F5` WARN, inspection: axis label" in md
                       and "**F06: false alarm** (status WARN).\n\nBaseline: source status WARN at 2026-09-18T10:00:00+0000 at n3wc0mm with F9 WARN. Not in it: F2. "
                       "Rule: false_alarm: the baseline entry (2026-09-18T10:00:00+0000 at n3wc0mm) is newer than the copy's result (2026-09-18T09:00:00+0000 at 0ldc0mm) "
                       "and lacks F2.\n\n- `F2` WARN, inspection: gridline" in md
                       and "**F14: false alarm** (status WARN).\n\nBaseline: source status PASS at 2026-09-18T10:00:00+0000 at abc1234 with no non-PASS check. Not in it: F6. "
                       "Rule: false_alarm: the source was audited at the same evaluator commit abc1234 without this finding. "
                       "Variance: the same auditor commit abc1234 passed this subject in run run_e (PASS).\n\n- `F6` WARN, inspection: colour decode" in md
                       and "the baseline Loki recorded after_run at 2026-09-18T11:00:00+0000 was read" in md,
                       "with a baseline, the controls section groups the non-PASS controls by outcome and gives each its baseline, rule and variance")
                stale = yaml.safe_load(card_path.read_text())
                for l in stale["lines"]:
                    if l["subject"] == "F07":
                        l["outcome"] = "false_alarm"; l["note"] = "scored before the baseline existed"
                stale_path = tmp / run_dir.name / "stale.yaml"; stale_path.write_text(yaml.safe_dump(stale, sort_keys=False))
                card3 = tmp / run_dir.name / "scorecard3.yaml"
                run(HERE / "tools" / "score.py", run_dir, "--out", card3, "--carry", stale_path)
                l3 = next(l for l in yaml.safe_load(card3.read_text())["lines"] if l["subject"] == "F07")
                expect(l3["outcome"] == "consistent_with_source" and l3["note"].startswith("consistent with the source"),
                       "--carry does not undo a control the baseline cleared with a card scored without one")
            expect(all((card_path.parent / n).exists() for n in ("scorecard_grid.md", "scorecard.svg", "scorecard.png")),
                   "write_records.py renders the grid, the SVG and the PNG beside it")
            r = run(HERE / "tools" / "evaluation_status.py", auditors / "figure", "--commit", "abc1234")
            expect("mislabelled_axis_group_or_threshold  tested at this commit" in r.stdout and "missed" in r.stdout, "evaluation_status.py reports classes tested at a commit")
            r = run(HERE / "tools" / "evaluation_status.py", auditors / "figure", "--commit", "ffffff0")
            expect("UNTESTED at this commit" in r.stdout, "and classes untested at another commit")
            if not held_out:
                r = run(HERE / "tools" / "evaluation_status.py", auditors / "figure", "--commit", "abc1234")
                expect("step_wrong_axis_or_parameters  UNTESTED at this commit" in r.stdout, "a not_run outcome does not count as tested")
    print(f"{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
