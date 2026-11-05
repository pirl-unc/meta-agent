#!/usr/bin/env python3
"""What the system did on one day, gathered so that the highlights can be written.

    python3 tools/day.py                 # today
    python3 tools/day.py 2026-11-05      # one day
    python3 tools/day.py --since 2026-11-03   # a span, ending today

It reads five records and reports each one's day, newest first:

  decisions  the records in QUESTIONS.yaml carrying that date
  releases   a version cut, from the job system's log
  sessions   every unattended agent session that ran, with how long it took
  commits    every commit in every repository, with how many files it touched
  closed     inbox items moved into a done/ folder that day
  produced   what each project wrote that day: artifacts, figures, claims,
             decks and audit results

Nothing here ranks or summarises: which three to five of these are the day's
highlights is a judgment, and a tool that guessed it would be wrong on the days
that matter. What it removes is the half hour of reading six Git logs to find
out what there is to choose from.

A highlight is something the system achieved, not something that was committed.
`produced` is listed first for that reason: a day on which an analysis gained
seven artifacts is a better day than one with forty commits of plumbing, and the
first version of this tool read only the Git logs and so could not tell them
apart.
"""
import argparse
import datetime as dt
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path("/proj/bgvincentlab/users/dbortone/agent_work")
BROKER = ROOT / "meta/agent_def/shared_resources/jobs/broker.log"
QUESTIONS = ROOT / "meta/QUESTIONS.yaml"
EASTERN = dt.timedelta(hours=-5)      # the log writes UTC; the reader works in Eastern
# What the host's commit pass writes when it commits an agent's folder for it.
HOST_COMMIT = re.compile(r"^[\w-]+: \d+ file\(s\) under ")


def repos(root=ROOT):
    """Every repository of this system: the two definitions and one per project."""
    out = [root / "meta", root / "analysis_agent_def"]
    analyses = root / "analyses"
    if analyses.is_dir():
        out += sorted(p for p in analyses.iterdir() if (p / ".git").is_dir())
    return [p for p in out if (p / ".git").is_dir()]


def run(cmd, cwd=None):
    try:
        r = subprocess.run(cmd, cwd=cwd and str(cwd), capture_output=True,
                           text=True, timeout=300)
        return r.stdout
    except Exception:
        return ""


# A project's own configuration, which belongs to no agent in it.
PROJECT_OWN = {"meta_data", "PROJECT_RULES.md", "README.md", ".gitignore"}


DEFINITION_REPOS = {"meta", "analysis_agent_def"}


def whose(paths, repo):
    """The agents a commit's paths belong to, by the folder each one sits in.

    In a project every agent writes one folder of its own, so the folder names
    the agent whatever the commit message says. The host's commit pass writes a
    generic message, so the paths are the only thing that attributes its work.

    A definition repository has no agent folders: its top level is this agent's
    own structure and the agent types, so a commit there is the Meta-Agent's.
    """
    if repo in DEFINITION_REPOS:
        return ("meta",)
    out = set()
    for path in paths:
        head = path.split("/")[0]
        if head and head not in PROJECT_OWN and "/" in path:
            out.add(head)
    return tuple(sorted(out)) or ("a project's own configuration",)


def commits(day_from, day_to):
    """(day, repo, subject, hash, files touched, agents) for each commit."""
    out = []
    for repo in repos():
        log = run(["git", "log", "--no-merges", f"--since={day_from} 00:00",
                   f"--until={day_to} 23:59", "--date=short",
                   "--pretty=%h\x1f%ad\x1f%s", "--name-only"], cwd=repo)
        entry, paths = None, set()
        for line in log.splitlines():
            if "\x1f" in line:
                if entry:
                    out.append(entry + [len(paths), whose(paths, repo.name)])
                h, d, subject = line.split("\x1f", 2)
                entry, paths = [d, repo.name, subject, h], set()
            elif entry and line.strip():
                paths.add(line.strip())
        if entry:
            out.append(entry + [len(paths), whose(paths, repo.name)])
    return out


