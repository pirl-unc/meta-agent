#!/usr/bin/env bash
# Start one agent of a project in the one-folder-per-agent tree from the login node:
# a tmux session named after the agent's job-system name, holding an interactive
# allocation, holding the agent's container, started by launch_agent.py from the
# project's agent_registry.yaml.
#
#     bash start_agent.sh <project> <agent> [--dry-run] [--cpus N] [--sign-in] [--run RUN_ID]
#     bash start_agent.sh Brudno_InVivoCART_2026 project_manager      # tmux session brudno-pm
#
# An agent that works on the whole system is started with its name alone, because there
# is no project to name: the Meta-Agent and the Resource Audit.
#
#     bash start_agent.sh meta                                        # tmux session meta-1
#
# Run it again while that session is open and the next session is a reader, in its own
# tmux session (meta-2): it reads everything the primary reads and writes only its own
# workspace, its own Claude home and the inboxes it may post into (ARC-CM19).
#
# tmux owns the login node's shell and the allocation lives inside it, so a dropped
# connection leaves the session running: `tmux attach -t brudno-pm` returns to it.
#
# Typed inside a tmux window, it takes that window over: the session is renamed for the
# agent and the allocation replaces the shell the name was typed in, so no session has to
# be killed first and the session's other windows keep running. A session that still
# holds an allocation of its own name is left alone, and the start opens its own.
# Where the interactive partition already holds this user's processors and this session
# would not fit, it starts on the batch partition instead and says so, rather than
# queueing behind the cap with nothing on the screen saying why.
# --dry-run prints what it would run and starts nothing, on any node, and names what
# would refuse the start: another session of the agent open, a home with no login.
# --sign-in is for the first start of an agent whose Claude home has never been signed
# in: one cpu, and no shell left holding the allocation when the session ends.
# --run RUN_ID starts the agent against an adversarial run (launch_agent.py --run): its
# tmux session is named for the run, so it never re-attaches to a production session.
#
# --job submits that same session as a batch job instead: no allocation of yours and no
# tmux, and it comes up in the Claude app for you to pick up. It is for an agent the job
# system's broker may not start, which is the Meta-Agent (host_only_agents in the job
# system's site.yaml); every other agent of this tree is asked for through the broker,
# which records, caps and endorses the request. The job carries the session's own name, so
# the launcher refuses it while a terminal session of that agent is open and one session
# per agent holds whichever way it was started (MQ42).
#
#     --rc NAME        what the session answers to in the Claude app (default <name>-job)
#     --time HH:MM:SS  how long the job may run (default 8:00:00)
#
# --stop cancels the batch session of an agent and leaves a session in a terminal alone.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# The tree holds this repository, and AGENT_WORK_TREE names it where the caller is not
# on the login node: a session inside a container, and the test on its fixture.
TREE="${AGENT_WORK_TREE:-$(cd "$HERE/../.." && pwd)}"
# Whose jobs to ask Slurm about. USER is unset in a container, where the tests run.
WHO="${USER:-$(id -un)}"
LAUNCH="$HERE/launch_agent.py"

# <project> <agent>, or <agent> alone for an agent that works on the whole system: the
# second word is the agent unless it is absent or an option.
PROJECT="${1:-}"; AGENT="${2:-}"; DRY=0; CPUS_WANTED=""; SIGN_IN=0; RUN=""
JOB=0; STOP=0; RC=""; TIME="8:00:00"
if [ -z "$AGENT" ] || [ "${AGENT#-}" != "$AGENT" ]; then
    AGENT="$PROJECT"; PROJECT=""
    shift 1 >/dev/null 2>&1 || true
else
    shift 2 >/dev/null 2>&1 || true
