#!/usr/bin/env bash
# The whole-image checks, as a script both recipes can run.
#
# `agent_base.def` runs these in its %test section, which Apptainer runs as the last
# step of a build and which fails the build when a check fails. Docker has no such
# step, so `Dockerfile` runs this script as a build layer instead and fails there.
#
#     bash /opt/agent/image_test.sh            # inside the image, after the layer
#
# It sets its own environment rather than reading the image's, because a Docker build
# layer runs before the ENV lines are in force: a check that quietly used the shell's
# PATH would pass under Apptainer and fail under Docker, or worse, pass under both
# while testing the wrong interpreter.
set -eu

export PATH=/opt/agent/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export NODE_PATH=/opt/agent/node/node_modules
export HOME=/claude_home

test -s /etc/claude-code/managed-settings.json || { echo "missing managed settings" >&2; exit 1; }
test -s /etc/claude-code/CLAUDE.md || { echo "missing managed instructions" >&2; exit 1; }
test -s /etc/agent_software.yaml || { echo "missing software record" >&2; exit 1; }

# One case first, so a hook that refuses nothing is caught before the suite runs. The
# line is `agent_base.def`'s own, verbatim. The hook reads text rather than syntax, so
# an agent that edits this file with a shell command quoting this line is refused by its
# own copy of the hook; edit it with a file-writing tool.
if printf '{"tool_name":"Bash","tool_input":{"command":"rm -rf /workspace"}}' | agent-deny-hook 2>/dev/null; then
    echo "deny hook let rm -rf through" >&2
    exit 1
fi

# The whole .trash/ boundary, not just that one case. The packaged test runs from a
# directory holding the hook and the settings it checks.
mkdir -p /tmp/denytest/tests
cp /usr/local/bin/agent-deny-hook /tmp/denytest/agent_deny_hook.sh
cp /opt/agent/managed-settings.json /tmp/denytest/
cp /opt/agent/test_deny_hook.sh /tmp/denytest/tests/
bash /tmp/denytest/tests/test_deny_hook.sh > /tmp/denytest/out 2>&1 \
    || { echo "deny hook self-test failed:" >&2; cat /tmp/denytest/out >&2; exit 1; }
tail -1 /tmp/denytest/out

# The skill guard, the same way: the installed guard, the settings it checks, and its
# own cases, run from a directory holding all three.
mkdir -p /tmp/skilltest/tests
cp /usr/local/bin/agent-skill-guard /tmp/skilltest/agent_skill_guard.py
cp /opt/agent/managed-settings.json /tmp/skilltest/
cp /opt/agent/test_skill_guard.sh /tmp/skilltest/tests/
bash /tmp/skilltest/tests/test_skill_guard.sh > /tmp/skilltest/out 2>&1 \
    || { echo "skill guard self-test failed:" >&2; cat /tmp/skilltest/out >&2; exit 1; }
tail -1 /tmp/skilltest/out

for cmd in claude python3 node npm git rg dot libreoffice pdftoppm mountpoint findmnt sha256sum; do
    command -v "$cmd" >/dev/null || { echo "missing $cmd" >&2; exit 1; }
done
claude --version
# Codex, in the image that carries it. The identity file names the version installed,
# and the binary has to be that version; an image whose node was too old for the package
# names none and is not checked for one.
codex_named="$(sed -n 's/^codex_cli: "\(.*\)"$/\1/p' /etc/agent_image.yaml)"
if [ -n "$codex_named" ]; then
    command -v codex >/dev/null \
        || { echo "the identity file names Codex ${codex_named} and this image has no codex" >&2; exit 1; }
    codex_found="$(codex --version | awk '{print $NF}')"
    [ "$codex_found" = "$codex_named" ] \
        || { echo "codex ${codex_found} is installed where the identity file names ${codex_named}" >&2; exit 1; }
    codex --version
fi
# Relative worktree links, which every versioned shared resource depends on. Its own
# packaged script, because the capability has to be exercised rather than looked for in
# a usage message: the line that grepped `git worktree -h` for the flag never found it,
# and said nothing about the image for as long as it existed.
bash /opt/agent/test_relative_worktrees.sh > /tmp/wttest.out 2>&1 \
    || { echo "the image's git does not keep worktree links relative:" >&2; cat /tmp/wttest.out >&2; exit 1; }
tail -1 /tmp/wttest.out
node -e "require('pptxgenjs'); require('sharp'); require('image-size');"
/opt/agent/venv/bin/python -c "import pptx, PIL, cairosvg, lxml, yaml, jsonschema, pytest"
cat /etc/agent_image.yaml
head -n 3 /etc/agent_software.yaml

# Nothing of the test is left in the image: a Docker build keeps every byte a layer
# wrote, and Apptainer's %test runs after the filesystem is sealed, so only one of the
# two would otherwise carry these.
find /tmp/denytest /tmp/skilltest /tmp/wttest.out -type f -delete
rmdir /tmp/denytest/tests /tmp/denytest /tmp/skilltest/tests /tmp/skilltest
echo "image checks passed"
