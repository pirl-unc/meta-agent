#!/bin/bash
# Rewrites every agent's four hooks from the Meta-Agent's installer, so that the
# session-start collision check knows which project a session of the same agent type
# serves. Until it is run, a project's evaluator refuses to work while the same
# evaluator of another project is running, and the refused session writes no result.
#
# **On a login node:** on the host, not in an agent session. It prints one line per
# agent folder and ends with the count. Running it again rewrites the same four hook
# files from the same templates and changes nothing else.
#
# The Meta-Agent cannot do this itself: an agent's own folder inside a project is
# read-only to it, which is why this is handed over rather than run there.
set -euo pipefail

ROOT=${ROOT:-/proj/bgvincentlab/users/dbortone/agent_work}
INBOX=$ROOT/meta/tools/inbox.py
SITE=$ROOT/meta/agent_def/shared_resources/jobs/versions/current/site.yaml

count=0
install_into() {                       # $1 the agent's folder, $2 extra flags
    [ -d "$1" ] || { echo "skipped    $1 (no such folder)"; return; }
    python3 "$INBOX" "$1" --install ${2:-} >/dev/null
    echo "installed  $1"
    count=$((count + 1))
}

# Every agent of every project, from that project's own registry: its folder is the
# agent's name under the project.
for reg in "$ROOT"/analyses/*/meta_data/agent_registry.yaml; do
    project=$(dirname "$(dirname "$reg")")
    while read -r agent; do
        install_into "$project/$agent"
    done < <(python3 -c "
import yaml
for a in yaml.safe_load(open('$reg')).get('agents') or []:
    print(a['name'])
")
done

# The agents that belong to no project, each where the job system says its setup is.
while read -r ws; do
    install_into "$ws"
done < <(python3 -c "
import yaml
site = yaml.safe_load(open('$SITE'))
for name in ('loki', 'heimdall', 'raft', 'resource_audit'):
    row = (site.get('agents') or {}).get(name) or {}
    if row.get('setup'):
        print(row['setup'])
")

# The Meta-Agent's own workspace keeps no outbox: nothing is above it.
install_into "$ROOT/meta" --no-outbox

echo "$count agent folder(s) have the current hooks"
