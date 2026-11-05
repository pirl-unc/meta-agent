#!/usr/bin/env python3
"""The analysis loop, unattended: analysis session, audits, count, repeat while it helps.

    python3 tools/loop.py request <project spool name> [--max-passes 5] [--auditors a b ...] [--review] [--force-first]
    python3 tools/loop.py run <request dir>          # what the host program runs, as a Slurm job

`request` writes a request of kind `analysis_loop` into spool/<project>/. The
host program submits it as a one-CPU job that runs `loop.py run` on the host
(no container: it only writes requests and reads files). Each pass:

  1. Write one inbox item for the analysis agent: close every finding in the
     audit view that is yours to close, run the chain for the steps that are
     no longer current, validate, leave the commit message. Request its session
     and wait for it.
  2. Commit the analysis workspace (workspace/ minus the evaluators' subtrees)
     with the message the session left (D-53). If that commit is the one from
     before the session, stop: "the analysis made no change". HEAD itself is
     not the test: an audit-results commit moves it too.
  3. Request one session per auditor (all at once; each audits only its stale or
     missing subjects) and wait for all of them. With --review, the Scientific
     Context Review too, when claims.yaml changed in this pass.
  4. Count the open findings: every check in a current audit result whose
     status is FAIL or WARN, or NOT_RUN for a cause other than `unmeasurable`,
     plus one for every subject-and-audit cell the contract's audit view still
     shows as STALE. Stop when the count is 0 ("clean"), or when it did not
     fall below the previous pass ("no progress"), or when a session FAILED,
     or at --max-passes. The view's claim rows and subject rows that are not
     PASS are recorded too, for the report, but they are not the progress test:
     one WARN on one artifact makes every claim that cites it non-PASS, so the
     claim count stands still while findings close (D-50).

When the view shows STALE or missing cells before the first pass (a loop that
ended before its audits ran, an analysis session outside the loop), the audits
run first, as pass 0, so that pass 1 starts from a count of the state as found.

Every pass is recorded in `passes.yaml` beside the request (the sessions it
ran, the counts, the commit before and after), and `status.yaml` says how the
loop ended. A decision the analysis agent leaves for the user (its report, its
docs/QUESTIONS.md) is not read here: a finding it cannot close stays in the
count, and the loop stops on no progress; the user reads the last report.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import yaml

import finding_rounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commit_audits import EVALUATOR_SUBTREES, analysis_message  # noqa: E402

LOOP_MARKER = ".loop_no_autocommit"

CODE = Path(__file__).resolve().parents[1]      # this code: a released version on the host
sys.path.insert(0, str(CODE))
import registry  # noqa: E402
ROOT = registry.default_jobs_dir(CODE)            # the job system's state: spool/, control/
TUNING = registry.tuning_dir(CODE, ROOT)          # policy.yaml and settings/, where site.yaml says
# What the analysis agent's commit touches: the pathspec commit_audits.py commits under.
ANALYSIS_PATHSPEC = ["workspace", *[f":(exclude){e}" for e in EVALUATOR_SUBTREES]]
FINAL = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL", "BOOT_FAIL", "DEADLINE", "PREEMPTED"}
AUDITORS = ["rationale", "transformation_fidelity", "figure_fidelity", "statistics", "reproducibility"]
NON_PASS = {"FAIL", "WARN", "STALE", "NOT_RUN"}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime())


def read(p):
    return (yaml.safe_load(Path(p).read_text()) or {}) if Path(p).exists() else {}


def write(p, doc):
    Path(p).write_text(yaml.safe_dump(doc, sort_keys=False))


def git(path, *args):
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def last_commit(project, *pathspec):
    """The last commit that touched the pathspec (None when there is none)."""
    return git(project, "log", "-1", "--format=%H", "--", *pathspec) or None






def setup_of(agent):
    """The agent's setup directory, from the registry, as this process can read it."""
    try:
        reg = registry.Registry(CODE, ROOT)
        return reg.local(reg.setup(agent))
    except registry.RegistryError:
        return None


def endorse(agent, jid, kind, **context):
    """Write control/<agent>/<jid>.yaml before the request itself: the broker runs a loop
    kind, or a context other than the default, only when this is there (D-103)."""
    d = ROOT / "control" / agent
    d.mkdir(parents=True, exist_ok=True)
    doc = {"kind": kind, **{k: context.get(k) or "default" for k in ("project", "claude_home", "rerun")}, "endorsed_at": now()}
    write(d / f"{jid}.yaml", doc)


