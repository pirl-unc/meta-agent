#!/usr/bin/env python3
"""What system_state.py must not do: write a state file from a session that cannot
see everything the committed one describes. Run it with
`python3 tools/test_system_state.py`; it prints a line per case and exits non-zero
on the first failure.

The incident is D-125: a session bound to one project found the SessionStart
hook saying the committed state was out of date, and regenerating would have
replaced two thousand lines about the projects it could not see with "not
mounted". The cases are the ways a view can be partial, and the one way it is not.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import system_state  # noqa: E402


def check(label, ok):
    print(f"{'ok  ' if ok else 'FAIL'} {label}")
    return 0 if ok else 1


def st(projects=(), components=()):
    return {"projects": [{"name": n, "mounted": m} for n, m in projects],
            "components": [{"name": n, "exists": e} for n, e in components]}



def proj(built="2026-10-02T13:23:31Z", changed="2026-10-01T22:52:20+0000",
         overall=None, stated=("C001",), deck_claims=("C001",), stale_results=(),
         presentations=True, last_evaluated="2026-10-01T22:48:25+0000", reworded=(),
         omitted=(), shown=None, claims_sha=None, claims_sha_now=None,
         deck_figs=None, figs_now=None, view_claims=None):
    decks = [{"name": "car_figures", "built_at": built, "claims": list(deck_claims),
              "reworded": list(reworded), "omitted": list(omitted),
              "shown": shown or {}, "claims_sha256": claims_sha,
              "figure_sha256": deck_figs or {}}]
    return {
        "name": "P", "mounted": True,
        "claims": {"present": True, "claims": len(stated), "stated_ids": list(stated),
                   "sha256": claims_sha_now},
        "workspace": {"figures": {"manifest_sha256": figs_now or {}}},
        "audit_view": {"available": True, "claims_by_overall": overall or {"PASS": 1},
                       "stale_results": list(stale_results),
                       "claims": view_claims or []},
        "audits": {"Rationale Audit": {"last_evaluated": last_evaluated}},
        "presentations": {"present": True, "decks": decks} if presentations else {"present": False},
        "results_changed_at": changed,
        "setup": {"git": {"committed_at": changed}},
    }


def deck_currency_cases():
    """D-188: comparing a deck's build time with the last audit evaluation rebuilt the CAR
    project's full deck 34 times in nine days, most after re-audits that changed no status.
    A deck that records what it read is current while those inputs are unchanged."""
    bad = 0
    shown = {"C001": {"overall": "PASS", "audits": {"rationale": "PASS", "statistics": "PASS"}}}
    same = [{"claim_id": "C001", "importance": "main", "overall": "PASS",
             "audits": {"rationale": "PASS", "statistics": "PASS"}}]
    moved = [{"claim_id": "C001", "importance": "main", "overall": "WARN",
              "audits": {"rationale": "WARN", "statistics": "PASS"}}]
    reaudited = {"built": "2026-10-02T13:23:31Z", "changed": "2026-10-01T22:52:20+0000",
                 "last_evaluated": "2026-10-09T10:00:00+0000",
                 "shown": shown, "claims_sha": "aaa", "claims_sha_now": "aaa",
                 "deck_figs": {"F01": "fff"}, "figs_now": {"F01": "fff"}}

    ready, f = system_state.reportable(proj(view_claims=same, **reaudited))
    bad += check("a re-audit that confirms every status a deck showed leaves it current",
                 ready and not f)

    ready, f = system_state.reportable(proj(view_claims=moved, **reaudited))
    bad += check("a status that moved since the build is reported, naming the claim",
                 not ready and f and "C001" in f[0])

    ready, f = system_state.reportable(proj(view_claims=same, **{**reaudited, "claims_sha_now": "bbb"}))
    bad += check("a claims file edited since the build makes the deck stale",
                 not ready and f and "claims.yaml" in f[0])

    ready, f = system_state.reportable(proj(view_claims=same, **{**reaudited, "figs_now": {"F01": "ggg"}}))
    bad += check("a figure regenerated since the build makes the deck stale",
                 not ready and f and "F01" in f[0])

    ready, f = system_state.reportable(proj(built="2026-10-02T13:23:31Z",
                                            last_evaluated="2026-10-09T10:00:00+0000"))
    bad += check("a deck that recorded none of its inputs still falls back to the time rule (D-128)",
                 not ready and f and "records none of the inputs" in f[0])
    return bad


def reportable_cases():
    """D-128: the state reported defects only, so a finished analysis read exactly like
    an unfinished one and four-day-old decks went unremarked."""
    bad = 0
    ready, f = system_state.reportable(proj())
    bad += check("every claim settled and the decks built after the last change is reportable",
                 len(ready) == 1 and "reportable" in ready[0] and f == [])
    ready, f = system_state.reportable(proj(built="2026-09-28T18:44:00Z"))
    bad += check("a deck built before the last change is a finding, and nothing is reportable",
                 ready == [] and len(f) == 1 and "no longer says what the result says" in f[0]
                 and "car_figures" in f[0])
    ready, f = system_state.reportable(proj(overall={"PASS": 1, "WARN": 1}))
    bad += check("an unsettled claim leaves the project not reportable and raises no deck finding",
                 ready == [] and f == [])
    ready, f = system_state.reportable(proj(stated=("C001", "C033"), deck_claims=("C001",),
                                            overall={"PASS": 2}))
    bad += check("a claim no deck list accounts for is the user's to rule on, and still reportable",
                 len(ready) == 1 and "1 for the user to rule on" in ready[0]
                 and len(f) == 1 and "C033" in f[0] and "rule on" in f[0])
    ready, f = system_state.reportable(proj(stated=("C001", "C010"), deck_claims=("C001",),
                                            reworded=("C010",), overall={"PASS": 2}))
    bad += check("a claim a deck states only by rewording is accounted for, not unlisted",
                 len(ready) == 1 and f == [])
    ready, f = system_state.reportable(proj(stated=("C001", "C018"), deck_claims=("C001",),
                                            omitted=("C018",), overall={"PASS": 2}))
    bad += check("a claim the user ruled out of every deck is accounted for, not awaiting a ruling",
                 len(ready) == 1 and "rule on" not in ready[0] and f == [])
    ready, f = system_state.reportable(proj(stale_results=("A20",)))
    bad += check("an audit result whose subject was regenerated keeps the project not reportable",
                 ready == [] and f == [])
    ready, f = system_state.reportable(proj(presentations=False))
    bad += check("a project with no decks yet is neither reportable nor a finding",
                 ready == [] and f == [])
    ready, f = system_state.reportable(proj(last_evaluated="2026-10-02T20:00:00+0000"))
    bad += check("an audit evaluated after the last commit still ages the decks",
                 ready == [] and len(f) == 1)
    bad += check("a deck's 'Z', an audit's '+0000' and a commit's '+00:00' compare alike",
                 system_state.instant("2026-10-02T13:23:31Z")
                 == system_state.instant("2026-10-02T13:23:31+0000")
                 == system_state.instant("2026-10-02T13:23:31+00:00"))
    return bad


def held_cases():
    """A repo/CHANGELOG.md's Unreleased section, read for what waits on a release."""
    import pathlib
    import tempfile
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        repo = root / "contracts" / "repo"
        repo.mkdir(parents=True)
        (repo / "CHANGELOG.md").write_text(
            "# Changelog\n\n## Unreleased\n\n"
            "Prose that is not an item.\n\n"
            "- **A DOI fragment is read as a number.** Detail (D-127).\n"
            "- **A claim concerns a subject through its evidence.** Detail (D-143).\n"
            "- an item with no bold title, which is not counted\n\n"
            "## 0.1.50\n\n- **Released already.** Not held.\n")
        state = system_state.resource_state(str(root), False)
        held = state["contract"]["unreleased"]
        bad += check("only the Unreleased section's titled items are held",
                     held == ["A DOI fragment is read as a number.",
                              "A claim concerns a subject through its evidence."])
        bad += check("a held item becomes a finding naming where it is recorded",
                     any("2 item(s) held for the next release" in x
                         and "repo/CHANGELOG.md" in x
                         for x in system_state.findings(
                             {"resources": state, "projects": [], "components": [],
                              "sessions": []})))
        (repo / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n\n## 0.1.50\n")
        state = system_state.resource_state(str(root), False)
        bad += check("an empty Unreleased section holds nothing and is no finding",
                     state["contract"]["unreleased"] == []
                     and not any("held for the next release" in x
                                 for x in system_state.findings(
                                     {"resources": state, "projects": [], "components": [],
                                      "sessions": []})))
    return bad


def audits_held_cases():
    """The user may hold a project's audit round until the analysis is final.

    Naming every stale row then reads as work owed today, which is how the same
    round came to be offered to him twice in one evening (D-275). The state says
    the hold and the count, and nothing that looks like a worklist.
    """
    def state(held):
        return {"resources": {}, "loki_copies": [], "components": [], "sessions": [],
                "projects": [{
                    "name": "P", "mounted": True, "setup": {"git": {}},
                    "lock": {"image": {"pinned": False},
                             "contract": {"pinned": True, "version": "v0.1.56"}},
                    "workspace": {}, "audits": {}, "claims": {"present": False},
                    "jobs": {}, "presentations": {"present": False},
                    "audit_view": {"available": True,
                                   "stale_results": ["A001 (rationale)",
                                                     "A002 (rationale)"]},
                    "audits_held": held,
                }]}

    said = lambda held: [x for x in system_state.findings(state(held))
                         if "STALE" in x]
    bad = 0
    bad += check("a held project's stale results are reported as held, not as work",
                 len(said(True)) == 1
                 and "held until the analysis is final" in said(True)[0]
                 and "A001 (rationale)" not in said(True)[0])
    bad += check("and a project with no hold still names every stale row",
                 len(said(False)) == 1
                 and "A001 (rationale)" in said(False)[0]
                 and "held until" not in said(False)[0])
    return bad


def software_record_cases():
    """D-38: the software record, not the image version, is the reproducibility
    identity. A rebuilt image with the same packages keeps the record and its
    checksum, so a manifest naming the older version is not a difference to
    report; one that recorded no checksum, or a different one, still is.
    Before 2026-10-07 the state reported every version difference, and Hess's
    move to images 0.1.13 produced 19 findings for artifacts nothing had
    changed."""
    rc = 0
    lock = {"pinned": True, "name": "agent_r", "version": "v0.1.13",
            "software_sha256": "67dca2c0"}

    def state(label, records):
        return {"resources": {}, "loki_copies": [], "components": [], "sessions": [], "projects": [{
            "name": "P", "mounted": True, "setup": {"git": {}},
            "lock": {"image": lock, "contract": {"pinned": True, "version": "v0.1.49"}},
            "workspace": {"artifacts": {"manifests": 1, "generated_in": {label: 1},
                                        "software_records": {label: records}}},
            "audits": {}, "claims": {"present": False}, "jobs": {},
        }]}

    def image_findings(s):
        return [x for x in system_state.findings(s) if "record image" in x]

    rc += check("an older version with the same software record is not a finding",
                not image_findings(state("agent_r 0.1.12", ["67dca2c0"])))
    rc += check("a different record is still a finding",
                image_findings(state("agent_r 0.1.10", ["93432de6"])))
    rc += check("a manifest that recorded no record at all is still a finding",
                image_findings(state("agent_r 0.1.12", [""])))
    rc += check("one manifest with a different record is enough to report",
                image_findings(state("agent_r 0.1.12", ["67dca2c0", "93432de6"])))
    rc += check("the version the lock pins is not reported either way",
                not image_findings(state("agent_r 0.1.13", [""])))
    return rc


def closed_finding_cases():
    """An evaluator closes some of its own findings, and the report must say so.

    The Figure Fidelity precision warning on an illustrative panel is a WARN the
    analysis may not answer and the panel may not be redrawn for (FIG-S07, FIG-S10).
    Counted as a bare "WARN 2" it reads exactly like an open finding, and on
    2026-10-11 it was read that way and work was nearly commissioned that no agent
    was permitted to do. NOT_RUN with cause `unmeasurable` is not a finding at all.
    """
    import pathlib
    import tempfile
    import yaml
    rc = 0

    def subtree(subjects):
        d = pathlib.Path(tempfile.mkdtemp())
        ws = d / "workspace"
        for name, checks, status in subjects:
            s = ws / "audit" / "figures" / name
            s.mkdir(parents=True)
            (s / "audit.yaml").write_text(yaml.safe_dump(
                {"status": status, "audit_type": "figure", "evaluated_at": "2026-10-06T16:02:57+0000",
                 "evaluator": {"name": "figure-fidelity", "commit": "dce4d49"},
                 "contract": {"version": "v0.1.55"}, "checks": checks}))
        return system_state.audit_subtree_state(ws / "audit" / "figures", "audit/figures",
                                                "figure", ws)

    precision = [{"check_id": "F-X-points-D", "status": "WARN", "cause": "precision",
                  "closed": True},
                 {"check_id": "F-X-points-B", "status": "NOT_RUN", "cause": "unmeasurable"}]
    a = subtree([("F14c", precision, "WARN")])
    rc += check("a WARN whose only finding the evaluator closed is marked closed",
                a["status_counts"] == {"WARN": 1} and a["status_counts_closed"] == {"WARN": 1}
                and a["results"][0]["closed"] is True)
    rc += check("the rendered counts say how many of a status are closed",
                system_state.status_counts_line(a) == "WARN 1 (1 closed)")

    openw = [{"check_id": "R-X-assumptions", "status": "WARN"}]
    a = subtree([("F17", openw, "WARN")])
    rc += check("a WARN the evaluator left open is not marked closed",
                a["status_counts_closed"] == {} and a["results"][0]["closed"] is False)
    rc += check("the rendered counts say nothing extra when nothing is closed",
                system_state.status_counts_line(a) == "WARN 1")

    a = subtree([("F14c", precision, "WARN"), ("F17", openw, "WARN"),
                 ("F06", [{"check_id": "F-F06-points-A", "status": "PASS"}], "PASS")])
    rc += check("a subtree holding both kinds counts each, and PASS carries no closed count",
                system_state.status_counts_line(a) == "PASS 1, WARN 2 (1 closed)")

    mixed = precision + [{"check_id": "F-X-points-C", "status": "WARN"}]
    a = subtree([("F14d", mixed, "WARN")])
    rc += check("one open finding beside a closed one leaves the subject open",
                a["status_counts_closed"] == {} and a["results"][0]["closed"] is False)

    unmeasurable = [{"check_id": "F-X-points-B", "status": "NOT_RUN", "cause": "unmeasurable"}]
    a = subtree([("F20", unmeasurable, "PASS")])
    rc += check("NOT_RUN for a mark the picture does not draw is no finding and nothing to close",
                a["status_counts"] == {"PASS": 1} and a["status_counts_closed"] == {}
                and a["results"][0]["closed"] is False)

    # An empty result file is valid YAML, so it parses to nothing and carries no status.
    # Counting it as unreadable sent an agent to look for a fault in a file that was
    # exactly as its rules asked.
    def one_file(text):
        d = pathlib.Path(tempfile.mkdtemp())
        s = d / "workspace" / "audit" / "figures" / "F31"
        s.mkdir(parents=True)
        (s / "audit.yaml").write_text(text)
        return system_state.audit_subtree_state(d / "workspace" / "audit" / "figures",
                                                "audit/figures", "figure", d / "workspace")

    a = one_file("")
    rc += check("a result file that parsed and records no status is counted apart from an unreadable one",
                a["status_counts"] == {"no status recorded": 1})
    a = one_file("status: [unclosed\n")
    rc += check("a result file the parser could not read is counted as unreadable",
                a["status_counts"] == {"unreadable": 1})

    # The Scientific Context Review writes one file, so an unreadable one used to read
    # as a review nobody had written, which asks for nothing.
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "review").mkdir(parents=True)
    (d / "review" / "review.yaml").write_text("assessments: [unclosed\n")
    r = system_state.review_state(d / "review", d / "workspace")
    rc += check("an unreadable review file says so rather than reading as no review at all",
                r["subjects"] == 0 and r.get("unreadable"))
    return rc


