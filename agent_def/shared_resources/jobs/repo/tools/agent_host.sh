#!/usr/bin/env bash
# One front door for starting an agent from the login node.
#
#     cd <agent_resources>/jobs
#     bash agent meta                 # interactive, in tmux, inside an allocation
#     bash agent hess-raft            # an agent that serves either analysis: say which
#     bash agent raft --project brudno   # the same thing said the long way
#     bash agent hess                 # short names from site.yaml, case-insensitive
#     bash agent Hess_DH82_Neoantigen_2026 --batch   # unattended, through the broker
#     bash agent hess-pm --batch --rc Hess-PM-job     # ... driven from a phone instead
#     bash agent --list               # the names it knows
#
# `agent` is a symlink to versions/current/tools/agent_host.sh, the same shape as
# `release`: the copy in the released version, which the user has read and no agent can
# write.
#
# Why it exists: starting an agent interactively was three commands typed in order, one
# of them different per agent, and getting the order wrong (tmux inside the allocation
# rather than around it) loses the session when the connection drops.
#
# What it does not do: it submits no Slurm job itself for an unattended session. That is
# the broker's, through tools/session.py, which refuses to overlap two sessions of one
# agent, gives a job only the access the registry grants, and records the outcome.
set -euo pipefail

# --- where the code and the jobs folder are --------------------------------------
# $0 is the symlink `agent`; resolve it to this file, whose version folder holds the
# session.py and site.yaml that belong with it.
SELF="$(readlink -f "$0" 2>/dev/null || echo "$0")"
CODE="$(cd "$(dirname "$SELF")/.." && pwd)"
JOBS=""
usage() {
    sed -n '2,10p' "$SELF" | sed 's/^# \{0,1\}//'
    exit "${1:-0}"
}

NAME=""; MODE=interactive; NEW=0; DRY=0; TIME_OVERRIDE=""; JOBS_GIVEN=0; PROJECT=""; RC=""
CPUS_OVERRIDE=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --batch)   MODE=batch ;;
        --new)     NEW=1 ;;
        --dry-run) DRY=1 ;;
        --list)    MODE=list ;;
        --time)    TIME_OVERRIDE="${2:?--time needs HH:MM:SS}"; shift ;;
        --cpus)    CPUS_OVERRIDE="${2:?--cpus needs a whole number}"; shift ;;
        --project) PROJECT="${2:?--project needs a project name}"; shift ;;
        --rc)      RC="${2:?--rc needs the name the session answers to}"; shift ;;
        --jobs)    JOBS="$(cd "${2:?--jobs needs a directory}" && pwd)"; JOBS_GIVEN=1; shift ;;
        -h|--help) usage 0 ;;
        -*)        echo "unknown option: $1" >&2; usage 1 ;;
        *)         [[ -z "$NAME" ]] || { echo "name it once: $NAME or $1" >&2; exit 1; }
                   NAME="$1" ;;
    esac
    shift
done

if [[ -z "$JOBS" ]]; then
    # The nearest ancestor holding both repo/ and versions/, as release_host.sh finds it.
    JOBS="$CODE"
    while [[ "$JOBS" != / && ! ( -d "$JOBS/repo" && -d "$JOBS/versions" ) ]]; do JOBS="$(dirname "$JOBS")"; done
    [[ "$JOBS" != / ]] || { echo "cannot find the jobs folder above $CODE; name it with --jobs" >&2; exit 1; }
fi
# The configuration beside this copy of the code, which is what a released run reads.
# A named jobs folder takes precedence: naming one is asking for that folder's
# configuration, which is how the self-test runs this file against a fixture while the
# copy in the source folder sits beside the host's real site.yaml.
if [[ "$JOBS_GIVEN" == 1 ]]; then
    SITE="$JOBS/versions/current/site.yaml"
    [[ -f "$SITE" ]] || SITE="$CODE/site.yaml"
    SESSION_PY="$JOBS/versions/current/tools/session.py"
    [[ -f "$SESSION_PY" ]] || SESSION_PY="$CODE/tools/session.py"
else
    SITE="$CODE/site.yaml"
    [[ -f "$SITE" ]] || SITE="$JOBS/versions/current/site.yaml"
    SESSION_PY="$CODE/tools/session.py"
    [[ -f "$SESSION_PY" ]] || SESSION_PY="$JOBS/versions/current/tools/session.py"
