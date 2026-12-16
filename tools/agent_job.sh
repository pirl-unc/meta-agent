#!/usr/bin/env bash
# Start a session of an agent as a Slurm job you drive from your phone, first or second.
#
# One line in ~/.bashrc, or source tools/bashrc_agents.sh, which has it and gives each
# agent its own name:
#
#   agent-job() { bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/tools/agent_job.sh "$@"; }
#
# Then, from a login node:
#
#   hess-pm-job                   # or: agent-job hess-pm --rc Hess-PM-job
#   agent-job hess-pm --model opus   # anything else goes to Claude Code
#   agent-stop hess-pm            # stop the sessions of it that were submitted as jobs
#
# A session is called `<short name>-<slot>-job` in the Slurm queue, such as
# `hess-pm-2-job`, and the agent's own run script settles that name when it claims its
# slot (tools/clone_prelude.sh). The name here is read before the job starts, so it is
# the slot this would take and not a promise.
#
# One command, and which kind of session you get depends on what is already running,
# the way `agent <name> --new` already works for an interactive start (the user,
# 2026-10-17):
#
#   nothing of this agent is running   ->  the broker starts it, and records it
#   a session of this agent is running ->  this submits a reader, and says so
#
# A reader reads everything the first session reads and writes only its own workspace,
# its own Claude home, and the inboxes it may post into.
#
# Why the two routes exist. The broker builds its own container invocation from the
# registry and binds the agent's own claude_home and workspace read-write, so two broker
# sessions would write one Claude home, and tools/session.py refuses the second outright:
# "one session request at a time". What makes a second session safe is
# tools/clone_prelude.sh, and it lives in each agent's own run script, so only a start
# that runs that script claims a slot. This submits that run script.
#
# A broker session claims no slot, and still holds the first one: the broker names its
# job `<short>-1-job`, and tools/clones.py reads the Slurm queue for a job carrying a
# slot's name as well as for the job a claim records, so this start takes a reader and
# so does the next terminal start. How long a session has been quiet is never asked
# (D-285, D-288, D-289). The one moment the queue cannot answer is the half minute
# between the request and the broker submitting it, and the spool answers for that.
#
# When the job system's own session job claims a slot, this script is what it replaces.
#
# It is the retired meta_job.sh with the agent read from site.yaml rather than fixed. The
# Meta-Agent keeps its own script because the broker may not start that agent at all,
# and because that one takes a bind variant as its first argument. Merging the two waits
# until this has run on the host.
#
# Written by the Meta-Agent, 2026-10-18. Its routing, its refusals and the job script it
# writes are exercised by tools/test_agent_job.sh against stub commands; the real
# submission is only ever run by you, on the host.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
META="$(cd "$HERE/.." && pwd)"
JOBS="${AGENT_JOBS:-$META/agent_def/shared_resources/jobs}"
PARTITION="${AGENT_JOB_PARTITION:-general}"
TIME="${AGENT_JOB_TIME:-8:00:00}"
CPUS="${AGENT_JOB_CPUS:-2}"
MEM="${AGENT_JOB_MEM:-12G}"

usage() { sed -n '2,25p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

[ $# -gt 0 ] || usage 1
case "$1" in -h|--help) usage 0 ;; -*) echo "name the agent first: agent-job <agent> [...]" >&2; exit 1 ;; esac
WANT="$1"; shift

# The name a first session answers to on the phone, which only the broker route needs:
# a session this script submits is named by the agent's own run script, after the slot
# it claims, such as Hess-PM-Bill-job.
RC=""
while [ $# -gt 0 ]; do
    case "$1" in
        --rc)   RC="${2:?--rc needs the name the session answers to}"; shift 2 ;;
        --time) TIME="${2:?--time needs HH:MM:SS}"; shift 2 ;;
        *)      break ;;
    esac
done

SITE="$JOBS/versions/current/site.yaml"
[ -f "$SITE" ] || { echo "no site.yaml at $SITE; name the jobs folder with AGENT_JOBS" >&2; exit 1; }

# /usr/bin/python3 by preference, as meta_job.sh resolves it: a python3 earlier on your
# PATH may be a venv that exists only where you submitted from.
PY3=/usr/bin/python3
[ -x "$PY3" ] || PY3="$(command -v python3 || true)"
[ -n "$PY3" ] || { echo "no python3 on this node" >&2; exit 1; }

