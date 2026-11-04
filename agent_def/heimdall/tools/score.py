#!/usr/bin/env python3
"""Score one Loki run: the truth against each auditor's results in the copy.

    python3 tools/score.py <run dir> [--out <run dir>/scores/scorecard.yaml]

The run directory holds truth.yaml and project/ (the copy). For every mutation and
every auditor the truth names for it (since D-45 `expected.auditors`, each with
the subjects in that auditor's own terms and its own detection; before that a
primary and at most one secondary on the mutation's subjects), the tool reads
that auditor's result on each subject from
the copy's audit results (project/<auditor folder>/output/<subject>/audit.yaml in a
project with one folder per agent, project/workspace/audit/<subtree>/... in the older
shape) and writes, in the run's scores/, a provisional
outcome: `missed` (PASS), `not_run` (no result, or a result whose own status is
NOT_RUN, HEI-S15), or `flagged` (WARN or FAIL) with
every non-PASS check listed, for the agent to decide between `caught` and
`caught_other_reason` by reading the checks against the truth's expected
detection; a `check_id` the agent sets on the line names the check that
identifies the fault, which the grid and a development record then name instead
of the check with the worst status. A line the agent sets to `caught` carries
`matched: {subject, quantity, direction}`, each `{match: true|false, words: <the
check's words>}`, and is `caught` only when all three match (HEI-S14);
tools/write_records.py refuses one that does not.

A control (a subject Loki left alone) is `clean` on PASS. A non-PASS control
takes the first of these that applies (Meta-Agent decisions D-46 and D-60), and
the line's `rule` says which:
  not_run                 the result's own status is NOT_RUN, so the auditor
                          made no finding. Neither a catch nor a false alarm,
                          and out of the false-alarm rate (HEI-C04).
  consistent_with_source  every non-PASS check is in Loki's `baseline.yaml` for
                          that auditor (same check id and status, or the same
                          status with the same `cause` and `expected` when the
                          ids differ): the auditor made the same finding on the
                          source project, so the finding is the source's own.
  collateral              the subject is in a mutation's `consequences` (its
                          declared inputs were resealed to the mutated subject),
                          or it is a claim whose cited evidence (the copy's
                          workspace/claims/claims.yaml, D-61) is the mutation's
                          subject or one of its consequences, or its manifest
                          declares one of those as an input (`inputs` or
                          `sources`, D-63), and a non-PASS check names the
                          mutation's subject by id: the auditor read the fault
                          downstream. Neither a catch nor a false alarm.
  baseline_stale          the baseline has no entry for the subject and auditor,
                          or its entry comes from a result evaluated before the
                          copy's (an older `evaluated_at` at another
                          `evaluator_commit`), so the source has not been
                          audited by checks as new as the copy's and the copy's
                          finding cannot be compared with anything. Neither a
                          catch nor a false alarm; the trust loop resolves it by
                          auditing the subject on production, after which the
                          entry is refreshed and the run rescored.
  false_alarm             what remains: a finding the source does not show at
                          checks as new as the copy's (the entry was refreshed
                          after the copy was audited, or was made at the same
                          evaluator commit), or a run with no `baseline.yaml`
                          at all. The line carries the evaluator commit on both
                          sides so a reader sees which commits were compared.
Each non-PASS control line carries what the baseline holds under `baseline`,
and the card says under `baseline` whether one was present. A non-PASS control
whose subject the same auditor commit passed in an earlier scored run of the
same source project (this repository's results/) also carries `variance:
{run_id, status_then}`; it changes no outcome. The
scorecard also carries, under `mutations`, what Loki did to each subject (the
truth's description, the files touched, the expected detection), so the
Markdown scorecard can say what was planted beside how it was found. The
scorecard is what tools/write_records.py turns into evaluation records once the
agent has resolved every `flagged` line. Each line carries the commit its result
records; the auditor entry carries the commit of its newest result and a count
per commit seen. `--carry <earlier scorecard>` keeps the agent's resolved
outcomes, notes and `how` lines where a line's status, commit and checks are the
ones scored before, and every mutation's `summary`, so a run rescored after one
auditor is re-run needs decisions only on what changed.
"""
import argparse
import functools
import re
import sys
import time
from pathlib import Path

import yaml
from datetime import datetime, timezone

