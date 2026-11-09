#!/usr/bin/env python3
"""Self-test for check_digest.py.

A digest is written by judgement and read as fact. What this pins is the part
that is not judgement: a commit it names resolves, a decision id is in a
decisions file, a path exists, and the two sections a digest cannot do without
are there. The hazard is a digest that reads perfectly and sends its reader to
a commit nobody has.

    python3 /skills/core/session-digest/test_check_digest.py
"""
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_digest as cd

FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what + (f"  [{detail}]" if not ok and detail else ""))
    if not ok:
        FAILED.append(what)


def repo_with_commit(tmp: pathlib.Path) -> tuple:
    repo = tmp / "repo"
    repo.mkdir()
    run = lambda *a: subprocess.run(["git", "-C", str(repo), *a],
                                    capture_output=True, text=True)
    run("init", "-q")
    run("config", "user.email", "t@example.com")
    run("config", "user.name", "T")
    (repo / "a.txt").write_text("x\n")
    run("add", "-A")
    run("commit", "-qm", "the first commit")
    sha = run("rev-parse", "--short", "HEAD").stdout.strip()
    return repo, sha


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp())
    repo, sha = repo_with_commit(tmp)
    decisions = tmp / "decisions.md"
    decisions.write_text("## D-100 A decision that exists\n\nbody\n")
    (tmp / "a_real_file.md").write_text("here\n")

    good = tmp / "good.md"
    good.write_text(
        f"# A session of the Meta-Agent, 2026-10-17\n\n"
        f"## What was asked\n\nThe user: \"do the thing\".\n\n"
        f"## What was decided\n\nThe chart draws the arrow from the edge, "
        f"recorded as the decision on backwards arrows (D-100).\n\n"
        f"## What changed\n\nThe generator and its test, in one commit (`{sha}`), "
        f"and the note at `a_real_file.md`.\n")
    expect(cd.check(good, [repo], [decisions], tmp) == [],
           "a digest whose commit, decision and path all exist passes")

    bad = tmp / "bad.md"
    bad.write_text(
        "# A session\n\n## What was asked\n\nThe user: \"do the thing\".\n\n"
        "## What was decided\n\nSomething, recorded as a decision (D-999).\n\n"
        "## What changed\n\nA commit (`deadbee`), and the file at `no_such_file.md`.\n")
    faults = cd.check(bad, [repo], [decisions], tmp)
    expect(any("no such commit" in f for f in faults),
           f"a commit nobody can resolve is refused: {faults}")
    expect(any("no such decision" in f for f in faults),
           "a decision id in no decisions file is refused")
    expect(any("no such path" in f for f in faults),
           "a path that is not there is refused")

    # A digest cites the turns it came from, and a mark in no conversation is
    # a reference its reader cannot follow.
    (tmp / "words").mkdir(exist_ok=True)
    (tmp / "words" / "cited.md").write_text(
        "## [t001] user\n\nask\n\n## [t002] assistant\n\nanswer\n")
    (tmp / "digests").mkdir(exist_ok=True)
    cited = tmp / "digests" / "cited.md"
    cited.write_text(
        "---\nwords: ../words/cited.md\n---\n\n# A session\n\n"
        "## What was asked\n\nThe user: \"ask\" [t001].\n\n"
        "## What was decided\n\nSomething [t002].\n")
    expect(cd.check(cited, [repo], [decisions], tmp) == [],
           "a digest citing turns its conversation holds passes")
    cited.write_text(
        "---\nwords: ../words/cited.md\n---\n\n# A session\n\n"
        "## What was asked\n\nThe user: \"ask\" [t001].\n\n"
        "## What was decided\n\nSomething [t099].\n")
    faults = cd.check(cited, [repo], [decisions], tmp)
    expect(any("no such turn" in f for f in faults),
           f"and one citing a turn that is not there is refused: {faults}")

    # The session id in the front matter is the transcript's name. One written
    # from memory names no session at all (2026-10-17).
    (tmp / "words" / "ided.md").write_text(
        "# 7e30ce13-fb90-4afe-a7cf-7fad0bb697ed\n\n"
        "## [t001] user\n\nask\n")
    ided = tmp / "digests" / "ided.md"
    head = ("---\nsession: {sid}\nwords: ../words/ided.md\n---\n\n# A session\n\n"
            "## What was asked\n\nThe user: \"ask\" [t001].\n\n"
            "## What was decided\n\nSomething.\n")
    ided.write_text(head.format(sid="7e30ce13-fb90-4afe-a7cf-7fad0bb697ed"))
    expect(cd.check(ided, [repo], [decisions], tmp) == [],
           "a digest whose session id is the conversation's passes")
    ided.write_text(head.format(sid="7e30ce13"))
    expect(cd.check(ided, [repo], [decisions], tmp) == [],
           "and so does the short form of the same id")
    ided.write_text(head.format(sid="7e30ce13-6ac8-4b4a-9c0d-cb1a1c7d9e3d"))
    faults = cd.check(ided, [repo], [decisions], tmp)
    expect(any("session id is not the one" in f for f in faults),
           f"but an id that belongs to no session is refused: {faults}")

    thin = tmp / "thin.md"
    thin.write_text("# A session\n\n## What changed\n\nNothing to speak of.\n")
    faults = cd.check(thin, [repo], [decisions], tmp)
    expect(any("What was asked" in f for f in faults)
           and any("What was decided" in f for f in faults),
           "a digest missing what was asked or what was decided is refused")

    rc = subprocess.run([sys.executable, str(pathlib.Path(cd.__file__)),
                         str(good), "--repo", str(repo),
                         "--decisions", str(decisions), "--root", str(tmp)],
                        capture_output=True, text=True)
    expect(rc.returncode == 0 and "resolves" in rc.stdout,
           "the command exits 0 on a digest that holds up", rc.stdout + rc.stderr)
    rc = subprocess.run([sys.executable, str(pathlib.Path(cd.__file__)),
                         "--dir", str(tmp), "--repo", str(repo),
                         "--decisions", str(decisions), "--root", str(tmp)],
                        capture_output=True, text=True)
    expect(rc.returncode == 1 and "cannot follow" in rc.stdout,
           "and 1 when any digest in a folder does not")

    # The roll-up: one page written from many sessions, where the label is the
    # whole of the way back to the conversation (SDG-R03).
    home = tmp / "home"
    (home / "digests").mkdir(parents=True)
    (home / "words").mkdir()
    (home / "digests" / "2026-10-19_01f4a5b9.md").write_text("# A session\n")
    (home / "words" / "2026-10-19_01f4a5b9.md").write_text(
        "## user [t008]\n\nsomething\n\n## user [t012]\n\nmore\n")
    rollup = home / "rollup.md"
    rollup.write_text(
        "# What the sessions have settled\n\n"
        "- The reader signs with its slot name. [2026-10-19_01f4a5b9 t008]\n")
    expect(cd.check_rollup(rollup, [repo], [decisions], tmp) == [],
           "a roll-up whose label finds its digest and its turn holds up")

    rollup.write_text(
        "# What the sessions have settled\n\n"
        "- A point from a digest that is not there. [2026-10-01_deadbeef t003]\n"
        "- A point citing a turn that conversation never had. [2026-10-19_01f4a5b9 t999]\n")
    faults = cd.check_rollup(rollup, [repo], [decisions], tmp)
    expect(any("no such digest" in f for f in faults),
           f"a label naming a digest that is not there is refused: {faults}")
    expect(any("no such turn" in f for f in faults),
           f"and so is a turn that conversation never had: {faults}")

    rc = subprocess.run([sys.executable, str(pathlib.Path(cd.__file__)),
                         str(rollup), "--rollup", "--repo", str(repo),
                         "--decisions", str(decisions), "--root", str(tmp)],
                        capture_output=True, text=True)
    expect(rc.returncode == 1 and "roll-up" in rc.stdout,
           "and the command says it is a roll-up it refused", rc.stdout + rc.stderr)

    # A digest travels in the agent's repository and its conversation copy stays in the
    # Claude home of the machine that wrote it, so a roll-up read on a second machine
    # cites sessions whose words are not there. That is a turn this machine cannot
    # verify, and refusing the roll-up for it would stop that machine sleeping at all.
    (home / "digests" / "2026-10-20_bb11cc22.md").write_text("# Another session\n")
    rollup.write_text(
        "# What the sessions have settled\n\n"
        "- A point whose session was written on another machine. [2026-10-20_bb11cc22 t004]\n"
        "- A point whose conversation is here. [2026-10-19_01f4a5b9 t012]\n")
    faults = cd.check_rollup(rollup, [repo], [decisions], tmp)
    expect(not [f for f in faults if not f.startswith("note: ")],
           f"a label whose conversation is on another machine refuses nothing: {faults}")
    expect(any(f.startswith("note: ") and "2026-10-20_bb11cc22" in f for f in faults),
           f"and the session it could not verify is named as a note: {faults}")
    rc = subprocess.run([sys.executable, str(pathlib.Path(cd.__file__)),
                         str(rollup), "--rollup", "--repo", str(repo),
                         "--decisions", str(decisions), "--root", str(tmp)],
                        capture_output=True, text=True)
    expect(rc.returncode == 0 and "not verified" in rc.stdout,
           "and the command passes, saying which it did not verify",
           rc.stdout + rc.stderr)

    # The digests and the roll-up sit in the agent's own folder, where the
    # repository keeps them, and the conversation copies stay in the agent's
    # Claude home (SDG-W13). The check finds them there without being told.
    agent = tmp / "agent"
    (agent / "digests").mkdir(parents=True)
    (agent / "digests" / "2026-10-19_01f4a5b9.md").write_text("# A session\n")
    kept = agent / "claude_home" / ".claude" / "projects" / "-workspace" / "words"
    kept.mkdir(parents=True)
    (kept / "2026-10-19_01f4a5b9.md").write_text("## user [t008]\n\nsomething\n")
    split = agent / "rollup.md"
    split.write_text(
        "# What the sessions have settled\n\n"
        "- The reader signs with its slot name. [2026-10-19_01f4a5b9 t008]\n")
    expect(cd.check_rollup(split, [repo], [decisions], tmp) == [],
           "a roll-up finds the conversations in the agent's Claude home")

    elsewhere = tmp / "moved_words"
    elsewhere.mkdir()
    (elsewhere / "2026-10-19_01f4a5b9.md").write_text("## user [t008]\n\nsomething\n")
    bare = tmp / "bare"
    (bare / "digests").mkdir(parents=True)
    (bare / "digests" / "2026-10-19_01f4a5b9.md").write_text("# A session\n")
    lonely = bare / "rollup.md"
    lonely.write_text(
        "# What the sessions have settled\n\n"
        "- A point. [2026-10-19_01f4a5b9 t008]\n")
    expect(cd.check_rollup(lonely, [repo], [decisions], tmp, elsewhere) == [],
           "and --words names the folder where neither place holds them")
    faults = cd.check_rollup(lonely, [repo], [decisions], tmp, tmp / "nothing")
    expect(any("--words" in f for f in faults),
           f"a --words that is not a folder is reported, not guessed past: {faults}")

    # A digest of its own, with its conversation kept in the Claude home.
    moved = agent / "digests" / "2026-10-19_01f4a5b9.md"
    moved.write_text("# A session\n\n## What was asked\n\nto move them [t008]\n"
                     "\n## What was decided\n\nthat they move\n")
    expect(cd.check(moved, [repo], [decisions], tmp) == [],
           "a digest finds its own conversation in the Claude home beside the agent")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
