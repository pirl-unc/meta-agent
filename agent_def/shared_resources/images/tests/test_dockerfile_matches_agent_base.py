#!/usr/bin/env python3
"""Every part of agent_base.def that `Dockerfile` has to carry as well.

Two recipes build the same base agent image: `agent_base.def` under Apptainer, which
is what the cluster runs and what every project's lock pins, and `Dockerfile` under
Docker, for a Mac, which has no Apptainer. A change made to one and not the other is a
Mac running something the cluster is not, and nothing finds it: the Apptainer build
goes on passing. This reads both recipes and reports what the Docker one is missing.

Run it on the host, outside any image, from this folder:

    python3 tests/test_dockerfile_matches_agent_base.py

What it compares:

  * the base image,
  * every file %files ships, at the same destination inside the image,
  * that .dockerignore lets each of those files into the build context,
  * every variable %environment exports, with the same value, PATH expanded,
  * every command %post runs,
  * the program %runscript starts,
  * and the whole-image checks: `tests/image_test.sh` holds them, %test runs it as the
    last step of an Apptainer build with `set -eu` so that a failing check refuses the
    image, the Dockerfile runs it as a build layer, and every packaged self-test it
    calls is shipped by both recipes.

What it does not compare: how a run binds folders, which is the launcher's
(tools/start_agent.sh on the cluster, tools/run_meta_docker.sh on a Mac), and the
container format itself.
"""

import json
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DEF = HERE / "agent_base.def"
DOCKERFILE = HERE / "Dockerfile"
IMAGE_TEST = HERE / "tests" / "image_test.sh"

# Ubuntu's own PATH, which `export PATH=/opt/agent/venv/bin:$PATH` extends in
# %environment. A Dockerfile's ENV cannot read the base image's PATH at build time, so
# the Docker recipe writes the whole value out and this is what makes the two equal.
BASE_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

# Both recipes now ship the same files, %files and COPY alike, so nothing is allowed
# here. A file one recipe needs and the other does not would be named in this set.
DOCKER_ONLY_FILES = set()

failures = []


def fail(message):
    failures.append(message)
    print(f"FAIL {message}")


def ok(message):
    print(f"ok   {message}")


def collapse(text):
    return " ".join(text.split())


def def_sections(text):
    """The definition's %sections, each as its own list of lines."""
    sections, current = {}, None
    for line in text.splitlines():
        if line.startswith("%"):
            current = line.split()[0][1:]
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return sections


def def_header(text):
    """Bootstrap and From, which sit above the first %section."""
    header = {}
    for line in text.splitlines():
        if line.startswith("%"):
            break
        if ":" in line and not line.lstrip().startswith("#"):
            key, value = line.split(":", 1)
            header[key.strip()] = value.strip()
    return header


def dockerfile_instructions(text):
    """(instruction, argument) pairs, continuations joined, comments dropped."""
    joined, buffer = [], ""
    for raw in text.splitlines():
        line = raw.rstrip()
        if not buffer and (not line.strip() or line.lstrip().startswith("#")):
            continue
        if line.endswith("\\"):
            buffer += line[:-1] + " "
            continue
        joined.append(buffer + line)
        buffer = ""
    if buffer:
        joined.append(buffer)
    out = []
    for line in joined:
        word, _, rest = line.strip().partition(" ")
        out.append((word.upper(), rest.strip()))
    return out


def copied_files(instructions):
    """Where each COPY source lands inside the image."""
    landed = {}
    for word, rest in instructions:
        if word != "COPY":
            continue
        parts = shlex.split(rest)
        sources, destination = parts[:-1], parts[-1]
        if destination.endswith("/"):
            for source in sources:
                landed[destination + Path(source).name] = source
        elif len(sources) == 1:
            landed[destination] = sources[0]
        else:
            fail(f"Dockerfile: COPY of {len(sources)} files into one name: {rest}")
    return landed


def docker_env(instructions):
    values = {}
    for word, rest in instructions:
        if word != "ENV":
            continue
        for token in shlex.split(rest):
            if "=" in token:
                key, value = token.split("=", 1)
                values[key] = value
    return values


