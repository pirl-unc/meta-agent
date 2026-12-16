#!/usr/bin/env bash
# Self-test for the login-node launcher. It runs every path in --dry-run against a jobs
# folder it builds in a temporary directory, so it needs no Slurm, no tmux and no
# container: those are what the dry run stands in for.
#
#     bash tests/test_agent_host.sh
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/../tools/agent_host.sh"
FAILED=0
ok()   { echo "ok    $1"; }
fail() { echo "FAIL  $1"; [[ -z "${2:-}" ]] || echo "      got: $2"; FAILED=$((FAILED + 1)); }
has()  { case "$2" in *"$3"*) ok "$1" ;; *) fail "$1" "$2" ;; esac; }
hasnt(){ case "$2" in *"$3"*) fail "$1" "$2" ;; *) ok "$1" ;; esac; }

T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
J="$T/jobs"
mkdir -p "$J/versions/current/tools" "$J/tuning" "$J/spool/probe" "$T/setup_probe" "$T/with space"
touch "$J/versions/current/tools/session.py"
printf '#!/usr/bin/env bash\necho started\n' > "$T/setup_probe/run_probe.sh"
printf '#!/usr/bin/env bash\necho started\n' > "$T/with space/run_probe.sh"
cat > "$J/versions/current/site.yaml" <<YAML
host_only_agents:
  meta_agent: $T/setup_meta
agent_aliases:
  pr: probe
  PM: probe_manager
  some-serves: {agent: serves, project: some}
  other-serves: {agent: serves, project: other}
projects:
  Some_Project_2026: {path: $T/some, data: $T/some_data}
  Other_Project_2026: {path: $T/other, data: $T/other_data}
project_aliases:
  some: Some_Project_2026
  other: Other_Project_2026
agents:
  probe: {role: analysis, setup: $T/setup_probe, project: x}
  probe_manager: {role: project_manager, setup: $T/setup_probe, project: x}
  spaced: {role: analysis, setup: $T/with space, project: x}
  serves: {role: analysis, setup: $T/setup_probe, project: x, needs_project: true}
YAML
# Numbers nothing in the launcher repeats: a hardcoded allocation would not match them.
cat > "$J/tuning/policy.yaml" <<'YAML'
kinds:
  agent_session: {cpus: 4, mem: 16G, time: "04:00:00"}
heartbeat_stale_seconds: 120  # a comment on the same line, which must not reach the test
interactive_partition: debugq
YAML
fresh() { printf '%s host 1\n' "$(date +%s)" > "$J/spool/probe/.broker_heartbeat"; }
fresh

# A stand-in for the Meta-Agent's tools/clones.py, which the launcher asks which slot the
# start would take. It answers what FAKE_SLOT_ROLE says, or fails as the real one does
# when every slot is live, and records what it was asked.
mkdir -p "$T/setup_meta/tools"
cat > "$T/setup_meta/tools/clones.py" <<'PY_FAKE'
import os, sys
open(os.environ.get("FAKE_SLOT_LOG", "/dev/null"), "a").write(" ".join(sys.argv[1:]) + "\n")
if os.environ.get("FAKE_SLOT_FAIL"):
    sys.exit("every slot is live")
print("CLONE_NAME=Bill")
print("CLONE_SLOT=2")
print("CLONE_ROLE=" + os.environ.get("FAKE_SLOT_ROLE", "primary"))
PY_FAKE

run() { bash "$TOOL" --jobs "$J" --dry-run "$@" 2>&1; }

out="$(bash "$TOOL" --jobs "$J" --list 2>&1)"
has "--list names an agent the broker can start" "$out" "probe"
has "--list names the agent that is interactive only" "$out" "meta_agent"

out="$(run probe)"; st=$?
# The name carries the clone number: this agent's folder holds no run script that claims
# a slot, so this session is the only one of it and the number is 1 (the user,
# 2026-10-29). Where a run script does claim one, the prelude renames the job itself.
has "an interactive start opens tmux first" "$out" "+ tmux new-session -d -s probe-1"
has "and takes the allocation as the window's own process" "$out" "new-session -d -s probe-1 \"srun --pty"
hasnt "and types nothing into a shell that may still be starting" "$out" "send-keys"
has "and runs the agent's own script in it" "$out" "bash $T/setup_probe/run_probe.sh"
has "the allocation takes the tuning file's partition, memory and time" "$out" "debugq, 1 cpus, 16G, 04:00:00"