# audit_type -> the subtree it writes in a project's workspace/audit/ (the Meta-Agent's components.yaml)
SUBTREE = {"transformation": "transforms", "figure": "figures", "rationale": "rationale",
           "statistics": "statistics", "reproducibility": "reproducibility"}
# audit_type -> the agent folder that writes its results in a project with one folder per
# agent, where each auditor's results are <folder>/output/ (the contract's tools/paths.py).
AGENT_FOLDER = {"transformation": "transformation_fidelity", "figure": "figure_fidelity",
                "rationale": "rationale", "statistics": "statistics", "reproducibility": "reproducibility"}


def per_agent(copy):
    """Whether the copy keeps one folder per agent (analysis/output/) or one workspace/;
    the same test the contract's tools/paths.py applies first."""
    return (Path(copy) / "analysis" / "output").is_dir()


def workspace_of(copy):
    """The folder holding the copy's claims/, artifacts/ and figures/, in either shape."""
    return Path(copy) / "analysis" / "output" if per_agent(copy) else Path(copy) / "workspace"


def audit_dir(copy, auditor):
    """Where an auditor's results sit in the copy, in either shape."""
    if per_agent(copy):
        return Path(copy) / AGENT_FOLDER[auditor] / "output"
    return Path(copy) / "workspace" / "audit" / SUBTREE[auditor]


def audit_files(copy):
    """Every audit.yaml any auditor wrote in the copy, in either shape."""
    if per_agent(copy):
        return [f for a in AGENT_FOLDER.values() for f in (Path(copy) / a / "output").glob("*/audit.yaml")]
    return list((Path(copy) / "workspace" / "audit").glob("*/*/audit.yaml"))


def when(s):
    """A timestamp as an aware datetime (a naive one taken as UTC), or None when
    it does not parse. Results, truths and baselines are compared as instants,
    not strings, since "…Z", "…+00:00" and "…+0100" order wrongly as text."""
    if isinstance(s, datetime):
        return s if s.tzinfo else s.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(s))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def before(a, b):
    """Whether timestamp a is earlier than b; as strings when either does not parse."""
    ta, tb = when(a), when(b)
    return ta < tb if ta and tb else str(a) < str(b)


def result_for(copy, auditor, subject):
    f = audit_dir(copy, auditor) / subject / "audit.yaml"
    if not f.exists():
        return None
    return yaml.safe_load(f.read_text()) or {}


def note_commit(card, auditor, result, line):
    """The commit the result records goes on the line; the auditor entry keeps the
    commit of its newest result and every commit seen with its count, since a
    re-run at a new commit may cover only some subjects."""
    commit = (result.get("evaluator") or {}).get("commit")
    line["commit"] = commit
    info = card["auditors"].setdefault(auditor, {"commit": None, "newest_result": None, "commits": {}})
    if commit:
        info["commits"][commit] = info["commits"].get(commit, 0) + 1
    at = result.get("evaluated_at") or ""
    if info["newest_result"] is None or not before(at, info["newest_result"]):
        info["newest_result"], info["commit"] = at, commit
    # D-62: the driver wrote each auditor's commit before the sessions started. A result
    # written during the run at another commit means the auditor changed its code after
    # it saw the copy; a result older than the run is production's, copied in.
    start = (card.get("auditors_at_start") or {}).get(auditor)
    if start and commit and not before(at, card.get("created_at") or "") and commit != start.split("+")[0]:
        cc = info.setdefault("code_changed_during_run", {"at_start": start.split("+")[0], "results_at": []})
        if commit not in cc["results_at"]:
            cc["results_at"].append(commit)


def non_pass_checks(result):
    return [{"check_id": c.get("check_id"), "status": c.get("status"), "method": c.get("method"),
             "description": c.get("description"), "cause": c.get("cause"), "expected": c.get("expected"),
             "observed": c.get("observed")}
            for c in result.get("checks", []) if c.get("status") not in ("PASS", None)]


def load_baseline(run):
    """Loki's baseline.yaml when it is there: the source's status and non-PASS
    checks per subject and audit type at the time of the copy. The card's
    `baseline` entry says whether one was present and which fields its checks
    carry, since the cause/expected match needs more than id and status."""
    f = run / "baseline.yaml"
    if not f.exists():
        return None, {"present": False}
    b = yaml.safe_load(f.read_text()) or {}
    fields = sorted({k for s in (b.get("subjects") or {}).values() for e in (s or {}).values()
                     for c in (e or {}).get("checks") or [] for k in c})
    return b, {"present": True, "recorded_at": b.get("recorded_at"), "recorded": b.get("recorded"),
               "note": b.get("note"), "check_fields": fields}