def inbox_dir(agent):
    setup = setup_of(agent)
    # Both names while the agents move one at a time, newest first (D-272).
    for cand in (setup / "workspace" / "comms" / "inbox",
                 setup / "comms" / "inbox",
                 setup / "workspace" / "meta_comms" / "inbox",
                 setup / "meta_comms" / "inbox"):
        if cand.is_dir():
            return cand
    raise FileNotFoundError(f"no comms/inbox or meta_comms/inbox under {setup}")


def add_item(agent, title, body, priority="before-other-work"):
    """The same file tools/inbox.py in the Meta-Agent writes; one item per pass."""
    import re
    today = time.strftime("%Y-%m-%d", time.gmtime())
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:60]
    path = inbox_dir(agent) / f"{today}_{slug}.md"
    k = 2
    while path.exists():
        path = inbox_dir(agent) / f"{today}_{slug}_{k}.md"; k += 1
    path.write_text(f"---\ntitle: {title}\nfrom: meta-agent (analysis loop)\ndate: {today}\npriority: {priority}\n---\n\n{body.rstrip()}\n")
    return path


# The job system refuses a second session request for one agent while one of its
# sessions is queued or running (D-76). For a driver that has to ask for that agent
# next, the refusal is a "not yet", not a failure: it waits and asks again. The Brudno
# trust loop of 2026-10-15 did the opposite and died at its last step, after Loki, the
# five auditors and three and a half hours of work, because a Heimdall session someone
# else had asked for was still pending; Heimdall scored the run a minute later anyway,
# so nothing of the run was lost but its own record (D-317).
BUSY = "one session request at a time"
SESSION_WAIT = 7200          # seconds, the longest a driver waits for the other session
SESSION_POLL = 60


def request_session(agent, project=None, claude_home=None, rerun=None,
                    wait=SESSION_WAIT, poll=SESSION_POLL, log=print):
    cmd = [sys.executable, str(CODE / "tools" / "session.py"), agent]
    if project:
        cmd += ["--project", str(project)]
    if claude_home:
        cmd += ["--claude-home", str(claude_home)]
    if rerun:
        cmd += ["--rerun", str(rerun)]
    waited, said = 0, False
    while True:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.strip().splitlines()[-1]
        said_why = (r.stderr or r.stdout).strip()
        if BUSY not in said_why or waited >= wait:
            raise RuntimeError(f"session.py {agent}: {said_why[-300:]}")
        if not said:
            log(f"  {agent}: a session of it is already open; waiting for it to end")
            said = True
        time.sleep(poll)
        waited += poll


def wait_sessions(requests, poll=60, log=print):
    """{agent: state} once every request is final; a request's own end.yaml counts."""
    states = {}
    while True:
        for agent, rid in requests.items():
            d = ROOT / "spool" / agent / rid
            st = read(d / "status.yaml")
            state = st.get("state", "QUEUED")
            end = read(d / "end.yaml")
            if state not in FINAL and end.get("ended_at"):
                state = "COMPLETED" if int(end.get("exit_code") or 0) == 0 else "FAILED"
            if states.get(agent) != state:
                log(f"  {agent}/{rid}: {state}")
                states[agent] = state
        if all(s in FINAL for s in states.values()) and len(states) == len(requests):
            return states
        time.sleep(poll)


def audit_view(project):
    """The contract's audit view of the project, as its --yaml output."""
    moved = project / "meta_data" / "contract.lock.yaml"
    lock = read(moved if moved.exists() else project / "contract.lock.yaml")
    contract = Path((lock.get("contract") or {}).get("path") or "")
    tool = contract / "tools" / "audit_view.py"
    if not tool.exists():
        raise FileNotFoundError(f"no audit_view.py under {contract}")
    r = subprocess.run([sys.executable, str(tool), str(project), "--yaml"], capture_output=True, text=True)
    return yaml.safe_load(r.stdout) or {}


def audit_counts(project, view=None):
    """(non-PASS claim rows, non-PASS subject rows, detail) from the contract's audit view."""
    view = audit_view(project) if view is None else view
    claims = [c for c in view.get("claims") or [] if (c.get("overall") in NON_PASS) or c.get("overall") == "not audited"]
    subjects = [s for s in view.get("subjects") or [] if any(v in NON_PASS for v in (s.get("audits") or {}).values())]
    by = {}
    for c in view.get("claims") or []:
        by[c.get("overall")] = by.get(c.get("overall"), 0) + 1
    return len(claims), len(subjects), by