# --- which agent, from the same file `agent` reads ---------------------------------
# site.yaml is the one place that says where an agent's setup directory is, for the
# agents the broker may start and for the ones it may not. Naming the directory here
# would be a second place to keep in step with it.
fields() {
    "$PY3" - "$SITE" "$1" <<'PY'
import os, sys, yaml, pathlib, shlex
site, want = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(site)))
try:
    from sitefile import read_site
except ImportError:  # a version from before sitefile.py
    read_site = lambda p: yaml.safe_load(open(p)) or {}
doc = read_site(site)
agents = doc.get("agents") or {}
host_only = {k: (v or "") for k, v in (doc.get("host_only_agents") or {}).items()}
# An alias may name an agent, or an agent and the project it serves: the two agents
# that take a project are refused without one, so `dotti-raft` has to carry `dotti`
# through to the request and to the run script, as the launcher's own resolver does.
def _alias(v):
    if isinstance(v, dict):
        return str(v.get("agent") or ""), str(v.get("project") or "")
    return str(v), ""
aliases = {str(k).lower(): _alias(v) for k, v in (doc.get("agent_aliases") or {}).items()}
alias_project = ""
known = dict(agents)
known.update({k: None for k in host_only})
if want in known:
    hit = [want]
elif want.lower() in aliases and aliases[want.lower()][0] in known:
    hit = [aliases[want.lower()][0]]
    alias_project = aliases[want.lower()][1]
elif want.lower() in {k.lower() for k in known}:
    hit = [k for k in known if k.lower() == want.lower()]
else:
    hit = sorted(k for k in known if want.lower() in k.lower())
def out(k, v):
    print("%s=%s" % (k, shlex.quote(str(v))))
def tree_agent(name):
    """(project, agent folder) where `name` is an agent of a project in the tree, else None.

    The broker builds those names itself, as `<project short>-<agent short>` from each
    project's own agent_registry.yaml, so site.yaml's agents map never lists one and a
    reader told only that the name is unknown goes looking for a name that does not exist.
    """
    for pname, p in (doc.get("layout_projects") or {}).items():
        reg = pathlib.Path(str(p.get("path") or "")) / "meta_data" / "agent_registry.yaml"
        if not reg.is_file():
            continue
        rdoc = yaml.safe_load(reg.read_text()) or {}
        short = str(rdoc.get("short") or "")
        for a in rdoc.get("agents") or []:
            if short and a.get("short") and name == "%s-%s" % (short, a["short"]):
                return pname, str(a.get("name") or "")
    return None
if len(hit) > 1:
    out("ERROR", "%s names several agents: %s" % (want, ", ".join(hit)))
elif not hit and tree_agent(want):
    pname, folder = tree_agent(want)
    meta = (doc.get("paths") or {}).get("meta_agent") or ""
    jobs = str(pathlib.Path(site).parents[2])
    out("ERROR", "%s is an agent of %s in the tree, which this script does not start. For a "
                 "session you drive, run: bash %s/tools/start_agent.sh %s %s ... and for an "
                 "unattended one, from the host or the Meta-Agent's container, run: python3 "
                 "%s/tools/session.py %s" % (want, pname, meta, pname, folder, jobs, want))
elif not hit:
    out("ERROR", "%s is not an agent in %s" % (want, site))
else:
    out("KEY", hit[0])
    # The name the queue calls this agent's sessions by: the shortest alias, as the
    # job system's registry.short() chooses it, so the broker's `hess-pm-1-job` and the
    # slots read here are one name.
    al = sorted(k for k, (a, pr) in aliases.items()
                if a == hit[0] and pr == alias_project)
    out("SHORT", min(al, key=len) if al else hit[0].lower())
    out("ALIAS_PROJECT", alias_project)
    out("SETUP", (agents.get(hit[0]) or {}).get("setup", "") if hit[0] in agents else host_only[hit[0]])
    out("HOST_ONLY", "1" if hit[0] in host_only else "")
PY
}
KEY=""; SHORT=""; SETUP=""; HOST_ONLY=""; ERROR=""; ALIAS_PROJECT=""
eval "$(fields "$WANT")"
[ -z "$ERROR" ] || { echo "$ERROR" >&2; exit 1; }
[ -n "$SETUP" ] || { echo "$KEY has no setup directory in $SITE" >&2; exit 1; }
[ -d "$SETUP" ] || { echo "$KEY: no setup directory at $SETUP" >&2; exit 1; }