fi
# The tuning files are where site.yaml's paths.tuning says, which the fold of the nested
# repositories moved into the Resource Audit's own output folder (MQ96); without that key,
# or when the folder it names is not there, they are tuning/ beside spool/.
TUNING="$(python3 - "$SITE" <<'TUNEPY'
import os, pathlib, sys, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[1])))
try:
    from sitefile import read_site
except ImportError:  # a version from before sitefile.py
    read_site = lambda p: yaml.safe_load(open(p)) or {}
doc = read_site(sys.argv[1])
named = (doc.get("paths") or {}).get("tuning") or ""
print(named if named and pathlib.Path(named).is_dir() else "")
TUNEPY
)"
POLICY="${TUNING:-$JOBS/tuning}/policy.yaml"

# --- what the registry says about this name ---------------------------------------
# The agents the broker can start come from site.yaml's `agents:`. An agent the broker
# may not start is named under `host_only_agents:` in the same file, with its setup
# directory: the Meta-Agent is there because the broker starting the agent that endorses
# its own requests would be a change to the boundaries. Both come from the host's own
# configuration rather than from a constant here, so this file carries no path that only
# one cluster resolves.

fields() {
    python3 - "$SITE" "$POLICY" "${1:-}" <<'PY'
import sys, yaml, pathlib, shlex
site, policy, want = sys.argv[1], sys.argv[2], sys.argv[3]
def out(key, value):
    # eval reads these, so every value is quoted: an agent list is one word per agent.
    print("%s=%s" % (key, shlex.quote(str(value))))
import os
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(site)))
try:
    from sitefile import read_site
except ImportError:  # a version from before sitefile.py
    read_site = lambda p: yaml.safe_load(open(p)) or {}
doc = read_site(site)
agents = doc.get("agents") or {}
host_only = {k: (v or "") for k, v in (doc.get("host_only_agents") or {}).items()}
# Short names a person types, case-insensitive and tried before any partial match, so
# `hess` names one agent and does not ask whether the project manager was meant. An
# alias may be a mapping instead of a name, and then it carries the project as well:
# `hess-raft: {agent: raft, project: hess}` is `raft --project hess`, which is how the
# name of an agent that serves either analysis says which one it is for.
def _alias(v):
    if isinstance(v, dict):
        return str(v.get("agent") or ""), str(v.get("project") or "")
    return str(v), ""
aliases = {str(k).lower(): _alias(v) for k, v in (doc.get("agent_aliases") or {}).items()}
pol = yaml.safe_load(pathlib.Path(policy).read_text()) or {}
alloc = ((pol.get("kinds") or {}).get("agent_session")) or {}
out("ALL", " ".join(sorted(agents)))
out("HOST_ONLY_ALL", " ".join(sorted(host_only)))
# One line per alias rather than one word, because an alias that carries a project is
# three words and the shell reads this list line by line.
out("ALIASES", "\n".join(f"{k}={a}" + (f" --project {pr}" if pr else "")
                         for k, (a, pr) in sorted(aliases.items())))
out("CPUS", alloc.get("cpus") or 2)
# What an interactive allocation takes, which is one unless this location raises it.
out("INTERACTIVE_CPUS", pol.get("interactive_cpus") or 1)
out("MEM", alloc.get("mem") or "8G")
out("TIME", alloc.get("time") or "08:00:00")
# The batch partition is policy's `partition`; an interactive allocation is a different
# queue, so it has its own key and falls back to the one the run blocks document.
out("PARTITION", pol.get("interactive_partition") or "interact")
# How many cpus this user has on that partition in all, and where a session that does
# not fit in what is left starts instead: a start that asks for more than is left is not
# refused, it queues, so the move is made here rather than waited out.
out("IPART_LIMIT", pol.get("interactive_cpu_limit") or 8)
out("IPART_FALLBACK", pol.get("interactive_fallback_partition") or pol.get("partition") or "general")
# The tool a run script claims its session slot with, read here to size a reader's
# allocation. It is the Meta-Agent's, which the slot machinery is, so it is found
# beside that agent's setup rather than named as a path this file would have to carry.
meta = host_only.get("meta_agent") or ""
out("SLOT_TOOL", str(pathlib.Path(meta) / "tools" / "clones.py") if meta else "")
if not want:
    raise SystemExit(0)
known = dict(agents)
known.update({k: None for k in host_only})
alias_project = ""
if want in known:
    hit = [want]