fi
while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY=1 ;;
        --sign-in) SIGN_IN=1 ;;
        --cpus)    CPUS_WANTED="${2:?--cpus needs a whole number}"; shift ;;
        --run)     RUN="${2:?--run needs a run id}"; shift ;;
        --job)     JOB=1 ;;
        --stop)    STOP=1 ;;
        --rc)      RC="${2:?--rc needs the name the session answers to}"; shift ;;
        --time)    TIME="${2:?--time needs HH:MM:SS}"; shift ;;
        *)         echo "start_agent: unknown option $1" >&2; exit 64 ;;
    esac
    shift
done
# A sign-in is an act at the keyboard: in a batch job it comes up at the sign-in screen
# with nobody there, which is how the 2:17 pm job of 2026-10-18 was lost (D-284).
[ "$JOB$SIGN_IN" = "11" ] && { echo "start_agent: --sign-in needs the keyboard, so it cannot be a job" >&2; exit 64; }
[ "$JOB$STOP" = "11" ] && { echo "start_agent: --job starts a session and --stop ends one; name one" >&2; exit 64; }
if [ -z "$AGENT" ] || [ "${AGENT#-}" != "$AGENT" ]; then
    sed -n '2,10p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2
    exit 64
fi

# The session's name: the project's short name from the machine config's project
# entry, or the registry's, and the agent's short name, as the job system names it.
read -r NAME PARTITION BATCH ILIMIT IFALLBACK < <(python3 - "$TREE" "$PROJECT" "$AGENT" <<'PY'
import sys, yaml, pathlib
tree, project, agent = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
config = yaml.safe_load((tree / "system" / "config.yaml").read_text()) or {}
meta_file = tree / "meta" / "agent_registry.yaml"
whole = (yaml.safe_load(meta_file.read_text()) or {}).get("agents") or [] if meta_file.exists() else []
slurm = ((config.get("jobs") or {}).get("slurm") or {})
part = slurm.get("interactive_partition") or "interact"
# Where a job of this session runs, for --job; the interactive partition is for a person.
batch = slurm.get("batch_partition") or "general"
# How many processors this user has on the interactive partition in all, and where a
# session that does not fit in what is left starts instead.
limit = slurm.get("interactive_cpu_limit") or 8
fallback = slurm.get("interactive_fallback_partition") or batch
if not project:
    # An agent that works on the whole system: its own entry, and no project in its name.
    entry = next((a for a in whole if a.get("name") == agent and a.get("needs_project") is False), None)
    if not entry:
        named = [a["name"] for a in whole if a.get("needs_project") is False]
        sys.exit(f"start_agent: {agent} is not an agent started without a project; "
                 f"those are {', '.join(named) or 'none'}")
    print(f"{entry.get('short') or agent} {part} {batch} {limit} {fallback}")
    raise SystemExit(0)
# The project's own configuration, in meta_data/ once its manager has moved it there
# (MQ53), as tools/project_files.py resolves it.
project_dir = tree / "analyses" / project
reg_file = next((f for f in (project_dir / "meta_data" / "agent_registry.yaml",
                             project_dir / "agent_registry.yaml") if f.exists()), None)
if reg_file is None:
    sys.exit(f"start_agent: {project} has no agent_registry.yaml, in {project_dir}/meta_data "
             f"or {project_dir}")
reg = yaml.safe_load(reg_file.read_text()) or {}
entry = next((a for a in reg.get("agents") or [] if a.get("name") == agent), None)
if not entry:
    # Loki and Heimdall belong to no project; they are started for one (meta/agent_registry.yaml).
    entry = next((a for a in whole if a.get("name") == agent and a.get("needs_project") is not False), None)
if not entry:
    if any(a.get("name") == agent and a.get("needs_project") is False for a in whole):
        sys.exit(f"start_agent: {agent} works on the whole system and is started with no "
                 f"project: `start_agent.sh {agent}`")
    sys.exit(f"start_agent: {reg_file} has no agent {agent}")
short = reg.get("short") or project.split("_")[0].lower()
print(f"{short}-{entry.get('short') or agent} {part} {batch} {limit} {fallback}")
PY
)