def review_staleness_cases():
    """The Scientific Context Review is the one evaluator the audit view holds no column
    for, so `stale_audits.py` cannot see it and nothing reported it stale. Its own
    `claims_file.sha256` is the wrong test: it moves on any claim's edit, which would call
    the review stale after a change to a claim it assessed identically (the D-188 failure).
    The test is per claim, against the statement each assessment records."""
    import pathlib
    import tempfile
    import yaml
    rc = 0

    def ws(stated, assessed):
        d = pathlib.Path(tempfile.mkdtemp()) / "workspace"
        (d / "claims").mkdir(parents=True)
        (d / "scientific_context").mkdir(parents=True)
        (d / "claims" / "claims.yaml").write_text(yaml.safe_dump(
            {"claims": [{"claim_id": k, "statement": v, "status": "stated"}
                        for k, v in stated.items()]}))
        (d / "scientific_context" / "review.yaml").write_text(yaml.safe_dump(
            {"review_id": "SCR-1", "reviewed_at": "2026-10-10T20:37:19+0000",
             "evaluator": {"name": "scientific-context-review", "commit": "6bb428e"},
             "contract": {"version": "v0.1.55"},
             "claims_file": {"path": "workspace/claims/claims.yaml", "sha256": "stale"},
             "assessments": [{"claim_id": k, "claim": v, "relation": "consistent"}
                             for k, v in assessed.items()]}))
        return d

    def review(stated, assessed):
        """review_state as a tool calls it: the folder the review writes, and the workspace."""
        w = ws(stated, assessed)
        return system_state.review_state(w / "scientific_context", w)

    same = {"C001": "Nine of eleven genes are higher.", "C002": "The arms differ."}
    a = review(same, same)
    rc += check("a review whose assessed statements all still stand is not stale",
                a["statements_moved"] == [] and a["claims_gone"] == [])

    moved = dict(same, C002="The arms differ by more than 0.08.")
    a = review(moved, same)
    rc += check("a claim whose statement was reworded since the review is named",
                a["statements_moved"] == ["C002"] and a["claims_gone"] == [])

    a = review({"C001": same["C001"]}, same)
    rc += check("a claim the claims file no longer states is reported separately",
                a["statements_moved"] == [] and a["claims_gone"] == ["C002"])

    def finding(state_ws):
        a = system_state.review_state(pathlib.Path(state_ws) / "scientific_context", state_ws)
        return [x for x in system_state.findings(
            {"resources": {}, "loki_copies": [], "components": [], "sessions": [], "projects": [{
                "name": "P", "mounted": True, "setup": {"git": {}},
                "lock": {"image": {"pinned": False}, "contract": {"pinned": True, "version": "v0.1.55"}},
                "workspace": {}, "audits": {"Scientific Context Review": a},
                "claims": {"present": False}, "jobs": {},
            }]}) if "Scientific Context Review" in x]

    rc += check("the finding names the claim and the review, and nothing fires when none moved",
                any("C002" in x and "statement has changed" in x for x in finding(ws(moved, same)))
                and not finding(ws(same, same)))
    rc += check("a changed claims file alone is not a finding, only a changed statement",
                not finding(ws(dict(same, C003="A third claim, newly stated."), same)))
    return rc


