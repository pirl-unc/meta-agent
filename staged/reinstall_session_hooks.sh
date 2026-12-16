#!/bin/bash
# Rewrites every agent's hooks and skill links from the Meta-Agent's installer, and
# writes that tree's copy of the three tools an agent runs inside its own container:
# asks.py, checkouts.py and session_checkout.py. An agent of a project binds none of
# the Meta-Agent's tree, so those copies are what it runs and a fix at the source
# reaches them only here.
#
# What it carries now:
#   - the ask tool's fallback for an agent whose folder is inside a project. It was the
#     literal path /workspace, which such a project does not bind, so writing an ask
#     ended in "Read-only file system" and every agent of every project had no route
#     for a decision the user must make (2026-11-10).
#   - the check-out tool leaving a digests/ folder alone, so a session writing its own
#     digest is not told to check the path out first.
#   - the check-out hook and its tool, which keep the sessions of one agent from
#     overwriting each other's work, and a link to the session-checkouts skill. The
#     hook does nothing in an agent whose folder has no comms/checkouts/, which the
#     launcher creates at the first start of a clone that writes.
#   - the session-start collision check, which tells a session of an agent type from
#     the same type's session on another project.
#
# **On a login node:** on the host, not in an agent session. It prints one line per
# agent folder and ends with the count. Running it again rewrites the same hook
# files from the same templates and changes nothing else.
#
# The Meta-Agent cannot do this itself: an agent's own folder inside a project is
# read-only to it, which is why this is handed over rather than run there.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}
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

# The agents that belong to no project. The fold put three of them inside this agent's
# own folder, under agent_def/, and the job system's site.yaml still names the archived
# older layout for two of them and nothing for the Resource Audit, so the folders are
# named here from the layout they are in.
for ws in "$ROOT"/meta/agent_def/loki "$ROOT"/meta/agent_def/heimdall \
          "$ROOT"/meta/agent_def/resource_audit \
          /vast/som/bgvincentlab/users/dbortone/raft_assistant_agent; do
    install_into "$ws"
done

# The Meta-Agent's own workspace keeps no outbox: nothing is above it.
install_into "$ROOT/meta" --no-outbox

echo "$count agent folder(s) have the current hooks"