elif want.lower() in aliases and aliases[want.lower()][0] in known:
    hit, alias_project = [aliases[want.lower()][0]], aliases[want.lower()][1]
elif want.lower() in {k.lower() for k in known}:
    hit = [k for k in known if k.lower() == want.lower()]
else:
    hit = sorted(k for k in list(agents) + list(host_only)
                 if want.lower() in k.lower())
if len(hit) > 1:
    out("ERROR", "%s names several agents: %s" % (want, ", ".join(hit)))
elif len(hit) == 1:
    out("KEY", hit[0])
    out("ALIAS_PROJECT", alias_project)
    # An agent that serves whichever analysis it is pointed at says which in the name it
    # is started by, and site.yaml says which agents those are rather than this file. The
    # names that carry a project for it are listed, so a refusal names what to type.
    out("NEEDS_PROJECT", "1" if (agents.get(hit[0]) or {}).get("needs_project") else "")
    out("PROJECT_NAMES", " ".join(sorted(k for k, (a, pr) in aliases.items()
                                         if a == hit[0] and pr)))
    if hit[0] in agents:
        out("SETUP", (agents[hit[0]] or {}).get("setup", ""))
        out("ROLE", (agents[hit[0]] or {}).get("role", ""))
        # What this agent's interactive allocation takes, where one cpu is not enough for
        # the work it does inside a session rather than in a job.
        out("AGENT_CPUS", (agents[hit[0]] or {}).get("interactive_cpus") or "")
    else:
        # An agent the broker may not start: interactive only, and its reason is the
        # boundary rather than an omission.
        out("SETUP", host_only[hit[0]])
        out("ROLE", "host_only")
        out("HOST_ONLY", "1")
        out("AGENT_CPUS", "")
PY
}

eval "$(fields "$NAME")"
if [[ "$MODE" == list ]]; then
    echo "agents the broker knows (site.yaml), which take --batch or an interactive start:"
    for a in $ALL; do echo "  $a"; done
    if [[ -n "${ALIASES:-}" ]]; then
        echo "short names you can type instead (site.yaml, agent_aliases):"
        while IFS= read -r a; do [[ -z "$a" ]] || echo "  $a"; done <<< "$ALIASES"
    fi
    if [[ -n "${HOST_ONLY_ALL:-}" ]]; then
        echo "started interactively only, because the broker may not start them:"
        for a in $HOST_ONLY_ALL; do echo "  $a"; done
    fi
    exit 0
fi
[[ -n "$NAME" ]] || usage 1
if [[ -n "${ERROR:-}" ]]; then echo "$ERROR" >&2; exit 1; fi

if [[ -z "${KEY:-}" ]]; then
    echo "$NAME is not an agent in $SITE, under agents: or host_only_agents:; $(basename "$SELF") --list shows the names" >&2
    exit 1
fi

# The project a name carries, and the one agents that serve either analysis must be given.
# `hess-raft` is `raft --project hess`: the two forms are the same start, so naming both
# is refused rather than one silently winning.
if [[ -n "${ALIAS_PROJECT:-}" ]]; then
    if [[ -n "$PROJECT" && "$PROJECT" != "$ALIAS_PROJECT" ]]; then
        echo "$NAME already means --project $ALIAS_PROJECT, so --project $PROJECT contradicts it" >&2
        exit 1
    fi
    PROJECT="$ALIAS_PROJECT"
fi
# The project a request names has to be the name site.yaml lists, because the registry
# takes those alone: `--project project:brudno` was refused as naming no project, so the
# short names this launcher advertises never reached a batch request (the user,
# 2026-10-23). Resolving here keeps site.yaml's `project_aliases` read by the launcher,
# as the README says, and leaves the interactive path passing what was typed to the
# agent's own run script, which resolves it the same way.
resolve_project() {
    python3 - "$SITE" "$1" <<'PY_PROJECT'
import sys, yaml
site, want = sys.argv[1], sys.argv[2]
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(site)))
try:
    from sitefile import read_site
except ImportError:  # a version from before sitefile.py
    read_site = lambda p: yaml.safe_load(open(p)) or {}
doc = read_site(site)
projects = doc.get("projects") or {}
aliases = {str(k).lower(): str(v) for k, v in (doc.get("project_aliases") or {}).items()}
want = aliases.get(want.lower(), want)
hit = [k for k in projects if k == want] or sorted(k for k in projects
                                                   if want.lower() in k.lower())