def clock_churn_cases():
    """--check must say "out of date" for a change, and never for the clock.

    A live session's age and heartbeat move on their own, so comparing them made
    the check report the committed state stale whenever any session was live,
    which is most of the day. The one signal that tells an agent to regenerate
    then told it nothing (2026-10-16).
    """
    bad = 0
    base = {"generated_at": "2026-10-16T20:58:15+0000",
            "projects": [{"name": "A", "mounted": True,
                          "setup": {"git": {"uncommitted_changes": 0}},
                          "live": {"heartbeat_age_s": 25, "minutes_ago": 170.3}}],
            "components": [], "findings": ["LIVE session in /x (0.1 min ago): do not remove"]}
    import copy
    later = copy.deepcopy(base)
    later["generated_at"] = "2026-10-16T20:59:57+0000"
    later["projects"][0]["live"] = {"heartbeat_age_s": 88, "minutes_ago": 173.5}
    later["projects"][0]["setup"]["git"]["uncommitted_changes"] = 3
    later["findings"] = ["LIVE session in /x (1.8 min ago): do not remove"]
    bad += check("two generations a minute apart compare the same",
                 system_state.stable(base) == system_state.stable(later))
    changed = copy.deepcopy(later)
    changed["projects"].append({"name": "B", "mounted": True})
    bad += check("a project that appeared does not compare the same",
                 system_state.stable(base) != system_state.stable(changed))
    return bad


