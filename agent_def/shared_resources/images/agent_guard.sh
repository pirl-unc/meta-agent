#!/usr/bin/env bash
# Startup guard shared by every agent image. Its one job is the write boundary:
# an agent may write only into directories that carry the sentinel file
# .allow_agent_work. Every writable bind mount must carry it, or the container
# refuses to start. Nothing else stops the agent. Everything else the guard
# knows how to check (versions against the lock, skill links, expected files)
# is reported as a warning, on stderr and in /claude_home/agent_guard_warnings.txt,
# and the agent starts so that it can help fix the problem.
#
# The guard has no notion of roles. The run command decides what is bound, and
# the binds, not this script, are the boundary. A new agent needs no rebuild.
#
#   agent-guard [--check] [claude arguments...]
#   agent-guard --exec PROGRAM [ARGUMENTS...]
#
# With no arguments and pending files in <working tree>/comms/inbox/, or in the older
# meta_comms/inbox/, Claude starts with a prompt that tells it to do them (the
# SessionStart hook has printed them).
#
# --check runs the checks, prints the result, and exits without starting Claude
# (0 when the agent would start, 64 when it would refuse).
#
# --exec runs the same checks and then runs PROGRAM with its arguments instead of
# Claude: the job system starts every batch job this way (`apptainer run IMAGE --exec
# ...`), so the write boundary is checked on a job as on a session (D-103).
set -euo pipefail

check_only=0
exec_mode=0
if [[ "${1:-}" == "--check" ]]; then
    check_only=1
    shift
elif [[ "${1:-}" == "--exec" ]]; then
    exec_mode=1
    shift
    (( $# )) || { echo "agent-guard: --exec needs a program to run" >&2; exit 64; }
fi

# The agent's own working tree. Every agent binds it at /workspace; an agent whose
# folder sits inside the project it works on, one folder per agent, binds it at that
# folder and the run command says which with --env AGENT_WORKDIR=/project/<agent>.
# Everything below that is about the agent's own tree reads this, so one image serves
# both bind patterns.
WORKDIR="${AGENT_WORKDIR:-/workspace}"

refusals=()
warnings=()
refuse() { refusals+=("$1"); }
warn()   { warnings+=("$1"); }

vfs_has()
{
    case ",$1," in
        *,"$2",*) return 0 ;;
        *) return 1 ;;
    esac
}

lock_value()
{
    python3 - "$1" "$2" <<'PY'
import sys, yaml
doc = yaml.safe_load(open(sys.argv[1])) or {}
node = doc
for key in sys.argv[2].split("."):
    node = node.get(key) if isinstance(node, dict) else None
    if node is None:
        break
print("" if node is None else node)
PY
}

