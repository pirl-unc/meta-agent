#!/bin/bash
# Creates each project's own communicator folder, the way every other agent of a project
# has one, and installs its channel, its hooks and the three skills every agent holds.
#
# **On a login node:** on the host, not in an agent session. It prints one line per
# project and ends with "every project has its communicator". Running it again changes
# nothing: each step is skipped where it is already done.
#
# Neither the Meta-Agent nor a project manager can do this: a project tree is read-only
# to the Meta-Agent but for its meta_data folder, its PROJECT_RULES.md and its manager's
# inbox, and a manager writes only its own folder and the inboxes of the agents it
# commissions.
set -euo pipefail

TREE=${TREE:-/proj/bgvincentlab/users/dbortone/agent_work}
INBOX=$TREE/meta/tools/inbox.py

titles=(
    "Dotti_B7H3CART_2026|Dotti B7-H3 CAR-T 2026"
    "Brudno_InVivoCART_2026|Brudno In Vivo CAR-T 2026"
    "Hess_DH82_Neoantigen_2026|Hess DH82 Neoantigen 2026"
    "Binder_Selection_Model|Binder Selection Model"
)

for row in "${titles[@]}"; do
    project=${row%%|*}
    title=${row##*|}
    agent=$TREE/analyses/$project/communicator
    echo "== $project"
    mkdir -p "$agent/output"
    touch "$agent/.allow_agent_work"

    if [ ! -f "$agent/CLAUDE.md" ]; then
        cat > "$agent/CLAUDE.md" <<RULES
# $title: Communicator

@/general_rules/ALL_AGENT_RULES.md
@/agent_rules/AGENT_TYPE_RULES.md
@/project/PROJECT_RULES.md
@THIS_AGENTS_RULES.md
RULES
        echo "   wrote CLAUDE.md"
    fi

    if [ ! -f "$agent/THIS_AGENTS_RULES.md" ]; then
        cat > "$agent/THIS_AGENTS_RULES.md" <<OWN
# $title: rules the Communicator added

This agent writes this file for itself. It holds standing rules the agent adopts for this project; it is read last and governed by every tier above it. Empty when the rule tiers were made.
OWN
        echo "   wrote THIS_AGENTS_RULES.md"
    fi

    # The three skills every agent holds, linked where an agent reads the collection,
    # `/skills/core/`, which resolves inside the container and not here. The installer
    # below takes that root from a link it finds, so the first one is made here or it
    # installs the hooks with no skill at all and the agent writes without the rules.
    mkdir -p "$agent/.claude/skills"
    for skill in communication-style reader-clone session-digest; do
        [ -e "$agent/.claude/skills/$skill" ] || [ -L "$agent/.claude/skills/$skill" ] \
            || ln -s "/skills/core/$skill" "$agent/.claude/skills/$skill"
    done

    python3 "$INBOX" "$agent" --install

    # The agent's rule files and its registry entry, which the Meta-Agent wrote and
    # cannot commit: a project's .git is read-only to it and to the project's manager.
    files="communicator/CLAUDE.md communicator/THIS_AGENTS_RULES.md"
    files="$files meta_data/agent_registry.yaml"
    git -C "$TREE/analyses/$project" add -- $files
    if git -C "$TREE/analyses/$project" diff --cached --quiet -- $files; then
        echo "   rule files and registry entry already committed"
    else
        git -C "$TREE/analyses/$project" commit -q -m "This project has its own communicator, which writes up its audit results

One per project, started by this project's manager (MQ66 in the Meta-Agent's
QUESTIONS.yaml). Its binds are in meta_data/agent_registry.yaml, with the
manager's two rows for its inbox and its request folder; its rules and tools
are the shared communicator type folder's." -- $files
        echo "   committed the rule files and the registry entry"
    fi
done

echo
echo "every project has its communicator"
