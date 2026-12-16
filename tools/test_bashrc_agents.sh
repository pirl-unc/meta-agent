#!/usr/bin/env bash
# The agent names a login shell gets from bashrc_agents.sh: one per agent in each
# project's registry, wherever that registry lives. A project keeps it in meta_data/,
# and reading only the project root defined no name at all, for any project, which
# reads as a shell that has no agents rather than as a file that found no registry.
#
#   bash tools/test_bashrc_agents.sh
#
# Each case builds a fixture tree, names it in AGENT_TREE, and sources the file in an
# interactive shell, because that is the only shell it defines names in.
#
# Four of the six cases fail against a copy that reads only the project root. The two
# that pass are about names the file defines itself rather than from a registry: the
# Meta-Agent's, and the absence of an interactive name for an audit.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# FILE names another copy to check, such as the one a login shell is sourcing today.
FILE="${FILE:-$HERE/bashrc_agents.sh}"
fails=0

fixture() {     # <where the registry goes, relative to the project folder>: the tree
    local where="$1" tree
    tree="$(mktemp -d)"
    mkdir -p "$tree/meta" "$(dirname "$tree/analyses/Fixture_Project/$where")"
    ln -s "$HERE" "$tree/meta/tools"
    cat > "$tree/analyses/Fixture_Project/$where" <<'YAML'
short: fix
job_system: true
agents:
  - name: analysis
    type: analysis
    short: analyst
  - name: statistics
    type: statistics
    short: stats
YAML
    mkdir -p "$tree/system" "$tree/raw_data" \
             "$tree/analyses/Fixture_Project/analysis" \
             "$tree/analyses/Fixture_Project/statistics"
    : > "$tree/analyses/Fixture_Project/analysis/a_file_it_holds.md"
    cat > "$tree/system/config.yaml" <<YAML
root: $tree
projects:
  Fixture_Project:
    data: $tree/raw_data
YAML
    echo "$tree"
}

defined() {     # <tree> <function name>: whether a login shell would define it
    AGENT_TREE="$1" bash -ic ". $FILE >/dev/null 2>&1; declare -F $2 >/dev/null" 2>/dev/null
}

check() {       # <what it pins> <tree> <function name...>
    local what="$1" tree="$2"; shift 2
    local missing=""
    for f in "$@"; do
        defined "$tree" "$f" || missing="$missing $f"
    done
    if [ -z "$missing" ]; then
        echo "ok   $what"
    else
        echo "FAIL $what: not defined:$missing"
        fails=$((fails + 1))
    fi
}

# 1. The registry where a project keeps it now.
t="$(fixture meta_data/agent_registry.yaml)"
check "a registry in meta_data/ defines the project's agent names" "$t" \
      fix-analyst fix-analyst-job fix-stats-job

# 2. The project root, for a project whose manager has not moved it.
t="$(fixture agent_registry.yaml)"
check "a registry at the project root still defines them" "$t" \
      fix-analyst fix-analyst-job fix-stats-job

# 3. An agent a person does not sit with has the job name alone: an audit computes for
#    hours and answers nobody, so there is no interactive name to type by mistake.
t="$(fixture meta_data/agent_registry.yaml)"
if defined "$t" fix-stats; then
    echo "FAIL an audit has no interactive name: fix-stats is defined"
    fails=$((fails + 1))
else
    echo "ok   an audit has no interactive name, only fix-stats-job"
fi

# 3b. A project the job system has no entries for yet: the plain name starts its agent
#     here, and there is no job name, because the broker would refuse the request. A
#     project being stood up had no name at all, of either kind, and no folder name.
t="$(fixture meta_data/agent_registry.yaml)"
sed -i 's/^job_system: true$/job_system: false/' "$t/analyses/Fixture_Project/meta_data/agent_registry.yaml"
check "a project being stood up still has its start name and its folder names" "$t" \
      fix-analyst fix_analyst fix fix_raw
if defined "$t" fix-analyst-job; then
    echo "ok   and a driven agent's job name, which starts through the launcher, not the broker"
else
    echo "FAIL a project with no job-system entry leaves fix-analyst-job undefined"
    fails=$((fails + 1))
fi