# The session's slot completes the name: every session is
# <analysis short name>-<agent type>-<slot>, and nothing in it says whether it is a batch
# job, because the partition says that (the user, 2026-10-29). The first session open
# takes the first slot and writes; every later one is a reader, and the launcher decides
# which before the container starts, because write access is a bind (ARC-CM18). This asks
# which slot that would be, so the allocation and the tmux session carry it; the start
# itself claims it, and a session opened in between takes it.
SLOT_LINE="$(python3 "$HERE/launch_agent.py" ${PROJECT:+$PROJECT }$AGENT --next-slot 2>/dev/null)"
SLOT="$(printf '%s' "$SLOT_LINE" | cut -d' ' -f1)"
SIGNED="$(printf '%s' "$SLOT_LINE" | cut -d' ' -f4)"
case "$SLOT" in
    ''|*[!0-9]*) SLOT=1 ;;
esac
NAME="$NAME-$SLOT"
RUN_ARG=""
if [ -n "$RUN" ]; then
    NAME="$NAME-run-${RUN##*_}"
    RUN_ARG=" --run $RUN"
fi

# One cpu, because an interactive session is a person typing: over 992 completed
# sessions the median used a fifth of a core and the ninetieth percentile half of one.
# Five kinds of agent rose above a core in their own sessions, because the person runs an
# analysis step or a fit inside them, and those take two (the user, 2026-10-29: the
# analysis agent at 1.54, transformation fidelity at 1.39, the RAFT assistant at 1.33,
# figure fidelity at 1.15 and statistics at 1.14). `--cpus N` beats both.
case "$AGENT" in
    analysis|transformation_fidelity|figure_fidelity|statistics|raft*|meta) CPUS=2 ;;
    *) CPUS=1 ;;
esac
CPUS_FROM="the work this kind of agent does in a session"
[ "$CPUS" = 1 ] && CPUS_FROM="one cpu, because an interactive session is a person typing"
# A reader runs nothing: it reads, drafts and queues, so it takes one cpu whatever its
# agent type does in its own session. The interactive pool is small and shared with
# every other session open, so a second session of one agent is not two cpus more.
if [ "$SLOT" != 1 ]; then
    CPUS=1
    CPUS_FROM="one cpu, because a reader reads and queues and runs nothing"
fi
# A sign-in is one act at the keyboard and no work at all: one cpu, and the allocation
# ends when the session does rather than leaving a shell holding it. Four homes signed in
# this way on 2026-10-29 left four allocations running afterwards, one of them for hours.
if [ "$SIGN_IN" = 1 ]; then
    CPUS=1
    CPUS_FROM="one cpu, because this is a sign-in"
fi
if [ -n "$CPUS_WANTED" ]; then
    case "$CPUS_WANTED" in
        ''|*[!0-9]*|0) echo "start_agent: --cpus takes a whole number: $CPUS_WANTED" >&2; exit 64 ;;
    esac
    CPUS="$CPUS_WANTED"; CPUS_FROM="your --cpus"
fi

# With no project the launcher takes the agent alone, so an empty PROJECT adds nothing.
LAUNCH_ARGS="${PROJECT:+$PROJECT }$AGENT$RUN_ARG"
START="python3 $LAUNCH $LAUNCH_ARGS"

# --- --stop: end the batch session of this agent ------------------------------------
# Only the one on the batch partition: a session in a terminal carries the same name, and
# cancelling by name alone would end the session the person is sitting at.
if [ "$STOP" = 1 ]; then
    command -v squeue >/dev/null || { echo "start_agent: no squeue here; run this on the login node" >&2; exit 1; }
    ids="$(squeue -h -u "$WHO" -n "$NAME" -p "$BATCH" -t R,PD -o '%i' 2>/dev/null || true)"
    if [ -z "$ids" ]; then
        echo "no batch session of $AGENT is running; a session in a terminal is left alone"
        exit 0
    fi
    # shellcheck disable=SC2086
    echo "stopping:" $ids
    # shellcheck disable=SC2086
    exec scancel $ids