def prompt_suggestion_cases():
    """A Claude home that still shows the greyed-out prompt suggestions is a finding.

    The user turned them off in every home on 2026-10-21 (D-340), because the
    suggestion is written by a request holding a part of what the session holds.
    A home created later would show them again with nobody told, so the scan
    reads every `claude_home*` of a setup, and a home with no settings file
    counts as showing them.
    """
    import json
    import pathlib
    import tempfile
    rc = 0

    def setup(homes):
        d = pathlib.Path(tempfile.mkdtemp())
        (d / "CLAUDE.md").write_text("# agent\n")
        for name, value in homes.items():
            h = d / name / ".claude"
            h.mkdir(parents=True)
            if value is not None:
                (h / "settings.json").write_text(json.dumps({"promptSuggestionEnabled": value}))
        return system_state.setup_state(d, pathlib.Path("/nonexistent"))

    off = setup({"claude_home": False})
    rc += check("a home with the suggestions off raises nothing",
                off["prompt_suggestions_on"] == []
                and not [f for f in system_state.setup_findings("X", off) if "prompt suggestions" in f])
    on = setup({"claude_home": True})
    rc += check("a home with the suggestions on is named in a finding",
                on["prompt_suggestions_on"] == ["claude_home"]
                and any("prompt suggestions not turned off in claude_home" in f
                        for f in system_state.setup_findings("X", on)))
    missing = setup({"claude_home": False, "claude_home_loki": None})
    rc += check("a Loki copy's home with no settings file counts as showing them",
                missing["prompt_suggestions_on"] == ["claude_home_loki"])
    return rc