def stale_cells(view):
    """Subject-and-audit cells the view shows as STALE: audited, but the subject changed since."""
    return sum(1 for s in view.get("subjects") or [] for v in (s.get("audits") or {}).values() if v == "STALE")


def open_findings(project, view=None):
    """(count, by audit type) of the findings still open: FAIL and WARN checks, NOT_RUN
    checks with a cause other than `unmeasurable`, in every audit.yaml under
    workspace/audit/, plus one per STALE cell of the view (an audit that has not
    yet seen the subject as it is). A NOT_RUN the auditor cannot measure by
    construction is not a finding anyone can close, and neither is a check the
    auditor marked `closed`: its own rules say the analysis cannot answer it
    (audit_contract.md, "What each status means"). Counting one of those kept the
    loop asking the analysis for a change the auditor's rules forbid it to make,
    which is an impasse by construction (2026-09-29, Brudno F14c and F14d).

    Two more kinds of finding are nobody's to close, and the view says which they are
    (`accepted_checks`, `superseded_claims`, contract 0.1.56):

    - a finding the project has accepted in `dispositions.yaml`, which the view shows as
      ACCEPTED and which the analysis is not asked to answer;
    - any finding in the result of a claim the project no longer states, which no auditor
      will evaluate again because the auditors list stated claims only.

    Both were counted on 2026-10-14, when the Brudno loop stopped on "no progress" with
    five findings: three in the results of superseded C043 and C044, one accepted since
    2026-10-08, and one the Figure Fidelity auditor had misread. None was work the
    analysis could do."""
    view = audit_view(project) if view is None else view
    accepted = set(view.get("accepted_checks") or [])
    superseded = set(view.get("superseded_claims") or [])
    by = {}
    for path in sorted((project / "workspace" / "audit").glob("*/*/audit.yaml")):
        doc = read(path)
        subjects = {s.get("id") for s in (doc.get("subjects") or [])}
        if subjects and subjects <= superseded:
            continue
        for ch in doc.get("checks") or []:
            st = ch.get("status")
            if ch.get("closed") or ch.get("check_id") in accepted:
                continue
            if st in ("FAIL", "WARN") or (st == "NOT_RUN" and ch.get("cause") != "unmeasurable"):
                t = doc.get("audit_type") or path.parts[-3]
                by[t] = by.get(t, 0) + 1
    stale = stale_cells(view)
    if stale:
        by["stale"] = stale
    return sum(by.values()), by


def notify(jobdir, result):
    """Send the loop's end signal to a push channel if one is configured in policy.yaml
    (`notify_webhook`: any URL that accepts a POST body — ntfy.sh, a Slack/Discord
    webhook). Best-effort and deterministic (curl, no agent); a failure never fails
    the loop. Slurm's own --mail-user is the always-on fallback (D-55)."""
    policy = {**read(TUNING / "policy.yaml"), **read(ROOT / "notify.yaml")}   # notify.yaml: gitignored, the addresses
    url = policy.get("notify_webhook")
    if not url:
        return
    icon = {"clean": "✅", "impasse": "⛔", "escalate": "⛔", "failed": "✕"}.get(result.get("status"), "ℹ")
    project = jobdir.parent.name
    title = f"{icon} Loop {project}: {str(result.get('status', 'ended')).upper()}"
    body = f"{title}\n{result.get('signal') or result.get('outcome') or ''}"
    try:
        subprocess.run(["curl", "-sS", "--max-time", "20", "-H", f"Title: {title}",
                        "-d", body, url], capture_output=True, timeout=30)
    except Exception:
        pass


def hold_autocommit(project, on, jobid=""):
    """Create or remove the marker that tells the host program's commit_quiet to
    leave this project's commits to the loop while it runs (D-53). Removed in the
    loop's finally block, and ignored by the host once it is a day old, so a loop
    that dies without cleaning up does not suppress commits for ever."""
    m = project / LOOP_MARKER
    if on:
        m.write_text(f"{now()} analysis loop {jobid}\n")
    elif m.exists():
        m.unlink()