# The interactive partition gives this user a fixed number of cpus, and a start that asks
# for more than is left queues rather than refusing. What is held there is counted from
# squeue, pending requests included, and a session that does not fit starts on the
# fallback partition instead. The stand-in answers the cpu question from FAKE_HELD and
# every other question with nothing.
mkdir -p "$T/binq"
cat > "$T/binq/squeue" <<'SQ'
#!/usr/bin/env bash
case "$*" in
    *%C*) printf '%s' "${FAKE_HELD:-}" ;;
    *)    printf '' ;;
esac
SQ
chmod +x "$T/binq/squeue"
held() { PATH="$T/binq:$PATH" FAKE_HELD="$1" bash "$TOOL" --jobs "$J" --dry-run probe 2>&1; }
out="$(held "$(printf '4\n4\n')")"
has "a session that does not fit starts on the fallback partition" "$out" "allocation:   general,"
has "and says how many of the interactive cpus are held" "$out" \
    "debugq already holds 8 of your 8 cpus and this session wants 1"
out="$(held "$(printf '4\n3\n')")"
has "a session that fits stays on the interactive partition" "$out" "allocation:   debugq,"
hasnt "and nothing is said about moving it" "$out" "already holds"
has "the Slurm job carries the agent's name" "$out" "--job-name=probe"
[[ $st -eq 0 ]] && ok "an interactive dry run succeeds" || fail "an interactive dry run succeeds" "exit $st"

# A run script that claims no slot always starts the primary, whatever the slot tool says,
# and an interactive start is one cpu either way.
out="$(FAKE_SLOT_ROLE=reader run probe)"
has "an agent with no slot machinery is one cpu as well" "$out" "--cpus-per-task=1"

out="$(run probe_man)"
has "a unique part of a name is enough" "$out" "run_probe.sh"

# An agent that serves whichever analysis it is pointed at: the name says which, and a
# start that does not say it is refused rather than quietly taking the agent's default.
out="$(run serves)"; st=$?
has "a start that does not say which analysis is refused" "$out" "has to say which"
has "and the refusal names what to type instead" "$out" "some-serves"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"
out="$(run some-serves)"; st=$?
has "a name carrying the project runs the agent's script for it" "$out" "run_probe.sh some"
has "and the tmux session is named after that project" "$out" "+ tmux new-session -d -s some-serves"
has "and so is the allocation" "$out" "--job-name=some-serves"
[[ $st -eq 0 ]] && ok "and that succeeds" || fail "and that succeeds" "exit $st"
out="$(run other-serves)"
has "the other name carries the other analysis" "$out" "run_probe.sh other"
has "and is a second session rather than the first one again" "$out" "-s other-serves"
out="$(run some-serves --project other)"; st=$?
has "a name and a contradicting --project is refused" "$out" "contradicts"
[[ $st -ne 0 ]] && ok "and that is an error too" || fail "and that is an error too" "exit $st"
out="$(run serves --project other)"
has "the long form says it just as well" "$out" "run_probe.sh other"
has "and takes the same session name as the short one" "$out" "-s other-serves"
out="$(bash "$TOOL" --jobs "$J" --list 2>&1)"
has "--list shows a name that carries a project" "$out" "some-serves=serves --project some"
# A second session is a reader only where the run script claims a slot.
out="$(run probe --new)"; st=$?
has "a second session of an agent with no slot machinery is refused" "$out" "claims no slot"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"
printf '#!/usr/bin/env bash\nsource "$META_TOOLS/clone_prelude.sh"\n' > "$T/setup_probe/run_probe.sh"
out="$(run probe --new)"; st=$?
has "a second session is allowed where it claims one" "$out" "+ tmux new-session -d -s probe"
[[ $st -eq 0 ]] && ok "and that succeeds" || fail "and that succeeds" "exit $st"
# With nothing of this agent running, --new starts the first session and it keeps the
# plain name, so a shortcut can pass --new always. The suffixed name for a session that
# would collide needs a running tmux, which no container has, so it is not pinned here.
has "and with nothing running it is the plain name" "$out" "-s probe \"srun"