fi

# --- --job: the same session on a compute node, to be picked up in the Claude app ---
if [ "$JOB" = 1 ]; then
    RC="${RC:-$NAME-job}"
    JOBDIR="$TREE/system/job_sessions"
    stamp="$(date +%Y%m%d_%H%M%S)"
    script="$JOBDIR/${stamp}_$NAME.sbatch"
    log="$JOBDIR/${stamp}_$NAME.log"
    DEBUG_IN="/claude_home/.claude/debug/job_${stamp}_$NAME.txt"
    # /usr/bin/python3 by preference: a python3 earlier on the PATH may be a venv that
    # exists only on the node the job was submitted from.
    PY3=/usr/bin/python3
    [ -x "$PY3" ] || PY3="$(command -v python3 || true)"
    [ -n "$PY3" ] || { echo "start_agent: no python3 on this node" >&2; exit 1; }
    # The tree this start was given, for a caller that named one; the launcher works it
    # out from its own location otherwise.
    # The image the session runs in, for the DNS check below: Claude Code looks names up
    # inside it, where the node's own lookup service is not used.
    SIF="$("$PY3" "$LAUNCH" $LAUNCH_ARGS --dry-run 2>/dev/null | grep -o '/[^ ()]*\.sif' | head -1)"
    TREE_ENV="# the launcher reads the tree from its own location"
    [ -z "${AGENT_WORK_TREE:-}" ] || TREE_ENV="export AGENT_WORK_TREE=$AGENT_WORK_TREE"
    JOBSCRIPT="$(cat <<EOF
#!/bin/bash
#SBATCH --job-name=$NAME
#SBATCH --partition=$BATCH
#SBATCH --cpus-per-task=$CPUS
#SBATCH --mem=16g
#SBATCH --time=$TIME
#SBATCH --output=$log
#SBATCH --error=$log
# A session of $AGENT on a compute node, answering to $RC in the Claude app. Written by
# start_agent.sh on the login node at $stamp, which submitted it and started nothing.
set -euo pipefail
$TREE_ENV
export RC_NAME=$RC
# A session that cannot resolve api.anthropic.com never reaches Anthropic, and Remote
# Control says only "Session creation failed". Give DNS a minute, then hand the session
# to another node, leaving out every node already found dead, three times at most.
# The lookup is made in a container mounted as launch_agent.py mounts the session's, since
# the node's own lookup can pass where the session's fails (2026-12-08).
dns_ok() { if [ -n "$SIF" ]; then apptainer exec --containall --no-mount home,cwd,hostfs,bind-paths --bind /etc/resolv.conf:/etc/resolv.conf:ro --bind /etc/hosts:/etc/hosts:ro "$SIF" getent hosts api.anthropic.com; else getent hosts api.anthropic.com; fi >/dev/null 2>&1; }
for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do
    dns_ok && break
    sleep 5
done
if ! dns_ok; then
    dead="\${AGENT_DEAD_NODES:+\$AGENT_DEAD_NODES,}\$(hostname -s)"
    echo "dns: \$(hostname -s) cannot resolve api.anthropic.com; dead so far: \$dead"
    if [ "\$(echo "\$dead" | tr ',' '\n' | wc -l)" -gt 3 ]; then
        echo "dns: four nodes without DNS; not resubmitting. Tell Research Computing: \$dead"
        exit 1
    fi
    sbatch --exclude="\$dead" --open-mode=append --export=ALL,AGENT_DEAD_NODES="\$dead" "$script"
    exit 0
