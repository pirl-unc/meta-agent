#!/usr/bin/env bash
# Self-test for tools/agent_job.sh: which route it takes, what it refuses, and what it
# submits.
#
#   bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/tools/test_agent_job.sh
#
# Nothing here submits a job, starts a container or reaches the broker. The script under
# test is pointed at a temporary jobs folder with AGENT_JOBS and given a stub `sbatch` on
# its PATH and a stub `agent` in that folder, so what is pinned is the decision it makes
# and the job script it writes. The real tools/ is used, not a copy, so the slot and
# login checks under test are the ones that run on the host.
#
# Run it on the host: the script is written for the host's shell, and the agent image's
# coreutils are not the host's.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UNDER_TEST="$HERE/agent_job.sh"
REPO="$(cd "$HERE/.." && pwd)"
FAILED=0

expect() {                  # <ok|fail> <what>
    if [ "$1" = ok ]; then printf 'ok    %s\n' "$2"
    else printf 'FAIL  %s\n' "$2"; FAILED=$((FAILED + 1)); fi
}
has() {                     # <file> <text> <what>
    if grep -qF -- "$2" "$1"; then expect ok "$3"; else expect fail "$3 ($2)"; fi
}
says() {                    # <output> <text> <what>
    case "$1" in *"$2"*) expect ok "$3" ;; *) expect fail "$3: $1" ;; esac
}

# A jobs folder and one agent's setup, as site.yaml describes them. The setup's run
# script sources clone_prelude, which is what makes a second session safe; the login is
# the caller's to add.
tree() {                    # prints the root
    local root; root="$(mktemp -d)"
    mkdir -p "$root/jobs/versions/current" "$root/jobs/spool" \
             "$root/pm/claude_home/.claude" "$root/pm/comms/clones"
    cat > "$root/jobs/versions/current/site.yaml" <<YAML
agent_aliases:
  hess-pm: project_manager_Hess_DH82_Neoantigen_2026
agents:
  project_manager_Hess_DH82_Neoantigen_2026:
    role: project_manager
    setup: $root/pm
YAML
    printf '{"hasCompletedOnboarding": true}\n' > "$root/pm/claude_home/.claude.json"
    { echo '# source "$META_TOOLS/clone_prelude.sh"'
      echo 'echo "would start the agent"'; } > "$root/pm/run_manager.sh"
    # The broker route, which this script hands over to rather than reaching itself.
    cat > "$root/jobs/agent" <<'STUB'
#!/usr/bin/env bash
echo "$@" > "$TEST_BROKER"
echo "would ask the broker"
STUB
    chmod +x "$root/jobs/agent"
    cat > "$root/bin_sbatch" <<'STUB'
#!/usr/bin/env bash
for a in "$@"; do case "$a" in -*) ;; *) echo "$a" > "$TEST_SUBMITTED" ;; esac; done
echo 4242
STUB
    mkdir -p "$root/bin"
    mv "$root/bin_sbatch" "$root/bin/sbatch"
    chmod +x "$root/bin/sbatch"
    # The Slurm queue, as `id|name` lines in a file the case writes.
    printf '#!/usr/bin/env bash\ncat "$TEST_QUEUE" 2>/dev/null\nexit 0\n' > "$root/bin/squeue"
    chmod +x "$root/bin/squeue"
    : > "$root/queue"
    printf '%s' "$root"
}

# A session of this agent that the broker started: live in the spool, claiming no slot.
broker_running() {          # <root> [slurm job id]
    local req="$1/jobs/spool/project_manager_Hess_DH82_Neoantigen_2026/20261019_000923_session"
    mkdir -p "$req"
    printf 'kind: agent_session\njob_id: 20261019_000923_session\n' > "$req/job.yaml"
    { echo "state: RUNNING"; [ -z "${2:-}" ] || echo "slurm_job_id: '$2'"; } > "$req/status.yaml"
    # Slurm has it too, under the name the broker gives its session (D-288).
    [ -z "${2:-}" ] || echo "$2|hess-pm-1-job" >> "$1/queue"
}

run() {                     # <root> [args...]: the script under test, with the stubs
    local root="$1"; shift
    PATH="$root/bin:$PATH" AGENT_JOBS="$root/jobs" \
        TEST_SUBMITTED="$root/submitted" TEST_BROKER="$root/broker" TEST_QUEUE="$root/queue" \
        bash "$UNDER_TEST" "$@" 2>&1
}

