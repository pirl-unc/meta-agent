#!/usr/bin/env bash
# The agent layer shared by every image: command-line tools, Claude Code from
# Anthropic's release service, presentation and diagram tooling, the
# mount guard, and the image's identity file. Run from %post as
#   bash /opt/agent/agent_layer.sh <image name>
# The image name (agent_base or agent_r) and /opt/agent/VERSION become
# /etc/agent_image.yaml, which the guard compares with a project's lock.
set -eu

image_name="${1:?image name (agent_base or agent_r)}"
image_version="$(tr -d '[:space:]' < /opt/agent/VERSION)"

export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y --no-install-recommends \
    bash \
    ca-certificates \
    coreutils \
    curl \
    file \
    fontconfig \
    fonts-dejavu \
    fonts-liberation2 \
    fonts-noto-core \
    fonts-noto-cjk \
    ghostscript \
    git \
    gnupg \
    graphviz \
    jq \
    less \
    libreoffice-impress \
    nodejs \
    npm \
    poppler-utils \
    procps \
    python3 \
    python3-pip \
    python3-venv \
    python3-yaml \
    python3-jsonschema \
    ripgrep \
    sqlite3 \
    tree \
    unzip \
    util-linux \
    wget

# Claude Code from Anthropic's signed stable APT repository.
install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://downloads.claude.ai/keys/claude-code.asc \
    -o /etc/apt/keyrings/claude-code.asc

fingerprint="$(
    gpg --batch --with-colons --show-keys /etc/apt/keyrings/claude-code.asc \
    | awk -F: '$1 == "fpr" {print $10; exit}'
)"
expected_fingerprint="31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE"
if [ "$fingerprint" != "$expected_fingerprint" ]; then
    echo "ERROR: Claude Code signing-key fingerprint does not match." >&2
    echo "Expected: $expected_fingerprint" >&2
    echo "Received: $fingerprint" >&2
    exit 1
fi
echo "deb [signed-by=/etc/apt/keyrings/claude-code.asc] https://downloads.claude.ai/claude-code/apt/stable stable main" \
    > /etc/apt/sources.list.d/claude-code.list
apt-get update
apt-get install -y --no-install-recommends claude-code

# The signed channel above stays the way Claude Code is installed, and it wins
# whenever it is current. It does run behind the release: on 2026-09-25 it
# served 2.1.274 when 2.1.280 was the lowest version the API would accept for
# Claude Opus 5.5, so no agent could run the current model and no rebuild could
# fix it. When the signed channel is below the floor, download the release
# binary as well, verified against that release's own manifest checksum, into
# /usr/local/bin, which comes before /usr/bin in PATH, so the newer CLI is the
# one an agent runs. It is the native binary rather than the npm package
# because npm's needs Node 22 and the R base image carries Node 12, which
# failed the v0.1.8 agent_r build; installing a newer Node would change the
# software record, and the harness must not (D-100). The harness is not part of
# any artifact's reproducibility identity, so it may move like this; the
# software layer, which is that identity, stays pinned exactly as before.
claude_code_floor="2.1.280"
claude_code_source="apt"
claude_code_version="$(claude --version | awk '{print $1}')"

below_floor() {
    [ "$(printf '%s\n%s\n' "$claude_code_floor" "$1" | sort -V | head -n 1)" != "$claude_code_floor" ]
}

