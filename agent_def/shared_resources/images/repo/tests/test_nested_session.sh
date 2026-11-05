#!/usr/bin/env bash
# A session inside a session is refused. The container's runscript is the guard, so an
# apptainer verb typed inside the container reaches it as Claude's first prompt and
# starts a second session, whose reply comes back as the output of that command: text
# that reads as the agent's own report, inside tool output. The guard exports a marker
# into the session it starts, and every process descended from that session carries it.
#
#   bash tests/test_nested_session.sh
#
# Runs anywhere: no case here starts Claude, as long as the guard under test has the
# refusal. Against a guard that does not, the first case starts a session and hangs
# until it is killed, which is the fault itself and the reason to run this only against
# a guard from 0.1.17 on.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GUARD="${GUARD:-}"
for cand in "$HERE/../agent_guard.sh" "$HERE/agent_guard.sh" /usr/local/bin/agent-guard; do
    [ -n "$GUARD" ] && break
    [ -r "$cand" ] && GUARD="$cand"
done
[ -n "$GUARD" ] || { echo "no agent_guard.sh to check"; exit 1; }
echo "checking $GUARD"

fails=0
ok()   { echo "ok   $1"; }
bad()  { echo "FAIL $1"; shift; [ $# -gt 0 ] && echo "      $*"; fails=$((fails + 1)); }

# 1. Inside a session, a start that would run Claude is refused before it runs.
out="$(AGENT_SESSION=1 bash "$GUARD" "sed -n '1,10p' /opt/lenstools/src/metadata.py" 2>&1)"
status=$?
if [ "$status" = 64 ]; then
    ok "a second session is refused"
else
    bad "a second session is refused: exit $status, expected 64" "$out"
fi
if printf '%s' "$out" | grep -q "exec, run, shell"; then
    ok "the refusal names the verbs that lead to it"
else
    bad "the refusal names the verbs that lead to it" "$out"
fi

# 2. The two modes that start no session still work inside one.
out="$(AGENT_SESSION=1 bash "$GUARD" --check 2>&1)"; status=$?
if [ "$status" = 0 ] || [ "$status" = 64 ]; then
    case "$out" in
        *"already running in this container"*) bad "--check still reports the binds" "$out" ;;
        *) ok "--check still reports the binds, refused or not, on its own grounds" ;;
    esac
else
    bad "--check still reports the binds: exit $status" "$out"
fi
out="$(AGENT_SESSION=1 bash "$GUARD" --exec printf 'ran\n' 2>/dev/null)"
if [ "$out" = "ran" ]; then
    ok "--exec still runs its program"
else
    bad "--exec still runs its program" "got \"$out\""
fi

# 3. With no marker set, nothing refuses on these grounds: the message belongs to the
#    nested case alone. Checked through --exec, which reaches the same point without
#    starting anything.
out="$(unset AGENT_SESSION; bash "$GUARD" --exec printf 'ran\n' 2>&1)"
case "$out" in
    *"already running in this container"*) bad "a first session is not refused" "$out" ;;
    *) ok "a first session is not refused" ;;
esac

echo
if [ "$fails" -gt 0 ]; then
    echo "$fails case(s) failed"
    exit 1
fi
echo "every case passed"
