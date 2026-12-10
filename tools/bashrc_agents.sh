# Starting an agent from the login node, for ~/.bashrc.
#
#   . /vast/som/bgvincentlab/users/dbortone/agent_work/meta/tools/bashrc_agents.sh
#
# The leading dot is the whole of it: this file defines shell functions, and running it
# with `bash` defines them in a shell that exits at once.
#
# Every agent of every project runs in the one-folder-per-agent tree. The names are read
# from the projects' own registries each time this file is sourced, so no name here can
# fall behind what exists and a new agent in a registry has its two names at your next
# login. `agent-list` prints them.
#
# Two ways to start each agent.
#
# The plain name starts it here, in tmux with its own interactive allocation, through the
# tree's launcher. It exists for the agents a person sits with: the analysis agent, the
# project manager, the RAFT run designer, the presenter, Loki and Heimdall. An audit
# computes for hours and answers nobody, so each audit and the review has the `-job` name
# alone (the user, 2026-10-29).
#
# A plain name typed inside a tmux window takes that window over: the session is renamed
# for the agent and the allocation replaces the shell, so no session has to be killed
# first. A session still holding an allocation of its own name is left alone.
#
# The `-job` name asks the broker instead: no allocation of yours and no tmux. For the
# agents a person drives it comes up on a compute node waiting for you, under the name it
# answers to on the phone; an audit does its inbox and stops. Every agent of a project
# the job system holds entries for has a `-job` name. A project being stood up has none,
# and its agents have the plain name alone until it is registered, because a request the
# broker cannot place is a name that fails wherever it is typed.
#
# Arguments go to start_agent.sh, not to claude: --dry-run prints the commands and starts
# nothing, --cpus N and --sign-in for an interactive start, --time HH:MM:SS for a job.
# Typed after launch_agent.py itself, --sign-in reaches claude, which refuses it.
# Heimdall scores one adversarial run, so both its names take `--run <run id>`: the job
# name turns that into the two keys a request needs, the run's own folder and the home
# inside it.
#
# What is still in the older layout, and is reached with `agent-run` and `agent-job`
# rather than a name of its own: the gamer, the RAFT assistant, and Loki and Heimdall in
# their own setups. `list-agents` prints every name the job system knows. The Meta-Agent
# is in the tree and has both of its names, at the end of this file.

# This file defines shell functions, so it has to be sourced in the shell that will
# type the names. `bash bashrc_agents.sh` defines them in a shell of its own that exits
# a line later, printing nothing and leaving nothing behind, which reads as a file that
# did its job.
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
    echo "bashrc_agents.sh is sourced, not run: run this way it defines the agent names in" >&2
    echo "a shell that exits immediately and leaves your own shell without them." >&2
    echo "    . ${BASH_SOURCE[0]}" >&2
    exit 64
fi

# The job system, in the copy inside the tree (the switch of 2026-10-29). The older
# agent_resources/jobs is a link to this folder, so either name reaches the one broker.
# A caller that names a tree is taken at its word, which is how the test beside this file
# runs against a fixture; a login shell names none and gets this machine's.
# The tree is read from this file's own location, so a move of the folder needs no
# edit here: this file sits at <tree>/meta/tools/.
export AGENT_TREE=${AGENT_TREE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
export AGENT_JOBS=${AGENT_JOBS:-$AGENT_TREE/meta/agent_def/shared_resources/jobs}

_agent_start() {                 # <name the job system knows> [launcher flags]
    ( cd "$AGENT_JOBS" || return 1
      bash agent "$@" --new )
}

_agent_job() {                   # <name> <name on the phone> [launcher flags]
    local name="$1" rc="$2"; shift 2
    agent-job "$name" --rc "$rc" "$@"
}

_tree_start() {                  # <project folder> <agent in its registry> [flags]
    bash "$AGENT_TREE/meta/tools/start_agent.sh" "$@"
}

_tree_job() {                    # <name the job system knows> [flags]
    python3 "$AGENT_JOBS/tools/session.py" "$@"
}

# An agent that works on one adversarial run takes `--run <run id>` here, as it does
# interactively, and the request needs that run named twice: as the project it works on
# and as the Claude home it works in. Naming only one is refused, with the message that
# asks for a run, which reads as though no run had been given at all.
_tree_job_run() {                # <name> [--run <run id>] [flags]
    local -a pass=(); local run=""
    while [ $# -gt 0 ]; do
        case "$1" in
            --run) run="${2:?--run needs a run id}"; shift 2 ;;
            *)     pass+=("$1"); shift ;;
        esac
    done
    if [ -n "$run" ]; then
        pass+=(--project "run:$run" --claude-home "run:$run")
    fi
    python3 "$AGENT_JOBS/tools/session.py" "${pass[@]}"
}