def main():
    for path in (DEF, DOCKERFILE, IMAGE_TEST):
        if not path.is_file():
            print(f"FAIL no {path}")
            print("1 expectation(s) failed")
            return 1

    definition = DEF.read_text()
    sections = def_sections(definition)
    instructions = dockerfile_instructions(DOCKERFILE.read_text())
    image_test = IMAGE_TEST.read_text()

    # The base image.
    base = def_header(definition).get("From")
    docker_base = next((rest for word, rest in instructions if word == "FROM"), None)
    if base and docker_base == base:
        ok(f"both recipes build from {base}")
    else:
        fail(f"agent_base.def builds from {base}, Dockerfile from {docker_base}")

    # Every file %files ships, at the same destination.
    landed = copied_files(instructions)
    shipped = {}
    for line in sections.get("files", []):
        fields = line.split()
        if not fields or fields[0].startswith("#"):
            continue
        shipped[fields[1]] = fields[0]
    missing = [f"{src} at {dst}" for dst, src in shipped.items()
               if landed.get(dst) != src]
    if missing:
        fail("Dockerfile ships none of these the way %files does: " + ", ".join(missing))
    else:
        ok(f"all {len(shipped)} file(s) %files ships are COPYed to the same place")
    extra = set(landed) - set(shipped) - DOCKER_ONLY_FILES
    if extra:
        fail("Dockerfile ships what %files does not: " + ", ".join(sorted(extra)))
    else:
        ok("Dockerfile ships nothing %files does not")

    # A file the build context leaves out is a build that stops at its COPY.
    ignore = HERE / ".dockerignore"
    if not ignore.is_file():
        fail("no .dockerignore, so a build sends this whole folder, versions/ with it")
    else:
        kept = {line[1:].strip() for line in ignore.read_text().splitlines()
                if line.startswith("!")}
        unsent = sorted({source for source in landed.values()
                         if source.split("/")[0] not in kept})
        if unsent:
            fail(".dockerignore keeps these out of the build context, so the COPY of "
                 "each one fails: " + ", ".join(unsent))
        else:
            ok(f"the build context carries all {len(landed)} file(s) COPY asks for")

    # Every variable %environment exports, with the same value.
    exported = {}
    for line in sections.get("environment", []):
        match = re.match(r"\s*export\s+([A-Za-z_][A-Za-z0-9_]*)=(.*)", line)
        if match:
            key, value = match.group(1), match.group(2).strip()
            exported[key] = value.replace("$PATH", BASE_PATH)
    env = docker_env(instructions)
    wrong = [f"{key}: %environment says {value}, ENV says {env.get(key)}"
             for key, value in exported.items() if env.get(key) != value]
    if wrong:
        fail("the two recipes disagree on " + "; ".join(wrong))
    else:
        ok(f"all {len(exported)} variable(s) %environment exports are ENV, same values")
    env_extra = sorted(set(env) - set(exported))
    if env_extra:
        fail("Dockerfile sets what %environment does not: " + ", ".join(env_extra))
    else:
        ok("Dockerfile sets no variable %environment leaves unset")

    # Every command %post runs.
    run_text = collapse(" ".join(rest for word, rest in instructions if word == "RUN"))
    unrun = [collapse(line) for line in sections.get("post", [])
             if line.strip() and not line.lstrip().startswith("#")
             and collapse(line) not in run_text]
    if unrun:
        fail("no RUN layer carries what %post does: " + "; ".join(unrun))
    else:
        ok("every command %post runs is in a RUN layer")

    # The program %runscript starts.
    started = next((collapse(line).replace("exec ", "").replace(' "$@"', "")
                    for line in sections.get("runscript", []) if line.strip()), None)
    entrypoint = next((rest for word, rest in instructions if word == "ENTRYPOINT"), "")
    try:
        entry_program = json.loads(entrypoint)[0]
    except (ValueError, IndexError):
        entry_program = entrypoint
    if started and entry_program == started:
        ok(f"both recipes start {started}")
    else:
        fail(f"%runscript starts {started}, ENTRYPOINT starts {entry_program}")

    # The whole-image checks: one script, which both recipes have to run, and which has
    # to refuse the image rather than print and carry on.
    test_text = "\n".join(sections.get("test", []))
    if "/opt/agent/image_test.sh" in run_text:
        ok("a RUN layer runs the whole-image checks")
    else:
        fail("no RUN layer runs tests/image_test.sh, so a Docker build checks nothing")
    if "/opt/agent/image_test.sh" in test_text:
        ok("%test runs the same script, so there is one copy of the checks")
    else:
        fail("%test does not run tests/image_test.sh, so each recipe checks its own list")
    if re.search(r"^\s*set -[a-z]*e", test_text, re.M):
        ok("%test stops at the first failing check")
    else:
        fail("%test has no `set -e`: a failing check prints and the build passes anyway")

    # A self-test the script runs and the recipes do not ship is a check that cannot run.
    packaged = re.compile(r"/opt/agent/(test_[a-z0-9_]+\.sh)")
    run_by_checks = set(packaged.findall(image_test))
    shipped_names = {Path(dst).name for dst in shipped}
    unshipped = sorted(name for name in run_by_checks if name not in shipped_names)
    if unshipped:
        fail("the checks run self-tests that neither recipe ships: " + ", ".join(unshipped))
    else:
        ok(f"all {len(run_by_checks)} packaged self-test(s) the checks run are shipped")

    print(f"{len(failures)} expectation(s) failed")
    return len(failures)


if __name__ == "__main__":
    sys.exit(main())
