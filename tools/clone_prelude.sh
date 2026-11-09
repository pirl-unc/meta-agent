#!/usr/bin/env bash
# Shared by every agent's run script: take a session slot, and turn a primary's
# bind list into a reader's.
#
# A run script builds its bind list as it always has, then sources this file and
# calls two functions:
#
#     clone_claim  "$SETUP_DIR" "$SETUP_DIR/claude_home" Hess-PM   # sets CLONE_* below
#     clone_binds  BINDS                                           # rewrites the array
#
# A session signs in from the Claude home it starts in, which is the slot's own.
# `clone_binds` says which home that is and warns when it holds no login, because a
# session that comes up at a sign-in screen reaches nobody (D-292). It also refuses a
# bind the image's guard would refuse, so a launch that cannot start says so before the
# container runs rather than after (`clone_check_binds`).
#
# The third argument is the agent's short name, which the session is called by: the
# Slurm job becomes `hess-pm-2-job` and the name on the phone `Hess-PM-Bill-job`.
#
# `clone_claim` asks tools/clones.py which slot is free. The first session of an
# agent is the primary and keeps the write access it has always had. Every later
# session is a reader: the same bind list with every `rw` turned to `ro`, minus
# any bind to a destination a writable exception takes, plus the exceptions, so
# it can read everything and change nothing except what it queues.
#
# The three exceptions, and why each is there:
#   * its own workspace, inside its slot folder, which is where it drafts and
#     which the image's guard requires to be writable;
#   * its own Claude home, so two sessions never write one;
#   * every agent's inbox, which is the one door: it queues work and starts
#     nothing, because the job spool stays read-only.
#
# Exercised against stub commands only. Nothing here starts a container, so the
# shape of an Apptainer bind argument is what it pins, not that one mounts.

CLONES_PY="${CLONES_PY:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/clones.py}"

# The pid recorded is the run script's own (`$$`), which lives as long as the
# session does, and the Slurm job id when there is one. With the short name, which
# the queue calls this session by, they are how the next launch reads from the queue
# whether this session is still running; how long it has been quiet is never asked
# (D-285, D-289).
clone_claim() {           # <setup dir> <the agent's own claude_home> [short name]
    local setup="$1" home="$2" out
    CLONE_SETUP="$setup"; export CLONE_SETUP
    CLONE_SHORT="${3:-}"; export CLONE_SHORT
    out="$(python3 "$CLONES_PY" claim "$setup" --home "$home"              --pid "$$" --job-id "${SLURM_JOB_ID:-}"              ${CLONE_SHORT:+--short "$CLONE_SHORT"}              ${CLONE_THEME:+--theme "$CLONE_THEME"})" || return 1
    eval "$out"
    export CLONE_NAME CLONE_SLOT CLONE_ROLE CLONE_HOME CLONE_WORKSPACE CLONE_INBOX
    if [ "$CLONE_ROLE" = primary ]; then
        echo "slot: $CLONE_NAME, the primary; this session writes as it always has"
    else
        echo "slot: $CLONE_NAME, a reader; it writes only its own workspace and the inboxes"
    fi
    clone_rename_job
}

# What this session is called in the Slurm queue: the agent's short name, the slot's
# number, and `-job` when it was submitted as one, so `hess-pm-2-job` is the second
# session of the Hess project manager on a compute node and `hess-pm-1` is the first in
# a terminal. The number rather than the slot's own name, because `squeue` shows the
# name in a narrow column and the number is what says how many are open. The queue used
# to show the agent's registry key, `project_manager_Hess_DH82_Neoantigen_2026`, which
# says neither which session it is nor which project without reading to the end (the
# user, 2026-10-18).
clone_job_name() {
    # Nothing in a job's name says how the session was started: the partition says that,
    # interactive or not, and the name is the analysis, the agent type and the clone
    # number alone (the user, 2026-10-29). The phone list has no partition column, so
    # `clone_rc` keeps that suffix.
    printf '%s-%s' "$CLONE_SHORT" "$CLONE_SLOT" | tr 'A-Z' 'a-z'
}