# An interactive allocation is one CPU, the primary and the reader alike (the user,
# 2026-10-29): a session is a person typing, and the work that rises above a core runs as
# a job, sized from that job's own record. The policy can raise it with interactive_cpus.
SL="$T/slot.log"
out="$(FAKE_SLOT_LOG="$SL" FAKE_SLOT_ROLE=primary run probe --new)"
has "the primary is allocated one cpu" "$out" "--cpus-per-task=1"
has "and says why" "$out" "debugq, 1 cpus, 16G, 04:00:00 (one cpu, because an interactive session is a person typing)"
has "the slot is read in the agent's own setup, under its short name" "$(cat "$SL")" "next $T/setup_probe --home $T/setup_probe/claude_home --short pr"
out="$(FAKE_SLOT_ROLE=reader run probe --new)"
has "a reader is allocated one cpu" "$out" "--cpus-per-task=1"
has "a reader says the same" "$out" "debugq, 1 cpus, 16G, 04:00:00 (one cpu, because an interactive session is a person typing)"
out="$(FAKE_SLOT_ROLE=reader run probe)"
has "without --new a start that would be a reader is one cpu too" "$out" "--cpus-per-task=1"
# More than one cpu where the work inside the session needs it: the flag, which wins
# over everything, and the agent's own entry in site.yaml (the user, 2026-10-29: "some of
# the interactive sessions need more than 1").
out="$(run probe --new --cpus 4)"
has "the flag asks for more cpus" "$out" "--cpus-per-task=4"
has "and the launcher says the number is yours" "$out" "(your --cpus)"
out="$(run probe --new --cpus two)"; st=$?
[[ $st -ne 0 ]] && ok "a cpus value that is not a number is refused" \
    || fail "a cpus value that is not a number is refused" "exit $st"
cp "$J/versions/current/site.yaml" "$J/site.keep"
sed -i 's/^\(  probe: {role: analysis[^}]*\)}/\1, interactive_cpus: 3}/' "$J/versions/current/site.yaml"
out="$(run probe --new)"
has "an agent's own entry raises its interactive allocation" "$out" "--cpus-per-task=3"
has "and the launcher names where it came from" "$out" "(site.yaml, this agent's interactive_cpus)"
out="$(run probe --new --cpus 1)"
has "the flag still wins over the agent's entry" "$out" "--cpus-per-task=1"
mv "$J/site.keep" "$J/versions/current/site.yaml"

# The one way back to more than one cpu interactively: this location says so.
cp "$J/tuning/policy.yaml" "$J/tuning/policy.keep"
printf 'interactive_cpus: 3\n' >> "$J/tuning/policy.yaml"
out="$(run probe --new)"
has "the policy can raise an interactive allocation" "$out" "--cpus-per-task=3"
# The launcher names the file it read, by the path it resolved, because the tuning files
# are no longer always inside the jobs folder (MQ96, site.yaml's paths.tuning).
has "and the launcher names the file it read" "$out" "policy.yaml, interactive_cpus)"
mv "$J/tuning/policy.keep" "$J/tuning/policy.yaml"

# The same value, with the tuning folder outside the jobs folder, which is where the fold
# of the nested repositories puts it.
mkdir -p "$T/resource_audit/output/tuning"
cp "$J/tuning/policy.yaml" "$T/resource_audit/output/tuning/policy.yaml"
printf 'interactive_cpus: 4\n' >> "$T/resource_audit/output/tuning/policy.yaml"
cp "$J/versions/current/site.yaml" "$J/site.keep"
printf 'paths:\n  tuning: %s\n' "$T/resource_audit/output/tuning" \
    | cat - "$J/site.keep" > "$J/versions/current/site.yaml"
out="$(run probe --new)"
has "a policy outside the jobs folder is read where site.yaml names it" "$out" "--cpus-per-task=4"
mv "$J/site.keep" "$J/versions/current/site.yaml"