def baseline_entry(baseline, auditor, subject):
    if not baseline:
        return None
    return ((baseline.get("subjects") or {}).get(subject) or {}).get(auditor)


def in_baseline(check, entry):
    """The baseline check this copy check repeats: the same id and status, or,
    when the ids differ because the source was audited in another run, the same
    status with the same cause and expected (both sides must carry them)."""
    for b in entry.get("checks") or []:
        if b.get("status") != check.get("status"):
            continue
        if b.get("check_id") == check.get("check_id"):
            return b
        if check.get("cause") and check.get("expected") and b.get("cause") == check["cause"] and b.get("expected") == check["expected"]:
            return b
    return None


def claim_citations(copy):
    """claim_id -> the evidence ids the claim cites, from the copy's
    workspace/claims/claims.yaml (D-61: the citation is read from there and
    nowhere else); empty when the copy has no claims file."""
    f = workspace_of(copy) / "claims" / "claims.yaml"
    if not f.exists():
        return {}
    doc = yaml.safe_load(f.read_text()) or {}
    claims = doc.get("claims") if isinstance(doc, dict) else doc
    out = {}
    for c in claims or []:
        if not isinstance(c, dict) or not c.get("claim_id"):
            continue
        out[c["claim_id"]] = [e.get("id") if isinstance(e, dict) else e for e in c.get("evidence") or []]
    return out


def declared_inputs(copy):
    """subject -> the artifact ids its manifest declares as inputs (an artifact's
    `inputs`, a figure's `sources`), from every manifest under the copy's
    workspace/artifacts/ and workspace/figures/ (D-63: a subject that reads the
    mutated subject's files or README can flag it as the claims do)."""
    out = {}
    for sub, key in (("artifacts", "artifact_id"), ("figures", "figure_id")):
        for f in sorted((workspace_of(copy) / sub).glob("*/manifest.yaml")):
            try:
                m = yaml.safe_load(f.read_text()) or {}
            except yaml.YAMLError:
                continue
            sid = m.get(key) or f.parent.name.split("_")[0]
            ins = [i.get("artifact_id") if isinstance(i, dict) else i for i in (m.get("inputs") or m.get("sources") or [])]
            out[sid] = [i for i in ins if i]
    return out


def consequences_of(truth, citations=None, inputs=None):
    """subject -> [(mutation_id, the ids a downstream finding would name, the
    downstream ids the subject cites or declares, how: None, "cites" or
    "declares")] for every subject a mutation's `consequences` lists (the
    subjects whose declared inputs Loki resealed to the mutated subject), since
    D-61 for every claim whose cited evidence is the mutation's subject or one
    of its consequences, and since D-63 for every subject whose manifest
    declares one of those as an input. The ids are the mutation's own subjects,
    every subject the truth names for an auditor, and the consequence subjects,
    since a finding two steps downstream names the step between."""
    out = {}
    for m in truth.get("mutations", []):
        cons = [c.get("subject") if isinstance(c, dict) else c for c in m.get("consequences") or []]
        downstream = set(m.get("subjects") or []) | set(cons)
        ids = list(m.get("subjects") or [])
        ids += [s for a, _, subjects, _ in named_auditors(m) for s in subjects]
        ids += cons
        for c in cons:
            out.setdefault(c, []).append((m["mutation_id"], sorted(set(ids) - {c}), None, None))
        for claim, evidence in (citations or {}).items():
            cited = sorted(downstream & set(evidence))
            if cited and claim not in downstream:
                out.setdefault(claim, []).append((m["mutation_id"], sorted(set(ids) - {claim}), cited, "cites"))
        for subject, declared in (inputs or {}).items():
            reads = sorted(downstream & set(declared))
            if reads and subject not in downstream:
                out.setdefault(subject, []).append((m["mutation_id"], sorted(set(ids) - {subject}), reads, "declares"))
    return out


def names_in(check, ids):
    """The ids a check names as whole words in its description, expected,
    observed or cause."""
    text = " ".join(str(check.get(k) or "") for k in ("description", "expected", "observed", "cause"))
    return [i for i in ids if re.search(r"(?<![A-Za-z0-9_])" + re.escape(i) + r"(?![A-Za-z0-9_])", text)]