# Tell Slurm that name, once the slot is known. The name a job was submitted under is a
# guess: the slot is claimed when the session starts, and a session opened in between
# takes it, so this is the only point where the slot is certain. Skipped where there is
# no job to rename and where `scontrol` is not installed, which is every terminal
# session on a login node, and never fatal: a session that runs under the wrong name is
# worth less than a session that does not start.
clone_rename_job() {
    [ -n "${SLURM_JOB_ID:-}" ] || return 0
    [ -n "${CLONE_SHORT:-}" ] || return 0
    command -v scontrol >/dev/null 2>&1 || return 0
    local n; n="$(clone_job_name)"
    if scontrol update "JobId=$SLURM_JOB_ID" "JobName=$n" >/dev/null 2>&1; then
        echo "slurm job $SLURM_JOB_ID is now called $n"
    else
        echo "note: slurm would not rename job $SLURM_JOB_ID to $n; it keeps the name it was given" >&2
    fi
}

# The name this session answers to when it is driven from a phone: what the run script
# calls the agent, with the slot appended, for every session including the primary. Two
# live sessions of one agent used to come up under one name, so the list on the phone
# could not say which was which. Where a project has more than one agent, the run script
# passes the project and the part: `Hess-PM-Bob` and `Hess-Analyst-Bob`, the user's own
# form (2026-10-17).
clone_rc() {              # [the agent's short name; the one given to clone_claim by default]
    # CLONE_RC_SUFFIX says how this session was started when that is worth seeing on
    # the phone: a session submitted as a job sets `job`, so `Meta-Bob-job` is a
    # compute node and `Meta-Bob` is a terminal somebody is sitting at.
    # AGENT_MACHINE leads the name where the machine has one, because an agent that
    # runs on every machine has a session in that list from each of them.
    printf '%s%s-%s%s' "${AGENT_MACHINE:+$AGENT_MACHINE-}" \
        "${1:-$CLONE_SHORT}" "${CLONE_NAME:-primary}" \
        "${CLONE_RC_SUFFIX:+-$CLONE_RC_SUFFIX}"
}

# The destination of a bind argument, which is the second field of
# `source:destination[:mode]`, or the source itself when there is only one.
clone_dest() { local s="${1#*:}"; printf '%s' "${s%%:*}"; }

# The image's guard refuses to start when a directory is bound read-write and
# does not hold .allow_agent_work, so an inbox a reader may post into carries
# one. The run script checks its own writable binds before starting; these are
# added here, so they are marked here (2026-10-17).
clone_allow() {
    local d="$1"
    [ -f "$d/.allow_agent_work" ] && return 0
    touch "$d/.allow_agent_work" 2>/dev/null \
        || { echo "note: cannot mark $d as writable work; the guard will refuse it" >&2
             return 0; }
    echo "marked writable for a reader: $d/.allow_agent_work"
}