# 1. Nothing of this agent is running: the broker is asked, and nothing is submitted here.
first="$(tree)"
printf '{}\n' > "$first/pm/claude_home/.claude/.credentials.json"
out="$(run "$first" hess-pm --rc Hess-PM-job)"; status=$?
[ "$status" = 0 ] && expect ok "a first session is handed to the broker" \
                  || { expect fail "a first session is handed to the broker"; echo "$out"; }
says "$out" "the first one and the broker records it" "and it says which route it took"
if [ -f "$first/broker" ]; then
    has "$first/broker" "hess-pm --batch --time 8:00:00 --rc Hess-PM-job" "with the name you gave it for the phone"
else expect fail "with the name you gave it for the phone (the broker was never reached)"; fi
[ -e "$first/submitted" ] && expect fail "nothing is submitted by this script" \
                          || expect ok "nothing is submitted by this script"

# 2. A session the broker started is live and holds the first slot by its job's name, so
# a reader goes, and nothing has to be written into the slot table for it.
# This is the case the script exists for: `hess-pm-job` used to refuse it outright.
busy="$(tree)"
printf '{}\n' > "$busy/pm/claude_home/.claude/.credentials.json"
broker_running "$busy" 5618279
mkdir -p "$busy/pm/comms/clones/Bill/claude_home/.claude"
printf '{}\n' > "$busy/pm/comms/clones/Bill/claude_home/.claude/.credentials.json"
out="$(run "$busy" hess-pm)"; status=$?
[ "$status" = 0 ] && expect ok "a second session is submitted as a reader" \
                  || { expect fail "a second session is submitted as a reader"; echo "$out"; }
says "$out" "Bill (reader, signed in)" "and takes the next slot, which is a reader"
[ -e "$busy/pm/comms/clones/Bob/claim.yaml" ] \
    && expect fail "no claim is written for the broker's session: the queue answers for it" \
    || expect ok "no claim is written for the broker's session: the queue answers for it"
[ -e "$busy/broker" ] && expect fail "the broker is not asked for a second session" \
                      || expect ok "the broker is not asked for a second session"
script="$(cat "$busy/submitted" 2>/dev/null || echo /dev/null)"
has "$script" "--job-name=hess-pm-2-job" "the Slurm job says the agent, the slot it would take and that it is a job"
has "$script" "export CLONE_RC_SUFFIX=job" "the session's name on the phone ends in -job"
has "$script" "bash $busy/pm/run_manager.sh" "it runs the agent's own run script"
has "$script" "import pty" "under a pseudo-terminal, which Remote Control needs"

# 3. The same, with the reader slot never signed in: nothing is submitted.
bare="$(tree)"
printf '{}\n' > "$bare/pm/claude_home/.claude/.credentials.json"
broker_running "$bare" 5618279
out="$(run "$bare" hess-pm)"; status=$?
[ "$status" = 1 ] && expect ok "a reader slot with no login is refused" \
                  || expect fail "a reader slot with no login is refused (status $status)"
[ -e "$bare/submitted" ] && expect fail "nothing is submitted when it refuses" \
                         || expect ok "nothing is submitted when it refuses"
says "$out" "has no login" "the refusal says the slot cannot sign in"
says "$out" "bash agent hess-pm --new" "and gives the one command that signs it in"

# 4. A live broker session not yet handed to Slurm: the queue cannot answer for it, so
# the primary is refused rather than taken under a session about to start.
blind="$(tree)"
printf '{}\n' > "$blind/pm/claude_home/.claude/.credentials.json"
broker_running "$blind"
out="$(run "$blind" hess-pm)"; status=$?
[ "$status" = 1 ] && expect ok "a broker session with no job id refuses the primary slot" \
                  || expect fail "a broker session with no job id refuses the primary slot (status $status)"
says "$out" "Until the broker" "and says what it is waiting for"
[ -e "$blind/submitted" ] && expect fail "nothing is submitted when the home is held" \
                          || expect ok "nothing is submitted when the home is held"

# 5. Extra arguments on a first session, which the broker builds its own command for.
args="$(tree)"
printf '{}\n' > "$args/pm/claude_home/.claude/.credentials.json"
out="$(run "$args" hess-pm --model opus)"; status=$?
[ "$status" = 1 ] && expect ok "arguments the broker cannot pass are refused, not dropped" \
                  || expect fail "arguments the broker cannot pass are refused, not dropped (status $status)"