def layout_project_cases():
    """A project that holds one folder per agent is read as a folder of agent setups.

    What this pins: the shape is read from the project, not named in projects.yaml; the
    workspace, the audit results, the review and the decks are resolved to the agent
    folders that hold them; each agent's folder is checked for what an agent folder must
    hold, and the project for what a project holds; each agent's request folder in the
    job system is its project's and its own short names joined, not the folder's name;
    and the checks that read a rule file are not asked of the project, which has none.
    """
    import pathlib
    import tempfile
    import yaml
    rc = 0

    d = pathlib.Path(tempfile.mkdtemp())
    mount = d / "A_Project"
    ws = mount / "analysis" / "output"
    (ws / "claims").mkdir(parents=True)
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump(
        {"claims": [{"claim_id": "C001", "statement": "One.", "status": "stated",
                     "kind": "empirical", "importance": "primary"}]}))
    (mount / "figure_fidelity" / "output" / "F01").mkdir(parents=True)
    (mount / "figure_fidelity" / "output" / "F01" / "audit.yaml").write_text(yaml.safe_dump(
        {"status": "PASS", "audit_type": "figure", "evaluated_at": "2026-10-29T01:00:00+0000",
         "evaluator": {"name": "figure-fidelity", "commit": "abc1234"},
         "contract": {"version": "v0.1.66"},
         "checks": [{"check_id": "F-F01-points-A", "status": "PASS"}]}))
    (mount / "presenter" / "output" / "a_deck").mkdir(parents=True)
    (mount / "presenter" / "output" / "a_deck" / "deck.yaml").write_text(yaml.safe_dump(
        {"audience": "everything", "built_at": "2026-10-29T02:00:00+0000", "claims": ["C001"]}))
    for agent in ("analysis", "figure_fidelity", "presenter"):
        (mount / agent / "comms" / "inbox" / "done").mkdir(parents=True)
        (mount / agent / "comms" / "outbox" / "resolved").mkdir(parents=True)
        (mount / agent / "rules").mkdir(exist_ok=True)
        (mount / agent / "rules" / "PROJECT_RULES.md").write_text("# rules\n")
        (mount / agent / "CLAUDE.md").write_text("# agent\n")
        (mount / agent / "THIS_AGENTS_RULES.md").write_text("")
        (mount / agent / ".allow_agent_work").write_text("")      # the launcher's, not asked for
    (mount / "README.md").write_text("# A_Project\n")
    (mount / ".allow_agent_work").write_text("")
    (mount / ".gitignore").write_text("claude_home/\n*/comms/\nimage/\n*.sif\n*/.trash/\n.trash/\n")
    (mount / "contract.lock.yaml").write_text("contract:\n  version: v0.0.0\n")
    (mount / "agent_registry.yaml").write_text(yaml.safe_dump(
        {"short": "proj",
         "agents": [{"name": "analysis", "type": "analysis", "short": "analyst"},
                    {"name": "figure_fidelity", "type": "figure_fidelity", "short": "figure"},
                    {"name": "presenter", "type": "presenter", "short": "presenter"}]}))

    components = [{"name": "Figure Fidelity Audit", "subtree": "audit/figures",
                   "audit_type": "figure"},
                  {"name": "Scientific Context Review", "subtree": "scientific_context"}]
    resources = {k: {"versions": {}} for k in system_state.RESOURCES}
    p = system_state.project_state({"name": "A_Project", "mount": str(mount)}, components,
                                   resources, pathlib.Path("/nonexistent"), False, 30,
                                   str(d / "no_resources"))

    rc += check("the shape is read from the project", p["shape"] == "one-folder-per-agent")
    rc += check("its agents are its folders, from its own registry",
                sorted(p["agents"]) == ["analysis", "figure_fidelity", "presenter"])
    rc += check("the claims are read in the analysis agent's output",
                p["claims"]["present"] and p["claims"]["claims"] == 1)
    rc += check("an audit's results are read in that auditor's folder",
                p["audits"]["Figure Fidelity Audit"]["present"]
                and p["audits"]["Figure Fidelity Audit"]["subjects"] == 1)
    rc += check("the review, which has no folder here, is read as absent rather than wrongly",
                p["audits"]["Scientific Context Review"]["present"] is False)
    rc += check("the decks are read in the presenter's output",
                [x["name"] for x in p["presentations"]["decks"]] == ["a_deck"])
    rc += check("each agent's request folder is named for the job system, not for the folder",
                p["agents"]["figure_fidelity"]["jobs"]["path"].endswith("proj-figure")
                if p["agents"]["figure_fidelity"]["jobs"].get("present") else True)
    f = system_state.setup_findings("project A_Project", p["setup"])
    rc += check("the project is not asked for a rule file or a session hook",
                not [x for x in f if "CLAUDE.md" in x or "SessionStart" in x])
    rc += check("the project is asked for its registry and its ignore rules",
                not [x for x in f if "missing" in x or "gitignore" in x])
    agent_f = system_state.setup_findings("project A_Project, its analysis agent",
                                          p["agents"]["analysis"])
    rc += check("an agent folder that holds everything it must raises nothing of its own",
                not [x for x in agent_f if "missing" in x])
    short = dict(p["agents"]["analysis"])
    short["files"] = dict(short["files"], **{"rules/PROJECT_RULES.md": False})
    rc += check("an agent folder with no project rules is reported",
                any("missing rules/PROJECT_RULES.md" in x
                    for x in system_state.setup_findings("X", short)))
    return rc


