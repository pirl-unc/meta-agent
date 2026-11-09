#!/usr/bin/env bash
# Self-test for clone_prelude.sh.
#
# What it pins is the one thing a reader session must not get wrong: a writable
# bind it should not have. The run script builds one list, and a reader's list
# is derived from it, so a bind added to an agent later cannot be forgotten
# here. The checks are on the argument list, not on a running container:
# nothing in this file starts Apptainer.
#
#     bash /workspace/tools/test_clone_prelude.sh
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
failed=0
ok()   { echo "ok    $1"; }
fail() { echo "FAIL  $1"; failed=$((failed + 1)); }
check() { if [ "$2" = "$3" ]; then ok "$1"; else fail "$1: expected [$3], got [$2]"; fi; }

tmp="$(mktemp -d)"
setup="$tmp/an_agent"
mkdir -p "$setup/comms/inbox/done" "$setup/claude_home"
other="$tmp/another_agent"
mkdir -p "$other/comms/inbox"

export CLONES_PY="$HERE/clones.py"
source "$HERE/clone_prelude.sh"

# The first session is the primary and its binds are left exactly as they were.
clone_claim "$setup" "$setup/claude_home" >/dev/null
check "the first session is the primary" "$CLONE_ROLE" "primary"
INBOX_ROOTS=("$setup" "$other")
BINDS=(--bind "$setup:/workspace:rw" --bind "/refs:/refs:ro")
before="${BINDS[*]}"
clone_binds BINDS
check "a primary's bind list is untouched" "${BINDS[*]}" "$before"

# The second session is a reader: every rw becomes ro, and the exceptions are
# added after, where Apptainer applies them over what is beneath.
clone_claim "$setup" "$setup/claude_home" >/dev/null
check "the second session is a reader" "$CLONE_ROLE" "reader"
BINDS=(--bind "$setup:/workspace:rw" --bind "$setup/claude_home:/claude_home:rw"
       --bind "$setup:/managed/an_agent:rw" --bind "/refs:/refs:ro"
       --bind "$tmp/spool:/jobs/spool:rw")
clone_binds BINDS
joined="${BINDS[*]}"

case "$joined" in
  *"$setup:/managed/an_agent:rw"*) fail "the agent's own tree is no longer writable" ;;
  *"$setup:/managed/an_agent:ro"*) ok "the agent's own tree is read-only to a reader" ;;
  *) fail "the agent's own tree is bound at all" ;;
esac
case "$joined" in
  *"/jobs/spool:rw"*) fail "the job spool stays read-only, so a reader starts nothing" ;;
  *"/jobs/spool:ro"*) ok "the job spool stays read-only, so a reader starts nothing" ;;
  *) fail "the job spool is bound at all" ;;
esac
case "$joined" in
  *"$CLONE_WORKSPACE:/workspace:rw"*) ok "it writes its own workspace" ;;
  *) fail "it writes its own workspace" ;;
esac
case "$joined" in
  *"$CLONE_HOME:/claude_home:rw"*) ok "and its own Claude home, never the agent's" ;;
  *) fail "and its own Claude home, never the agent's" ;;
esac
case "$joined" in
  *"$setup/comms/inbox:$setup/comms/inbox:rw"*) ok "the agent's inbox is its one door" ;;
  *) fail "the agent's inbox is its one door" ;;
esac
case "$joined" in
  *"$other/comms/inbox:$other/comms/inbox:rw"*) ok "and another agent's inbox, so it can send work there" ;;
  *) fail "and another agent's inbox, so it can send work there" ;;
esac
# Apptainer keeps the first mount at a destination and refuses the rest, so the
# agent's own workspace and home must be gone from the list, not merely turned
# read-only underneath the reader's own (2026-10-17).
case "$joined" in
  *"$setup:/workspace:ro"*) fail "the agent's own workspace is dropped, not laid under the reader's" ;;
  *) ok "the agent's own workspace is dropped, not laid under the reader's" ;;