if len(hit) == 1:
    print(hit[0])
else:
    sys.stderr.write(("%s names several projects: %s\n" % (want, ", ".join(hit))) if hit
                     else ("%s is not a project in %s; it lists %s, with the short names %s\n"
                           % (want, site, ", ".join(sorted(projects)),
                              ", ".join(sorted(aliases)) or "none")))
    sys.exit(1)
PY_PROJECT
}

# The name an interactive session is known by: the tmux session, and the Slurm job the
# allocation runs under. It is the name a batch job of the same agent and project is
# given, so `dotti-raft` and `hess-raft` are two sessions rather than one called `raft`
# that the second start attaches to, and the queue says which project an interactive
# session serves as it already says it for a batch one (the user, 2026-10-27).
#
# The rule is registry.py's `Registry.short`: among the aliases naming this agent, those
# whose own project resolves to this project, then the shortest, ties by alphabet. It is
# written again here because this launcher reads site.yaml alone, with no agents.yaml and
# no registry, which is what lets its self-test run against a fixture.
session_name() {
    python3 - "$SITE" "$1" "${2:-}" <<'PY_NAME'
import sys, yaml
site, agent, project = sys.argv[1], sys.argv[2], sys.argv[3]
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(site)))
try:
    from sitefile import read_site
except ImportError:  # a version from before sitefile.py
    read_site = lambda p: yaml.safe_load(open(p)) or {}
doc = read_site(site)
pal = {str(k): str(v) for k, v in (doc.get("project_aliases") or {}).items()}
def named(v):
    return str(v.get("agent") or "") if isinstance(v, dict) else str(v)
# An alias names its project the way a person types it; the caller has the name
# site.yaml lists, so the alias's own name is resolved before they are compared.
def serves(v):
    key = str(v.get("project") or "") if isinstance(v, dict) else ""
    return str(pal.get(key, key))
items = [(str(k), v) for k, v in (doc.get("agent_aliases") or {}).items()
         if named(v) == agent]
if project:
    # No alias serves this project: the name stays what it was, because a name saying
    # the wrong project is better than refusing to start a session over a name.
    items = [kv for kv in items if serves(kv[1]) == project] or items
names = sorted(k for k, _ in items)
# An alias naming both the analysis and the type beats the shorter one that names only
# the type, so a session reads `hess-analyst` rather than `hess` (the user, 2026-10-29).
both = [n for n in names if "-" in n]
if both:
    print(min(both, key=len)); raise SystemExit
kind = min(names, key=len) if names else agent
# An evaluator's only alias is its type, so the analysis goes in front of it: the one it
# audits, or for Loki, the gamer and the resource audit the one they are bound to (the
# user, 2026-10-29). An agent bound to no analysis keeps its own name, because nothing
# would be true in that field.
if project:
    for key, listed in pal.items():
        if listed == project and not kind.startswith(key):
            print(f"{key}-{kind}"); raise SystemExit
print(kind)
PY_NAME
}

if [[ -n "${NEEDS_PROJECT:-}" && -z "$PROJECT" ]]; then
    echo "$KEY serves whichever analysis it is pointed at, so a start has to say which" >&2
    if [[ -n "${PROJECT_NAMES:-}" ]]; then
        echo "the names that say it:" >&2
        for a in $PROJECT_NAMES; do echo "  $(basename "$SELF" .sh | sed 's/_host$//') $a" >&2; done
    fi
    echo "or name it the long way: $(basename "$SELF" .sh | sed 's/_host$//') $NAME --project <analysis>" >&2
    exit 1
fi