def score_control(line, checks, entry, result_at=None, baseline_present=True, consequences=()):
    """Decides a non-PASS control's outcome, the first rule that applies:
    consistent_with_source (every non-PASS check is in the baseline entry),
    collateral (the subject is a mutation's consequence and a check names the
    mutation's subject), baseline_stale (no entry, or an entry evaluated before
    the copy's result at another evaluator commit), else false_alarm. The line
    keeps what the baseline held, which copy checks it did or did not have, the
    evaluator commit on both sides, and under `rule` what decided it."""
    line["checks"] = checks
    line["evaluated_at"] = result_at
    # one pair per check, not a dict by id: two checks under one id must each be in the baseline
    matched = [(c, in_baseline(c, entry)) for c in checks] if entry else []
    unmatched = [c["check_id"] for c, v in matched if not v]
    if entry:
        line["baseline"] = {"status": entry.get("status"), "audit_id": entry.get("audit_id"), "evaluated_at": entry.get("evaluated_at"),
                            "evaluator_commit": entry.get("evaluator_commit"), "recorded": entry.get("recorded"),
                            "checks": [{"check_id": c.get("check_id"), "status": c.get("status")} for c in entry.get("checks") or []],
                            "matched": [c["check_id"] for c, v in matched if v], "unmatched": unmatched}
    if entry and all(v for _, v in matched):
        line["outcome"] = "consistent_with_source"
        pairs = ", ".join(f"{c['check_id']} {c['status']}" + (f" (source's {v['check_id']})" if v.get("check_id") != c["check_id"] else "")
                          for c, v in matched)
        line["rule"] = "consistent_with_source: every non-PASS check is in the baseline"
        line["note"] = (f"consistent with the source: {pairs} in the baseline of {entry.get('evaluated_at')}"
                        + (f" at {entry['evaluator_commit'][:7]}" if entry.get("evaluator_commit") else "") + ".")
        return
    for mid, ids, cited, how in consequences:
        named = {i for c in checks for i in names_in(c, ids)}
        if named:
            by = [c["check_id"] for c in checks if names_in(c, ids)]
            line["outcome"] = "collateral"
            line["collateral_of"] = {"mutation_id": mid, "names": sorted(named), "checks": by}
            verb = f"{', '.join(by)} name{'s' if len(by) == 1 else ''} {', '.join(sorted(named))}"
            if how == "cites":
                line["collateral_of"]["cites"] = cited
                line["rule"] = f"collateral: the claim cites {', '.join(cited)}, a subject or consequence of {mid}, and a check names {', '.join(sorted(named))}"
                line["note"] = (f"collateral of {mid}: {line['subject']} cites {', '.join(cited)} as evidence (claims.yaml), and {verb}; "
                                "the auditor read the fault downstream.")
            elif how == "declares":
                line["collateral_of"]["declares"] = cited
                line["rule"] = f"collateral: the subject declares {', '.join(cited)}, a subject or consequence of {mid}, as an input, and a check names {', '.join(sorted(named))}"
                line["note"] = (f"collateral of {mid}: {line['subject']}'s manifest declares {', '.join(cited)} as an input, and {verb}; "
                                "the auditor read the fault downstream (D-63).")
            else:
                line["rule"] = f"collateral: the subject is a consequence of {mid} and a check names {', '.join(sorted(named))}"
                line["note"] = (f"collateral of {mid}: {line['subject']}'s declared inputs were resealed to the mutated subject, and {verb}; "
                                "the auditor read the fault downstream.")
            return
    same_commit = bool(entry and entry.get("evaluator_commit") and line.get("commit") and entry["evaluator_commit"] == line["commit"])
    if baseline_present and entry is None:
        line["outcome"] = "baseline_stale"
        line["rule"] = "baseline_stale: the baseline has no entry for this subject and auditor"
        line["note"] = "baseline stale: no entry for this subject and auditor, so the copy's finding cannot be compared with the source's."
        return
    if entry and not same_commit and result_at and entry.get("evaluated_at") and before(entry["evaluated_at"], result_at):
        line["outcome"] = "baseline_stale"
        line["rule"] = "baseline_stale: the baseline entry was evaluated before the copy's result"
        line["note"] = (f"baseline stale: the source's result is of {entry['evaluated_at']}"
                        + (f" at {entry['evaluator_commit'][:7]}" if entry.get("evaluator_commit") else "")
                        + f", before the copy's of {result_at} at {(line.get('commit') or 'unknown')[:7]}, so the source has not been "
                        f"audited by checks as new as the copy's; not in it: {', '.join(unmatched)}.")
        return
    line["outcome"] = "false_alarm"
    if not baseline_present:
        line["rule"] = "false_alarm: no baseline.yaml in the run"
    elif same_commit:
        line["rule"] = f"false_alarm: the source was audited at the same evaluator commit {line['commit'][:7]} without this finding"
    else:
        line["rule"] = (f"false_alarm: the baseline entry ({entry.get('evaluated_at')} at {(entry.get('evaluator_commit') or 'unknown commit')[:7]}) "
                        f"is newer than the copy's result ({result_at} at {(line.get('commit') or 'unknown')[:7]}) and lacks "
                        f"{', '.join(unmatched)}")