# Both tables, in one reading, because a login pays for every start of a program.
#
# The agent rows carry the name you type, the project folder, the agent's name in that
# registry, the name it answers to on the phone when it is one a person drives (`-` when
# it is not), whether it works on one adversarial run, and whether the job system holds
# entries for its project. Loki and Heimdall belong to no project and are started for one
# whose registry says its auditors are tested. The folder rows carry a name, its path and
# what it is.
#
# tools/places.py is where RStudio reads the folder rows too, so one word means one thing
# wherever it is typed: hess-pm starts that agent, hess_pm goes to its folder here, and
# hess_pm() goes to the same folder in RStudio's file browser.
_name_tables() {
    python3 "$AGENT_TREE/meta/tools/places.py" --both
}

# One interactive function and one job function per row. Nothing else defines an agent
# name, so what `agent-names` prints is what the registries hold.
#
# Only an interactive shell reads the registries. Every `bash -lc` that starts an agent,
# in a job and inside tmux, sources this file too, and none of them types a name, so they
# are spared the read and anything it would print.
if [[ $- != *i* ]]; then
    :
elif ! _both_tables="$(_name_tables 2>&1)" || [ -z "$_both_tables" ]; then
    echo "bashrc_agents: the tree's registries could not be read, so no agent name and no" >&2
    echo "folder name was defined. agent-run and agent-job still work. The reason:" >&2
    printf '%s\n' "$_both_tables" >&2
else
    _agent_table="$(printf '%s\n' "$_both_tables" | sed -n '/^#agents$/,/^#places$/p' | grep -v '^#')"
    _place_table="$(printf '%s\n' "$_both_tables" | sed -n '/^#places$/,$p' | grep -v '^#')"
    while IFS=$'\t' read -r _cmd _project _agent _phone _run _jobs; do
        [ -n "$_cmd" ] || continue
        _job=_tree_job; [ "$_run" = "run" ] && _job=_tree_job_run
        if [ "$_phone" != "-" ]; then
            eval "${_cmd}() { _tree_start ${_project} ${_agent} \"\$@\"; }"
        fi
        # An agent a person drives starts as a job through the launcher, as `meta-job`
        # does, so a second one takes a reader slot of its own rather than being refused
        # as the job system refuses a second request (2026-12-08, the user's word: several
        # sessions of every agent). An agent nobody drives is asked for through the job
        # system, and only where it holds entries for the project: a project being stood
        # up has none, so the request would be refused wherever the name was typed.
        if [ "$_phone" != "-" ]; then
            eval "${_cmd}-job() { _tree_start ${_project} ${_agent} --job --rc ${_phone} \"\$@\"; }"
        elif [ "$_jobs" = "jobs" ]; then
            eval "${_cmd}-job() { ${_job} ${_cmd} \"\$@\"; }"
        fi
    done <<< "$_agent_table"
fi
unset _both_tables _agent_table _cmd _project _agent _phone _run _jobs _job