# --- batch: hand it to the broker --------------------------------------------------
if [[ "$MODE" == batch ]]; then
    if [[ -n "${HOST_ONLY:-}" ]]; then
        echo "$KEY has no entry in $SITE, so the broker cannot start it: run it interactively" >&2
        exit 1
    fi
    # The broker writes a heartbeat into every agent's own request folder, so this agent's
    # is the one to read; before its first request there is no folder, and the newest of
    # the others says just as well whether the host program is running.
    HB="$JOBS/spool/$KEY/.broker_heartbeat"
    [[ -f "$HB" ]] || HB="$(ls -t "$JOBS"/spool/*/.broker_heartbeat 2>/dev/null | head -1 || true)"
    STALE="$(sed -n 's/^heartbeat_stale_seconds:[[:space:]]*//p' "$POLICY" | head -1 | sed 's/#.*//' | tr -d '[:space:]')"
    if [[ -n "$HB" && -f "$HB" ]]; then
        WHEN="$(cut -d' ' -f1 "$HB")"
        if [[ ! "$WHEN" =~ ^[0-9]+$ ]]; then
            echo "the broker's heartbeat at $HB does not begin with a timestamp: $WHEN" >&2
            exit 1
        fi
        AGE=$(( $(date +%s) - WHEN ))
        if [[ "$AGE" -gt "${STALE:-120}" ]]; then
            # A heartbeat goes stale for two different reasons, and only one of them is a
            # dead end. The program may not be running at all, in which case a request
            # would sit for ever; or it may be between jobs, which is what a release does,
            # since the running loop exits after its pass and its successor starts on the
            # new version. In the second case the request is written and waits a minute,
            # which is what the person asking for a session expects. Refusing it sent a
            # user to start the agent by hand instead (2026-10-29, 2:09 pm Eastern: the
            # loop had restarted four seconds before the queue was read).
            BROKER_QUEUED=""
            if command -v squeue >/dev/null; then
                BROKER_QUEUED="$(squeue -h -u "${USER:-$(id -un)}" -o '%j' 2>/dev/null \
                    | grep -x broker | head -1 || true)"
            fi
            if [[ -z "$BROKER_QUEUED" ]]; then
                echo "the broker's last heartbeat was ${AGE}s ago, older than ${STALE:-120}s, and no broker job is queued or running: nothing will start until it runs again" >&2
                echo "starting it is in repo/README.md, \"Start the program on the host\"" >&2
                exit 1
            fi
            echo "the broker's last heartbeat was ${AGE}s ago, and a broker job is queued or running: the request is written and starts when it comes back" >&2
        fi
    else
        echo "no broker heartbeat under $JOBS/spool: the host program has not run, so nothing would start" >&2
        echo "starting it is in repo/README.md, \"Start the program on the host\"" >&2
        exit 1
    fi
    CMD=(python3 "$SESSION_PY" "$KEY")
    [[ -z "$TIME_OVERRIDE" ]] || CMD+=(--time "$TIME_OVERRIDE")
    # A project other than the agent's own is the session tool's own key, and only a
    # role the registry allows it for is honoured: that refusal is the session tool's to
    # make, not this one's, so the key is passed and its answer is the answer.
    if [[ -n "$PROJECT" ]]; then
        PROJECT_FULL="$(resolve_project "$PROJECT")" || exit 1
        CMD+=(--project "project:$PROJECT_FULL")
    fi
    # A batch session asked for by name is one the person drives from a phone: the
    # broker gives it no prompt, so it comes up waiting rather than doing its inbox and
    # stopping. The name is this flag's whole purpose, because a job has no slot to take
    # one from (the user, 2026-10-17).
    [[ -z "$RC" ]] || CMD+=(--remote-control "$RC")
    echo "+ ${CMD[*]}"
    [[ "$DRY" == 1 ]] || exec "${CMD[@]}"
    exit 0
fi

if [[ -n "$RC" ]]; then
    # An interactive session takes its name from its slot, in the agent's own run
    # script, which is the only place that knows the project and the part it names.
    echo "--rc names a batch session; an interactive one is named by its own run script" >&2
    exit 1
fi

# --- the run script, found rather than configured ----------------------------------
# Each setup directory holds exactly one run script. Naming it here as well would be a
# second place to keep in step with the agent's own folder.
if [[ ! -d "$SETUP" ]]; then
    [[ "$DRY" == 1 ]] || { echo "$KEY: no setup directory at $SETUP" >&2; exit 1; }
    echo "note: no setup directory at $SETUP from here, so the run script is unchecked"
    RUN="$SETUP/run_<agent>.sh"
else
    mapfile -t FOUND < <(ls -1 "$SETUP"/run_*.sh 2>/dev/null || true)
    if [[ "${#FOUND[@]}" -ne 1 ]]; then
        { echo "$KEY: expected one run_*.sh in $SETUP, found ${#FOUND[@]}"
          [[ "${#FOUND[@]}" -eq 0 ]] || printf '  %s\n' "${FOUND[@]}"; } >&2
        [[ "$DRY" == 1 ]] || exit 1
        RUN="$SETUP/run_<agent>.sh"
    else
        RUN="${FOUND[0]}"
    fi