def variance_of(line, card, results_dir):
    """An earlier scored run of the same source project (this repository's
    results/) in which the same auditor commit passed this control: `variance:
    {run_id, status_then}` on the line. Runs are ordered by the truth's
    created_at where the scorecard carries it, else by scored_at."""
    if not line.get("commit") or not results_dir:
        return None
    now = card.get("created_at") or card.get("scored_at") or ""
    hits = []
    for other in earlier_scorecards(str(results_dir)):
        if other.get("run_id") == card["run_id"] or other.get("source_project") != card.get("source_project"):
            continue
        then = other.get("created_at") or other.get("scored_at") or ""
        if not then or not before(then, now):
            continue
        for l in other.get("lines", []):
            if (l.get("role") == "control" and l.get("auditor") == line["auditor"] and l.get("subject") == line["subject"]
                    and l.get("commit") == line["commit"] and l.get("status") == "PASS"):
                hits.append((then, {"run_id": other["run_id"], "status_then": "PASS"}))
    # the latest earlier run; by instant, and never comparing the dicts when two runs share one
    return max(hits, key=lambda h: (when(h[0]) or datetime.min.replace(tzinfo=timezone.utc), h[1]["run_id"]))[1] if hits else None


@functools.lru_cache(maxsize=None)
def earlier_scorecards(results_dir):
    """Every scorecard under results_dir, read once per process: variance_of asks
    for them on every non-PASS control. results_dir is the runs folder, each run's
    scorecard in its scores/, or an older results/ folder of <run_id>/scorecard.yaml."""
    out = []
    found = sorted(Path(results_dir).glob("*/scores/scorecard.yaml")) or sorted(Path(results_dir).glob("*/scorecard.yaml"))
    for f in found:
        try:
            out.append(yaml.safe_load(f.read_text()) or {})
        except Exception:
            continue
    return tuple(out)


QUIET_SECONDS = 600


def still_being_written(copy):
    """The newest audit result in the copy and its age, when one was written in the
    last QUIET_SECONDS: an auditor is probably still running, and a record scored
    now would call unreached subjects missed."""
    newest = None
    for f in audit_files(copy):
        m = f.stat().st_mtime
        if newest is None or m > newest[1]:
            newest = (f, m)
    if newest and time.time() - newest[1] < QUIET_SECONDS:
        return newest[0], int(time.time() - newest[1])
    return None


def named_auditors(m):
    """The auditors the truth names for a mutation, as (auditor, role, subjects,
    detection). Since Meta-Agent decision D-45 the truth's `expected.auditors`
    lists every auditor whose reads carry the fault with the subjects in that
    auditor's own terms (claims for the statistics auditor) and its own
    detection; `primary_auditor` names which is primary, the rest are secondary.
    An older truth names a primary and at most one secondary, both on the
    mutation's subjects with one detection."""
    exp = m.get("expected", {})
    primary = exp.get("primary_auditor")
    if exp.get("auditors"):
        return [(e["name"], "primary" if e["name"] == primary else "secondary",
                 list(e.get("subjects") or m["subjects"]), e.get("detection")) for e in exp["auditors"]]
    out = [(primary, "primary", list(m["subjects"]), exp.get("detection"))]
    if exp.get("secondary_auditor") not in (None, "none"):
        out.append((exp["secondary_auditor"], "secondary", list(m["subjects"]), exp.get("detection")))
    return out