esac
dests=""
for ((n = 0; n < ${#BINDS[@]}; n++)); do
    [ "${BINDS[n]}" = "--bind" ] || continue
    dests="$dests$(clone_dest "${BINDS[n + 1]}")
"
done
dupes="$(printf '%s' "$dests" | sort | uniq -d | tr '\n' ' ')"
check "no destination is bound twice" "$dupes" ""

# The name a session answers to on the phone carries its slot, the primary included.
# Every case below that does not name a machine clears AGENT_MACHINE, so that what it
# pins is the name itself rather than the name on the machine the test happens to run
# on: with the variable inherited, five of these passed where the machine has no name
# and failed where it has one.
check "a session's remote-control name carries its slot" \
    "$(AGENT_MACHINE= clone_rc Meta)" "Meta-$CLONE_NAME"
case "$(AGENT_MACHINE= clone_rc Meta)" in Meta-*) ok "and it begins with the agent's short name" ;;
  *) fail "and it begins with the agent's short name" ;; esac
# And where the machine has a name, that leads, because this agent runs on every
# machine and two of its sessions in one phone list are told apart by nothing else.
check "a named machine leads the remote-control name" \
    "$(AGENT_MACHINE=longleaf clone_rc Meta)" "longleaf-Meta-$CLONE_NAME"
check "and a machine with no name adds nothing to it" \
    "$(AGENT_MACHINE= clone_rc Meta)" "Meta-$CLONE_NAME"

# A session submitted as a job says so in its name, so the phone shows which is which.
check "a job's name says how it was started" \
      "$(AGENT_MACHINE= CLONE_RC_SUFFIX=job clone_rc Meta)" "Meta-$CLONE_NAME-job"

# One root named twice, which a project manager's own list does: the inbox is bound
# once, because a second mount at one destination is refused (2026-10-17).
INBOX_ROOTS=("$setup" "$setup" "$other")
BINDS=(--bind "/refs:/refs:ro")
clone_binds BINDS
twice=$(printf '%s\n' "${BINDS[@]}" | grep -c "^$setup/comms/inbox:" || true)
check "a root named twice is bound once" "$twice" "1"
INBOX_ROOTS=("$setup" "$other")

# An analysis agent binds parts of its own workspace read-only inside it. A reader's
# workspace is its own, so those nested binds have nothing to sit in and would put the
# primary's content inside the reader's drafting folder (2026-10-17).
BINDS=(--bind "$setup/workspace:/workspace:rw"
       --bind "$setup/workspace/audit:/workspace/audit:ro"
       --bind "$setup/claude_home:/claude_home:rw"
       --bind "/refs:/refs:ro")
clone_binds BINDS
case "${BINDS[*]}" in
  *"/workspace/audit"*) fail "a bind nested in the reader's own workspace is dropped" ;;
  *) ok "a bind nested in the reader's own workspace is dropped" ;;
esac
case "${BINDS[*]}" in
  *"/refs:/refs:ro"*) ok "and a bind outside it is kept" ;;
  *) fail "and a bind outside it is kept" ;;
esac

# The guard refuses a writable directory without the sentinel, so a bound inbox
# carries one.
if [ -f "$setup/comms/inbox/.allow_agent_work" ]; then
  ok "an inbox a reader may post into is marked writable for the guard"
else
  fail "an inbox a reader may post into is marked writable for the guard"
fi

# The exceptions come last in the list. Nothing depends on that any more, now
# that a destination they take is dropped from the rest, but a reader's own
# workspace reads better at the end of the command than in the middle of it.
ro_at=$(awk -v s="$joined" 'BEGIN{print index(s, "/managed/an_agent:ro")}')
rw_at=$(awk -v s="$joined" 'BEGIN{print index(s, "/claude_home:rw")}')
if [ "$rw_at" -gt "$ro_at" ]; then
  ok "the writable binds come after the read-only ones"
else
  fail "the writable binds come after the read-only ones"
fi

# What the reader is told it may write has to be what was bound. A reader was
# sent to `/meta_agent/comms/inbox/`, a path inside a read-only mount, under a
# folder name this agent had already stopped using (2026-10-17).
clone_claim "$setup" "$setup/claude_home" >/dev/null
python3 "$HERE/clone_setup.py" "$setup" "$CLONE_WORKSPACE" \
        --name "$CLONE_NAME" --agent Test >/dev/null
BINDS=(--bind "$setup:/workspace:rw" --bind "$setup:/managed/an_agent:rw"
       --bind "/refs:/refs:ro")
clone_binds BINDS
rules="$CLONE_WORKSPACE/CLAUDE.md"
if grep -q 'clone-writable' "$rules"; then
  fail "the launcher replaces the marker with the paths it bound"
else
  ok "the launcher replaces the marker with the paths it bound"
fi
if grep -qF "\`$setup/comms/inbox\`" "$rules"; then
  ok "the reader is given the inbox path that was bound, not one inside a read-only mount"
else
  fail "the reader is given the inbox path that was bound, not one inside a read-only mount"
fi
for claimed in $(grep -o '^\* `[^`]*`' "$rules" | tr -d '*` '); do
  case " ${BINDS[*]} " in
    *" --bind $claimed:$claimed:rw "*|*":$claimed:rw "*) ;;
    *) fail "every path the reader is told it may write is bound rw: $claimed" ;;
  esac