says "$out" "takes none of: --model opus" "and names them"

# 6. Extra arguments on a second session, which runs the agent's run script.
pass="$(tree)"
printf '{}\n' > "$pass/pm/claude_home/.claude/.credentials.json"
broker_running "$pass" 5618279
mkdir -p "$pass/pm/comms/clones/Bill/claude_home/.claude"
printf '{}\n' > "$pass/pm/comms/clones/Bill/claude_home/.claude/.credentials.json"
out="$(run "$pass" hess-pm --model opus)"; status=$?
[ "$status" = 0 ] && expect ok "a second session takes the arguments you gave it" \
                  || { expect fail "a second session takes the arguments you gave it"; echo "$out"; }
has "$(cat "$pass/submitted" 2>/dev/null || echo /dev/null)" "--model opus" \
    "and passes them through to Claude Code"

# 7. A name site.yaml does not know, and a run script that claims no slot.
out="$(run "$first" nosuchagent)"; status=$?
[ "$status" = 1 ] && expect ok "an unknown agent is refused" \
                  || expect fail "an unknown agent is refused (status $status)"
says "$out" "is not an agent in" "and says where the names come from"

# A name the broker builds from a project's own registry, which this script does not start:
# the refusal names the two routes rather than sending the reader after a missing name.
treeproj="$(tree)"
mkdir -p "$treeproj/project/meta_data"
cat > "$treeproj/project/meta_data/agent_registry.yaml" <<YAML
short: brudno
job_system: true
agents:
- name: project_manager
  short: pm
YAML
cat >> "$treeproj/jobs/versions/current/site.yaml" <<YAML
paths:
  meta_agent: $treeproj/meta
layout_projects:
  Brudno_InVivoCART_2026:
    path: $treeproj/project
YAML
out="$(run "$treeproj" brudno-pm)"; status=$?
[ "$status" = 1 ] && expect ok "an agent of a project in the tree is refused here" \
                  || expect fail "an agent of a project in the tree is refused here (status $status)"
says "$out" "start_agent.sh Brudno_InVivoCART_2026 project_manager" "and names the session you drive"
says "$out" "tools/session.py brudno-pm" "and names the unattended one"

noslot="$(tree)"
printf '{}\n' > "$noslot/pm/claude_home/.claude/.credentials.json"
echo 'echo "would start the agent"' > "$noslot/pm/run_manager.sh"
out="$(run "$noslot" hess-pm)"; status=$?
[ "$status" = 1 ] && expect ok "an agent whose run script claims no slot is refused" \
                  || expect fail "an agent whose run script claims no slot is refused (status $status)"
says "$out" "claims no session slot" "and says why a second session would collide"

# 8. An agent the broker may not start, as the Meta-Agent is: the same script submits
# its run script for the first session too, and names the job after the slot.
host="$(tree)"
mkdir -p "$host/meta/claude_home/.claude" "$host/meta/comms/clones"
printf '{}\n' > "$host/meta/claude_home/.claude/.credentials.json"
{ echo '# source "$META_TOOLS/clone_prelude.sh"'; echo 'echo "would start"'; } > "$host/meta/run_meta.sh"
printf 'host_only_agents:\n  meta_agent: %s/meta\n' "$host" >> "$host/jobs/versions/current/site.yaml"
sed -i 's/^agent_aliases:/agent_aliases:\n  meta: meta_agent/' "$host/jobs/versions/current/site.yaml"
out="$(run "$host" meta)"; status=$?
[ "$status" = 0 ] && expect ok "a host-only agent's first session is submitted here" \
                  || { expect fail "a host-only agent's first session is submitted here"; echo "$out"; }
[ -e "$host/broker" ] && expect fail "and the broker is not asked for it" \
                      || expect ok "and the broker is not asked for it"
script="$(cat "$host/submitted" 2>/dev/null || echo /dev/null)"
has "$script" "--job-name=meta-1-job" "its job is named by the agent's short name and the slot"
has "$script" "bash $host/meta/run_meta.sh" "and it runs that agent's own run script"

echo
if [ "$FAILED" = 0 ]; then echo "all checks passed"; else echo "$FAILED check(s) failed"; fi
exit $((FAILED > 0))
