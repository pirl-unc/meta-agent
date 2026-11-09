#!/usr/bin/env python3
"""Refuse a session digest that points at something which does not exist.

Writing a digest is judgement: what a session was about, what it settled, what
it left open. Whether the things it names are real is not judgement, and that
is what this checks. A digest naming a commit nobody can resolve, a decision id
in no decisions file, or a path that is not there, sends its reader somewhere
that is not.

    check_digest.py DIGEST.md [--repo DIR]... [--decisions FILE]... [--root DIR]
    check_digest.py --dir digests/ --repo /workspace
    check_digest.py rollup.md --rollup --words /claude_home/.../words

Exit status 1 when anything in it cannot be resolved, with one line each.
"""
import argparse
import pathlib
import re
import subprocess
import sys

REQUIRED = ("What was asked", "What was decided")
COMMIT = re.compile(r"`([0-9a-f]{7,40})`")
DECISION = re.compile(r"\b(D-\d{1,4})\b")
# A path is a backticked token with a directory in it, or a bare file name
# with one of the extensions this system's files carry. Anything else in
# backticks is a command, a field or an id, and is not checked.
PATH = re.compile(
    r"`((?:(?:/|\./|[A-Za-z0-9_.-]+/)[A-Za-z0-9_./-]+)"
    r"|(?:[A-Za-z0-9_.-]+\.(?:py|sh|md|ya?ml|json|R|nf|tsv|csv|txt)))`")


def resolves(repos, sha: str) -> bool:
    for repo in repos:
        r = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", sha + "^{commit}"],
                           capture_output=True)
        if r.returncode == 0:
            return True
    return False


def decision_known(files, did: str) -> bool:
    for f in files:
        try:
            if re.search(rf"^##\s+{re.escape(did)}\b", pathlib.Path(f).read_text(),
                         re.M):
                return True
        except OSError:
            continue
    return False


TURN = re.compile(r"\[(t\d{3,4})\]")
# A roll-up labels every point with the digest it came from and the turn of the
# conversation behind that digest: `[2026-10-19_01f4a5b9 t008]` (SDG-R03). The
# label is the whole of the way back, so a label naming a digest that is not
# there, or a turn that conversation never had, is the one fault that matters.
LABEL = re.compile(r"\[(\d{4}-\d{2}-\d{2}_[0-9a-f]{6,8})\s+(t\d{3,4})\]")


def words_dir(near: pathlib.Path, given: pathlib.Path | None) -> pathlib.Path | None:
    """The folder holding the conversation copies: what `--words` names, a
    `words/` beside the digests, or the one in the agent's Claude home, which
    keeps the conversations and the transcripts while the digests sit in the
    agent's own folder (SDG-W13)."""
    if given:
        return given if given.is_dir() else None
    here = near / "words"
    if here.is_dir():
        return here
    # Claude Code names a home's project folder after the directory the session ran
    # in, with every slash a dash, so that name is tried before any glob: a home can
    # hold the folders of several directories, and the first match is not always the
    # one whose digests these are.
    slug = str(near.resolve()).replace("/", "-")
    for base in (near, pathlib.Path("/")):
        named = base / "claude_home" / ".claude" / "projects" / slug / "words"
        if named.is_dir():
            return named
    for base in (near, pathlib.Path("/")):
        for found in sorted(base.glob("claude_home/.claude/projects/*/words")):
            if found.is_dir():
                return found
    return None


def words_file(digest: pathlib.Path, folder: pathlib.Path | None) -> pathlib.Path | None:
    """The conversation a digest was written from: the `words:` line of its own
    front matter, or the file of the same name in the conversations folder."""
    m = re.search(r"^words:\s*(\S+)\s*$", digest.read_text(), re.M)
    if m:
        p = (digest.parent / m.group(1)).resolve()
        if p.exists():
            return p
    if folder is None:
        folder = words_dir(digest.parent.parent, None)
    if folder is None:
        return None
    p = folder / digest.name
    return p if p.exists() else None


def words_session(words: pathlib.Path) -> str | None:
    """The session id the conversation copy names on its first heading."""
    for line in words.read_text().splitlines():
        m = re.match(r"^#\s+([0-9a-f-]{8,})\s*$", line)
        if m:
            return m.group(1)
    return None


def check(path: pathlib.Path, repos, decisions, root: pathlib.Path,
          folder: pathlib.Path | None = None) -> list:
    text = path.read_text()
    faults = []
    # The front matter is copied from the conversation, never recalled: a digest
    # was once written with a session id that belonged to no session, and the
    # whole point of the id is that it finds the transcript (2026-10-17).
    m = re.search(r"^session:\s*(\S+)\s*$", text, re.M)
    if m:
        words = words_file(path, folder)
        said = words_session(words) if words else None
        if said and not said.startswith(m.group(1)):
            faults.append(f"session id is not the one {words.name} names: "
                          f"{m.group(1)} against {said}")
    # A digest cites the turns it was written from so its reader goes to the
    # passage rather than reading the session again. A mark that is in no
    # conversation sends them nowhere.
    cited = sorted(set(TURN.findall(text)))
    if cited:
        words = words_file(path, folder)
        if not words:
            faults.append("cites turns but names no conversation to find them in: "
                          + ", ".join(cited))
        else:
            have = set(TURN.findall(words.read_text()))
            for c in cited:
                if c not in have:
                    faults.append(f"no such turn in {words.name}: {c}")
    for section in REQUIRED:
        if not re.search(rf"^#+\s*{re.escape(section)}", text, re.M | re.I):
            faults.append(f"no section: {section}")
    for sha in sorted(set(COMMIT.findall(text))):
        if not resolves(repos, sha):
            faults.append(f"no such commit in {', '.join(str(r) for r in repos)}: {sha}")
    for did in sorted(set(DECISION.findall(text))):
        if not decision_known(decisions, did):
            faults.append(f"no such decision in {', '.join(str(d) for d in decisions)}: {did}")
    for p in sorted(set(PATH.findall(text))):
        if p.endswith("/") or "*" in p:
            continue
        candidates = [pathlib.Path(p), root / p.lstrip("./")]
        if not any(c.exists() for c in candidates):
            faults.append(f"no such path: {p}")
    return faults


