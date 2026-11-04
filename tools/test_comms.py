#!/usr/bin/env python3
"""Self-test for comms.py and `inbox.py --migrate`.

What it pins is the move from `meta_comms/` to `comms/`, which happens one agent
at a time while the others keep running. The hazard is an agent whose folder has
moved and whose hooks still hold the old path, or the reverse: either way the
agent stops seeing its own items and nothing says so. So: every tool resolves
the folder rather than naming it, the generated hooks resolve it at run time,
and a workspace holding both names is refused rather than guessed at.

    python3 /workspace/tools/test_comms.py
"""
import json
import pathlib
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import comms
import inbox

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def workspace(old=False, new=False):
    ws = pathlib.Path(tempfile.mkdtemp())
    if old:
        (ws / "meta_comms" / "inbox" / "done").mkdir(parents=True)
        (ws / "meta_comms" / "outbox" / "resolved").mkdir(parents=True)
    if new:
        (ws / "comms" / "inbox" / "done").mkdir(parents=True)
    return ws


def main():
    # 1. The resolver prefers the new name, falls back to the old one, and
    #    names the new one for an agent that has neither yet.
    expect(comms.comms_dir(workspace(old=True)).name == "meta_comms",
           "an agent that has not moved is still read at meta_comms/")
    expect(comms.comms_dir(workspace(new=True)).name == "comms",
           "an agent that has moved is read at comms/")
    expect(comms.comms_dir(workspace()).name == "comms",
           "an agent with neither is created under the new name")
    both = workspace(old=True, new=True)
    expect(comms.comms_dir(both).name == "comms",
           "and a workspace holding both reads the new one")

    # 2. The move itself: the items come with it, the hooks are rewritten, and
    #    the clone folder is created.
    ws = workspace(old=True)
    (ws / "meta_comms" / "inbox" / "2026-10-17_an_item.md").write_text("x\n")
    (ws / "meta_comms" / "NOTES.md").write_text("a note\n")
    inbox.migrate(ws)
    expect((ws / "comms" / "inbox" / "2026-10-17_an_item.md").exists(),
           "a pending item moves with the folder")
    expect((ws / "comms" / "NOTES.md").read_text().strip() == "a note",
           "and so do the user's notes")
    expect((ws / "comms" / "clones").is_dir(),
           "the clone folder is created by the move")
    expect(not (ws / "meta_comms").exists(),
           "nothing is left at the old name")

    # 2b. The folder is runtime state under either name, so the ignore list
    #     moves with it: otherwise the agent's next commit carries every item,
    #     every claim and every reader's workspace.
    ig = workspace(old=True)
    (ig / ".gitignore").write_text("claude_home/\nmeta_comms/\n*.sif\n")
    inbox.migrate(ig)
    expect("comms/" in (ig / ".gitignore").read_text().split()
           and "meta_comms/" not in (ig / ".gitignore").read_text().split(),
           "the ignore list names the folder under its new name")
    plain = workspace(old=True)
    (plain / ".gitignore").write_text("claude_home/\n")
    inbox.migrate(plain)
    expect("comms/" in (plain / ".gitignore").read_text().split(),
           "and an ignore list that never named it gains the line")

    # 3. The hooks resolve the folder at run time, under the agent's own folder
    #    wherever the run command bound it, so neither order of operations can leave
    #    an agent reading a folder that is not there, and an agent whose tree is not
    #    /workspace reads its own items. The hook is run here rather than read.
    start = ws / ".claude" / "hooks" / "session_start.sh"
    for name in ("comms", "meta_comms"):
        probe = workspace()
        (probe / name / "inbox").mkdir(parents=True)
        (probe / name / "inbox" / "2026-10-27_an_item.md").write_text(
            "---\ntitle: An item under " + name + "\npriority: normal\n---\n\nbody\n")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(probe))
        got = subprocess.run(["bash", str(start)], input="{}",
                             capture_output=True, text=True, env=env).stdout
        expect("An item under " + name + "" in got,
               "the start-up hook reads the inbox at " + name + "/ in the folder it is given")
    # An agent that serves the domain has one pair of channels for every project it
    # works on, bound where the run command says. The hook reads that folder and not
    # the one beside its work, so an item written to its one inbox is printed.
    probe = workspace()
    (probe / "comms" / "inbox").mkdir(parents=True)
    (probe / "comms" / "inbox" / "2026-10-27_beside_the_work.md").write_text(
        "---\ntitle: An item beside the work\n---\n\nbody\n")
    elsewhere = workspace()
    (elsewhere / "inbox").mkdir(parents=True)
    (elsewhere / "inbox" / "2026-10-27_the_one_inbox.md").write_text(
        "---\ntitle: An item in the one inbox\n---\n\nbody\n")
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(probe), AGENT_COMMS=str(elsewhere))
    got = subprocess.run(["bash", str(start)], input="{}",
                         capture_output=True, text=True, env=env).stdout
    expect("An item in the one inbox" in got,
           "the start-up hook reads the channels the run command names")
    expect("An item beside the work" not in got,
           "and not the folder beside the agent's work, which is another agent's")

    start_text = start.read_text()
    stop_text = (ws / ".claude" / "hooks" / "session_stop.py").read_text()
    expect("/workspace/comms" not in start_text
           and "/workspace/meta_comms" not in start_text,
           "and it holds neither folder as a path of its own")
    expect("CLAUDE_PROJECT_DIR" in stop_text and "/workspace/meta_comms" not in stop_text,
           "and so does the stop hook")

    # 3b. An agent whose hooks were installed under an older path keeps one hook of
    #     each kind, not two. A session that runs both prints the block twice at best
    #     and, where the old path does not exist in that container, an error.
    stale = workspace(new=True)
    (stale / ".claude").mkdir()
    (stale / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
        "SessionStart": [
            {"hooks": [{"type": "command", "command": "bash /old/.claude/hooks/session_style.sh"}]},
            {"hooks": [{"type": "command", "command": "bash /old/.claude/hooks/session_start.sh"}]}],
        "Stop": [
            {"hooks": [{"type": "command", "command": "python3 /old/.claude/hooks/session_stop.py"}]}]}}))
    inbox.install(stale)
    after = json.loads((stale / ".claude" / "settings.json").read_text())
    cmds = [h["command"] for k in ("SessionStart", "Stop")
            for e in after["hooks"][k] for h in e["hooks"]]
    for script in ("session_style.sh", "session_start.sh", "session_stop.py"):
        expect(sum(script in c for c in cmds) == 1,
               "one " + script + " hook is installed, not a second beside the old one")
    expect(not any("/old/" in c for c in cmds),
           "and the hook at the path the agent no longer has is gone")

    # 4. A workspace holding both names is refused: which one the agent has
    #    been reading is not a guess a tool should make.
    rc = subprocess.run([sys.executable, str(pathlib.Path(inbox.__file__)),
                         str(both), "--migrate"],
                        capture_output=True, text=True)
    expect(rc.returncode != 0 and "by hand" in rc.stderr,
           "a workspace holding both names is refused, not merged")

    # 5. A second move says so and changes nothing.
    before = sorted(p.name for p in (ws / "comms").iterdir())
    inbox.migrate(ws)
    expect(sorted(p.name for p in (ws / "comms").iterdir()) == before,
           "moving an agent that has already moved changes nothing")

    # 6. What the installer writes is committed in the agent's own repository, and
    #    nothing else is: a tracked tree left dirty by an install stops the trust
    #    loop before it starts (D-62, D-318).
    repo = workspace()
    def sh(*a):
        return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    sh("init", "-q"); sh("config", "user.email", "t@t"); sh("config", "user.name", "t")
    (repo / "README.md").write_text("the agent\n")
    # As every agent's repository does: the comms folder is runtime state under either
    # name, and the installer leaves an ignored path to the repository's own rules.
    (repo / ".gitignore").write_text("comms/\nmeta_comms/\n")
    sh("add", "-A"); sh("commit", "-q", "-m", "one")
    # The agent's own unfinished work, which is not this tool's to commit.
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs" / "half_written.md").write_text("mid-sentence\n")
    inbox.install(repo)
    expect(sh("status", "--porcelain").stdout.strip().splitlines() == ["?? docs/"],
           f"the install is committed, the ignored comms folder is left ignored, and "
           f"the agent's own work is left alone: "
           f"{sh('status', '--porcelain').stdout.strip().splitlines()}")
    last = sh("log", "-1", "--name-only", "--format=%s").stdout
    expect("installed by the Meta-Agent" in last and ".claude/hooks/session_start.sh" in last,
           f"the commit says what it is and names the paths it wrote: {last[:200]}")
    expect("half_written" not in last, f"and carries none of the agent's own files: {last[:200]}")
    # The two skills every agent holds are linked where the repository already reads
    # the collection, and go into the same commit. A repository with no link of its
    # own is left alone: the target root is read, never assumed (META-W06, D-318).
    linked = workspace()
    def lsh(*a):
        return subprocess.run(["git", "-C", str(linked), *a], capture_output=True, text=True)
    lsh("init", "-q"); lsh("config", "user.email", "t@t"); lsh("config", "user.name", "t")
    (linked / ".claude" / "skills").mkdir(parents=True)
    (linked / ".claude" / "skills" / "write-commit-message").symlink_to(
        "/somewhere/else/core/write-commit-message")
    (linked / "README.md").write_text("an agent\n")
    lsh("add", "-A"); lsh("commit", "-q", "-m", "one")
    inbox.install(linked)
    for name in inbox.EVERY_AGENT_SKILLS:
        at = linked / ".claude" / "skills" / name
        expect(at.is_symlink() and str(os.readlink(at)) == f"/somewhere/else/core/{name}",
               f"{name} is linked where this repository already reads the collection: "
               f"{os.readlink(at) if at.is_symlink() else 'missing'}")
    expect("skills/reader-clone" in lsh("log", "-1", "--name-only", "--format=").stdout,
           "and the link is committed with the hooks, not left untracked")
    bare = workspace()
    subprocess.run(["git", "-C", str(bare), "init", "-q"], capture_output=True)
    inbox.install(bare)
    expect(not (bare / ".claude" / "skills" / "reader-clone").exists(),
           "a repository with no link of its own gets no guessed one")

    # What a session is shown about its own past: the roll-up when there is one, and
    # otherwise, where there are digests, the line that says the page is its to keep
    # (D-321). Seventeen rule files would have said it once each and drifted.
    shown = workspace()
    (shown / ".claude" / "hooks").mkdir(parents=True)
    hook = shown / ".claude" / "hooks" / "session_start.sh"
    home = shown / "claude_home" / ".claude" / "projects" / "-workspace"
    (home / "digests").mkdir(parents=True)
    (home / "digests" / "2026-10-19_abcd1234.md").write_text("# a digest\n")
    hook.write_text(inbox.HOOK_SCRIPT.replace("/workspace/claude_home", str(shown / "claude_home"))
                                     .replace("/claude_home/.claude", str(shown / "claude_home" / ".claude")))
    def run_hook():
        return subprocess.run(["bash", str(hook)], capture_output=True, text=True,
                              input='{"session_id": "x"}', cwd=str(shown)).stdout
    out = run_hook()
    expect("YOU KEEP NO ROLL-UP YET" in out and "1 DIGEST(S)" in out,
           f"an agent with digests and no roll-up is told the page is its to keep: {out[:160]}")
    (home / "rollup.md").write_text("# the page\n\n- **A point.** [2026-10-19_abcd1234 t007]\n")
    out = run_hook()
    expect("YOU KEEP NO ROLL-UP YET" not in out,
           "and stops being told it the moment the page exists")
    expect("A point." in out and "WHAT YOUR PAST SESSIONS HAVE SETTLED" in out,
           f"the page itself is printed instead: {out[:160]}")

    # A session of that agent that is open stops the commit: a commit under a running
    # session changes the code that session reports as its own, which is how five
    # auditors' commits moved in the middle of a held-out run (D-319).
    guarded = workspace()
    def gsh(*a):
        return subprocess.run(["git", "-C", str(guarded), *a], capture_output=True, text=True)
    gsh("init", "-q"); gsh("config", "user.email", "t@t"); gsh("config", "user.name", "t")
    (guarded / "README.md").write_text("an agent\n")
    (guarded / ".gitignore").write_text("comms/\nmeta_comms/\n")
    gsh("add", "-A"); gsh("commit", "-q", "-m", "one")
    jobs = pathlib.Path(tempfile.mkdtemp())
    (jobs / "versions" / "current").mkdir(parents=True)
    (jobs / "versions" / "current" / "site.yaml").write_text(
        "agents:\n  theagent: {setup: %s}\n" % guarded)
    req = jobs / "spool" / "theagent" / "20261020_010038_session"
    req.mkdir(parents=True)
    (req / "job.yaml").write_text("kind: agent_session\n")
    (req / "status.yaml").write_text("state: RUNNING\n")
    os.environ["JOBS_ROOT"] = str(jobs)
    try:
        inbox.install(guarded)
        expect(gsh("status", "--porcelain").stdout.strip() != "",
               "an install under a running session of that agent is left uncommitted")
        expect(inbox.session_open_for(guarded).startswith("theagent/"),
               f"and the reason names the session: {inbox.session_open_for(guarded)}")
        # Two agents can share a directory name, a project and its manager being the
        # pair this system has, and the host's path is not this container's, so every
        # agent of that name is consulted rather than the first one found.
        (jobs / "versions" / "current" / "site.yaml").write_text(
            "agents:\n  theagent: {setup: /elsewhere/projects/%s}\n"
            "  itsmanager: {setup: %s}\n" % (guarded.name, guarded))
        expect(inbox.session_open_for(guarded).startswith("theagent/"),
               f"an agent whose name another agent shares is still found: "
               f"{inbox.session_open_for(guarded)}")
        (req / "status.yaml").write_text("state: COMPLETED\n")
        inbox.install(guarded)
        expect(gsh("status", "--porcelain").stdout.strip() == "",
               f"and it is committed once that session has ended: "
               f"{gsh('status', '--porcelain').stdout.strip()}")
    finally:
        os.environ.pop("JOBS_ROOT", None)

    before = sh("rev-parse", "HEAD").stdout.strip()
    inbox.install(repo)
    expect(sh("rev-parse", "HEAD").stdout.strip() == before,
           "installing again writes no second commit, because nothing changed")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