if below_floor "$claude_code_version"; then
    echo "Claude Code ${claude_code_version} from the signed channel is below the floor ${claude_code_floor}; adding the release binary."
    releases="https://downloads.claude.ai/claude-code-releases"

    release_version="$(curl -fsSL "${releases}/latest")"
    case "$release_version" in
        [0-9]*.[0-9]*.[0-9]*) ;;
        *)
            echo "ERROR: unexpected version from ${releases}/latest: ${release_version}" >&2
            exit 1
            ;;
    esac

    case "$(uname -m)" in
        x86_64)  release_platform="linux-x64" ;;
        aarch64) release_platform="linux-arm64" ;;
        *)
            echo "ERROR: Anthropic publishes no Claude Code build for $(uname -m)." >&2
            exit 1
            ;;
    esac

    release_checksum="$(
        curl -fsSL "${releases}/${release_version}/manifest.json" \
        | jq -r --arg p "$release_platform" '.platforms[$p].checksum // empty'
    )"
    case "$release_checksum" in
        [0-9a-f][0-9a-f]*) ;;
        *)
            echo "ERROR: ${release_platform} carries no checksum in the manifest for ${release_version}." >&2
            exit 1
            ;;
    esac

    curl -fsSL -o /usr/local/bin/claude \
        "${releases}/${release_version}/${release_platform}/claude"
    echo "${release_checksum}  /usr/local/bin/claude" | sha256sum -c - \
        || { echo "ERROR: the Claude Code binary does not match the release manifest." >&2; exit 1; }
    chmod 0755 /usr/local/bin/claude

    claude_code_source="release/${release_platform}"
    claude_code_version="$(claude --version | awk '{print $1}')"
fi

# The API refuses a model the CLI is too old to know, and it refuses it at run
# time, inside an agent's session, where the failure costs a job. Fail the
# build here instead.
if below_floor "$claude_code_version"; then
    echo "ERROR: Claude Code ${claude_code_version} is older than the floor ${claude_code_floor}." >&2
    exit 1
fi
claude --version

# Codex CLI, the second harness. The story writer is run by it and not by Claude
# Code, so one image carries both rather than a second image carrying one.
#
# It comes from npm at an exact version, as the node packages below do: the Rust
# binary ships as a platform package of that same release and npm takes the one
# this architecture needs, which is how one recipe serves an arm64 Mac and an
# x86_64 cluster node. The package declares node >= 16 and the R base image
# carries Node 12, where installing a newer Node would move the software record
# and the harness must not (D-100). So the install is skipped where Node is too
# old and the identity file then names no Codex: an image without it starts no
# Codex session, rather than failing to build for an agent it never runs.
#
# Nothing of the Claude Code block above applies to it. The managed settings and
# the deny hook are read by Claude Code alone, so a Codex session keeps the
# binds and the mirror and not the second of the three boundaries
# (ARC-PI13 to ARC-PI18); what a Codex session may write is the bind list its
# run gives it, and `--sandbox workspace-write` inside that.
codex_version="0.169.0"
codex_source="none"
codex_installed=""
node_major="$(node --version 2>/dev/null | sed 's/^v//; s/\..*//')"
if [ -n "$node_major" ] && [ "$node_major" -ge 16 ]; then
    npm install -g "@openai/codex@${codex_version}"
    codex_installed="$(codex --version | awk '{print $NF}')"
    if [ "$codex_installed" != "$codex_version" ]; then
        echo "ERROR: Codex ${codex_installed} was installed where ${codex_version} is pinned." >&2
        exit 1
    fi
    codex_source="npm"
    codex --version
else
    echo "Codex is not installed: node ${node_major:-none} is below the 16 its package requires."
fi

# Presentation and diagram tooling: PptxGenJS writes decks, python-pptx and
# LibreOffice render and check them, Graphviz draws architecture diagrams.
#
# Both sets come from a file of exact versions, never from a list of names: a
# name takes whatever the index serves on the day of the build, and images 0.1.11
# moved both images' software records while adding no package, by one patch
# release of npm sharp (D-159). The record is the reproducibility identity, so a
# rebuild that cannot reproduce it fails here rather than silently recording
# something else. The files are pins/node_package.json and
# pins/<image>.requirements.txt, shipped by each definition's %files.
mkdir -p /opt/agent/node
cp /opt/agent/node_package.json /opt/agent/node/package.json
cd /opt/agent/node
npm install --omit=dev
cd /

python3 -m venv /opt/agent/venv
/opt/agent/venv/bin/pip install --no-cache-dir -r /opt/agent/requirements.txt

