#!/usr/bin/env python3
"""Say whether this agent can start again, from the same launcher the user runs.

    python3 tools/check_restart.py [agent]        # default: meta

The session-stop hook runs it before the session ends. It loads the agent's binds as
launch_agent.py does and checks what a real start would trip over and a dry run does not:

* the launcher can load the agent at all, and the image file exists;
* every bind's host path exists (a read-write folder is made by the launcher, so only a
  read-only path or a read-write file must already be there);
* a read-write file is named to the guard in AGENT_WRITABLE_FILES, and the guard shipped
  beside the image knows that variable, because an older guard refuses the start;
* every skill link in the agent's working tree resolves, which is checked only inside a
  session: the links name the paths the container mounts, and on a login node they
  resolve nowhere. A link into a path that exists on the host but is not mounted (the
  skills folder of this repository is a link to a folder beside the tree) leaves the next
  session with no skill at all, and the start only warns.

It cannot run the guard itself, which needs the container, and inside a session it cannot
test a bind source that the container does not show at its own host path, so those are
counted and named as untested. Exit 0 when nothing is wrong, 1 with one line per problem
otherwise.
"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import launch_agent as la  # noqa: E402


IN_SESSION = bool(os.environ.get("AGENT_SESSION"))


def broken_skill_links(workdir):
    """The skill links under the agent's working tree that do not resolve.

    Inside the session the links read as the next session will read them, so a link
    repointed at a path the container does not mount is found by the session that wrote
    it. On a login node they point into the mounts and none of them resolves, so the
    check runs in a session only.
    """
    if not IN_SESSION:
        return []
    skills = pathlib.Path(workdir) / ".claude" / "skills"
    bad = []
    for link in sorted(skills.glob("*")):
        if not (link / "SKILL.md").is_file():
            target = os.readlink(link) if link.is_symlink() else "not a link"
            bad.append(f"{link} -> {target} holds no SKILL.md, so the next session "
                       "starts without that skill")
    return bad


def problems(agent):
    try:
        s = la.load(None, agent)
    except SystemExit:
        if IN_SESSION and not os.environ.get("AGENT_WORK_TREE"):
            # Not a fault of the agent's: the check cannot run at all here, and reporting
            # it as one would tell the session that the agent will not start again.
            print("not checked: this needs the tree, and the launcher that started this "
                  "session passes no AGENT_WORK_TREE into the container; run it on a login "
                  "node, or start the session again from the current launcher")
            return None
        return [f"the launcher cannot load {agent}; run: python3 tools/launch_agent.py {agent} --dry-run"]
    found = broken_skill_links(s["agent"]["workdir"])
    image = pathlib.Path(s["image"])
    if not image.exists():
        found.append(f"the image {image} is not built")
    named = set()
    for arg in la.command(s, "<tmp>", "1", []):
        if arg.startswith("AGENT_WRITABLE_FILES="):
            named = set(arg.split("=", 1)[1].split(":"))
    files = []
    unseen = []
    for host, container, mode in s["binds"]:
        h = pathlib.Path(host)
        # A session sees a bind's source only where the source is mounted at its own
        # path; every other source is behind the mount and reads as missing here.
        if IN_SESSION and host != container and not h.exists():
            unseen.append(host)
            continue
        if mode == "rw" and h.is_file():
            files.append(container)
            if container not in named:
                found.append(f"{container} is a file bound read-write and the launcher does not name it to the guard")
        elif mode != "rw" and not h.exists():
            found.append(f"{host} is bound read-only and does not exist")
    guard = image.parent / "agent_guard.sh"
    if files:
        if not guard.exists():
            found.append(f"no agent_guard.sh beside {image}, so the guard cannot be checked for file binds")
        elif "AGENT_WRITABLE_FILES" not in guard.read_text():
            found.append(f"{len(files)} file(s) are bound read-write and the guard in {image.parent.name} "
                         "refuses a file bound read-write; a guard that reads AGENT_WRITABLE_FILES (image 0.1.19 "
                         "or later) must be released, built and named in this agent's entry")
    if unseen:
        print(f"{len(unseen)} bind source(s) are not tested from inside the session, which "
              f"does not mount them at their own path, from {unseen[0]} on; a login node "
              "tests them all")
    return found


def main(argv):
    agent = argv[0] if argv else "meta"
    found = problems(agent)
    if found is None:               # nothing could be checked, and it said why
        return 0
    for line in found:
        print(line)
    if not found:
        print(f"{agent} can start again: binds, image and guard agree")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