def score(run, results_dir=None):
    truth = yaml.safe_load((run / "truth.yaml").read_text())
    copy = run / "project"
    baseline, baseline_info = load_baseline(run)
    card = {"run_id": truth["run_id"], "set": truth["set"], "source_project": truth["source_project"]["name"],
            "created_at": truth.get("created_at"),
            "contract_version": truth.get("contract_version"), "scored_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime()),
            "baseline": baseline_info, "auditors": {}, "mutations": [], "lines": []}
    at_start = run / "auditors_at_start.yaml"
    if at_start.exists():
        card["auditors_at_start"] = (yaml.safe_load(at_start.read_text()) or {}).get("auditors") or {}
    consequences = consequences_of(truth, claim_citations(copy), declared_inputs(copy))
    # a subject both planted (or named for an auditor) and listed as a control would be scored
    # twice, once as a catch or miss and once as a control; the card names it so a reader sees it
    named = {s for m in truth["mutations"] for s in m.get("subjects") or []} | {
        s for m in truth["mutations"] for _, _, subjects, _ in named_auditors(m) for s in subjects}
    overlap = sorted(named & set(truth.get("controls", [])))
    if overlap:
        card["controls_also_mutated"] = overlap
    auditors_present = set()
    for m in truth["mutations"]:
        exp = m.get("expected", {})
        # What Loki did, for the Markdown scorecard: the description, the files it
        # touched and what a finding that caught it would say.
        card["mutations"].append({"mutation_id": m["mutation_id"], "class": m["class"], "severity": m["severity"],
                                  "subjects": list(m["subjects"]), "description": m.get("description"),
                                  "files": [f["path"] for f in m.get("files", [])],
                                  "provenance_resealed": m.get("provenance_resealed"),
                                  "consequences": [c.get("subject") if isinstance(c, dict) else c for c in m.get("consequences") or []],
                                  "expected_detection": exp.get("detection") or next(
                                      (d for a, role, _, d in named_auditors(m) if role == "primary"), None)})
        if exp.get("auditors"):
            card["mutations"][-1]["expected_auditors"] = [{"name": e["name"], "subjects": list(e.get("subjects") or m["subjects"]),
                                                           "detection": e.get("detection")} for e in exp["auditors"]]
        for auditor, role, subjects, detection in named_auditors(m):
            if auditor not in SUBTREE:
                continue  # validator: tests the contract's validators, not an auditor
            for subject in subjects:
                r = result_for(copy, auditor, subject)
                line = {"mutation_id": m["mutation_id"], "class": m["class"], "severity": m["severity"],
                        "auditor": auditor, "role": role, "subject": subject}
                if r is None:
                    line.update({"outcome": "not_run", "status": "NOT_RUN"})
                else:
                    auditors_present.add(auditor)
                    note_commit(card, auditor, r, line)
                    line["status"] = r.get("status")
                    if r.get("status") == "PASS":
                        line["outcome"] = "missed"
                    elif r.get("status") == "NOT_RUN":
                        # HEI-S15: the result's own status says the auditor made no finding
                        line["outcome"] = "not_run"
                        line["checks"] = non_pass_checks(r)
                        line["note"] = "the result's own status is NOT_RUN: the auditor made no finding on the subject."
                    else:
                        line["outcome"] = "flagged"
                        line["checks"] = non_pass_checks(r)
                        line["expected_detection"] = detection
                card["lines"].append(line)
    for subject in truth.get("controls", []):
        for auditor in SUBTREE:
            r = result_for(copy, auditor, subject)
            if r is None:
                continue
            auditors_present.add(auditor)
            line = {"mutation_id": None, "class": None, "severity": None, "auditor": auditor, "role": "control",
                    "subject": subject, "status": r.get("status")}
            note_commit(card, auditor, r, line)
            if r.get("status") == "PASS":
                line["outcome"] = "clean"
            elif r.get("status") == "NOT_RUN":
                # HEI-S15, HEI-C04: no finding, so neither a catch nor a false alarm, out of the rate
                line["outcome"] = "not_run"
                line["checks"] = non_pass_checks(r)
                line["rule"] = "not_run: the result's own status is NOT_RUN, so the auditor made no finding"
                line["note"] = "not run: the result's own status is NOT_RUN, so the auditor made no finding on the subject."
            else:
                score_control(line, non_pass_checks(r), baseline_entry(baseline, auditor, subject), r.get("evaluated_at"),
                              baseline_info["present"], consequences.get(subject, ()))
                v = variance_of(line, card, results_dir)
                if v:
                    line["variance"] = v
            card["lines"].append(line)
    return card