# The Meta-Agent, which belongs to no project and so is started by its name alone. It
# lives in the tree, so both of its names go through the tree's launcher, which is the
# one place that says how a session of a tree agent starts.
#
# `meta-job` submits that same session as a batch job rather than asking the broker,
# because the broker may not start this agent: site.yaml lists it under
# host_only_agents, so the agent that endorses its own requests never submits one. The
# job carries the session's own name, `meta-1`, so the launcher refuses it while a
# session of this agent is open in a terminal, and one session per agent holds whichever
# way it was started. `meta-job-stop` cancels the batch one and leaves a session you are
# sitting at alone.
meta()           { _tree_start meta "$@"; }
meta-job()       { _tree_start meta --job --rc Meta-job "$@"; }
meta-job-stop()  { _tree_start meta --stop; }

# The binfotron maintainer belongs to no project either. It has no -job name until the job
# system holds an entry for it, so this plain name is the one way to start it.
binfotron()      { _tree_start binfotron "$@"; }

# Any name `list-agents` prints, for the agents still in the older layout: the gamer, the
# Resource Audit, Loki and Heimdall in their own setups, the RAFT assistant.
#
#   agent-run gamer
#   agent-run raft --project project:Hess_DH82_Neoantigen_2026
agent-run()      { _agent_start "$@"; }

list-agents()    { ( cd "$AGENT_JOBS" || return 1; bash agent --list ); }

# The agents you can start, read from the functions themselves, so the list cannot fall
# behind what exists. One name per agent: the plain name where the agent has a window of
# its own, and the `-job` name where that is the only name it has, which is every audit
# and the review. Nothing else is printed: the other commands this file defines are in
# the comments above, and a list that mixes them with the agent names is a list nobody
# reads to the end.
#
# `agent-list` and `agent-names` are the same listing. `list-agents` beside them asks the
# job system what it knows, which is a different question.
agent-list()     { agent-names "$@"; }

# One project's names, wrapped to the terminal's usual width and indented.
_agent_group() {
    [ -n "${1:-}" ] || return 0
    printf '%s\n' "$1" | fold -s -w 74 | sed 's/^/  /; s/ *$//'
    echo
}

agent-names() {
    local all names n last="" line="" example=""
    all="$(declare -F | awk '{print $3}' \
        | grep -vE '^(_|agent-job$|agent-run$|agent-stop$|agent-names$|agent-list$|list-agents$|cmnds$|meta-job-stop$|places$)' \
        | sort)"
    # A folder name is not an agent name, and `places` is where those are listed. The
    # name of a folder that is also an agent, such as `meta`, was never defined as a
    # folder here and stays in this list.
    if [ -n "${_AGENT_PLACES_NAMES:-}" ]; then
        all="$(printf '%s\n' "$all" | grep -vxF -f <(printf '%s\n' $_AGENT_PLACES_NAMES))"
    fi
    names=""
    while read -r n; do
        [ -n "$n" ] || continue
        # A `-job` name whose plain name is also defined is the same agent twice.
        case "$n" in
            *-job) printf '%s\n' "$all" | grep -qx "${n%-job}" && continue ;;
            # The example has to be a name that is defined: an agent with no job system
            # entry, such as the binfotron maintainer, has the plain name alone.
            *)     [ -n "$example" ] || ! printf '%s\n' "$all" | grep -qx "$n-job" || example="$n-job" ;;
        esac
        names="$names$n"$'\n'
    done <<< "$all"
    echo "agents you can start:"
    echo
    while read -r n; do
        [ -n "$n" ] || continue
        if [ "${n%%-*}" != "$last" ]; then
            _agent_group "$line"
            last="${n%%-*}"; line=""
        fi
        line="$line$n  "
    done <<< "$names"
    _agent_group "$line"
    # The example is this tree's own first name with a window, so it is a line that
    # works here rather than one naming a project this machine may not hold.
    echo "add -job to a name with no ending to submit it instead of opening a window:"
    echo "  ${example:-<name>-job}"
}