# --- the run script, found rather than configured ----------------------------------
mapfile -t FOUND < <(ls -1 "$SETUP"/run_*.sh 2>/dev/null || true)
[ "${#FOUND[@]}" -eq 1 ] || {
    echo "$KEY: expected one run_*.sh in $SETUP, found ${#FOUND[@]}" >&2; exit 1; }
RUN="${FOUND[0]}"
grep -q clone_prelude "$RUN" || {
    cat >&2 <<NOSLOT
not submitted: $KEY claims no session slot, so a second session would write the agent's
  own workspace and Claude home at the same time as the first.
  $RUN does not source tools/clone_prelude.sh. The slot machinery is the Meta-Agent's
  $META/tools/clone_prelude.sh, which its own run script and the two project managers'
  already use.
NOSLOT
    exit 1; }

# --- what is already running -------------------------------------------------------
# A session the broker started holds the agent's own Claude home and workspace and
# claims no slot, so the slot table cannot see it. This is the same question
# tools/session.py asks of the spool before it accepts a request, and the answer carries
# the Slurm job id, which is what makes the claim below exact.
broker_session() {              # prints "<request id> <state> <slurm job id>", or nothing
    "$PY3" - "$JOBS/spool/$KEY" <<'PY'
import pathlib, sys, yaml
spool = pathlib.Path(sys.argv[1])
for d in sorted(spool.iterdir()) if spool.is_dir() else []:
    job = d / "job.yaml"
    if not job.exists():
        continue
    try:
        j = yaml.safe_load(job.read_text()) or {}
        s = yaml.safe_load((d / "status.yaml").read_text()) if (d / "status.yaml").exists() else {}
    except (OSError, ValueError, yaml.YAMLError):
        continue
    s = s or {}
    if j.get("kind") == "agent_session" and s.get("state") in (None, "WAITING", "PENDING", "RUNNING"):
        print("%s %s %s" % (d.name, s.get("state") or "queued", s.get("slurm_job_id") or ""))
        break
PY
}
LIVE="$(broker_session)"
LIVE_ID="";  LIVE_STATE=""; LIVE_SLURM=""
# `read`, not `set --`: a request whose status.yaml records no Slurm job id prints two
# fields, and splitting that into the positional arguments would have taken one of the
# caller's own as the job id.
if [ -n "$LIVE" ]; then
    read -r LIVE_ID LIVE_STATE LIVE_SLURM <<< "$LIVE"
fi

# --- which slot this job would take, and whether it can sign in --------------------
# Nothing is claimed for this job here: it claims its slot when it starts, so a session
# opened in between takes this one and the job takes the next. That is why what follows
# says which slot it read rather than promising which slot the job will get.
read_slot() {
    CLONE_NAME=""; CLONE_ROLE=""; CLONE_HOME=""; CLONE_LOGGED_IN=""
    local out
    out="$("$PY3" "$META/tools/clones.py" next "$SETUP" --home "$SETUP/claude_home" --short "$SHORT" 2>&1)" || true
    # Only the assignments are evaluated, so a note the tool prints alongside them
    # cannot become something this shell runs.
    eval "$(printf '%s\n' "$out" | grep '^CLONE_[A-Z_]*=' || true)"
    if [ -z "$CLONE_HOME" ]; then
        echo "note: could not read which slot this job would take, so its login is unchecked:" >&2
        printf '%s\n' "$out" >&2
    fi
}
read_slot
clone_job_name() {        # <short>-<slot>-job, the name clone_prelude.sh settles on
    printf '%s-%s-job' "$(printf '%s' "$SHORT" | tr -c 'a-zA-Z0-9_-' '_')" \
        "${CLONE_SLOT:-1}" | tr 'A-Z' 'a-z'
}
NAME="$(clone_job_name)"

if [ -n "$LIVE" ] && [ "${CLONE_ROLE:-primary}" = primary ]; then
    cat >&2 <<BUSY