fi
# Claude Code opens a Remote Control session only from a terminal, and a batch job has
# none: without a pseudo-terminal it falls back to print mode and stops for want of a
# prompt, which is how the first phone session died 17 seconds in. The job system's
# broker starts its own sessions the same way.
spawn='import pty,sys,os; os._exit(os.waitstatus_to_exitcode(pty.spawn(sys.argv[1:])))'
# Claude Code's debug log, in the session's own Claude home, which every container binds:
# the screen says only "Session creation failed" when Remote Control does not open.
exec $PY3 -c "\$spawn" $PY3 $LAUNCH $LAUNCH_ARGS --debug-file $DEBUG_IN
EOF
)"
    # What would stop this start, asked before anything is said as though a session were
    # on its way: another session of this agent open, which the launcher refuses inside
    # the job as well, and a Claude home with no login, which comes up at the sign-in
    # screen with nobody there (D-284, D-292). A dry run names both rather than printing
    # a page that reads as a success, which is how a session was waited for in the app
    # that no command had queued.
    held=""
    if command -v squeue >/dev/null 2>&1; then
        held="$(squeue -h -u "$WHO" -n "$NAME" -t R,PD -o '%i %P %T' 2>/dev/null || true)"
    fi
    HOME_DIR="$(python3 "$LAUNCH" $LAUNCH_ARGS --print-binds 2>/dev/null \
        | sed -n 's|^  \(.*\):/claude_home:rw$|\1|p' | head -1)"
    NO_LOGIN=0
    # An expired login is none: the job would come up, fail its first request and
    # reach no phone, so the slot report (SIGNED) refuses it as a missing one is.
    if [ -n "$HOME_DIR" ] && { [ ! -s "$HOME_DIR/.claude/.credentials.json" ] || [ "$SIGNED" = 0 ]; }; then
        NO_LOGIN=1
    fi
    if [ "$DRY" = 1 ]; then
        echo "nothing is submitted: --dry-run prints the script and starts no session."
        echo "a start without --dry-run would ask for:"
        echo "  slurm job:  $NAME ($BATCH, $CPUS cpus, 16g, $TIME)"
        echo "  in the app: $RC, from the moment the job starts"
        echo "  its log:    $log"
        if [ -n "$held" ]; then
            echo "and it would be refused: a session of $AGENT is open already, and one agent"
            echo "keeps one. End that session, or scancel this:"
            printf '  %s\n' "$held"
        fi
        if [ "$NO_LOGIN" = 1 ]; then
            echo "and it would be refused: $HOME_DIR holds no usable login. Sign it in once, in a"
            echo "terminal: bash $HERE/start_agent.sh ${PROJECT:+$PROJECT }$AGENT --sign-in"
        fi
        echo "+ sbatch $script, holding:"
        printf '%s\n' "$JOBSCRIPT" | sed 's/^/    /'
        exit 0
    fi
    echo "slurm job:    $NAME ($BATCH, $CPUS cpus, 16g, $TIME)"
    echo "in the app:   $RC, once the job starts, which is usually under a minute"
    echo "its log:      $log"
    echo "debug log:    $DEBUG_IN, inside its Claude home"
    command -v sbatch >/dev/null || { echo "start_agent: no sbatch here; run this on the login node" >&2; exit 1; }
    if [ -n "$held" ]; then
        echo "not submitted: a session of $AGENT is open already, and one agent keeps one:" >&2
        printf '  %s\n' "$held" >&2
        echo "  end that session, or scancel the job id above, then submit this again" >&2
        exit 1
    fi
    if [ "$NO_LOGIN" = 1 ]; then
        echo "not submitted: $HOME_DIR holds no usable login, so this session would come up at the" >&2
        echo "  sign-in screen with nobody there. Sign it in once, in a terminal:" >&2
        echo "    bash $HERE/start_agent.sh ${PROJECT:+$PROJECT }$AGENT --sign-in" >&2
        exit 1
    fi
    mkdir -p "$JOBDIR"
    printf '%s\n' "$JOBSCRIPT" > "$script"
    jid="$(sbatch --parsable "$script")"
    echo "submitted $jid: $AGENT as a Remote Control session"
    echo "  stop:  bash $HERE/start_agent.sh ${PROJECT:+$PROJECT }$AGENT --stop   (or scancel -j $jid)"
    echo "  state: squeue -j $jid"
    exit 0