def tree_component_cases():
    """A component that has moved into the tree is read from its folder there.

    What this pins: the code and type rules come from the tree folder, whose repository
    HEAD is the commit a result written in the tree records; the channels of an agent
    that serves a project are not asked of its type folder, because they are in its
    folder in each project; and the folder the component had before it moved is reported
    beside it, with its open items, so nothing still open goes missing while both exist.
    """
    import pathlib
    import tempfile
    rc = 0
    d = pathlib.Path(tempfile.mkdtemp())
    tree = d / "tree" / "analysis_agent_def" / "rationale"
    (tree / "rules").mkdir(parents=True)
    (tree / "rules" / "AGENT_TYPE_RULES.md").write_text("# type rules\n")
    (tree / "README.md").write_text("# the rationale audit's code in the tree\n")
    older = d / "managed" / "auditing_agents" / "rationale"
    (older / "comms" / "inbox" / "done").mkdir(parents=True)
    (older / "comms" / "outbox" / "resolved").mkdir(parents=True)
    (older / "comms" / "outbox" / "2026-10-01_something_open.md").write_text("open\n")
    (older / "CLAUDE.md").write_text("# the older setup\n")

    c = {"name": "Rationale Audit", "kind": "audit", "setup": "auditing_agents/rationale",
         "agent": "rationale", "tree": "analysis_agent_def/rationale",
         "subtree": "audit/rationale", "audit_type": "rationale"}
    out = system_state.component_state(c, d / "managed", [], pathlib.Path("/nonexistent"),
                                       30, d / "tree")
    rc += check("its code is read from the tree", out.get("in_tree") is True
                and out["setup"]["path"] == str(tree))
    rc += check("a type folder is asked for its README and its type rules",
                sorted(out["setup"]["files"]) == ["README.md", "rules/AGENT_TYPE_RULES.md"])
    rc += check("the channels of an agent that serves a project are not asked of its type folder",
                out["setup"]["inbox_present"] is None
                and not [x for x in system_state.setup_findings("Rationale Audit", out["setup"])
                         if "inbox" in x])
    rc += check("the folder it had before it moved is reported with what is open in it",
                out["frozen"]["path"] == str(older)
                and out["frozen"]["outbox_open"] == ["2026-10-01_something_open.md"])
    state = {"resources": {}, "loki_copies": [], "projects": [], "sessions": [],
             "components": [out]}
    rc += check("and that open item becomes a finding naming the frozen folder",
                any("open outbox item(s) in" in x and "before it moved into the tree" in x
                    for x in system_state.findings(state)))
    rc += check("but not once that layout is archived: nothing in it is work owed",
                not [x for x in system_state.findings(state, "/somewhere/archive/pre_tree_layout")
                     if "before it moved into the tree" in x])

    without = dict(c)
    del without["tree"]
    out2 = system_state.component_state(without, d / "managed", [], pathlib.Path("/nonexistent"),
                                        30, d / "tree")
    rc += check("a component with no folder in the tree is read where it has always been",
                out2.get("in_tree") is False and out2["setup"]["path"] == str(older))
    return rc