fi

# --- interactive: tmux on the login node, the allocation inside it -----------------
# tmux has to own the login node's shell and the allocation has to live inside the tmux
# window. The other way round, the session dies with the allocation, which is the whole
# reason a dropped connection used to cost a session.
# A project this launcher cannot resolve is left to the agent's own run script to
# refuse, so a name is never the reason a start fails: without one the session keeps the
# agent's own name, as it did before.
SESS_NAME="$KEY"
if [[ -n "$PROJECT" ]]; then
    SESS_NAME="$(session_name "$KEY" "$(resolve_project "$PROJECT" 2>/dev/null || true)")"
fi
# The clone number completes the name. Where the agent's run script claims a slot, the
# prelude renames the job once the slot is certain and adds it there; where there is no
# such script, this is the only session of that agent, so it is 1 (the user, 2026-10-29).
if [[ ! -f "$RUN" ]] || ! grep -q clone_prelude "$RUN" 2>/dev/null; then
    SESS_NAME="$SESS_NAME-1"
fi
SESS="$(printf '%s' "$SESS_NAME" | tr -c 'a-zA-Z0-9_-' '_')"
if [[ "$NEW" == 1 ]]; then
    # A second concurrent session is safe only where the run script claims a slot: the
    # later session is then a reader. Without that, two sessions would both write the
    # agent's workspace and its Claude home.
    if [[ -f "$RUN" ]] && ! grep -q clone_prelude "$RUN"; then
        echo "$KEY cannot take a second session: $RUN claims no slot, so both would write" >&2
        echo "the slot machinery is the Meta-Agent's tools/clone_prelude.sh, which its own run script and the Hess manager's source" >&2
        exit 1
    fi
    # Only a session that would collide needs a new name. With nothing of this agent
    # running, `--new` starts the first one and it keeps the plain name, so a shortcut
    # can pass `--new` always and mean "start a session, and make it a reader if one is
    # already there" (the user, 2026-10-17).
    if tmux has-session -t "$SESS" 2>/dev/null; then
        SESS="${SESS}_$(date +%H%M)"
    fi
fi
[[ -n "$TIME_OVERRIDE" ]] && TIME="$TIME_OVERRIDE"

# Already inside an allocation: use it rather than nesting a second one.
if [[ -n "${SLURM_JOB_ID:-}" ]]; then
    echo "inside Slurm job ${SLURM_JOB_ID}, so this starts $KEY here rather than allocating"
    echo "+ bash $RUN${PROJECT:+ $PROJECT}"
    if [[ "$DRY" != 1 ]]; then
        if [[ -n "$PROJECT" ]]; then exec bash "$RUN" "$PROJECT"; else exec bash "$RUN"; fi
    fi
    exit 0
fi

# Neither tmux nor srun is needed above, which is why that branch comes first: a start
# inside an allocation runs the agent's own script here and allocates nothing. The check
# below used to stand ahead of it, so a start from inside an interactive allocation was
# refused for a missing tmux it would never have called (the user, 2026-10-19).
for t in tmux srun; do
    command -v "$t" >/dev/null 2>&1 || { [[ "$DRY" == 1 ]] || { echo "$t is not on PATH: run this on the login node, not inside a container" >&2; exit 1; }; }
done

# How this client reaches that session. tmux refuses `attach` from inside a tmux session
# ("sessions should be nested with care"), so a person already in one is switched to the
# agent's session instead. Before this, a start from inside any tmux session created the
# session, typed the allocation into it, and then stopped on that refusal: the agent came
# up in a window the person was not in (the user, 2026-10-18).
if [[ -n "${TMUX:-}" ]]; then
    ATTACH=(tmux switch-client -t "$SESS"); ATTACH_SAYS="switching this client to it"
else
    ATTACH=(tmux attach -t "$SESS"); ATTACH_SAYS="attaching to it"
fi