fi

# The interactive partition gives this user a fixed number of processors in all, and a
# start that asks for more than is left is not refused: srun queues, the window sits
# there, and nothing on the screen says why. So what this user already holds there is
# counted first, pending requests included, because a request already queued is itself
# waiting on the same processors; a session that does not fit starts on the batch
# partition instead, which is slower to start and not capped at eight (the user,
# 2026-11-25). `interactive_cpu_limit` and `interactive_fallback_partition` in the machine
# config's slurm block set the number and where it falls back to; a fallback equal to
# the interactive partition turns the move off and leaves the start where it was.
PART_FROM=""
case "$ILIMIT" in ''|*[!0-9]*|0) ILIMIT=0 ;; esac
if [ "$ILIMIT" != 0 ] && [ "$IFALLBACK" != "$PARTITION" ] && command -v squeue >/dev/null 2>&1; then
    HELD="$({ squeue -h -u "$WHO" -p "$PARTITION" -t R,PD -o '%C' 2>/dev/null || true; } |
        awk '{ n += $1 } END { print n + 0 }')"
    case "$HELD" in ''|*[!0-9]*) HELD=0 ;; esac
    if [ "$((HELD + CPUS))" -gt "$ILIMIT" ]; then
        PART_FROM="$PARTITION already holds $HELD of your $ILIMIT processors and this session wants $CPUS"
        PARTITION="$IFALLBACK"
    fi
fi
INNER="$START; echo; echo \"the session ended; exit this shell to release the allocation\"; exec bash"
# A first session in a home with no login is the sign-in, and Remote Control is decided
# before it starts, so that session reaches no phone whatever the sign-in does. The line
# below says so where the person is looking, above the session rather than after it: on
# 2026-11-24 three sessions of two agents were worked in for an afternoon and none of
# them was in the app, because the note the launcher prints had scrolled past. No
# apostrophe in it: the whole command is passed to bash -lc inside single quotes.
if [ "$SIGNED" = 0 ] && [ "$SIGN_IN" != 1 ]; then
    INNER="echo \"this slot has a Claude home with no usable login, so this first session is the sign-in and reaches no phone: end it as soon as you are signed in, and the next session starts here by itself with Remote Control open\"; echo; $START; echo; echo \"signed in; starting the session again, because Remote Control opens only at a start whose home already has a login\"; $INNER"
fi
if [ "$SIGN_IN" = 1 ]; then
    # No shell after it: the allocation is released the moment the sign-in session ends.
    INNER="$START; echo \"signed in; the allocation is released\""
fi
ALLOC="srun --pty -p $PARTITION -t 8:00:00 --job-name=$NAME --cpus-per-task=$CPUS --mem=16g bash -lc '$INNER'"
# What the window runs, rather than what is typed into it. A window opened empty runs
# the login shell, and keys sent while that shell is still reading its startup files are
# read by nothing and lost: the window then sits at a prompt with the start never made,
# which is what it did on 2026-11-24 once the tree held enough registries to make that
# shell slow. As the window's own process there is no shell to race.
#
# The tail keeps the window open whatever happens, so a refusal from Slurm is on the
# screen to read instead of closing the window as it is printed.
WINDOW="$ALLOC; echo; echo \"the allocation ended or was refused; the lines above say which, and this window stays so you can read them\"; exec bash"
# The window this start was typed in, which the start takes over. Typing the next
# agent's name in the window the last one ran in used to leave that window open for good
# (the user, 2026-11-05), and a window already carrying the agent's own name was killed by
# the start running inside it, which ended the start too, so a session had to be killed by
# hand before every start (the user, 2026-12-09). Now the session is renamed for the
# agent and the pane the name was typed in is replaced by the allocation: nothing is
# killed, and the session's other windows go on running.
#
# A session that still holds an allocation of its own name is left as it is, because its
# name is how squeue finds that allocation, and the start opens a session of its own.
REUSE=""; REUSE_NOT=""
if [ -n "${TMUX:-}" ] && command -v tmux >/dev/null 2>&1; then
    CUR="$(tmux display-message -p '#S' 2>/dev/null || true)"
    if [ -z "$CUR" ]; then
        :
    elif ! command -v squeue >/dev/null 2>&1; then
        REUSE_NOT="no squeue here can say what $CUR holds, so it is left as it is"
    elif [ -n "$(squeue -h -u "$WHO" -n "$CUR" -t R,PD -o %i 2>/dev/null)" ]; then
        [ "$CUR" = "$NAME" ] || REUSE_NOT="$CUR still holds an allocation, so it is left as it is"
    else
        REUSE="$CUR"
    fi