# A job session of an agent that is still in the older layout, where each agent has a
# run script of its own and the session slots that go with it. The tree's agents are the
# `-job` names above, and the Meta-Agent's own route is the one below.
#
# It decides which kind of session you get from what is already running. With nothing of
# that agent running it hands the request to the broker, exactly as these names always
# did, so the first session is recorded, capped and endorsed. With a session already
# running it submits the agent's own run script instead, which claims a session slot, so
# the second session is a reader: it reads everything the first reads and writes only its
# own workspace, its own Claude home and the inboxes it may post into. The broker cannot
# start that one, because it binds the agent's own Claude home whatever slot machinery
# the agent has, and refuses a second session for that reason.
#
#   agent-job <name>            # the first session, or a reader if one is running
#   agent-stop <name>           # stop the sessions of it that were submitted as jobs
agent-job()      { bash "$AGENT_TREE/meta/tools/agent_job.sh" "$@"; }

# Stop the sessions of an agent that were submitted as jobs, whatever slot each took.
#
# A session is called `<short name>-<slot>-job` in the queue, such as `hess-pm-2-job`,
# and which slot it got is settled when it starts, so there is no one name to cancel.
# A session you are sitting at in a terminal is called `<short name>-<slot>`, without
# the ending, and is left alone by this.
agent-stop() {                   # <name>, as you would type it to agent-job
    local n="${1:?name the agent, as you would type it to agent-job}" ids
    ids="$(squeue -h -u "$USER" -o '%i %j' | awk -v p="^${n}-[0-9]+-job$" '$2 ~ p {print $1}')"
    if [ -z "$ids" ]; then echo "no job session of $n is running"; return 0; fi
    echo "stopping: $ids"
    # shellcheck disable=SC2086
    scancel $ids
}

# The folders you go to, one name for each, from the same reading of the registries that
# gave the names above. A hyphen starts an agent and an underscore goes to its folder:
# `dotti-pm` opens a session of the Dotti project manager, `dotti_pm` takes this shell to
# its folder, and `dotti_raw` to the data that lab delivered. RStudio defines the same
# names as functions, from the same rows, so `dotti_pm` and `dotti_pm()` go to one place.
#
# A name goes to a subfolder of its own when you give it one: `dotti_pm output`. Each
# says where it arrived and lists what it found there, which are the two things you were
# about to ask for, and the path is what you paste into the next command. Where the
# folder is not on this machine, `cd` says so and nothing is printed after it.
#
# A name something else already answers to is left alone, because a shell where `meta`
# or `tree` has a new meaning is worse than a missing shortcut. `places` names the ones
# that were left alone, at the end of its list.
_AGENT_PLACES_TAKEN=""
_AGENT_PLACES_NAMES=""

if [[ $- != *i* ]] || [ -z "${_place_table:-}" ]; then
    :
else
    while IFS=$'\t' read -r _name _path _what; do
        [ -n "$_name" ] || continue
        if type "$_name" >/dev/null 2>&1; then
            _AGENT_PLACES_TAKEN="$_AGENT_PLACES_TAKEN $_name"
            continue
        fi
        _AGENT_PLACES_NAMES="$_AGENT_PLACES_NAMES $_name"
        eval "${_name}() { cd \"${_path}\${1:+/\$1}\" && pwd && ls; }"
    done <<< "$_place_table"
fi
unset _place_table _name _path _what

# The folders you can go to, all of them or the ones whose name or path carries the text
# you give: `places hess`. It reads the registries again, so it shows what exists now.
places() {
    local name path what
    while IFS=$'\t' read -r name path what; do
        [ -n "$name" ] || continue
        if [ -n "${1:-}" ] && [[ "$name" != *"$1"* && "$path" != *"$1"* ]]; then
            continue
        fi
        printf '%-26s %s\n' "$name" "$path"
    done < <(python3 "$AGENT_TREE/meta/tools/places.py" --places)
    if [ -n "$_AGENT_PLACES_TAKEN" ]; then
        echo
        echo "no folder name here, because each already does something else in a shell:"
        echo "  $_AGENT_PLACES_TAKEN"
    fi
}