done
ok "every path the reader is told it may write is bound rw"

# And the other direction, which is how a writable bind went unlisted: the tree in
# `agent_work` was added to the bind list after `clone_binds` had written the list, so
# a reader was told everything but its own workspace, home and inboxes was read-only
# while it could write there (a reader session, 2026-10-28).
for i in "${!BINDS[@]}"; do
  [ "${BINDS[i]}" = "--bind" ] || continue
  spec="${BINDS[i + 1]}"
  case "$spec" in *":rw") ;; *) continue ;; esac
  dest="${spec%:rw}"; dest="${dest##*:}"
  grep -qF "\`$dest\`" "$rules" || fail "every rw bind is named in the reader's list: $dest"
done
ok "every rw bind is named in the reader's list"

# A run script's own writable bind, named before clone_binds: a reader gets it and is
# told what it is.
CLONE_EXTRA_BINDS=(--bind "$tmp/tree:$tmp/tree:rw")
CLONE_EXTRA_NOTE="the one-folder-per-agent tree"
mkdir -p "$tmp/tree"
python3 "$HERE/clone_setup.py" "$setup" "$CLONE_WORKSPACE" \
        --name "$CLONE_NAME" --agent Test >/dev/null
BINDS=(--bind "$setup:/workspace:rw" --bind "/refs:/refs:ro")
clone_binds BINDS
case " ${BINDS[*]} " in
  *" --bind $tmp/tree:$tmp/tree:rw "*) ok "a run script's own writable bind reaches a reader" ;;
  *) fail "a run script's own writable bind reaches a reader" ;;
esac
if grep -qF "\`$tmp/tree\` : the one-folder-per-agent tree" "$CLONE_WORKSPACE/CLAUDE.md"; then
  ok "and the reader is told what it is"
else
  fail "and the reader is told what it is"
fi
unset CLONE_EXTRA_BINDS CLONE_EXTRA_NOTE

# A run script runs under `set -e`, which this file does not, so the reader path
# is exercised once in a subshell that does. One `((i++))` whose value was 0
# ended a launch at the first bind with nothing printed, and a folder with no
# inbox would end `clone_writable` the same way (2026-10-17).
if ( set -euo pipefail
     INBOX_ROOTS=("$setup" "$tmp/an_agent_with_no_inbox")
     STRICT=(--bind "$setup:/managed/an_agent:rw" --bind "/refs:/refs:ro")
     clone_binds STRICT
     [ "${#STRICT[@]}" -ge 8 ] ); then
  ok "the reader path survives a run script's set -e"
else
  fail "the reader path survives a run script's set -e"
fi

# What the claim records is what the next launch tests against: this script's
# own pid, not the pid of the python that wrote the file, and the Slurm job id
# when there is one. Without them a launch waits out the silence window after a
# session that has already died (D-285). A setup of its own, so the slots this
# file has already taken do not decide which name these claims get.
fresh="$tmp/a_fresh_agent"
mkdir -p "$fresh/comms/inbox/done" "$fresh/claude_home"
SLURM_JOB_ID=5561564 clone_claim "$fresh" "$fresh/claude_home" >/dev/null
claim="$fresh/comms/clones/$CLONE_NAME/claim.yaml"
check "the claim records the launcher's own pid" \
      "$(awk '$1 == "pid:" {print $2}' "$claim")" "$$"
check "and the Slurm job id the launcher was given" \
      "$(awk '$1 == "job_id:" {print $2}' "$claim" | tr -d "'\"")" "5561564"
check "and the host, so a later launch knows whether the pid is its own to test" \
      "$(awk '$1 == "host:" {print $2}' "$claim")" "$(hostname)"
alone="$tmp/an_agent_outside_slurm"
mkdir -p "$alone/comms/inbox/done" "$alone/claude_home"
( unset SLURM_JOB_ID
  clone_claim "$alone" "$alone/claude_home" >/dev/null
  job="$(awk '$1 == "job_id:" {print $2}' \
         "$alone/comms/clones/$CLONE_NAME/claim.yaml" | tr -d "'\"")"
  [ -z "$job" ] ) \
  && ok "a launch outside Slurm records no job id and still claims" \
  || fail "a launch outside Slurm records no job id and still claims"