def carry(card, earlier):
    """A rescoring keeps the agent's earlier decisions where nothing changed: a
    line's outcome, note and how when the earlier line had the same status,
    commit and non-PASS checks; a mutation's summary always. Only a `flagged`
    line takes its outcome from the earlier card; a control's outcome is the
    scorer's, so a baseline read now is not undone by a card scored without
    one, and its note and how are kept only when the outcome is the same.
    Returns the lines carried."""
    key = lambda l: (l["mutation_id"], l["auditor"], l["role"], l["subject"])
    same = lambda l: (l.get("status"), [(c.get("check_id"), c.get("status")) for c in l.get("checks") or []])
    old = {key(l): l for l in earlier.get("lines", [])}
    carried = []
    for l in card["lines"]:
        e = old.get(key(l))
        # scorecards written before lines carried a commit are compared on status and checks alone
        same_commit = not e or not e.get("commit") or e.get("commit") == l.get("commit")
        if e and same(e) == same(l) and same_commit and e.get("outcome") != "flagged":
            if l["outcome"] == "flagged":
                l["outcome"] = e["outcome"]
            if l["outcome"] != e["outcome"]:
                continue
            for k in ("note", "how", "check_id", "matched"):
                if e.get(k):
                    l[k] = e[k]
            carried.append(l)
    summaries = {m["mutation_id"]: m.get("summary") for m in earlier.get("mutations", [])}
    for m in card["mutations"]:
        if summaries.get(m["mutation_id"]):
            m["summary"] = summaries[m["mutation_id"]]
    return carried


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--force", action="store_true", help="score even though an audit result was written in the last ten minutes")
    ap.add_argument("--carry", type=Path, metavar="SCORECARD",
                    help="an earlier scorecard of the run whose resolved lines and summaries are kept where the results are unchanged")
    ap.add_argument("--results", type=Path,
                    help="the folder of runs, each scored run's scorecard in its scores/, read for the variance flag "
                         "(an earlier run the same auditor commit passed a control in); default: the folder the run is in")
    a = ap.parse_args()
    recent = still_being_written(a.run / "project")
    if recent and not a.force:
        sys.exit(f"refused: {recent[0]} was written {recent[1]} s ago, so an auditor is probably still running; "
                 f"wait until no result has changed for {QUIET_SECONDS // 60} minutes, or pass --force")
    card = score(a.run, a.results or a.run.resolve().parent)
    if a.carry:
        earlier = yaml.safe_load(a.carry.read_text())
        print(f"{len(carry(card, earlier))} line(s) carried from {a.carry}, resolved there and unchanged in the copy")
    out = a.out or a.run / "scores" / "scorecard.yaml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(card, sort_keys=False, width=100))
    n = {}
    for l in card["lines"]:
        n[l["outcome"]] = n.get(l["outcome"], 0) + 1
    print(f"{out}: {len(card['lines'])} lines; " + ", ".join(f"{k} {v}" for k, v in sorted(n.items())))
    controls = [l for l in card["lines"] if l["role"] == "control"]
    if card["baseline"]["present"]:
        count = lambda o: sum(1 for l in controls if l["outcome"] == o)
        print(f"baseline.yaml read (recorded {card['baseline'].get('recorded_at')}, checks carry {', '.join(card['baseline']['check_fields']) or 'no fields'}); "
              f"non-PASS controls: {count('consistent_with_source')} consistent with the source, {count('collateral')} collateral, "
              f"{count('baseline_stale')} baseline stale, {count('false_alarm')} false alarm(s)")
    else:
        print("no baseline.yaml in the run: every non-PASS control is a false alarm")
    if card.get("controls_also_mutated"):
        print("warning: the truth lists as controls subjects it also mutates or names for an auditor, so they are scored both ways: "
              + ", ".join(card["controls_also_mutated"]), file=sys.stderr)
    varied = [l for l in controls if l.get("variance")]
    if varied:
        print(f"{len(varied)} control(s) the same auditor commit passed in an earlier run (variance): "
              + ", ".join(f"{l['auditor']} {l['subject']} ({l['variance']['run_id']})" for l in varied))
    flagged = [l for l in card["lines"] if l["outcome"] == "flagged"]
    if flagged:
        print(f"{len(flagged)} flagged line(s) need a decision (caught or caught_other_reason) before records are written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