def decisions(day_from, day_to):
    """(day, id, question) for each record in QUESTIONS.yaml dated in the span."""
    if not QUESTIONS.is_file():
        return []
    text = QUESTIONS.read_text(encoding="utf-8", errors="ignore")
    out, rid, question = [], None, ""
    for block in re.split(r"\n(?=- id: )", text):
        m = re.match(r"- id: (\S+)", block)
        if not m:
            continue
        rid = m.group(1)
        d = re.search(r"^  date: '?(\d{4}-\d\d-\d\d)'?", block, re.M)
        q = re.search(r"^  question: >-\n((?:    .*\n)+)", block, re.M) \
            or re.search(r"^  question: (.+)$", block, re.M)
        if not d or not (day_from <= d.group(1) <= day_to):
            continue
        question = " ".join(q.group(1).split()) if q else ""
        out.append((d.group(1), rid, question))
    return out


def broker_lines(day_from, day_to):
    """Sessions that ran and versions that were cut, from the job system's log."""
    if not BROKER.is_file():
        return [], []
    sessions, releases = [], []
    for line in BROKER.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)\+0000 (.*)$", line)
        if not m:
            continue
        when = dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}") + EASTERN
        day = when.date().isoformat()
        if not (day_from <= day <= day_to):
            continue
        rest = m.group(3)
        s = re.match(r"(\S+)/(\S+_session): (COMPLETED|FAILED|TIMEOUT) .*? in (\S+?),", rest)
        if s:
            sessions.append((day, s.group(1), s.group(3), s.group(4)))
        r = re.search(r"^(\S+):\s+released (v[\w.]+)", rest)
        if r:
            releases.append((day, r.group(2), r.group(1)))
    return sessions, releases


def closed_items(day_from, day_to):
    """(day, agent, title) for every inbox item moved into a done/ folder."""
    out = []
    roots = [ROOT / "meta", ROOT / "meta/agent_def", ROOT / "analyses"]
    seen = set()
    for base in roots:
        if not base.is_dir():
            continue
        for done in base.glob("**/comms/inbox/done"):
            if not done.is_dir() or str(done) in seen:
                continue
            seen.add(str(done))
            agent = done.parent.parent.parent.name
            for f in done.glob("*.md"):
                day = dt.date.fromtimestamp(f.stat().st_mtime).isoformat()
                if not (day_from <= day <= day_to):
                    continue
                title = ""
                head = f.read_text(encoding="utf-8", errors="ignore")[:400]
                t = re.search(r"^title: (.+)$", head, re.M)
                title = t.group(1).strip() if t else f.stem
                out.append((day, agent, title))
    return out


# Where a project writes what it makes, under each agent's folder in it.
PRODUCED = (("artifact", "*/output/artifacts/*"), ("figure", "*/output/figures/*"),
            ("claim", "*/output/claims/*"), ("deck", "*/output/presentations/*"))


def produced(day_from, day_to):
    """(project, kind, subject) for everything each project wrote in the span."""
    out, start, end = [], None, None
    try:
        start = dt.datetime.fromisoformat(day_from + "T00:00:00").timestamp()
        end = dt.datetime.fromisoformat(day_to + "T23:59:59").timestamp()
    except ValueError:
        return out
    analyses = ROOT / "analyses"
    if not analyses.is_dir():
        return out
    for project in sorted(p for p in analyses.iterdir() if p.is_dir()):
        seen = set()
        for kind, pattern in PRODUCED:
            for f in project.glob(pattern.replace("*/", "*/", 1) + "*"):
                try:
                    if not f.is_file() or not (start <= f.stat().st_mtime <= end):
                        continue
                except OSError:
                    continue
                rel = f.relative_to(project).parts
                # The subject is the folder under artifacts/ or figures/, where
                # there is one, and otherwise the file itself.
                subject = rel[3] if len(rel) > 4 else rel[-1]
                seen.add((kind, subject))
        for kind, subject in sorted(seen):
            out.append((project.name, kind, subject))
    for project in sorted(p for p in analyses.iterdir() if p.is_dir()):
        for f in project.glob("*/output/*/audit.yaml"):
            try:
                if start <= f.stat().st_mtime <= end:
                    out.append((project.name, "audit result",
                                f"{f.parent.parent.parent.name} {f.parent.name}"))
            except OSError:
                pass
    return out