not submitted: the broker's own session of $KEY is $LIVE_STATE (its request, $LIVE_ID),
  and it holds the agent's Claude home without claiming a slot, so the primary slot this
  reads as free is not free:

    slot read:  ${CLONE_NAME:-?} (primary)
    its home:   ${CLONE_HOME:-$SETUP/claude_home}
    its job:    ${LIVE_SLURM:-not recorded in that request's status.yaml}

  Two sessions in one Claude home is what the slots exist to prevent. Until the broker
  has handed that session to Slurm, the queue cannot say it holds the first slot; that
  is usually under a minute, so run this again then.
BUSY
    exit 1
fi

# --- nothing of this agent is running: the broker starts it, and records it --------
if [ "${CLONE_ROLE:-primary}" = primary ] && [ -z "$HOST_ONLY" ]; then
    if [ $# -gt 0 ]; then
        echo "the broker builds the session's own command, so it takes none of: $*" >&2
        echo "start this one without them, or pass them to a second session, which runs the agent's run script" >&2
        exit 1
    fi
    echo "no session of $KEY is running, so this is the first one and the broker records it"
    cd "$JOBS"
    BROKER=(bash agent "$WANT" --batch --time "$TIME")
    [ -z "$RC" ] || BROKER+=(--rc "$RC")
    exec "${BROKER[@]}"
fi

# --- a second session: submitted here, as a reader ---------------------------------
# One CPU for a session that is not the primary. A reader reads, drafts and tests in its
# own workspace and the primary makes the writes, so two threads are two held for one
# (the user, 2026-10-19). The slot is read above, before the job is submitted, which is
# the only reason this can be asked of Slurm at all: a session the broker starts claims
# its slot inside the container, long after its allocation is fixed. Naming AGENT_JOB_CPUS
# still wins, so a reader can be given more for one launch.
if [ -z "${AGENT_JOB_CPUS:-}" ] && [ -n "$CLONE_ROLE" ] && [ "$CLONE_ROLE" != primary ]; then
    CPUS=1
fi
if [ -n "$CLONE_HOME" ] && [ "${CLONE_LOGGED_IN:-0}" != 1 ]; then
    cat >&2 <<REFUSED
not submitted: slot $CLONE_NAME has no login, so the session could not be reached remotely
  its Claude home:  $CLONE_HOME
  Claude Code opens a Remote Control session only for a browser sign-in, and every
  session slot has a Claude home of its own. A job starting there comes up at the login
  screen with nobody to answer it, which is how the 2:17 pm job of 2026-10-18 was lost
  (D-284).

  Sign that slot in once, on the login node:

    cd $JOBS && bash agent $WANT --new

  then type /login in the session that opens, finish in the browser, and stay in that
  session until it says you are signed in. After that this slot never asks again. Which
  slots are taken and which have spoken lately:

    python3 $META/tools/clones.py list $SETUP
REFUSED
    exit 1
fi

command -v sbatch >/dev/null || { echo "no sbatch here: run this on a login node" >&2; exit 1; }

LOGS="$SETUP/.job_sessions"
mkdir -p "$LOGS"
stamp="$(date +%Y%m%d_%H%M%S)"
log="$LOGS/$stamp.log"
job="$LOGS/$stamp.sbatch"

# The extra arguments, quoted as given, so a value with a space survives.
extra=""
# An alias that carries a project passes it to the run script as its first argument,
# which is where the launcher puts it too: the two agents that serve a named project
# bind that project alone, and without it a reader of `dotti-raft` would come up on the
# project the registry names as the default.
[ -z "$ALIAS_PROJECT" ] || extra+=" $(printf '%q' "$ALIAS_PROJECT")"
for a in "$@"; do extra+=" $(printf '%q' "$a")"; done

cat > "$job" <<EOF
#!/bin/bash
#SBATCH --job-name=$NAME
#SBATCH --partition=$PARTITION
#SBATCH --cpus-per-task=$CPUS
#SBATCH --mem=$MEM
#SBATCH --time=$TIME
#SBATCH --output=$log
#SBATCH --error=$log
# A session of $KEY you drive from a phone. Written by agent_job.sh at $stamp.
set -euo pipefail
cd $SETUP
export CLONE_RC_SUFFIX=job
exec $PY3 -c 'import pty,sys,os; os._exit(os.waitstatus_to_exitcode(pty.spawn(sys.argv[1:])))' \\
    bash $RUN$extra
EOF

jid="$(sbatch --parsable "$job")"
cat <<DONE
submitted $jid: $KEY as a Remote Control session
  slot:  ${CLONE_NAME:-read at startup} ${CLONE_ROLE:+($CLONE_ROLE, signed in)}
  named  after the slot it claims, with -job on the end, such as Hess-PM-Bill-job
  it appears in the Claude app once the job starts, which is usually under a minute
  runs:  $RUN
  log:   $log
  stop:  scancel -j $jid
  state: squeue -j $jid
  the name is settled when the session claims its slot, which may not be the one read
  here, so the job id is what stops it; `agent-stop $WANT` stops every job session of
  this agent whatever slot each took
DONE