# What the record will name must be what the definition pinned. The Python side
# is an exact comparison, because requirements.txt holds the whole freeze and not
# only the packages asked for by name. The Node side compares every package of
# the installed top level, because `npm ls --depth=0` is what the record reads
# and it reports a hoisted transitive package as well as a direct one.
/opt/agent/venv/bin/pip freeze --all | LC_ALL=C sort > /tmp/freeze.txt
grep -v '^[[:space:]]*#' /opt/agent/requirements.txt | sed '/^[[:space:]]*$/d' \
    | LC_ALL=C sort > /tmp/pinned.txt
if ! diff -u /tmp/pinned.txt /tmp/freeze.txt; then
    echo "ERROR: the venv does not hold what requirements.txt pins (- pinned, + installed)." >&2
    exit 1
fi
rm -f /tmp/freeze.txt /tmp/pinned.txt
python3 - <<'CHECK_NODE_PINS'
import json, subprocess, sys
declared = json.load(open("/opt/agent/node/package.json"))
pinned = dict(declared.get("dependencies") or {})
pinned.update(declared.get("overrides") or {})
# `npm ls` exits non-zero while any hoisted package is extraneous, which every
# transitive one here is, so its exit status is not the test. Its tree is.
listed = subprocess.run(["npm", "ls", "--prefix", "/opt/agent/node", "--depth=0", "--json"],
                        capture_output=True, text=True).stdout
if not listed.strip():
    sys.exit("ERROR: npm ls printed no tree, so what was installed cannot be checked.")
wrong = []
for name, info in (json.loads(listed).get("dependencies") or {}).items():
    installed = info.get("version")
    if pinned.get(name) != installed:
        wrong.append(f"{name} {installed or 'no version'} installed,"
                     f" package.json says {pinned.get(name) or 'nothing'}")
if wrong:
    sys.exit("ERROR: the node packages the record will name are not pinned: " + "; ".join(wrong))
CHECK_NODE_PINS

# Mount points, intentionally empty in the image. Which of them a run binds
# depends on the agent's role; the guard checks whichever are present.
mkdir -p /workspace /claude_home /project /data /contract /skills \
    /managed/agent_resources

# Identity, read by the guard and recorded in artifact provenance.
# The harness layer's identity. This file already carries a build time, so it is
# not checksum-stable and is not what any lock or manifest pins: the software
# record (/etc/agent_software.yaml) is, and Claude Code is deliberately absent
# from it, because the harness writes the scripts and does not compute the
# results. Recording the CLI here says which harness built an image without
# making a CLI update look like a change of reproducibility identity. Which
# model an agent actually ran on is a runtime fact and is recorded per session
# by the job broker, not here (D-99).
cat > /etc/agent_image.yaml <<EOY
name: ${image_name}
version: "${image_version}"
built_at: "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
claude_code: "${claude_code_version}"
claude_code_source: "${claude_code_source}"
claude_code_package: "$(dpkg-query -W -f='${Version}' claude-code 2>/dev/null)"
codex_cli: "${codex_installed}"
codex_cli_source: "${codex_source}"
EOY

install -m 0755 /opt/agent/agent_guard.sh /usr/local/bin/agent-guard

# The write boundary inside the container: deny rules and a blocking hook that
# Claude Code applies in every permission mode, from a file no agent can edit.
install -m 0755 /opt/agent/agent_deny_hook.sh /usr/local/bin/agent-deny-hook
install -m 0755 /opt/agent/agent_skill_guard.py /usr/local/bin/agent-skill-guard
install -d -m 0755 /etc/claude-code
install -m 0644 /opt/agent/managed-settings.json /etc/claude-code/managed-settings.json
# Managed instructions: only the user, the rule files and the inbox instruct an agent
# (ARC-PI25 to ARC-PI27). Claude Code loads this file in every session.
install -m 0644 /opt/agent/managed-claude.md /etc/claude-code/CLAUDE.md

apt-get clean
rm -rf /var/lib/apt/lists/* /root/.cache