out="$(FAKE_SLOT_FAIL=1 FAKE_SLOT_ROLE=reader run probe --new)"; st=$?
has "a slot tool that fails still gives one cpu" "$out" "--cpus-per-task=1"
[[ $st -eq 0 ]] && ok "and the start is not refused for it" || fail "and the start is not refused for it" "exit $st"
: > "$SL"
out="$(FAKE_SLOT_LOG="$SL" FAKE_SLOT_ROLE=reader run some-serves --new)"
has "a session for one analysis reads the slot under that analysis's short name" "$(cat "$SL")" "--short some-serves"

out="$(run rob)"; st=$?
has "a name matching several agents is refused" "$out" "names several agents"
[[ $st -ne 0 ]] && ok "and the refusal is an error" || fail "and the refusal is an error" "exit $st"

out="$(run probe)"
has "an exact name wins over the agents it is part of" "$out" "+ tmux new-session -d -s probe \"srun"
out="$(run nothing_like_this)"; st=$?
has "an unknown name is refused" "$out" "is not an agent"
[[ $st -ne 0 ]] && ok "and that refusal is an error too" || fail "and that refusal is an error too" "exit $st"

out="$(run spaced)"; st=$?
has "a run script path needing quotes is refused rather than mangled" "$out" "needs quoting"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"

out="$(SLURM_JOB_ID=4242 run probe)"
has "inside an allocation it says so" "$out" "inside Slurm job 4242"
hasnt "and allocates nothing further" "$out" "srun"

# Starting from inside a tmux session, which is where the person already is most of the
# time. tmux refuses `attach` from inside one, so the launcher switches the client to the
# agent's session instead (the user, 2026-10-18).
out="$(TMUX=/tmp/tmux-1000/default,1,0 run probe)"
has "inside tmux the client is switched to the agent's session" "$out" "+ tmux switch-client -t probe"
hasnt "and no attach is printed, which tmux would refuse there" "$out" "tmux attach"
out="$(run probe)"
has "outside tmux it attaches as it always did" "$out" "+ tmux attach -t probe"

# What it runs rather than what it prints: a fake tmux on PATH records every call, so the
# path that used to end in a refused attach is exercised. A fake srun is there for the
# check that srun exists; executing it is a failure, because the allocation belongs
# inside the tmux window and not around it.
L="$T/tmux.log"
: > "$L"
out="$(TMUX=inside PATH="$HERE/fakebin:$PATH" FAKE_TMUX_LOG="$L" bash "$TOOL" --jobs "$J" probe 2>&1)"
has "and switching is what actually runs" "$(cat "$L")" "switch-client -t probe"
hasnt "with no attach among the calls" "$(cat "$L")" "attach"
hasnt "and the allocation is typed into the window, not run here" "$out" "fake srun was executed"
: > "$L"
out="$(PATH="$HERE/fakebin:$PATH" FAKE_TMUX_LOG="$L" bash "$TOOL" --jobs "$J" probe 2>&1)"
has "outside tmux attaching is what actually runs" "$(cat "$L")" "attach -t probe"
: > "$L"
out="$(TMUX=inside PATH="$HERE/fakebin:$PATH" FAKE_TMUX_LOG="$L" FAKE_TMUX_SESSIONS=probe bash "$TOOL" --jobs "$J" probe 2>&1)"
has "a session already running is joined by switching too" "$(cat "$L")" "switch-client -t probe"
has "and it says that is what it did" "$out" "switching this client to it"
hasnt "and no second session is started" "$(cat "$L")" "new-session"

# The window the start was typed in, which closes as the agent's own window opens, so
# the window of an agent already finished with is not left open on a dead shell (the
# user, 2026-11-05).
mkdir -p "$T/slurm_leave"
: > "$T/slurm_leave/queue"
inside() {                       # <session the client is in> [a row for the fake queue]
    printf '%s' "${2:-}" > "$T/slurm_leave/queue"
    TMUX=inside FAKE_TMUX_SESSION="$1" PATH="$HERE/fakebin:$PATH" \
        FAKE_SLURM_DB="$T/slurm_leave" bash "$TOOL" --jobs "$J" --dry-run probe 2>&1
}
out="$(inside gamer-1)"
has "the window the start was typed in closes as the new one opens" "$out" \
    "+ tmux kill-session -t gamer-1"