def check_rollup(path: pathlib.Path, repos, decisions, root: pathlib.Path,
                 folder: pathlib.Path | None = None) -> list:
    """The same, for the one roll-up: every label has to find its digest and its turn.

    A roll-up is written from many sessions, so it has no one conversation of its
    own and no required sections; what it does have is a label on every point,
    and a label that resolves to nothing sends the reader back to searching the
    transcripts the roll-up exists to replace (SDG-R03).
    """
    text = path.read_text()
    faults, absent = [], set()
    digests = path.parent / "digests"
    conversations = words_dir(path.parent, folder)
    for stem, turn in sorted(set(LABEL.findall(text))):
        digest = digests / f"{stem}.md"
        if not digest.exists():
            faults.append(f"no such digest: digests/{stem}.md")
            continue
        if conversations is None:
            faults.append(f"no folder of conversation copies to find {turn} in: "
                          f"name it with --words")
            continue
        copy = conversations / f"{stem}.md"
        if not copy.exists():
            # The digests travel in the agent's repository and the conversation copies
            # stay in the Claude home of the machine that wrote them (`SDG-W13`), so a
            # roll-up read on a second machine cites sessions whose words are not here.
            # That is a turn this machine cannot verify, not a label that resolves to
            # nothing, and refusing the roll-up for it would stop that machine sleeping
            # at all.
            absent.add(stem)
            continue
        if turn not in set(TURN.findall(copy.read_text())):
            faults.append(f"no such turn in {copy}: {turn}")
    for sha in sorted(set(COMMIT.findall(text))):
        if not resolves(repos, sha):
            faults.append(f"no such commit in {', '.join(str(r) for r in repos)}: {sha}")
    for did in sorted(set(DECISION.findall(text))):
        if not decision_known(decisions, did):
            faults.append(f"no such decision in {', '.join(str(d) for d in decisions)}: {did}")
    for p in sorted(set(PATH.findall(text))):
        if p.endswith("/") or "*" in p:
            continue
        if not any(c.exists() for c in (pathlib.Path(p), root / p.lstrip("./"))):
            faults.append(f"no such path: {p}")
    if absent:
        faults.append(f"note: {len(absent)} session(s) cited here have no conversation "
                      f"copy on this machine, so their turns were not verified: "
                      f"{', '.join(sorted(absent)[:4])}"
                      + (" and more" if len(absent) > 4 else ""))
    return faults


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("digest", nargs="*", type=pathlib.Path)
    ap.add_argument("--dir", type=pathlib.Path, help="check every .md in here")
    ap.add_argument("--repo", action="append", default=[],
                    help="a repository commits may live in (repeatable)")
    ap.add_argument("--decisions", action="append", default=[],
                    help="a decisions file ids may live in (repeatable)")
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path("/"),
                    help="what a relative path in the digest is relative to")
    ap.add_argument("--words", type=pathlib.Path,
                    help="the folder holding the conversation copies, where it "
                         "is neither beside the digests nor in the agent's "
                         "Claude home")
    ap.add_argument("--rollup", action="store_true",
                    help="check the one roll-up instead of a digest: every label "
                         "has to find its digest and the turn it cites")
    a = ap.parse_args(argv)

    files = list(a.digest)
    if a.dir:
        files += sorted(a.dir.glob("*.md"))
    if not files:
        sys.exit("name a digest, or --dir")
    repos = a.repo or ["/workspace"]
    decisions = a.decisions or ["/workspace/docs/decisions.md"]

    bad = 0
    for f in files:
        faults = (check_rollup if a.rollup else check)(f, repos, decisions,
                                                       a.root, a.words)
        notes = [l for l in faults if l.startswith("note: ")]
        faults = [l for l in faults if not l.startswith("note: ")]
        for line in notes:
            print(f"{f}: {line}")
        if faults:
            bad += 1
            print(f"{f}: {len(faults)} place(s) a reader cannot follow")
            for line in faults:
                print(f"  {line}")
    kind = "roll-up" if a.rollup else "digest"
    if bad:
        print(f"\n{bad} of {len(files)} {kind}(s) name something that is not "
              f"there. Fix the {kind}, never this check (SDG-C02).")
        return 1
    print(f"{len(files)} {kind}(s): everything they name resolves")
    return 0


if __name__ == "__main__":
    sys.exit(main())