# The window this start was typed in, which it leaves behind. Typing the next agent's
# name in the window the last one ran in used to leave that window open for good: a
# login shell, a dead allocation and a screen nobody attaches to again. So the window
# being left goes as this one opens (the user, 2026-11-05).
#
# Only a window one of these launchers named is killed, which is every window whose last
# dash-separated word is its slot number, with the time after it where a second session
# of one agent took the name: gamer-1, gamer-1_1431. A tmux session of the person's own
# is left alone, and so is a window that still holds an allocation of its own name: the
# pane a name can be typed in runs nothing, but the session it belongs to may hold a
# second window with the agent running in it, and killing a session kills all of its
# windows. The window being started is never the window being left.
LEAVING=""; LEAVING_STAYS=""
if [[ -n "${TMUX:-}" ]] && command -v tmux >/dev/null 2>&1; then
    CUR="$(tmux display-message -p '#S' 2>/dev/null || true)"
    SLOT_OF="${CUR%_[0-9][0-9][0-9][0-9]}"; SLOT_OF="${SLOT_OF##*-}"
    SLOTTED=0
    case "$SLOT_OF" in ''|*[!0-9]*) ;; *) SLOTTED=1 ;; esac
    if [[ -z "$CUR" || "$CUR" == "$SESS" ]]; then
        :
    elif [[ "$SLOTTED" == 0 ]]; then
        LEAVING_STAYS="$CUR is not named as an agent's window, so it stays open"
    elif ! command -v squeue >/dev/null 2>&1; then
        LEAVING_STAYS="no squeue here can say what $CUR holds, so it stays open"
    elif [[ -n "$(squeue -h -u "${USER:-$(id -un)}" -n "$CUR" -t R,PD -o %i 2>/dev/null)" ]]; then
        LEAVING_STAYS="$CUR still holds an allocation, so it stays open"
    else
        LEAVING="$CUR"
    fi
fi
# The client moves to the new window first and the window it came from is killed after:
# the kill ends every process in that window, this script among them.
leave_behind() {
    [[ -z "$LEAVING_STAYS" ]] || echo "$LEAVING_STAYS"
    [[ -z "$LEAVING" ]] || echo "+ tmux kill-session -t $LEAVING  (the window this was typed in)"
    [[ "$DRY" == 1 ]] && return 0
    "${ATTACH[@]}"
    [[ -z "$LEAVING" ]] || exec tmux kill-session -t "$LEAVING"
    exec "${ATTACH[@]}"
}

if [[ "$NEW" == 0 ]] && tmux has-session -t "$SESS" 2>/dev/null; then
    echo "$KEY already has a tmux session called $SESS: $ATTACH_SAYS"
    echo "a second concurrent session of an agent that supports it is a reader, which --new opens deliberately"
    echo "+ ${ATTACH[*]}"
    leave_behind
    exit 0
fi

# The payload is typed into the window rather than passed as a command string, so what
# runs is what the printed line says and the only quoting is the single pair around the
# argument of bash -lc. A path with a space or a quote in it would break that, and none of
# the setup directories has one.
case "$RUN" in
    *[[:space:]]*|*"'"*) echo "the run script path needs quoting, which this does not do: $RUN" >&2; exit 1 ;;
esac
# The window keeps a shell after the agent exits, so the last of its output stays
# readable instead of the window closing with it.
RUN_ARGS=""
if [[ -n "$PROJECT" ]]; then
    # The run script takes the project it prepares for as its first argument, and it is
    # the script that knows where that project's locations come from (the released
    # site.yaml). A name with a space or a quote in it would break the one pair of
    # quotes this types into the window, so it is refused rather than mangled.
    case "$PROJECT" in *[[:space:]]*|*"'"*)
        echo "a project name needing quotes is not passed: $PROJECT" >&2; exit 1 ;;
    esac
    RUN_ARGS=" $PROJECT"
fi
# One CPU for a session that is not the primary. A reader reads, drafts and tests in its
# own workspace and the primary makes the writes, so a second CPU is held for nothing
# (the user, 2026-10-19 for a job, 2026-10-28 for a start from here). The run script
# claims its slot inside the allocation, after the allocation's size is fixed, so the
# slot is read here first with `clones.py next`, which claims nothing. A session that
# opens in between can still take that slot, and this start is then sized for the slot
# it read. A run script that claims no slot is always the primary.
SLOT_ROLE=""
if [[ -f "$RUN" ]] && grep -q clone_prelude "$RUN" && [[ -n "${SLOT_TOOL:-}" && -f "$SLOT_TOOL" ]]; then
    SHORT_PROJECT=""
    [[ -z "$PROJECT" ]] || SHORT_PROJECT="$(resolve_project "$PROJECT" 2>/dev/null || true)"
    SHORT="$(session_name "$KEY" "$SHORT_PROJECT" | tr 'A-Z' 'a-z')"
    SLOT_ROLE="$(python3 "$SLOT_TOOL" next "$SETUP" --home "$SETUP/claude_home" \
        --short "$SHORT" 2>/dev/null | sed -n 's/^CLONE_ROLE=//p' | head -1)" || SLOT_ROLE=""