def report(day_from, day_to, out=sys.stdout):
    cs = commits(day_from, day_to)
    ds = decisions(day_from, day_to)
    ss, rs = broker_lines(day_from, day_to)
    ks = closed_items(day_from, day_to)
    ps = produced(day_from, day_to)
    span = day_from if day_from == day_to else f"{day_from} to {day_to}"
    print(f"# What was done, {span}\n", file=out)

    print(f"## What the projects produced ({len(ps)})", file=out)
    for project in sorted({p[0] for p in ps}):
        rows = [p for p in ps if p[0] == project]
        print(f"  {project} ({len(rows)})", file=out)
        for _, kind, subject in rows:
            print(f"    {kind:13s} {subject[:70]}", file=out)
    if not ps:
        print("  none: no project wrote an artifact, figure, claim, deck or"
              " audit result", file=out)
    print("", file=out)

    print(f"## Decisions recorded ({len(ds)})", file=out)
    for day, rid, q in sorted(ds):
        print(f"  {day}  {rid}  {q[:110]}", file=out)
    if not ds:
        print("  none", file=out)

    print(f"\n## Versions cut ({len(rs)})", file=out)
    for day, ver, what in sorted(rs):
        print(f"  {day}  {ver}  {what[:80]}", file=out)
    if not rs:
        print("  none", file=out)

    done = [s for s in ss if s[2] == "COMPLETED"]
    print(f"\n## Unattended sessions that ran ({len(done)} completed,"
          f" {len(ss) - len(done)} did not)", file=out)
    for day, agent, state, elapsed in sorted(ss):
        print(f"  {day}  {agent:42s} {state:9s} {elapsed}", file=out)
    if not ss:
        print("  none", file=out)

    # The host's commit pass writes its own message, one per agent folder it finds
    # changed. Those are the system saving work rather than work, so they are counted
    # and not listed: on a busy day they outnumber the authored commits five to one.
    auto = [c for c in cs if HOST_COMMIT.match(c[2])]
    authored = [c for c in cs if c not in auto]
    print(f"\n## Commits ({len(authored)} authored, {len(auto)} by the host's"
          f" commit pass)", file=out)
    for repo in sorted({c[1] for c in authored}):
        rows = [c for c in authored if c[1] == repo]
        print(f"  {repo} ({len(rows)})", file=out)
        for day, _, subject, h, files, _who in sorted(rows, reverse=True):
            print(f"    {day}  {h}  {files:3d} file(s)  {subject[:88]}", file=out)
    if not authored:
        print("  none authored", file=out)
    for repo in sorted({c[1] for c in auto}):
        n = len([c for c in auto if c[1] == repo])
        print(f"  {repo}: {n} by the host's commit pass, not listed", file=out)

    # Whose work each commit was, by the folder it touched. The host's pass commits
    # for an agent under a message of its own, so without this an agent's whole day
    # reads as one line saying how many files moved.
    by_agent = {}
    for c in cs:
        for who in c[5]:
            by_agent.setdefault(who, [0, 0])
            by_agent[who][0] += 1
            by_agent[who][1] += c[4]
    print(f"\n## Whose commits they were ({len(by_agent)})", file=out)
    for who, (n, files) in sorted(by_agent.items(), key=lambda x: -x[1][1]):
        print(f"  {who:30s} {n:3d} commit(s), {files:4d} file(s)", file=out)
    if not by_agent:
        print("  none: every commit touched a project's own configuration", file=out)

    print(f"\n## Inbox items closed ({len(ks)})", file=out)
    for day, agent, title in sorted(ks):
        print(f"  {day}  {agent:24s} {title[:84]}", file=out)
    if not ks:
        print("  none", file=out)
    return {"commits": cs, "decisions": ds, "sessions": ss,
            "releases": rs, "closed": ks, "produced": ps}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("day", nargs="?", default=None,
                    help="the day to report, as YYYY-MM-DD (default: today)")
    ap.add_argument("--since", default=None,
                    help="the first day of a span ending on `day`")
    a = ap.parse_args(argv)
    day_to = a.day or dt.date.today().isoformat()
    day_from = a.since or day_to
    report(day_from, day_to)


if __name__ == "__main__":
    main()