# What the session is called in the queue. The slot is certain only once it is claimed,
# so the name is set here rather than where the job was submitted. `scontrol` is stubbed:
# nothing in this file reaches Slurm.
stub="$tmp/bin"
mkdir -p "$stub"
cat > "$stub/scontrol" <<'STUB'
#!/usr/bin/env bash
echo "$@" >> "$SCONTROL_SAW"
STUB
chmod +x "$stub/scontrol"
export SCONTROL_SAW="$tmp/scontrol.saw"
named="$tmp/a_named_agent"
mkdir -p "$named/comms/inbox/done" "$named/claude_home"
PATH="$stub:$PATH" SLURM_JOB_ID=5618279 clone_claim "$named" "$named/claude_home" Hess-PM >/dev/null
check "the first session is slot 1" "$CLONE_SLOT" "1"
check "and its Slurm job is renamed after the agent and the slot" \
      "$(cat "$SCONTROL_SAW")" "update JobId=5618279 JobName=hess-pm-1"
check "the name on the phone keeps the slot's own name, from the one short name given" \
      "$(AGENT_MACHINE= clone_rc)" "Hess-PM-Bob"
: > "$SCONTROL_SAW"
PATH="$stub:$PATH" SLURM_JOB_ID=5618280 CLONE_RC_SUFFIX=job \
    clone_claim "$named" "$named/claude_home" Hess-PM >/dev/null
check "a second session is slot 2" "$CLONE_SLOT" "2"
check "and a session submitted as a job is named the same way, the partition being what says it is one" \
      "$(cat "$SCONTROL_SAW")" "update JobId=5618280 JobName=hess-pm-2"
check "while the name on the phone, which has no partition to read, still says it" \
      "$(AGENT_MACHINE= CLONE_RC_SUFFIX=job clone_rc)" "Hess-PM-Bill-job"
: > "$SCONTROL_SAW"
quiet="$tmp/an_unnamed_agent"
mkdir -p "$quiet/comms/inbox/done" "$quiet/claude_home"
PATH="$stub:$PATH" SLURM_JOB_ID=5618281 clone_claim "$quiet" "$quiet/claude_home" >/dev/null
[ ! -s "$SCONTROL_SAW" ] \
  && ok "a run script that names no short name leaves the job's name alone" \
  || fail "a run script that names no short name leaves the job's name alone"
outside="$tmp/an_agent_in_a_terminal"
mkdir -p "$outside/comms/inbox/done" "$outside/claude_home"
( unset SLURM_JOB_ID
  PATH="$stub:$PATH" clone_claim "$outside" "$outside/claude_home" Hess-PM >/dev/null
  [ ! -s "$SCONTROL_SAW" ] ) \
  && ok "and a session outside Slurm has no job to rename" \
  || fail "and a session outside Slurm has no job to rename"

# The login a session uses: the Claude home it starts in, which is the slot's own,
# because every session a launcher starts is remote-controlled and Claude Code opens
# Remote Control only for a browser sign-in (D-292). A login kept anywhere else is read
# by nothing, however a launcher names it, and no credentials file is bound into a
# session at all (D-312). A setup of its own, because these checks start sessions and
# the slots already taken above would decide which names they get.
shared="$tmp/an_agent_signed_in"
mkdir -p "$shared/comms/inbox/done" "$shared/claude_home/.claude"
printf '{"claudeAiOauth":{}}\n' > "$shared/claude_home/.claude/.credentials.json"
login_dir="$tmp/a_login_kept_elsewhere"
mkdir -p "$login_dir/login"
printf 'a-long-lived-token\n' > "$login_dir/login/oauth_token"
printf '{"claudeAiOauth":{"refreshToken":"x"}}\n' > "$login_dir/login/.credentials.json"
LOGIN_AT="/claude_home/.claude/.credentials.json"
# Both ways a launcher could have named a login: the variable, and the resources tree
# whose login folder the withdrawn design fell back to. Each check below sets both.
export AGENT_RESOURCES_DIR="$login_dir"

# Nothing is bound and nothing is exported, in either role: a bind of this file is what
# the image's guard refused, twice, and a token in the environment is what Remote
# Control refuses (D-291, D-292, D-312).
clone_claim "$shared" "$shared/claude_home" >/dev/null
check "the first session is the primary" "$CLONE_ROLE" "primary"
INBOX_ROOTS=("$shared")
BINDS=(--bind "$shared:/workspace:rw" --bind "$shared/claude_home:/claude_home:rw")
was="${BINDS[*]}"
( unset APPTAINERENV_CLAUDE_CODE_OAUTH_TOKEN
  CLONE_LOGIN="$login_dir/login/.credentials.json" clone_binds BINDS >/dev/null
  [ "${BINDS[*]}" = "$was" ] && [ -z "${APPTAINERENV_CLAUDE_CODE_OAUTH_TOKEN:-}" ] ) \
  && ok "a primary binds no login and exports no token" \
  || fail "a primary binds no login and exports no token"