out="$(inside gamer-1_1431)"
has "a second session's window, which carries the time, closes too" "$out" \
    "+ tmux kill-session -t gamer-1_1431"
out="$(inside gamer-1 '9|gamer-1|RUNNING|c1|0:10')"
has "a window that still holds an allocation stays open" "$out" "still holds an allocation"
hasnt "and is not killed" "$out" "kill-session"
out="$(inside mywork)"
has "a tmux session of the person's own stays open" "$out" "is not named as an agent's window"
hasnt "and is not killed" "$out" "kill-session"
out="$(inside probe)"
hasnt "the window being started is never the window being closed" "$out" "kill-session"
out="$(FAKE_TMUX_SESSION=gamer-1 run probe)"
hasnt "a start outside tmux closes nothing" "$out" "kill-session"
# What it runs: the client moves to the new window before the old one is killed, because
# the kill ends every process in the old window, this script among them.
: > "$L"
TMUX=inside FAKE_TMUX_SESSION=gamer-1 PATH="$HERE/fakebin:$PATH" FAKE_TMUX_LOG="$L" \
    FAKE_SLURM_DB="$T/slurm_leave" bash "$TOOL" --jobs "$J" probe >/dev/null 2>&1
has "the client is moved to the new window" "$(cat "$L")" "switch-client -t probe"
has "and the window left behind is killed" "$(cat "$L")" "kill-session -t gamer-1"
leave_order="$(grep -n -e switch-client -e kill-session "$L" | cut -d: -f1 | tr '\n' ' ')"
case "$leave_order" in
    *" "*) a="${leave_order%% *}"; b="${leave_order#* }"; b="${b%% *}"
           [[ "$a" -lt "$b" ]] && ok "the client moves before the old window is killed" \
               || fail "the old window is killed before the client moves" "$(cat "$L")" ;;
    *) fail "the client did not move, or the old window was not killed" "$(cat "$L")" ;;
esac
: > "$L"
TMUX=inside FAKE_TMUX_SESSION=gamer-1 PATH="$HERE/fakebin:$PATH" FAKE_TMUX_LOG="$L" \
    FAKE_TMUX_SESSIONS=probe FAKE_SLURM_DB="$T/slurm_leave" \
    bash "$TOOL" --jobs "$J" probe >/dev/null 2>&1
has "joining a session already running closes the old window too" "$(cat "$L")" \
    "kill-session -t gamer-1"


out="$(run probe --batch)"
has "a batch start hands the request to the broker's session tool" "$out" "tools/session.py probe"
hasnt "and submits nothing itself" "$out" "sbatch"
out="$(run probe --batch --rc Probe-job)"
has "a batch session can be named for the phone" "$out" "--remote-control Probe-job"
out="$(run probe --rc Probe-job)"; st=$?
has "and naming an interactive one that way is refused" "$out" "named by its own run script"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"

out="$(run probe --batch --time 02:00:00)"
has "a time override reaches the session tool" "$out" "--time 02:00:00"

out="$(run meta --batch)"; st=$?
has "the Meta-Agent cannot be started by the broker" "$out" "has no entry"
[[ $st -ne 0 ]] && ok "and asking for that is an error" || fail "and asking for that is an error" "exit $st"
out="$(run meta)"
has "the Meta-Agent still starts interactively" "$out" "+ tmux new-session -d -s meta_agent"

# A short name a person types beats any partial match, and case does not matter: `pr`
# would otherwise match both probes (the user, 2026-10-17).
out="$(run pr)"
has "a short name from the configuration names one agent" "$out" "+ tmux new-session -d -s probe \"srun"
out="$(run PM)"
has "and it is case-insensitive" "$out" "run_probe.sh"
out="$(bash "$TOOL" --jobs "$J" --list 2>&1)"
has "--list prints the short names" "$out" "pr=probe"