fi
# An interactive allocation holds its cpus for as long as the person keeps the session
# open, out of the few the interactive partition gives them, and a session is a person
# typing: over 992 completed sessions the median used a fifth of a core and the ninetieth
# percentile half of one. What rose above a core was long unattended work, which runs as a
# job and is sized from that job's own record. So an interactive start takes one cpu
# unless the policy names another, and the primary and the reader are alike in it.
CPUS=1
CPUS_FROM="one cpu, because an interactive session is a person typing"
if [[ -n "$INTERACTIVE_CPUS" && "$INTERACTIVE_CPUS" != 1 ]]; then
    CPUS="$INTERACTIVE_CPUS"
    CPUS_FROM="$POLICY, interactive_cpus"
fi
# What this agent's own entry asks for, where its work needs more than a person typing:
# an analysis step run in the session, a deck built in it. site.yaml, per agent.
if [[ -n "$AGENT_CPUS" && "$AGENT_CPUS" != 1 ]]; then
    CPUS="$AGENT_CPUS"
    CPUS_FROM="site.yaml, this agent's interactive_cpus"
fi
# And what you asked for on the command line, which wins over both.
if [[ -n "$CPUS_OVERRIDE" ]]; then
    [[ "$CPUS_OVERRIDE" =~ ^[1-9][0-9]*$ ]] || { echo "--cpus takes a whole number: $CPUS_OVERRIDE" >&2; exit 1; }
    CPUS="$CPUS_OVERRIDE"
    CPUS_FROM="your --cpus"
fi
# What the interactive partition already holds for this user, pending requests included,
# because a request already queued waits on the same cpus. A session that does not fit
# starts on the fallback partition, which is slower to start and not capped, rather than
# queueing behind the cap with nothing on the screen saying why (the user, 2026-11-25).
# `interactive_cpu_limit` and `interactive_fallback_partition` in the policy set the
# number and the partition; a fallback equal to the interactive partition turns it off.
PART_FROM=""
[[ "$IPART_LIMIT" =~ ^[1-9][0-9]*$ ]] || IPART_LIMIT=0
if [[ "$IPART_LIMIT" != 0 && "$IPART_FALLBACK" != "$PARTITION" ]] && command -v squeue >/dev/null 2>&1; then
    HELD="$({ squeue -h -u "${USER:-$(id -un)}" -p "$PARTITION" -t R,PD -o '%C' 2>/dev/null || true; } |
        awk '{ n += $1 } END { print n + 0 }')"
    [[ "$HELD" =~ ^[0-9]+$ ]] || HELD=0
    if (( HELD + CPUS > IPART_LIMIT )); then
        PART_FROM="$PARTITION already holds $HELD of your $IPART_LIMIT cpus and this session wants $CPUS"
        PARTITION="$IPART_FALLBACK"
    fi
fi
PAYLOAD="bash $RUN$RUN_ARGS; echo; echo \"the session ended; exit this shell to release the allocation\"; exec bash"
ALLOC="srun --pty -p $PARTITION -t $TIME --job-name=$SESS --cpus-per-task=$CPUS --mem=$MEM bash -lc '$PAYLOAD'"
# Keys sent to a window whose login shell is still reading its startup files are read by
# nothing and lost: the window then sits at a prompt with the start never made, which is
# what three starts did on 2026-11-24 once this tree held enough project registries to
# make that shell slow. As the window's own process there is no shell to race.
WINDOW="$ALLOC; echo; echo \"the allocation ended or was refused; the lines above say which, and this window stays so you can read them\"; exec bash"
echo "tmux session: $SESS"
echo "allocation:   $PARTITION, $CPUS cpus, $MEM, $TIME ($CPUS_FROM)"
[[ -z "$PART_FROM" ]] || echo "              $PART_FROM, so this session starts on $PARTITION"
echo "+ tmux new-session -d -s $SESS \"$WINDOW\""
echo "+ ${ATTACH[*]}"
if [[ "$DRY" == 0 ]]; then
    tmux new-session -d -s "$SESS" "$WINDOW"
fi
leave_behind