( unset APPTAINERENV_CLAUDE_CODE_OAUTH_TOKEN
  CLONE_LOGIN="$login_dir/login/.credentials.json" clone_binds BINDS 2>/dev/null \
    | grep -qF "login: this session's own Claude home" ) \
  && ok "and says the login it will use is its own home's" \
  || fail "and says the login it will use is its own home's"
[ -s "$shared/claude_home/.claude/.credentials.json" ] \
  && ok "and the login that home holds is left exactly as it is" \
  || fail "and the login that home holds is left exactly as it is"

# A reader, whose home is the slot's and has never been signed in: it is said plainly,
# because that session comes up at a sign-in screen and reaches nobody.
clone_claim "$shared" "$shared/claude_home" >/dev/null
check "the second session is a reader" "$CLONE_ROLE" "reader"
python3 "$HERE/clone_setup.py" "$shared" "$CLONE_WORKSPACE" \
        --name "$CLONE_NAME" --agent Test >/dev/null
BINDS=(--bind "$shared:/workspace:rw" --bind "$shared/claude_home:/claude_home:rw"
       --bind "/refs:/refs:ro")
was="${BINDS[*]}"
( unset APPTAINERENV_CLAUDE_CODE_OAUTH_TOKEN
  CLONE_LOGIN="$login_dir/login/.credentials.json" clone_binds BINDS >/dev/null
  [ -z "${APPTAINERENV_CLAUDE_CODE_OAUTH_TOKEN:-}" ] ) \
  && ok "a reader is given no token either" \
  || fail "a reader is given no token either"
case "${BINDS[*]}" in
  *"$LOGIN_AT"*) fail "and no credentials file is bound into a reader: ${BINDS[*]}" ;;
  *) ok "and no credentials file is bound into a reader" ;;
esac
( CLONE_LOGIN="$login_dir/login/.credentials.json" clone_binds BINDS 2>&1 >/dev/null \
    | grep -qF "has no login" ) \
  && ok "and a slot that has never been signed in is named as such" \
  || fail "and a slot that has never been signed in is named as such"
if grep -qF "$LOGIN_AT" "$CLONE_WORKSPACE/CLAUDE.md"; then
  fail "and the reader's rule file names no login among the paths it may write"
else
  ok "and the reader's rule file names no login among the paths it may write"
fi

# A file bound read-write, which the image's guard refuses once the allocation is taken
# and the slot is claimed. The launcher says so first, names the bind, and gives the
# slot back (D-312).
refused="$tmp/an_agent_binding_a_file"
mkdir -p "$refused/comms/inbox/done" "$refused/claude_home/.claude"
printf '{"claudeAiOauth":{}}\n' > "$refused/claude_home/.claude/.credentials.json"
printf 'a file somebody bound\n' > "$refused/a_file_bound_read_write"
clone_claim "$refused" "$refused/claude_home" >/dev/null
INBOX_ROOTS=("$refused")
BINDS=(--bind "$refused:/workspace:rw" --bind "$refused/claude_home:/claude_home:rw"
       --bind "$refused/a_file_bound_read_write:/claude_home/.claude/.credentials.json:rw")
out="$(clone_binds BINDS 2>&1 >/dev/null)"; status=$?
check "a file bound read-write refuses the launch" "$status" "1"
case "$out" in *"a_file_bound_read_write is a file bound read-write"*)
      ok "and the message names the bind, not the rule alone" ;;
  *) fail "and the message names the bind, not the rule alone: $out" ;; esac
case "$out" in *"free again"*) ok "and the slot is given back, so the next launch is not pushed down the list" ;;
  *) fail "and the slot is given back: $out" ;; esac

# The empty placeholder the shared bind needed as a mount point. Nothing is mounted on
# it now, and a session that found one would read it as its login and reach nobody.
placeholder="$tmp/an_agent_with_a_placeholder"
mkdir -p "$placeholder/comms/inbox/done" "$placeholder/claude_home/.claude"
printf '{}\n' > "$placeholder/claude_home/.claude/.credentials.json"
clone_claim "$placeholder" "$placeholder/claude_home" >/dev/null
INBOX_ROOTS=("$placeholder")
BINDS=(--bind "$placeholder:/workspace:rw" --bind "$placeholder/claude_home:/claude_home:rw")
clone_binds BINDS 2>/dev/null >/dev/null
[ ! -e "$placeholder/claude_home/.claude/.credentials.json" ] \
  && ok "an empty placeholder left by the shared bind is removed" \
  || fail "an empty placeholder left by the shared bind is removed"

echo
if [ "$failed" -gt 0 ]; then echo "$failed check(s) failed"; exit 1; fi
echo "every check passed"