# Every path a reader may write. INBOX_ROOTS is set by the run script to the
# agent folders whose inboxes this reader may post into.
clone_writable() {
    local -n _out="$1"
    _out=("--bind" "$CLONE_WORKSPACE:/workspace:rw"
          "--bind" "$CLONE_HOME:/claude_home:rw")
    local d i seen=" "
    for d in "${INBOX_ROOTS[@]}"; do
        for i in comms meta_comms; do
            [ -d "$d/$i/inbox" ] || continue
            # A run script may reach one root two ways: a project manager names the
            # analysis agent's workspace outright and again through its table of
            # inboxes. Binding it twice would have Apptainer refuse the second and
            # warn, for no gain (2026-10-17).
            case "$seen" in *" $d/$i/inbox "*) continue ;; esac
            seen+="$d/$i/inbox "
            clone_allow "$d/$i/inbox"
            _out+=("--bind" "$d/$i/inbox:$d/$i/inbox:rw")
        done
    done
    # A bind this agent's own run script wants writable for a reader as well as for
    # the primary, named before `clone_binds` runs. It goes through here rather than
    # being appended afterwards, so the reader's rule file names it: a writable bind
    # added after the list was written is one the reader never learns it may write,
    # and a reader that believes a path read-only queues work the primary did not
    # need to do. `CLONE_EXTRA_NOTE` says what it is, in the reader's own words.
    if [ "${CLONE_EXTRA_BINDS+set}" = set ] && [ ${#CLONE_EXTRA_BINDS[@]} -gt 0 ]; then
        _out+=("${CLONE_EXTRA_BINDS[@]}")
    fi
    # A run script sets `set -e`, and the loop's status is its last test: an
    # agent folder without an inbox would end this function at status 1 and take
    # the whole launch with it.
    return 0
}

# Which login a session uses, and whether it has one at all.
#
# The Claude home it starts in, which is the slot's own: every session this launcher
# starts is remote-controlled, and Claude Code opens Remote Control only for a
# browser sign-in. "Long-lived tokens (from `claude setup-token` or
# CLAUDE_CODE_OAUTH_TOKEN) are limited to inference-only for security reasons" is the
# client's own refusal, so no token can sign a session in here whatever it is bound
# or exported as (D-292).
#
# No credentials file is bound into a session, read-write or read-only (D-312). A
# read-write file bind is refused by the image guard, which is how one commit stopped
# every session of every agent from starting, twice on 2026-10-19; a read-only one
# cannot take the refreshed token Claude Code writes about six hours in, so the
# session loses its login in the middle. Nothing is bound and nothing is exported:
# a slot is signed in once, with `claude auth login` inside it, and keeps that login.
#
# The long-lived token at `<agent_resources>/login/oauth_token` is for a session that
# is not remote-controlled, and this launcher starts none. A launcher that wants one
# exports APPTAINERENV_CLAUDE_CODE_OAUTH_TOKEN itself and says in that line why that
# session is not one the user will pick up.

clone_login_check() {
    local at="$CLONE_HOME/.claude/.credentials.json"
    # The empty placeholder the withdrawn shared bind needed as a mount point, which
    # nothing is mounted on now. Left in place it is the login this session would read.
    if [ -f "$at" ] && [ "$(tr -d '[:space:]' < "$at")" = "{}" ]; then
        rm -f "$at"
    fi
    if [ -s "$at" ]; then
        echo "login: this session's own Claude home, $CLONE_HOME"
    else
        echo "note: $CLONE_HOME has no login, so this session will come up at a sign-in screen and reach nobody; sign it in once with \`claude auth login\` inside it" >&2
    fi
    return 0
}

# Turn the primary's bind list into a reader's: everything read-only except the
# destinations the writable exceptions take, which are dropped, and then the
# exceptions. Apptainer refuses a second mount at a destination it already has
# and keeps the first, so a writable bind laid over a read-only one of the same
# destination never applied: /workspace and /claude_home stayed read-only, the
# guard warned that state would not persist and then refused to start because
# the working tree was not writable (2026-10-17).
# What the reader's own rule file says it may write, taken from the binds that
# were actually made. `clone_setup.py` writes the rule file before this runs and
# leaves a marker line for the list; it cannot compute the list itself, because
# which inboxes a reader may post into is the run script's choice. A reader was
# told its primary's inbox was at `/meta_agent/comms/inbox/`, which is inside a
# read-only mount and under a folder name this agent no longer uses, so it
# believed it could not reach the primary at all (a reader session, 2026-10-17).
clone_note_writable() {   # <name of the writable-bind array>
    local -n _ex="$1"
    local f="$CLONE_WORKSPACE/CLAUDE.md"
    [ -f "$f" ] || return 0
    local i dest list="" what
    for ((i = 0; i < ${#_ex[@]}; i++)); do
        [ "${_ex[i]}" = "--bind" ] || continue
        dest="$(clone_dest "${_ex[i + 1]}")"
        case "$dest" in
            /workspace)   what="this session's own workspace, where it drafts" ;;
            /claude_home) what="this session's own state; the primary's is untouched" ;;
            "$CLONE_SETUP"/*)
                what="the inbox of this agent's primary session" ;;
            */inbox)
                what="the inbox of the agent in ${dest%/*/inbox}" ;;
            *)            what="${CLONE_EXTRA_NOTE:-writable}" ;;
        esac
        list+="* \`$dest\` : $what"$'\n'
    done
    [ -n "$list" ] || return 0
    # The marker is one line, so replacing it is one rule and the two files
    # agree on nothing but that line.
    CLONE_LIST="$list" awk '
        /^<!-- clone-writable/ { printf "%s", ENVIRON["CLONE_LIST"]; next }
        { print }
    ' "$f" > "$f.next" && mv "$f.next" "$f"
}