fi

echo "tmux session: $NAME"
echo "allocation:   $PARTITION, $CPUS cpus, 16g, 8:00:00 ($CPUS_FROM)"
[ -z "$PART_FROM" ] || echo "              $PART_FROM, so this session starts on $PARTITION"
if [ -n "$REUSE" ]; then
    [ "$REUSE" = "$NAME" ] || echo "+ tmux rename-session -t $REUSE $NAME"
    echo "+ tmux respawn-pane -k \"$WINDOW\"  (the window this was typed in)"
else
    echo "+ tmux new-session -d -s $NAME \"$WINDOW\""
    echo "+ tmux attach -t $NAME"
fi
[ -z "$REUSE_NOT" ] || echo "$REUSE_NOT"
[ "$DRY" = 1 ] && exit 0

command -v tmux >/dev/null || { echo "start_agent: no tmux here; run this on the login node" >&2; exit 1; }
command -v srun >/dev/null || { echo "start_agent: no srun here; run this on the login node" >&2; exit 1; }
# A session whose allocation has gone holds a dead shell: attaching to it shows a
# prompt and starts nothing, which reads as "already running" and is not. The Slurm
# job carries the session's name, so its absence says the allocation is gone.
# The session being taken over is never killed: it is the one this script runs in.
if [ "$NAME" != "$REUSE" ] && tmux has-session -t "$NAME" 2>/dev/null; then
    # Killing a session ends whatever runs inside it, so this asks Slurm first and
    # leaves the session alone unless the answer is a clear "no job of that name".
    if ! command -v squeue >/dev/null 2>&1; then
        echo "$NAME exists, and no squeue here can say whether it holds an allocation:"
        echo "  it is left as it is."
    elif HELD="$(squeue -h -u "$WHO" -n "$NAME" -t R,PD -o %i 2>/dev/null)" &&
            [ -z "$HELD" ]; then
        echo "$NAME exists but holds no allocation, so it is replaced"
        tmux kill-session -t "$NAME"
    fi
fi
if [ "$NAME" != "$REUSE" ] && tmux has-session -t "$NAME" 2>/dev/null; then
    echo "$NAME is already running: attaching to it"
    [ -n "${TMUX:-}" ] || exec tmux attach -t "$NAME"
    tmux switch-client -t "$NAME"
    # The pane the name was typed in goes, and with it nothing else: a session with
    # other windows keeps them. The client has moved first, so no one is left detached.
    [ -z "$REUSE" ] || exec tmux kill-pane ${TMUX_PANE:+-t "$TMUX_PANE"}
    exit 0
fi
if [ -n "$REUSE" ]; then
    [ "$REUSE" = "$NAME" ] || tmux rename-session -t "$REUSE" "$NAME"
    # Replacing this pane's process ends this script, so it is the last thing done.
    exec tmux respawn-pane -k ${TMUX_PANE:+-t "$TMUX_PANE"} "$WINDOW"
fi
tmux new-session -d -s "$NAME" "$WINDOW"
[ -n "${TMUX:-}" ] || exec tmux attach -t "$NAME"
tmux switch-client -t "$NAME"