# ---------------------------------------------------------------------------
# The boundary. Every mount that the run command bound (everything except the
# container's own root, /dev, /proc, /sys, /tmp, /var/tmp, /etc and /run) is
# either read-only, and then the agent cannot write there, or read-write, and
# then it must carry .allow_agent_work. /claude_home is Claude Code's own
# state, owned by the run command, and is exempt. A writable file bind cannot
# carry the sentinel, so it is refused unless the run command lists it by name in
# AGENT_WRITABLE_FILES (container paths, colon-separated): the listing is the
# run command's grant, and a file it does not list is refused as before.
# ---------------------------------------------------------------------------
container_own()
{
    case "$1" in
        /|/dev|/dev/*|/proc|/proc/*|/sys|/sys/*|/tmp|/tmp/*|/var/tmp|/var/tmp/*|/etc/*|/run|/run/*) return 0 ;;
        *) return 1 ;;
    esac
}

writable_file_listed()
{
    case ":${AGENT_WRITABLE_FILES:-}:" in
        *:"$1":*) return 0 ;;
        *) return 1 ;;
    esac
}

while read -r target opts; do
    [[ -n "$target" ]] || continue
    container_own "$target" && continue
    [[ "$target" == /claude_home ]] && continue
    [[ "$target" == /claude_home/.claude/.credentials.json ]] && continue
    vfs_has "$opts" ro && continue
    if [[ -d "$target" ]]; then
        [[ -f "$target/.allow_agent_work" ]] \
            || refuse "$target is bound read-write and does not contain .allow_agent_work."
    elif [[ -f "$target" ]] && writable_file_listed "$target"; then
        :
    else
        refuse "$target is a file bound read-write; bind it read-only, or list it in AGENT_WRITABLE_FILES."
    fi
done < <(findmnt -rn -o TARGET,VFS-OPTIONS | sort -u)

# The agent's own working tree is the one bind that must exist.
if ! mountpoint -q "$WORKDIR"; then
    refuse "$WORKDIR is not a mount point."
elif ! { vfs_has "$(findmnt -T "$WORKDIR" -n -o VFS-OPTIONS)" rw && [[ -w "$WORKDIR" ]]; }; then
    refuse "$WORKDIR must be mounted read-write."
fi

# ---------------------------------------------------------------------------
# Warnings. None of these stops the agent.
# ---------------------------------------------------------------------------
[[ -f "$WORKDIR/CLAUDE.md" ]] \
    || warn "$WORKDIR does not contain CLAUDE.md; the agent has no specification."

if ! mountpoint -q /claude_home; then
    warn "/claude_home is not a mount point; Claude Code's state will not persist."
elif ! [[ -w /claude_home ]]; then
    warn "/claude_home is not writable; Claude Code's state will not persist."
fi

if mountpoint -q /contract && ! [[ -r /contract/VERSION ]]; then
    warn "/contract does not contain a readable VERSION file; is it a versioned worktree?"
fi

# The skills collection is one live checkout, not pinned; /skills has no VERSION.
if mountpoint -q /skills && ! [[ -d /skills/core ]]; then
    warn "/skills does not contain core/; is the skills collection mounted there?"
fi

if mountpoint -q /project; then
    [[ -r /project/contract.lock.yaml ]] \
        || warn "/project does not contain a readable contract.lock.yaml."
    case "$WORKDIR" in
        /project/*) : ;;   # one folder per agent: this agent's folder is inside the project
        /reader) : ;;      # a reader session: its own workspace, with the project read-only
        *) [[ -d /project/workspace ]] \
               || warn "/project does not contain workspace/." ;;
    esac
fi

# The project's lock: at /project/contract.lock.yaml for an evaluator, or
# bound alone at /contract.lock.yaml for the analysis agent. When present, this
# image should be the one it pins. The contract mount is not compared with it: a
# lock pins no contract, and the release bound at /contract is the newest one.
lock=""
[[ -r /contract.lock.yaml ]] && lock=/contract.lock.yaml
[[ -z "$lock" && -r /project/contract.lock.yaml ]] && lock=/project/contract.lock.yaml
if [[ -n "$lock" ]]; then
    lock_image="$(lock_value "$lock" image.name)"
    this_image="$(lock_value /etc/agent_image.yaml name)"
    if [[ -n "$lock_image" && "$lock_image" == "$this_image" ]]; then
        want="$(lock_value "$lock" image.version | sed 's/^v//')"
        have="$(lock_value /etc/agent_image.yaml version | sed 's/^v//')"
        [[ "$want" == "$have" ]] \
            || warn "this image is $this_image $have but $lock pins $want."
    fi
fi

# Installed skill links that do not resolve: the collection is not mounted, is
# mounted at another path, or no longer has that skill.
shopt -s nullglob
for skill in "$WORKDIR"/.claude/skills/*; do
    [[ -e "$skill" ]] && continue
    warn "$skill -> $(readlink "$skill" 2>/dev/null) does not resolve; the skills collection is not mounted there or no longer has that skill."
done
shopt -u nullglob

# ---------------------------------------------------------------------------
# Report, then start or refuse.
# ---------------------------------------------------------------------------
warning_file=/claude_home/agent_guard_warnings.txt
if (( ${#warnings[@]} )); then
    for w in "${warnings[@]}"; do
        echo "AGENT WARNING: $w" >&2
    done
    if [[ -w /claude_home ]]; then
        printf '%s\n' "${warnings[@]}" > "$warning_file" 2>/dev/null || true
        echo "AGENT WARNING: ${#warnings[@]} warning(s), also written to $warning_file; the agent starts anyway." >&2
    fi
elif [[ -w /claude_home ]]; then
    rm -f "$warning_file"
fi

if (( ${#refusals[@]} )); then
    for r in "${refusals[@]}"; do
        echo "AGENT REFUSED TO START: $r" >&2
    done
    exit 64
fi

if (( check_only )); then
    echo "agent-guard: the agent would start (${#warnings[@]} warning(s))."
    exit 0
fi

cd "$WORKDIR"

if (( exec_mode )); then
    exec "$@"
fi

# A session inside a session. This script is the container's runscript, so an
# apptainer verb typed inside the container, `/singularity exec IMAGE COMMAND`,
# arrives here as Claude's first prompt and starts a second session. Its reply comes
# back as the output of that command: text that reads as the agent's own report,
# inside tool output, and able to ask for anything. The marker below is exported into
# the session's own environment, so every process descended from it carries it and
# every such start is refused. --check and --exec still work, because neither starts a
# session.
if [[ -n "${AGENT_SESSION:-}" ]]; then
    echo "agent-guard: a session is already running in this container, so starting another is refused." >&2
    echo "  Its reply would come back as this command's output and read as your own report." >&2
    echo "  apptainer's verbs (exec, run, shell) belong outside a container; inside one, run the" >&2
    echo "  program directly, or use --exec PROGRAM to run it through this guard." >&2
    exit 64
fi
export AGENT_SESSION=1

# Claude Code waits for a first prompt before it does anything, so an inbox that
# the SessionStart hook prints into the context is not acted on until the user
# types something. When instructions are pending and the run command passed no
# arguments, start with a prompt that consumes them.
# The channel folder is comms/, and was meta_comms/ until the agents moved one at a
# time, so both names are read, newest first.
if (( $# == 0 )); then
    for inbox in "$WORKDIR"/comms/inbox "$WORKDIR"/meta_comms/inbox; do
        ls "$inbox"/*.md >/dev/null 2>&1 || continue
        set -- "Do the pending Meta-Agent inbox items printed above, those marked before-other-work first; then report what you did."
        break
    done
fi
exec claude "$@"