def own_commit_cases():
    """--check must not call the state out of date because the state's own commit moved.

    The committed state lives in the Meta-Agent's repository, so committing it moves
    that repository's HEAD and the next comparison saw a new commit. The state names
    that repository by its host path, a second name for this session's own folder, and
    matching the two by the spelling of the path stopped working when the agent moved
    into the tree: the check then reported "out of date" seconds after the write, twice
    on 2026-10-31.
    """
    import copy
    import os
    import tempfile
    bad = 0
    here = Path(system_state.HERE).parent
    link = Path(tempfile.mkdtemp()) / "meta"
    os.symlink(here, link)
    base = {"generated_at": "2026-10-31T19:33:00+0000", "projects": [],
            "components": [{"name": "Project Meta-Agent",
                            "setup": {"path": str(link),
                                      "git": {"commit": "aaa", "subject": "one"}}}],
            "findings": []}
    later = copy.deepcopy(base)
    later["components"][0]["setup"]["git"] = {"commit": "bbb", "subject": "two"}
    bad += check("the state's own repository at a new commit compares the same, "
                 "under a second name for its folder",
                 system_state.stable(base) == system_state.stable(later))
    other = copy.deepcopy(base)
    other["components"][0]["setup"]["path"] = str(here)
    other_later = copy.deepcopy(later)
    other_later["components"][0]["setup"]["path"] = str(here)
    bad += check("and the same under the path this session itself works in",
                 system_state.stable(other) == system_state.stable(other_later))
    foreign = copy.deepcopy(base)
    foreign["components"][0]["setup"]["path"] = str(here / "tools")
    foreign_later = copy.deepcopy(later)
    foreign_later["components"][0]["setup"]["path"] = str(here / "tools")
    bad += check("while another component's commit moving does not compare the same",
                 system_state.stable(foreign) != system_state.stable(foreign_later))
    project = {"generated_at": "2026-11-05T20:05:00+0000", "components": [], "findings": [],
               "projects": [{"name": "Hess", "lock": {"image": {"version": "v0.1.16"}},
                             "setup": {"git": {"commit": "aaa", "describe": "aaa",
                                               "committed_at": "one", "subject": "one"}},
                             "agents": [{"jobs": {"present": True, "by_state": {"PENDING": 1},
                                                  "failed_last_day": []}}]}]}
    project_later = copy.deepcopy(project)
    project_later["projects"][0]["setup"]["git"] = {
        "commit": "bbb", "describe": "bbb", "committed_at": "two", "subject": "two"}
    project_later["projects"][0]["agents"][0]["jobs"]["by_state"] = {"RUNNING": 1}
    project_later["findings"] = ["project Hess: 1 job(s) waiting and broker.py last looked 6 min ago"]
    bad += check("a project's own commit and a job moving through the queue compare the same",
                 system_state.stable(project) == system_state.stable(project_later))
    relocked = copy.deepcopy(project_later)
    relocked["projects"][0]["lock"]["image"]["version"] = "v0.1.21"
    bad += check("and a project's lock naming a new image does not",
                 system_state.stable(project) != system_state.stable(relocked))
    return bad