# An agent that prepares work for one project of several is told which, and the name
# reaches the run script rather than claude (the user, 2026-10-17).
out="$(run probe --project Some_Project_2026)"
has "a named project reaches the run script as its first argument" "$out" "run_probe.sh Some_Project_2026"
out="$(run probe --batch --project Some_Project_2026)"
has "and a batch start passes it as the session tool's own key" "$out" "--project project:Some_Project_2026"
# The registry takes the name site.yaml lists, so a short name is resolved before the
# request is written; the interactive path above leaves it to the agent's run script.
out="$(run probe --batch --project some)"
has "a short name reaches the session tool as the listed project name" "$out" "--project project:Some_Project_2026"
out="$(run probe --batch --project OTHER)"
has "and a short name is case-insensitive" "$out" "--project project:Other_Project_2026"
out="$(run probe --batch --project project)"; st=$?
has "a name matching several projects is refused" "$out" "names several projects"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"
out="$(run probe --batch --project nosuch)"; st=$?
has "a name matching no project is refused, naming the ones there are" "$out" "Some_Project_2026"
[[ $st -ne 0 ]] && ok "and that is an error too" || fail "and that is an error too" "exit $st"
out="$(run probe --project "two words")"; st=$?
has "a project name needing quotes is refused rather than mangled" "$out" "needing quotes"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"
out="$(SLURM_JOB_ID=4242 run probe --project Some_Project_2026)"
has "inside an allocation the project is passed too" "$out" "run_probe.sh Some_Project_2026"

# Inside an allocation nothing is allocated and no tmux window is opened, so a missing
# tmux must not refuse the start. This one runs for real rather than as a dry run: the
# dry run skips every check for a missing tool, which is why it passed while a start
# from inside an interactive allocation was refused on a compute node with no tmux (the
# user, 2026-10-19). Neither tmux nor srun is installed in the image these tests run in.
mkdir -p "$T/setup_here"
printf '#!/usr/bin/env bash\necho "the agent started for $*"\n' > "$T/setup_here/run_here.sh"
cat >> "$J/versions/current/site.yaml" <<YAML
  here: {role: analysis, setup: $T/setup_here, project: x}
YAML
out="$(SLURM_JOB_ID=4242 bash "$TOOL" --jobs "$J" here --project Some_Project_2026 2>&1)"; st=$?
has "inside an allocation the agent starts here, with no tmux on PATH" "$out" "the agent started for Some_Project_2026"
hasnt "and nothing says tmux is missing" "$out" "tmux is not on PATH"
[[ $st -eq 0 ]] && ok "and the start succeeds" || fail "and the start succeeds" "exit $st"

printf '%s host 1\n' "$(( $(date +%s) - 900 ))" > "$J/spool/probe/.broker_heartbeat"
out="$(run probe --batch)"; st=$?
has "a stale broker heartbeat with no broker job stops a batch start" "$out" "no broker job is queued"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"
# The same stale heartbeat with the loop between jobs, which is what a release leaves:
# the request is written and waits for it (the user, 2026-10-29).
SDB="$T/slurm"; mkdir -p "$SDB"
printf '7000001|broker|RUNNING|c1|0:04\n' > "$SDB/queue"
out="$(PATH="$HERE/fakebin:$PATH" FAKE_SLURM_DB="$SDB" bash "$TOOL" --jobs "$J" --dry-run probe --batch 2>&1)"; st=$?
has "a stale heartbeat with a broker job queued writes the request" "$out" "starts when it comes back"
hasnt "and does not refuse it" "$out" "nothing will start"
[[ $st -eq 0 ]] && ok "and the start succeeds" || fail "and the start succeeds" "exit $st"
: > "$SDB/queue"
out="$(PATH="$HERE/fakebin:$PATH" FAKE_SLURM_DB="$SDB" bash "$TOOL" --jobs "$J" --dry-run probe --batch 2>&1)"; st=$?
has "and with no broker job in the queue it is refused again" "$out" "no broker job is queued"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"
rm -f "$J/spool/probe/.broker_heartbeat"
out="$(run probe --batch)"; st=$?
has "no heartbeat at all stops it as well" "$out" "has not run"
[[ $st -ne 0 ]] && ok "and that is an error" || fail "and that is an error" "exit $st"
fresh

echo
if [[ $FAILED -eq 0 ]]; then echo "every check passed"; else echo "$FAILED check(s) failed"; fi
exit $(( FAILED > 0 ))