def commit_analysis(project, agent):
    """Commit the analysis workspace (minus the evaluator subtrees) now, with the
    message the session left. The loop commits it itself the moment the session
    job is COMPLETED, so the Reproducibility Audit's clone (reset to HEAD) has this
    pass's code, without waiting for the host's quiet-window commit. Returns the
    analysis subtree's HEAD after the commit."""
    excludes = [f":(exclude){e}" for e in EVALUATOR_SUBTREES]
    st = git(project, "status", "--porcelain", "--", "workspace", *excludes) or ""
    files = [l for l in st.splitlines() if l.strip()]
    if files:
        git(project, "add", "-A", "--", "workspace", *excludes)
        git(project, "commit", "-q", "-m", analysis_message(project, agent, len(files)), "--", "workspace", *excludes)
    return last_commit(project, *ANALYSIS_PATHSPEC)


def commit_audit_results(project, label):
    """Commit the auditors' subtrees and the review in one commit (the loop batches
    these; the host program holds off while the marker is present). Returns the
    file count committed, 0 when there was nothing."""
    paths = ["workspace/audit", "workspace/scientific_context"]
    # Only the subtrees that actually have changes: a pathspec matching nothing
    # (an empty scientific_context) makes `git commit` fail.
    present = [p for p in paths if (git(project, "status", "--porcelain", "--", p) or "").strip()]
    if not present:
        return 0
    files = [l for p in present for l in (git(project, "status", "--porcelain", "--", p) or "").splitlines() if l.strip()]
    git(project, "add", "-A", "--", *present)
    git(project, "commit", "-q", "-m",
        f"Audit results: {label}, {len(files)} file(s)\n\nBatched by the analysis loop.", "--", *present)
    return len(files)


def analysis_item_body(n, force=False):
    chain = ("Run the whole chain, every step whether current or not "
             "(`bash scripts/run_chain.sh --force`, which submits the steps as jobs and waits)"
             if force else
             "Run the chain for every step that is no longer current "
             "(`bash scripts/run_chain.sh`, which submits the steps as jobs and waits)")
    return f'''Pass {n} of the analysis loop, unattended. In this order:

1. `python3 /contract/tools/audit_view.py /workspace` shows every claim and
   subject with each audit's status. Close every finding that is yours to close:
   a declaration, a citation, a parameter's reason, a script that does not run
   as documented, a number a statement gives that its evidence does not hold, a
   figure that does not show its data. Change no method and no threshold: a
   finding that cannot be closed without such a change goes into
   `docs/QUESTIONS.md` with the audit's check id, and you leave it.
2. {chain}, then `python3 scripts/validate_manifests.py` and the claims validator.
3. Leave the commit message in `comms/commit_message.md` (the loop commits
   your workspace as soon as your session ends). Save no memories from this session.
4. End with your report: what you closed, with check ids; what you left and why;
   what you ran. Then stop.

If the audit view shows nothing to close and {"the chain has run" if force else "every step is current"}, say so and
stop without changing anything.'''