# 4. The listing, under both of its names: the agent names and one example of the job
#    form, and none of the other commands this file defines. A listing that printed every
#    agent twice and four commands beside them ran to 72 lines and was not read.
t="$(fixture meta_data/agent_registry.yaml)"
for name in agent-list agent-names; do
    out="$(AGENT_TREE="$t" bash -ic ". $FILE >/dev/null 2>&1; $name" 2>/dev/null)"
    want_shown="fix-analyst fix-stats-job"
    want_hidden="agent-run list-agents agent-stop"
    missing=""; shown=""
    for w in $want_shown; do printf '%s' "$out" | grep -qw -- "$w" || missing="$missing $w"; done
    for w in $want_hidden; do printf '%s' "$out" | grep -qw -- "$w" && shown="$shown $w"; done
    # The job form appears once, as the example under the names, and not again beside
    # the plain name it belongs to.
    [ "$(printf '%s\n' "$out" | grep -cw -- fix-analyst-job)" = 1 ] \
        || missing="$missing fix-analyst-job-as-the-one-example"
    if [ -z "$missing" ] && [ -z "$shown" ]; then
        echo "ok   $name prints one name per agent and nothing else"
    else
        [ -n "$missing" ] && echo "FAIL $name leaves out:$missing"
        [ -n "$shown" ] && echo "FAIL $name still prints:$shown"
        printf '%s\n' "$out" | sed 's/^/      /'
        fails=$((fails + 1))
    fi
done

# 5. The Meta-Agent belongs to no project and is named on its own, whatever the
#    registries hold.
t="$(fixture meta_data/agent_registry.yaml)"
check "the Meta-Agent's own names come from the file itself" "$t" meta meta-job

# 6. The folder names, which are the same words with underscores: `fix-pm` starts that
#    agent and `fix_pm` goes to its folder. A shell that defines one and not the other
#    reads as a machine where half the names were typed wrong.
t="$(fixture meta_data/agent_registry.yaml)"
check "every agent's folder has a name of its own" "$t" fix_analyst fix_stats
check "the project and its raw data have one too" "$t" fix fix_raw agent_work

# 7. The name has to go there. A function that is defined and changes nothing is the
#    fault this case would catch.
for name in fix_analyst fix_raw; do
    want="$(AGENT_TREE="$t" bash -ic ". $FILE >/dev/null 2>&1; places $name | awk '{print \$2}'" 2>/dev/null | head -1)"
    went="$(AGENT_TREE="$t" bash -ic ". $FILE >/dev/null 2>&1; $name && pwd" 2>/dev/null | tail -1)"
    if [ -n "$want" ] && [ "$want" = "$went" ]; then
        echo "ok   $name goes to $went"
    else
        echo "FAIL $name went to '$went', and places says it is '$want'"
        fails=$((fails + 1))
    fi
done

# 7b. It says what it found. Arriving in a folder with no idea what is in it is the
#     next command typed every time, so the name runs it.
out="$(AGENT_TREE="$t" bash -ic ". $FILE >/dev/null 2>&1; fix_analyst" 2>/dev/null)"
if [ "$(printf '%s' "$out" | head -1)" = "$t/analyses/Fixture_Project/analysis" ] \
   && printf '%s' "$out" | grep -qx "a_file_it_holds.md"; then
    echo "ok   a folder name says where it arrived, then lists what it found"
else
    echo "FAIL fix_analyst printed: '$out'"
    fails=$((fails + 1))
fi

# 8. The two listings stay apart: `agent-names` is the agents you can start, `places` is
#    the folders you can go to. A folder name in the agent list is read as an agent.
out="$(AGENT_TREE="$t" bash -ic ". $FILE >/dev/null 2>&1; agent-names" 2>/dev/null)"
leaked=""
for w in fix_analyst fix_raw fix agent_work places; do
    printf '%s' "$out" | tr -s ' ' '\n' | grep -qx -- "$w" && leaked="$leaked $w"
done
if [ -z "$leaked" ]; then
    echo "ok   agent-names prints no folder name"
else
    echo "FAIL agent-names prints folder names:$leaked"
    fails=$((fails + 1))
fi

# 9. A name a shell already answers to keeps its meaning. `meta` starts the Meta-Agent,
#    so the Meta-Agent's folder gets no name here and `places` says which were left.
taken="$(AGENT_TREE="$t" bash -ic ". $FILE >/dev/null 2>&1; echo \$_AGENT_PLACES_TAKEN" 2>/dev/null | tail -1)"
if printf '%s' "$taken" | grep -qw meta; then
    echo "ok   a folder name that already starts an agent is left alone"
else
    echo "FAIL the Meta-Agent's folder name overwrote something: taken is '$taken'"
    fails=$((fails + 1))
fi

echo
if [ "$fails" -gt 0 ]; then
    echo "$fails case(s) failed"
    exit 1
fi
echo "every case passed"