def main():
    bad = 0
    bad += check(
        "a project the committed state saw and this session cannot blocks the write",
        system_state.blind_to(st(projects=[("A", True), ("B", True)]),
                              st(projects=[("A", True), ("B", False)])) == ["B"])
    bad += check(
        "a project unmounted in both blocks nothing: it was already unknown",
        system_state.blind_to(st(projects=[("A", True), ("B", False)]),
                              st(projects=[("A", True), ("B", False)])) == [])
    bad += check(
        "a component whose setup was there and is not blocks the write",
        system_state.blind_to(st(components=[("Loki", True)]),
                              st(components=[("Loki", False)])) == ["Loki"])
    bad += check(
        "a component that has never existed blocks nothing, so one not set up yet is no bar",
        system_state.blind_to(st(components=[("Planned", False)]),
                              st(components=[("Planned", False)])) == [])
    bad += check(
        "a component or project the committed state does not mention at all blocks nothing",
        system_state.blind_to(st(), st(projects=[("New", False)], components=[("New", False)])) == [])
    bad += check(
        "nothing is lost when this session sees everything, so the file is written",
        system_state.blind_to(st(projects=[("A", True)], components=[("Loki", True)]),
                              st(projects=[("A", True)], components=[("Loki", True)])) == [])
    bad += check(
        "every name this session is blind to is reported, not just the first",
        system_state.blind_to(st(projects=[("A", True), ("B", True)], components=[("Loki", True)]),
                             st(projects=[("A", False), ("B", False)], components=[("Loki", False)]))
        == ["A", "B", "Loki"])
    bad += reportable_cases()
    bad += deck_currency_cases()
    bad += held_cases()
    bad += audits_held_cases()
    bad += software_record_cases()
    bad += closed_finding_cases()
    bad += review_staleness_cases()
    bad += clock_churn_cases()
    bad += own_commit_cases()
    bad += prompt_suggestion_cases()
    bad += layout_project_cases()
    bad += tree_component_cases()
    if bad:
        print(f"{bad} case(s) failed")
        return 1
    print("all cases pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