# Every bind the image's guard will refuse, said here rather than inside the container.
# The guard refuses a file bound read-write, because a file cannot carry the
# `.allow_agent_work` marker a writable bind needs, and it refuses it after the
# allocation is taken and the slot is claimed: "AGENT REFUSED TO START:
# /claude_home/.claude/.credentials.json is a file bound read-write; bind it read-only."
# That is how every session of every agent was stopped twice on 2026-10-19, once by a
# launcher and once by the host program (D-291, D-312). A launch that cannot start is
# refused before apptainer runs, with the bind named and the slot given back.
clone_check_binds() {     # <name of the bind array>
    local -n _cb="$1"
    local i spec src mode bad=0
    for ((i = 0; i < ${#_cb[@]}; i++)); do
        [ "${_cb[i]}" = "--bind" ] || continue
        spec="${_cb[i + 1]}"
        mode="${spec##*:}"
        [ "$mode" = rw ] || continue
        src="${spec%%:*}"
        [ -f "$src" ] || continue
        echo "this launch would be refused by the image's guard: $src is a file bound read-write, and a file cannot carry .allow_agent_work. Bind the directory it is in, or bind the file read-only." >&2
        bad=1
    done
    [ "$bad" = 0 ] || {
        python3 "$CLONES_PY" release "$CLONE_SETUP" "$CLONE_NAME" >/dev/null 2>&1 || true
        echo "nothing started, and slot $CLONE_NAME is free again" >&2
        return 1
    }
    return 0
}

clone_binds() {           # <name of the bind array to rewrite>
    local -n _binds="$1"
    clone_login_check
    if [ "$CLONE_ROLE" = primary ]; then
        clone_check_binds _binds
        return $?
    fi
    local extra=()
    clone_writable extra
    local i taken=" "
    for ((i = 0; i < ${#extra[@]}; i++)); do
        [ "${extra[i]}" = "--bind" ] || continue
        taken+="$(clone_dest "${extra[i + 1]}") "
    done
    local out=() spec d t nested
    for ((i = 0; i < ${#_binds[@]}; i++)); do
        if [ "${_binds[i]}" = "--bind" ]; then
            spec="${_binds[i + 1]}"
            # `i=$((i + 1))`, never `((i++))`: the arithmetic form takes the
            # value of the expression as its status, so skipping past the first
            # bind, where i is 0, returned 1 and `set -e` ended the launch with
            # nothing printed (a reader session of this agent, 2026-10-17).
            i=$((i + 1))
            d="$(clone_dest "$spec")"
            case "$taken" in *" $d "*) continue ;; esac
            # And any bind nested inside one of those destinations: an analysis
            # agent binds `workspace/audit` read-only under its own workspace,
            # and laying that inside a reader's small drafting workspace puts
            # the primary's content where the reader writes (2026-10-17).
            nested=0
            for t in $taken; do
                case "$d/" in "$t"/*) nested=1; break ;; esac
            done
            [ "$nested" = 0 ] || continue
            out+=("--bind" "${spec/%:rw/:ro}")
        else
            out+=("${_binds[i]}")
        fi
    done
    _binds=("${out[@]}" "${extra[@]}")
    clone_note_writable extra
    clone_check_binds _binds
}