def run(jobdir, log=print):
    job = read(jobdir / "job.yaml")
    agent = jobdir.parent.name
    project = setup_of(agent)
    max_passes = int(job.get("max_passes") or 5)
    cap = int(job.get("cap") or finding_rounds.CAP)   # rounds a finding may survive (D-298)
    commit_every = int(job.get("commit_every") or 5)
    auditors = job.get("auditors") or AUDITORS
    review = bool(job.get("review"))
    passes = read(jobdir / "passes.yaml").get("passes") or []
    prev = None
    outcome = None
    status = None
    final_open = None
    pending_audit_commit = False  # audit results written since the last batch commit

    def audit_step(n, rec, claims_changed, force_all=False):
        """Request every auditor (and the review when the claims changed), wait, count.
        Returns (session states, open findings); fills rec. force_all: re-audit every
        subject, not just the stale/missing ones (used once when the contract rules
        changed, since that does not change any subject's identity)."""
        log(f"pass {n}: audits {', '.join(auditors)}" + (" (re-audit all: contract changed)" if force_all else ""))
        scope = ("every subject of your type, all of them, stale or not: the contract's rules changed this run, "
                 "which does not change any subject and so does not show as STALE, but every result must be re-judged"
                 if force_all else
                 "every subject the contract's audit view (`audit_view.py /project`) shows as STALE or missing (`-`) for your audit type")
        for a in auditors:
            add_item(a, f"Analysis loop pass {n}: audit {'every subject (contract changed)' if force_all else 'every stale or missing subject'} of the project at /project",
                     f"The analysis loop's pass. Audit {scope}, as your rules say. Work through the subjects in this one "
                     "session and reuse the context you have loaded; do not spawn a subagent per subject (each reloads the "
                     "whole contract and design docs and is billed as its own conversation). Heavy recompute goes to the job "
                     "system as batch jobs, as your rules say. Write only your own subtree; save no memories; report and stop.")
        reqs = {a: request_session(a) for a in auditors}
        if review and claims_changed:
            add_item("scientific_context", f"Analysis loop pass {n}: review every stated claim", "The claims file changed; review every stated claim as your rules say; save no memories; report and stop.")
            reqs["scientific_context"] = request_session("scientific_context")
        rec["audit_sessions"] = reqs
        st = wait_sessions(reqs, log=log)
        rec["audit_states"] = st
        # The findings are read straight from the working tree the auditors wrote;
        # their results are committed in a batch, not waited on here (D-53).
        view = audit_view(project)
        total, by_type = open_findings(project, view)
        claims_np, subjects_np, by = audit_counts(project, view)
        rec.update({"open_findings": total, "open_findings_by": by_type,
                    "non_pass_claims": claims_np, "non_pass_subjects": subjects_np, "claims_by_overall": by, "ended": now()})
        log(f"pass {n}: {total} finding(s) open {by_type}; {claims_np} claim row(s) and {subjects_np} subject row(s) not PASS; {by}")
        return st, total

    hold_autocommit(project, True, jobdir.name)
    try:
        force_audit = bool(job.get("force_audit"))
        if not passes and (force_audit or stale_cells(audit_view(project))):
            note = ("the contract changed; every result re-judged before the first pass" if force_audit
                    else "audit results were STALE before the first pass; the audits ran first")
            rec = {"pass": 0, "started_at": now(), "note": note}
            st, total = audit_step(0, rec, claims_changed=True, force_all=force_audit)
            pending_audit_commit = True
            passes.append(rec); write(jobdir / "passes.yaml", {"passes": passes})
            if any(s != "COMPLETED" for s in st.values()):
                log("loop ended: an audit session of pass 0 did not complete")
                return {"status": "failed", "open_findings": total,
                        "outcome": "an audit session did not complete: " + ", ".join(f"{a} {s}" for a, s in st.items() if s != "COMPLETED"),
                        "signal": "Shutting down: an audit session did not complete. See the loop log and the session's status.yaml."}
            prev = total
        for n in range(len([p for p in passes if p.get("pass")]) + 1, max_passes + 1):
            rec = {"pass": n, "started_at": now(), "analysis_commit_before": last_commit(project, *ANALYSIS_PATHSPEC)}
            claims_before = last_commit(project, "workspace/claims/claims.yaml")
            log(f"pass {n}: analysis session")
            force = n == 1 and bool(job.get("force_first"))
            add_item(agent, f"Analysis loop pass {n}: close the audit findings, run the chain{' in full' if force else ''}",
                     analysis_item_body(n, force))
            rid = request_session(agent)
            rec["analysis_session"] = rid
            st = wait_sessions({agent: rid}, log=log)
            if st[agent] != "COMPLETED":
                rec["ended"] = now(); passes.append(rec); write(jobdir / "passes.yaml", {"passes": passes})
                status = "failed"; outcome = f"analysis session {rid} {st[agent]}"; break
            # Commit the analysis workspace now (no host quiet-wait): the audits below
            # rerun from a clone of HEAD, so this pass's code must be committed first.
            rec["analysis_commit_after"] = commit_analysis(project, agent)
            if rec["analysis_commit_after"] == rec["analysis_commit_before"]:
                rec["ended"] = now(); passes.append(rec); write(jobdir / "passes.yaml", {"passes": passes})
                status = "impasse"; final_open = prev
                outcome = "the analysis made no change" + (f"; {prev} finding(s) remain" if prev else ""); break
            claims_changed = last_commit(project, "workspace/claims/claims.yaml") != claims_before
            st, total = audit_step(n, rec, claims_changed=claims_changed)
            pending_audit_commit = True
            if n % commit_every == 0:
                rec["audit_results_committed"] = commit_audit_results(project, f"loop through pass {n}")
                pending_audit_commit = False
            passes.append(rec); write(jobdir / "passes.yaml", {"passes": passes})
            if any(s != "COMPLETED" for s in st.values()):
                status = "failed"; outcome = "an audit session did not complete: " + ", ".join(f"{a} {s}" for a, s in st.items() if s != "COMPLETED"); break
            final_open = total
            if total == 0:
                status = "clean"; outcome = "clean: no finding is open"; break
            # One finding that survives while others close keeps the total falling, so
            # the tests below never see it. Count the rounds each finding has survived,
            # across every loop, and stop for a decision rather than a fourth fix (D-298).
            capped = finding_rounds.summary(project / "workspace", cap)["escalate"]
            if capped:
                rec["escalate"] = capped
                passes[-1] = rec; write(jobdir / "passes.yaml", {"passes": passes})
                status = "escalate"
                outcome = (f"{len(capped)} finding(s) open after {cap} rounds: "
                           + ", ".join(f"{c['audit']}/{c['subject']} {c['check_id']} ({c['rounds']})"
                                       for c in capped))
                break
            if prev is not None and total >= prev:
                status = "impasse"; outcome = f"no progress: {total} finding(s) open after pass {n}, {prev} after pass {n - 1}"; break
            prev = total
        else:
            final_open = prev
            status = "clean" if not prev else "impasse"
            outcome = f"stopped at max passes ({max_passes})" + (f"; {prev} finding(s) still open" if prev else "")
    finally:
        if pending_audit_commit:
            commit_audit_results(project, "loop final")
        hold_autocommit(project, False)
    # The signal the user reads: a plain line saying whether it finished or is stuck.
    if status == "clean":
        signal = "Clean: every audited claim and subject is PASS. Shutting down."
    elif status == "impasse":
        signal = (f"We are at an impasse. Shutting down: {final_open if final_open is not None else 'some'} finding(s) "
                  "remain and stopped falling. They need a decision: read the analysis agent's last report and "
                  "docs/QUESTIONS.md, then decide the method or threshold and start a new loop.")
    elif status == "escalate":
        signal = ("Shutting down: " + outcome + ". A finding that has survived the round cap is a question about "
                  "the approach, not another fix. The project manager raises it with the user.")
    elif status == "failed":
        signal = "Shutting down: a session did not complete. See the loop log and the session's status.yaml."
    else:
        signal = "Loop ended."
    log(f"loop ended: {outcome}")
    log(signal)
    return {"status": status or "unknown", "outcome": outcome, "signal": signal, "open_findings": final_open}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("request"); p.add_argument("project"); p.add_argument("--max-passes", type=int, default=5)
    p.add_argument("--auditors", nargs="+", default=AUDITORS); p.add_argument("--review", action="store_true")
    p.add_argument("--force-first", action="store_true", help="the first pass runs every chain step, current or not")
    p.add_argument("--force-audit", action="store_true", help="re-audit every subject once before the first pass (use after a contract change, which does not mark subjects STALE)")
    p.add_argument("--commit-every", type=int, default=5,
                   help="commit the auditors' results every N passes (default 5); the analysis workspace is committed every pass, which the Reproducibility Audit's clone needs")
    q = sub.add_parser("run"); q.add_argument("jobdir", type=Path)
    a = ap.parse_args()
    if a.cmd == "request":
        spool = ROOT / "spool" / a.project
        if setup_of(a.project) is None or not spool.is_dir():
            sys.exit(f"{a.project} is not an agent in the job system's registry, or has no spool folder")
        jid = time.strftime("%Y%m%d_%H%M%S", time.gmtime()) + "_loop"
        endorse(a.project, jid, "analysis_loop")
        d = spool / jid; d.mkdir()
        write(d / "job.yaml", {"job_id": jid, "name": "loop", "kind": "analysis_loop", "submitted_at": now(),
                               "max_passes": a.max_passes, "commit_every": a.commit_every, "auditors": a.auditors,
                               "review": a.review, "force_first": a.force_first, "force_audit": a.force_audit})
        print(jid)
    else:
        jobdir = a.jobdir.resolve()
        log_file = jobdir / "loop.log"
        def log(msg):
            line = f"{now()} {msg}"
            print(line, flush=True)
            with open(log_file, "a") as f:
                f.write(line + "\n")
        try:
            result = run(jobdir, log)
            if isinstance(result, str):  # defensive: older callers returned a bare string
                result = {"status": "unknown", "outcome": result, "signal": result, "open_findings": None}
            write(jobdir / "loop_outcome.yaml", {**result, "ended_at": now()})
            notify(jobdir, result)
        except Exception as e:
            log(f"loop error: {type(e).__name__}: {e}")
            result = {"status": "failed", "outcome": f"error: {type(e).__name__}: {e}",
                      "signal": "Shutting down: the loop hit an error. See the loop log."}
            write(jobdir / "loop_outcome.yaml", {**result, "ended_at": now()})
            notify(jobdir, result)
            sys.exit(1)


if __name__ == "__main__":
    main()
