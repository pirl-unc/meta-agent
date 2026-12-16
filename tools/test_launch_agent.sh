#!/usr/bin/env bash
# Checks for launch_agent.py.
#
# On the real tree, reading only: the agent registry gives the analysis agent exactly the
# binds the launcher it replaced gave it (that launcher's own list, kept in
# expected/<project>_analysis.txt), every other agent's
# binds fill in, and a dry run prints the same binds it lists. Nothing is started and
# nothing is written.
#
# On a fixture tree it builds in a temporary folder: every refusal a start makes, and a
# start through a stand-in for apptainer that records what it was given.
#
#     bash meta/tools/test_launch_agent.sh [project]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# The tree is the folder holding this repository, or AGENT_WORK_TREE where that names
# one: inside an agent session the repository is bound at its own path and not two
# levels down the tree, so every check that reads the tree would read /.
TREE="${AGENT_WORK_TREE:-$(cd "$HERE/../.." && pwd)}"
TOOL="$HERE/launch_agent.py"
P="${1:-Brudno_InVivoCART_2026}"
FAILED=0
ok()   { echo "ok    $1"; }
fail() { echo "FAIL  $1"; [ -z "${2:-}" ] || printf '      %s\n' "$2"; FAILED=$((FAILED + 1)); }
has()  { case "$2" in *"$3"*) ok "$1" ;; *) fail "$1" "$2" ;; esac; }
hasnt() { case "$2" in *"$3"*) fail "$1" "$2" ;; *) ok "$1" ;; esac; }

# --- the real tree, read only ----------------------------------------------------
# The contract version in both is written as `pinned`: the list is here for which paths
# are bound and in which mode, and the version moves with the project's lock at every
# release, which would otherwise fail this check until the file was refreshed.
pinned() { sed -E 's|contracts/versions/v[0-9.]+|contracts/versions/pinned|g'; }
old="$(pinned < "$HERE/expected/${P}_analysis.txt")"
# The job system's two rows (/jobs and the agent's request folder) are new with the
# registry's job_system: true; the old launcher bound neither, so they are left out here.
# --primary, because the list to compare is a primary session's: without it the
# launcher answers for whichever slot is free, so this passed on a machine where the
# primary slot was free and read as a change in the launcher where it was taken.
new="$(python3 "$TOOL" "$P" analysis --print-binds --primary 2>&1 | grep -v -E ':/jobs(/[^:]*)?:r[ow]$' | pinned)"
if [ "$old" = "$new" ]; then
    ok "the analysis agent's printed list is the one its old launcher printed ($(printf '%s\n' "$new" | grep -c ':/') binds)"
else
    fail "the analysis agent's printed list differs from its old launcher's" "$(diff <(printf '%s\n' "$old") <(printf '%s\n' "$new"))"
fi
# The project's registry, wherever that project keeps it: in meta_data/ or at its root.
# Named by hand, this loop ran over no agent at all once the registries moved.
names() {
    python3 -c "
import sys, yaml
sys.path.insert(0, '$HERE')
from project_files import project_file
import pathlib
f = project_file(pathlib.Path(sys.argv[1]), 'agent_registry.yaml')
print(' '.join(a['name'] for a in (yaml.safe_load(f.read_text())['agents'] or [])))" "$1"
}
for a in $(names "$TREE/analyses/$P"); do
    if out="$(python3 "$TOOL" "$P" "$a" --print-binds 2>&1)"; then
        ok "$a: every name in its binds is filled ($(printf '%s\n' "$out" | grep -c ':/') binds)"
    else
        fail "$a" "$out"
    fi
done
# An agent that works on the whole system, started with no project (the user, 2026-10-30).
for a in $(python3 -c "import yaml,sys;print(' '.join(x['name'] for x in yaml.safe_load(open(sys.argv[1]))['agents'] if x.get('needs_project') is False))" "$TREE/meta/agent_registry.yaml"); do
    if out="$(python3 "$TOOL" "$a" --print-binds 2>&1)"; then
        has "$a: starts with no project, and every name in its binds is filled" "$out" "none: this agent works on the whole system"
        case "$out" in
            *"{"*) fail "$a: a name in its binds was not filled" "$out" ;;
            *) ok "$a: every name in its binds is filled, and none waits on a project" ;;
        esac
    else
        fail "$a with no project" "$out"
    fi
    out="$(python3 "$TOOL" "$P" "$a" --print-binds 2>&1)"
    has "$a: naming a project with it is refused, and says how to start it" "$out" "is started with no project"
done
# The tree is read-only to the Meta-Agent (MQ50): one read-only row for all of it, and over it
# only a project's own configuration (its registry, its lock and its rules, or meta_data/ once
# they have moved there, MQ52) and the project manager's inbox are writable. Each writable row
# must come after the tree row, or the tree row would cover it.
# MQ86 opened a window in which that row is read-write, so this case asks the registry which
# mode is written there and holds the printed binds to it. Read-only is the guard MQ50 states and
# the state this returns to; read-write is reported as the open window, because a case that
# simply expected rw would fail from inside a live session, where --print-binds returns a
# reader's list and every row of it is read-only.
# The primary's list, because this suite runs inside a session of this agent and the
# plain listing is then the next slot's, where a clone holds none of the rows below
# read-write and the shape cannot be read at all.
out="$(python3 "$TOOL" meta --print-binds --primary 2>&1)"
root_row="$(printf '%s\n' "$out" | grep -n "^  $TREE:$TREE:ro$" | cut -d: -f1)"
[ -n "$root_row" ] && ok "meta: the whole tree is bound read-only" || fail "meta: no read-only row for the tree"
# A project being stood up is the exception the user granted per project (MQ152, MQ156):
# none of its content exists yet and this agent writes the first of it, so its whole
# folder is one read-write row. The names are in this agent's own registry, under
# standing_up, so the exception is written down where the binds are and expires when the
# name goes.
STANDING_UP="$(python3 -c "import yaml,sys;print(' '.join(yaml.safe_load(open(sys.argv[1])).get('standing_up') or []))" "$TREE/meta/agent_registry.yaml")"
for pr in $STANDING_UP; do
    [ -d "$TREE/analyses/$pr" ] && ok "meta: $pr, named as being stood up, is a project of this tree" \
        || fail "meta: standing_up names $pr, which is no project of this tree" "$(ls "$TREE/analyses")"
done
for pr in $(ls "$TREE/analyses"); do
    rows="$(printf '%s\n' "$out" | grep -n "^  $TREE/analyses/$pr\(/.*\)\?:.*:rw$")"
    first="$(printf '%s\n' "$rows" | head -1 | cut -d: -f1)"
    case " $STANDING_UP " in
        *" $pr "*)
            whole="$(printf '%s\n' "$rows" | grep -c "^[0-9]*:  $TREE/analyses/$pr:")"
            if [ "$(printf '%s\n' "$rows" | grep -c .)" = 1 ] && [ "$whole" = 1 ] \
               && [ -n "$root_row" ] && [ "$first" -gt "$root_row" ]; then
                ok "meta: $pr is being stood up, so its whole folder is one writable row after the tree row"
            else
                fail "meta: $pr is being stood up, so it takes one writable row for the whole folder" "${rows:-no writable rows found}"
            fi
            continue ;;
    esac
    stray="$(printf '%s\n' "$rows" | grep -v -E "/analyses/$pr/(agent_registry.yaml|contract.lock.yaml|PROJECT_RULES.md|meta_data|project_manager/comms/inbox):" )"
    if [ -n "$rows" ] && [ -z "$stray" ] && [ -n "$root_row" ] && [ "$first" -gt "$root_row" ]; then
        ok "meta: $pr is writable only in its configuration and its manager's inbox, after the tree row"
    else
        fail "meta: $pr has a writable row beyond its configuration, or one before the tree row" "${stray:-no writable rows found}"
    fi
done

# The copies the host runs are read-only to this agent (D-103, MQ98). The job system's
# released versions and the released image definitions sit inside meta/, which is bound
# read-write at /workspace, so each folder needs its own read-only row after that one: without
# it this agent can rewrite the broker's loop, the host release scripts and the definition
# every agent's image is built from. This case reads the registry rather than the printed
# binds, because from inside a live session --print-binds returns a reader's list in which
# every row is read-only whatever the registry says.
if out="$(python3 - "$TREE/meta/agent_registry.yaml" <<'HOSTRUN'
import sys, yaml
rows = [a for a in yaml.safe_load(open(sys.argv[1]))["agents"] if a["name"] == "meta"][0]["binds"]
ws = [i for i, b in enumerate(rows) if b["at"] == "/workspace"]
bad = []
if not ws:
    bad.append("no row binds meta/ at /workspace")
for rel in ("jobs", "images"):
    at = f"/workspace/agent_def/shared_resources/{rel}/versions"
    hit = [i for i, b in enumerate(rows) if b["at"] == at]
    if not hit:
        bad.append(f"no row for {at}")
        continue
    i = hit[0]
    if rows[i]["mode"] != "ro":
        bad.append(f"{at} is mode {rows[i]['mode']}")
    if ws and i < ws[-1]:
        bad.append(f"{at} comes before the row that binds meta/")
print("; ".join(bad))
HOSTRUN
)"; then
    [ -z "$out" ] && ok "meta: the released job system and image copies the host runs are read-only, after the row that binds meta/" \
        || fail "meta: the released copies the host runs are not protected" "$out"
else
    fail "meta: the registry could not be read for the released copies" "$out"
fi

out="$(python3 "$TOOL" no_such_system_agent --print-binds 2>&1)"
case "$out" in
    *"<project> <agent>"*) ok "a name that is neither a project nor one of those agents prints the usage" ;;
    *) fail "an unknown name prints the usage" "$out" ;;
esac

listed="$(python3 "$TOOL" "$P" analysis --print-binds | sed -n 's/^  //p' | sort)"
dry="$(SLURM_JOB_ID= python3 "$TOOL" "$P" analysis --dry-run 2>&1)"; st=$?
inrun="$(printf '%s\n' "$dry" | sed -n 's/.*--bind \([^ ]*\).*/\1/p' | sort)"
[ $st -eq 0 ] && [ "$listed" = "$inrun" ] && ok "a dry run of the analysis agent binds exactly what it lists, and starts nothing" \
    || fail "a dry run binds what it lists" "$dry"
has "and runs the image the lock pins" "$dry" "agent_r.sif"
out="$(python3 "$TOOL" "$P" nobody --print-binds 2>&1)"; st=$?
[ $st -eq 66 ] && ok "an agent the registry does not list is refused" || fail "an unknown agent exits $st" "$out"

# --- a fixture tree, for the start itself ------------------------------------------
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
F="$T/agent_work"; FP="$F/analyses/Fix_Project_2026"
mkdir -p "$FP/worker/rules" "$F/system" "$T/bin" "$T/data"
# Every agent has a rule file; a reader's workspace is generated with it inlined.
printf '# Fix worker\n\nWhat this agent is for.\n' > "$FP/worker/CLAUDE.md"
cat > "$F/system/config.yaml" <<YAML
root: $F
jobs: {slurm: {interactive_partition: debugq, batch_partition: bigq}}
projects:
  Fix_Project_2026: {data: $T/data}
YAML
# The release the lock names, with the two recipes and the built images beside them,
# and the copy of each recipe the project keeps under meta_data/image/ (MQ95): a start
# refuses a copy that does not match the release, so every case below needs one.
touch "$T/agent_r.sif" "$T/agent_base.sif"
printf '%%files\n    VERSION /opt/agent/VERSION\n' > "$T/agent_r.def"
cp "$T/agent_r.def" "$T/agent_base.def"
printf 'v0.1.16\n' > "$T/VERSION"
for i in agent_r agent_base; do
    mkdir -p "$FP/meta_data/image/$i"
    cp "$T/$i.def" "$T/VERSION" "$FP/meta_data/image/$i/"
done
cat > "$FP/contract.lock.yaml" <<YAML
contract: {path: $T/contract}
image:
  version: v0.1.16
  path: $T/agent_r.sif
  sha256: $(sha256sum "$T/agent_r.sif" | cut -d" " -f1)
YAML
cat > "$FP/agent_registry.yaml" <<'YAML'
project: Fix_Project_2026
short: fix
job_system: false
agents:
- name: worker
  image: agent_base
  workdir: /project/worker
  binds:
  - {at: /project,                    from: "{project}",          mode: ro}
  - {at: /project/worker,             from: "{project}/worker",   mode: rw}
  - {at: /project/contract.lock.yaml, from: "{lock_copy}",        mode: ro}
  - {at: /claude_home,                from: "{homes}/worker",     mode: rw}
  - {at: /hidden,                     from: "{empty}",            mode: ro}
  - {at: "{data}",                    from: "{data}",             mode: ro}
  - {at: /jobs,  from: "{general}/shared_resources/jobs",  mode: ro, jobs: true}
YAML
cat > "$T/bin/apptainer" <<'SH'
#!/usr/bin/env bash
printf '%s\n' "$@" > "$FAKE_APPTAINER_LOG"
SH
chmod +x "$T/bin/apptainer"
fx() { AGENT_WORK_TREE="$F" PATH="$T/bin:$PATH" python3 "$TOOL" Fix_Project_2026 worker "$@" 2>&1; }

out="$(SLURM_JOB_ID= fx)"; st=$?
[ $st -eq 2 ] && ok "outside an allocation a start is refused" || fail "outside an allocation exits $st" "$out"
has "and says how to start one, on the machine's interactive partition" "$out" "srun --pty -p debugq"
[ ! -e "$F/system/homes/worker" ] && ok "and writes nothing" || fail "a refused start wrote the Claude home"
[ ! -d "$FP/worker/comms/clones" ] && ok "and takes no session slot" || fail "a refused start claimed a slot"
L="$T/apptainer.log"
out="$(SLURM_JOB_ID=4242 SLURM_CPUS_PER_TASK=3 FAKE_APPTAINER_LOG="$L" fx --model x)"; st=$?
[ $st -eq 0 ] && ok "inside an allocation the image is run" || fail "a start inside an allocation exits $st" "$out"
log="$(cat "$L" 2>/dev/null)"
has "with the agent's working tree" "$log" "--pwd
/project/worker"
has "in the image the agent registry names for it, from the pinned version" "$log" "$T/agent_base.sif"
has "with the allocation's cpus for the maths libraries" "$log" "OMP_NUM_THREADS=3"
has "with the agent's own folder read-write" "$log" "$FP/worker:/project/worker:rw"
has "with the empty folder over what it must not see" "$log" "$F/system/scratch/empty:/hidden:ro"
case "$log" in *"/jobs:"*) fail "a jobs bind was given while job_system is false" ;; *) ok "and no jobs bind while job_system is false" ;; esac
has "with the user's own arguments passed on" "$log" "--model
x"
has "and a name for the phone that is the one the queue calls it, with its slot" "$log" "--remote-control
fix-worker-Bob"
# And where this machine has a name, that leads it: one agent runs on every machine, so
# two of its sessions in one phone list are told apart by nothing else in the name.
printf 'machine: longleaf\n' >> "$F/system/config.yaml"
named="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$T/named.log" fx >/dev/null 2>&1; \
         cat "$T/named.log" 2>/dev/null)"
# The slot is whichever is free when this second start runs, so what is pinned here is
# the machine leading the name and not which slot it got: naming a slot made this case
# pass where the one before it had left Bob free and fail where it had not.
rcname="$(printf '%s\n' "$named" | sed -n '/^--remote-control$/{n;p;}')"
case "$rcname" in longleaf-fix-worker-*) ok "and a named machine leads that phone name" ;;
  *) fail "and a named machine leads that phone name" "$rcname" ;; esac
sed -i '/^machine: longleaf$/d' "$F/system/config.yaml"
copy="$(printf '%s\n' "$log" | sed -n 's/^\(.*\):\/project\/contract.lock.yaml:ro$/\1/p')"
case "$copy" in "$F/system/scratch/agent_tmp/"*) ok "the lock is bound from a copy made for the session" ;; *) fail "the lock is bound from a copy" "$copy" ;; esac
cmp -s "$copy" "$FP/contract.lock.yaml" && ok "and the copy matches the lock" || fail "the lock copy differs"
[ -f "$FP/worker/.allow_agent_work" ] && ok "the agent's own folder gets the guard's sentinel" || fail "no sentinel in the agent's folder"
[ -d "$F/system/homes/worker" ] && [ ! -e "$F/system/homes/worker/.allow_agent_work" ] && ok "the Claude home is made, without a sentinel" || fail "the Claude home"
has "a home with no login is reported" "$out" "has no login"
case "$log" in *AGENT_COMMIT*) fail "a version was passed with no shared code to name" ;; *) ok "with no shared code no version is passed" ;; esac

# The type's shared code under Git: the launcher passes the last commit that changed it,
# and says when it has uncommitted changes.
mkdir -p "$F/meta/agent_def/worker/lib" "$F/meta/agent_def/other"
echo "def check(): pass" > "$F/meta/agent_def/worker/lib/checks.py"
echo "unrelated" > "$F/meta/agent_def/other/notes.md"
g() { git -C "$F/meta" -c user.name=t -c user.email=t@t "$@" >/dev/null 2>&1; }
g init -q; g add agent_def/worker; g commit -q -m "worker code"
code_commit="$(git -C "$F/meta" rev-parse HEAD)"
g add agent_def/other; g commit -q -m "an unrelated change"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; log="$(cat "$L")"
has "the last commit that changed the shared code is passed, not the newest" "$log" "AGENT_COMMIT=$code_commit"
has "and it is clean" "$log" "AGENT_COMMIT_STATE=clean"
echo "def check(): return 1" > "$F/meta/agent_def/worker/lib/checks.py"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; log="$(cat "$L")"
has "uncommitted changes to it are reported as dirty" "$log" "AGENT_COMMIT_STATE=dirty"
out="$(fx --dry-run)"
has "a dry run shows the version it would pass" "$out" "shared code:   $code_commit (dirty)"

# A session is open when another running Slurm job has this allocation's name. The fake
# squeue answers from $FAKE_JOBS, lines of "<id> <name> <state>".
mkdir -p "$T/bin"
cat > "$T/bin/squeue" <<'SQ'
#!/bin/bash
# No FAKE_JOBS means no queue: awk given an empty file name reads stdin, and a check
# that ran without one hung the suite rather than failing it.
FAKE_JOBS="${FAKE_JOBS:-/dev/null}"
j=""; n=""; o=""; while [ $# -gt 0 ]; do case "$1" in -j) j="$2"; shift;; -n) n="$2"; shift;; -o) o="$2"; shift;; esac; shift; done
if [ "$o" = '%i|%j' ]; then awk '{print $1 "|" $2}' "$FAKE_JOBS"
elif [ -n "$j" ]; then awk -v j="$j" '$1==j {print $2}' "$FAKE_JOBS"
else awk -v n="$n" '$2==n && $3=="R" {print $1}' "$FAKE_JOBS"; fi
SQ
chmod +x "$T/bin/squeue"
printf '4242 fix-worker-1 R\n' > "$T/jobs"
out="$(PATH="$T/bin:$PATH" FAKE_JOBS="$T/jobs" SLURM_JOB_ID= fx)"
has "a reader is told to ask for one cpu" "$out" "--cpus-per-task=1"
# The first slot is held while a job of its name is in the queue, so the next session is
# a reader: it reads everything and writes its own workspace, its own Claude home and the
# inboxes (ARC-CM18, ARC-CM19).
printf '4242 fix-worker-1 R\n' > "$T/jobs"
clones="$FP/worker/comms/clones"
out="$(PATH="$T/bin:$PATH" FAKE_JOBS="$T/jobs" SLURM_JOB_ID=4243 FAKE_APPTAINER_LOG="$L" fx)"; st=$?
log="$(cat "$L")"
[ $st -eq 0 ] && ok "with the first slot held, a second session starts as a reader" || fail "a second session exits $st" "$out"
has "and says which session it is" "$out" "a reader; it writes its own workspace"
has "its own workspace is the working tree the guard is told about" "$log" "AGENT_WORKDIR=/reader"
ws="$(printf '%s\n' "$log" | sed -n 's|^\(.*\):/reader:rw$|\1|p')"
case "$ws" in "$clones"/*/workspace) ok "and is bound there read-write, from its own slot folder" ;;
    *) fail "the reader's workspace is not a slot folder" "$ws" ;; esac
name="$(basename "$(dirname "$ws")")"
has "the agent's own folder is read-only" "$log" "$FP/worker:/project/worker:ro"
has "its Claude home is its own" "$log" "$clones/$name/claude_home:/claude_home:rw"
case "$log" in *"$F/system/homes/worker:/claude_home"*) fail "a reader was given the primary's Claude home" ;; *) ok "and not the primary's" ;; esac
case "$log" in *":rw"*) :;; *) fail "a reader was given nothing writable at all" ;; esac
[ -f "$ws/CLAUDE.md" ] && ok "its rule file is generated at every start" || fail "no rule file in the reader's workspace"
grep -q "this session's own workspace, where it drafts" "$ws/CLAUDE.md" \
    && ok "and lists the paths the launcher actually bound writable" || fail "the writable list was not written"
grep -q "^# The agent's own rules" "$ws/CLAUDE.md" \
    && ok "with the agent's own rules inlined under them" || fail "the agent's rules were not inlined"
[ -f "$ws/.allow_agent_work" ] && ok "with the sentinel the guard requires" || fail "no sentinel in the reader's workspace"
has "and a name for the phone that carries the slot" "$log" "--remote-control
fix-worker-$name"
rw_count="$(printf '%s\n' "$log" | grep -c ':rw$')"
[ "$rw_count" -le 3 ] && ok "and writes no more than its workspace, its home and an inbox ($rw_count)" \
    || fail "a reader has $rw_count writable binds" "$(printf '%s\n' "$log" | grep ':rw$')"
printf '4242 fix-worker-1 PD\n4244 other-1 R\n' > "$T/jobs"
mv "$clones" "$clones.before_the_primary_case"
out="$(PATH="$T/bin:$PATH" FAKE_JOBS="$T/jobs" SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; st=$?
[ $st -eq 0 ] && ok "a pending job and another name hold no slot, so this one is the primary" || fail "no other session, yet exit $st" "$out"
has "and the primary writes as the registry says" "$out" "the primary; this session writes as the registry says"

touch "$F/system/scratch/empty/leak"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; st=$?
[ $st -eq 66 ] && ok "an empty folder that is not empty is refused" || fail "a non-empty empty folder exits $st" "$out"
rm -f "$F/system/scratch/empty/leak"

mv "$T/agent_base.sif" "$T/agent_base.sif.away"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; st=$?
[ $st -eq 66 ] && ok "an image missing from the pinned version is refused" || fail "a missing image exits $st" "$out"
mv "$T/agent_base.sif.away" "$T/agent_base.sif"

# The recipe copy and the release it was taken from (MQ95). A copy that has drifted
# describes an image nobody ran, so the start stops and names the file.
printf 'edited here\n' >> "$FP/meta_data/image/agent_r/agent_r.def"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; st=$?
[ $st -eq 66 ] && ok "a recipe copy that differs from the release is refused" || fail "a drifted recipe exits $st" "$out"
has "and the refusal names the file and how to take the copy again" "$out" "agent_r.def differs from release"
cp "$T/agent_r.def" "$FP/meta_data/image/agent_r/agent_r.def"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; st=$?
[ $st -eq 0 ] && ok "and the copy taken again starts" || fail "a restored recipe exits $st" "$out"

# Nothing pins the contract (MQ95): with no contract block in the lock, {contract} is
# the newest release in the domain's shared resources, read by version number and not
# by the name's alphabetical order.
sed '/^contract: /d' "$FP/contract.lock.yaml" > "$T/nocontract.yaml"
cp "$T/nocontract.yaml" "$FP/contract.lock.yaml"
CV="$F/analysis_agent_def/shared_resources/contracts/versions"
mkdir -p "$CV/v0.1.9" "$CV/v0.1.67"
printf 'domain: analysis\n' >> "$FP/agent_registry.yaml"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx --dry-run)"; st=$?
has "with no contract pinned, the newest release is the one bound" "$out" "contracts/versions/v0.1.67"

# The project's own files in meta_data/ (MQ52): read from there once they have moved, committed
# before a start when left uncommitted, and the commit passed to the agent.
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
mkdir -p "$FP/meta_data"
{ cat "$FP/contract.lock.yaml"; echo "moved: yes"; } > "$FP/meta_data/contract.lock.yaml"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; log="$(cat "$L")"
copy="$(printf '%s\n' "$log" | sed -n 's/^\(.*\):\/project\/contract.lock.yaml:ro$/\1/p')"
grep -q "moved: yes" "$copy" 2>/dev/null && ok "a lock moved to meta_data/ is the one read, with the registry still at the root" || fail "the lock in meta_data/ was not read" "$out"
case "$log" in *AGENT_PROJECT_FILES_COMMIT*) fail "a commit was passed for a folder that is no repository" ;; *) ok "a project that is no Git repository passes no commit, and the start goes on" ;; esac
git -C "$FP" init -q; git -C "$FP" add -A; git -C "$FP" commit -q -m "the project as moved"
base="$(git -C "$FP" log -1 --format=%H -- meta_data)"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; log="$(cat "$L")"
has "clean files are passed as the commit they are at" "$log" "AGENT_PROJECT_FILES_COMMIT=$base"
echo "# edited by hand" >> "$FP/meta_data/contract.lock.yaml"
echo "not meta_data" >> "$FP/worker/notes.txt"
out="$(fx --dry-run)"
has "a dry run shows uncommitted project files" "$out" "project files: $base (dirty)"
[ "$(git -C "$FP" status --porcelain -- meta_data)" != "" ] && ok "and commits nothing" || fail "a dry run committed"
printf '4242 fix-worker-1 R\n' > "$T/jobs"
out="$(PATH="$T/bin:$PATH" FAKE_JOBS="$T/jobs" SLURM_JOB_ID=4243 FAKE_APPTAINER_LOG="$L" fx)"
[ "$(git -C "$FP" log -1 --format=%H -- meta_data)" = "$base" ] && ok "a reader session commits nothing" || fail "a reader committed" "$out"
printf '' > "$T/jobs"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; log="$(cat "$L")"
new_commit="$(git -C "$FP" log -1 --format=%H -- meta_data)"
[ "$new_commit" != "$base" ] && ok "the primary session commits what was left uncommitted" || fail "nothing was committed" "$out"
has "with a message that names the file and says it was made at launch" "$(git -C "$FP" log -1 --format=%s)" "Uncommitted at the launch of worker: meta_data/contract.lock.yaml"
has "and the commit it made is the one passed" "$log" "AGENT_PROJECT_FILES_COMMIT=$new_commit"
[ -z "$(git -C "$FP" status --porcelain -- meta_data)" ] && ok "leaving meta_data/ clean" || fail "meta_data/ is dirty after the launch commit"
case "$(git -C "$FP" status --porcelain)" in *notes.txt*) ok "and leaving the project's other changes uncommitted" ;; *) fail "a file outside meta_data/ was committed" ;; esac
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"
[ "$(git -C "$FP" log -1 --format=%H -- meta_data)" = "$new_commit" ] && ok "a start with nothing uncommitted adds no commit" || fail "an empty commit was made"

sed -i 's/v0.1.16/v0.1.15/' "$FP/contract.lock.yaml" "$FP/meta_data/contract.lock.yaml"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fx)"; st=$?
[ $st -eq 69 ] && ok "an image older than 0.1.16 is refused" || fail "an old image exits $st" "$out"

# --- a project's further read-only inputs, named in system/config.yaml -------------
# A project may read a folder that is neither its delivered data nor under the tree: an
# earlier project's data, or a model the user built before the project existed. The name
# is what the registry writes the bind with, so the registry still shows every path the
# agent reaches and the project travels to a machine that fills the name differently.
cp "$F/system/config.yaml" "$T/config.before"
cp "$FP/agent_registry.yaml" "$T/registry.before"
mkdir -p "$T/earlier_model"
python3 - "$F/system/config.yaml" "$FP/agent_registry.yaml" "$T" <<'PYY'
import sys, yaml
cfg, reg, tmp = sys.argv[1], sys.argv[2], sys.argv[3]
c = yaml.safe_load(open(cfg))
c["projects"]["Fix_Project_2026"]["inputs"] = {"earlier": f"{tmp}/earlier_model",
                                               "gone": f"{tmp}/no_such_folder"}
yaml.safe_dump(c, open(cfg, "w"))
r = yaml.safe_load(open(reg))
r["agents"][0]["binds"] += [{"at": "{earlier}", "from": "{earlier}", "mode": "ro"},
                            {"at": "{gone}", "from": "{gone}", "mode": "ro", "optional": True}]
yaml.safe_dump(r, open(reg, "w"))
PYY
out="$(fx --print-binds)"
has "a project's named input fills a bind of its own" "$out" "$T/earlier_model:$T/earlier_model:ro"
hasnt "and the folder that is not there is left out of the binds" "$out" "$T/no_such_folder:$T"
has "and the start says which row went and why" "$out" "$T/no_such_folder is not there"
# A name that is already the launcher's own would silently replace it, so it is refused.
python3 - "$F/system/config.yaml" <<'PYY'
import sys, yaml
c = yaml.safe_load(open(sys.argv[1]))
inputs = c["projects"]["Fix_Project_2026"]["inputs"]
inputs["data"] = inputs.pop("earlier")
yaml.safe_dump(c, open(sys.argv[1], "w"))
PYY
out="$(fx --print-binds)"; st=$?
[ $st -ne 0 ] && ok "an input named for one of the launcher's own names is refused" || fail "an input named data started" "$out"
has "and the refusal says which name it collides with" "$out" "already the name of"
cp "$T/config.before" "$F/system/config.yaml"
cp "$T/registry.before" "$FP/agent_registry.yaml"

# --- a whole-system agent on the fixture tree, started through the stand-in ---------
mkdir -p "$F/overseer" "$F/meta/agent_def/shared_resources/images/versions/v0.1.16"
touch "$F/meta/agent_def/shared_resources/images/versions/v0.1.16/agent_base.sif"
cat > "$F/meta/agent_registry.yaml" <<YAML
agents:
- name: overseer
  short: over
  image: agent_base
  image_version: v0.1.16
  needs_project: false
  workdir: /overseer
  binds:
  - {at: /overseer,    from: "{root}/overseer", mode: rw}
  - {at: "{root}",     from: "{root}",          mode: rw}
  - {at: /claude_home, from: "{homes}/overseer", mode: rw}
YAML
fsys() { AGENT_WORK_TREE="$F" PATH="$T/bin:$PATH" python3 "$TOOL" overseer "$@" 2>&1; }
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" fsys)"; st=$?
log="$(cat "$L")"
[ $st -eq 0 ] && ok "a whole-system agent starts with no project" || fail "a whole-system agent exits $st" "$out"
has "its working tree is its own folder" "$log" "$F/overseer:/overseer:rw"
has "it is given the image its own entry names" "$log" "versions/v0.1.16/agent_base.sif"
has "a phone reaches it by its own short name" "$log" "--remote-control
over"
has "its first line names the agent, with no project before it" "$out" "overseer, working tree /overseer"
case "$out" in
    None*) fail "its first line names a project it does not have" "$out" ;;
    *) ok "its first line says nothing of a project" ;;
esac
has "it is told where the tree is, for a check run inside it" "$log" "AGENT_WORK_TREE=$F"
case "$log" in
    *"contract.lock"*) fail "a whole-system agent was given a lock" "$log" ;;
    *) ok "it is given no lock, because no project pins one for it" ;;
esac
[ -f "$F/overseer/.allow_agent_work" ] && ok "its own folder gets the guard's sentinel" \
    || fail "its own folder has no sentinel"
out="$(SLURM_JOB_ID=4242 FAKE_APPTAINER_LOG="$L" AGENT_WORK_TREE="$F" PATH="$T/bin:$PATH" \
    python3 "$TOOL" Fix_Project_2026 overseer 2>&1)"; st=$?
[ $st -eq 64 ] && has "naming a project with it is refused" "$out" "is started with no project" \
    || fail "naming a project with it exits $st" "$out"

# --- start_agent.sh, which writes the tmux and srun lines and starts nothing ------
S="$HERE/start_agent.sh"
out="$(bash "$S" meta --dry-run 2>&1)"
# The slot number depends on what is open on this machine, and a suite run from inside
# a session of the agent would read its own slot, so these check the name and not the
# number; which slot a start takes is checked in test_clones.py.
has "start_agent: the Meta-Agent's session is named for the agent alone" "$out" "tmux session: meta-"
has "start_agent: it starts the Meta-Agent with no project" "$out" "launch_agent.py meta;"
out="$(bash "$S" resource_audit --dry-run 2>&1)"
has "start_agent: the Resource Audit's session is named for the agent alone" "$out" "tmux session: resources-"
out="$(bash "$S" "$P" analysis --dry-run 2>&1)"
has "start_agent: a project's agent keeps its project in the name and the command" "$out" "$P analysis;"
out="$(bash "$S" "$P" meta --dry-run 2>&1)"; st=$?
[ $st -ne 0 ] && has "start_agent: naming a project with a whole-system agent is refused" "$out" "started with no project" \
    || fail "start_agent: naming a project with a whole-system agent exits 0" "$out"
out="$(bash "$S" nonesuch --dry-run 2>&1)"; st=$?
[ $st -ne 0 ] && has "start_agent: an unknown single name names the agents that take none" "$out" "resource_audit" \
    || fail "start_agent: an unknown single name exits 0" "$out"

# --- start_agent.sh and the tmux window the start was typed in --------------------
# Stand-ins for tmux, squeue and srun on PATH: the fake tmux records every call and
# refuses has-session unless FAKE_HAS names the session, and nothing real is allocated
# or killed.
mkdir -p "$T/bin3"
cat > "$T/bin3/tmux" <<'SH'
#!/usr/bin/env bash
[ -z "${FAKE_TMUX_LOG:-}" ] || printf '%s\n' "$*" >> "$FAKE_TMUX_LOG"
case "$1" in
    display-message) printf '%s\n' "${FAKE_TMUX_SESSION:-}" ;;
    has-session)     [ -n "${FAKE_HAS:-}" ] && [ "$3" = "$FAKE_HAS" ] || exit 1 ;;
esac
exit 0
SH
cat > "$T/bin3/squeue" <<'SH'
#!/usr/bin/env bash
# Two questions are asked of squeue here, and this answers each: how many processors
# this user holds on a partition (-o %C, one line per job), and what a tmux window's
# own name still holds (-o %i).
case "$*" in
    *%C*) printf '%s' "${FAKE_INTERACT_CPUS:-}" ;;
    *"-n ${FAKE_SQUEUE_LIVE:-none} "*) printf '1' ;;
    *)    printf '%s' "${FAKE_SQUEUE_OUT:-}" ;;
esac
SH
cat > "$T/bin3/srun" <<'SH'
#!/usr/bin/env bash
exit 0
SH
chmod +x "$T/bin3/tmux" "$T/bin3/squeue" "$T/bin3/srun"
inside() { PATH="$T/bin3:$PATH" TMUX="${TMUX_SET-/tmp/tmux-1000/default,1,0}" \
    FAKE_TMUX_SESSION="$1" FAKE_SQUEUE_OUT="${2:-}" bash "$S" meta --dry-run 2>&1; }


# --- start_agent.sh and a full interactive partition ------------------------------
# The Meta-Agent's session asks for two processors, and the interactive partition gives
# this user eight in all. What it already holds is counted from squeue, pending requests
# included, and a session that does not fit starts on the batch partition instead of
# queueing with nothing on the screen saying why.
full() { PATH="$T/bin3:$PATH" TMUX= FAKE_INTERACT_CPUS="$1" bash "$S" meta --dry-run 2>&1; }
out="$(full "$(printf '2\n2\n2\n1\n')")"
has "start_agent: a session that does not fit starts on the batch partition" "$out" \
    "allocation:   general,"
has "start_agent: and says how many of the interactive processors are held" "$out" \
    "interact already holds 7 of your 8 processors and this session wants 2"
out="$(full "$(printf '2\n2\n2\n')")"
has "start_agent: a session that fits exactly, to the last processor, stays on the interactive partition" "$out" \
    "allocation:   interact,"
hasnt "start_agent: and nothing is said about moving it" "$out" "already holds"
out="$(full "")"
has "start_agent: an empty interactive partition keeps the interactive one" "$out" \
    "allocation:   interact,"
# A sign-in asks for one processor, so it still fits where a two-processor session does not.
out="$(PATH="$T/bin3:$PATH" TMUX= FAKE_INTERACT_CPUS="$(printf '2\n2\n2\n1\n')" \
    bash "$S" meta --sign-in --dry-run 2>&1)"
has "start_agent: a one-processor sign-in fits in the one processor left" "$out" \
    "allocation:   interact,"

out="$(inside brudno-pm-1)"
has "start_agent: the window the start was typed in is renamed for the agent" "$out" \
    "+ tmux rename-session -t brudno-pm-1 meta-"
has "start_agent: and its pane is replaced by the allocation" "$out" "+ tmux respawn-pane -k"
hasnt "start_agent: and nothing is killed" "$out" "kill-session"
out="$(inside brudno-pm-1 123456)"
has "start_agent: a window still holding an allocation is left as it is" "$out" \
    "brudno-pm-1 still holds an allocation"
hasnt "start_agent: and is not taken over" "$out" "respawn-pane"
has "start_agent: and the start opens its own session" "$out" "+ tmux new-session -d -s meta-"
out="$(inside gamer-1_1431)"
has "start_agent: a second session's window, which carries the time, is taken over too" "$out" \
    "+ tmux rename-session -t gamer-1_1431 meta-"
# With nothing to ask about what a window holds, it is left as it is. The stand-in folder
# here holds no squeue, which is every container; where the suite is run somewhere that
# has one, the case cannot be made and is not checked.
mkdir -p "$T/bin4"
ln -sf "$T/bin3/tmux" "$T/bin4/tmux"; ln -sf "$T/bin3/srun" "$T/bin4/srun"
if command -v squeue >/dev/null 2>&1; then
    ok "start_agent: a window with nothing to ask about it is not checked where squeue exists"
else
    out="$(PATH="$T/bin4:$PATH" TMUX=/tmp/tmux-1000/default,1,0 FAKE_TMUX_SESSION=brudno-pm-1 \
        bash "$S" meta --dry-run 2>&1)"
    has "start_agent: with no squeue to ask, the window is left as it is" "$out" "no squeue here can say"
    hasnt "start_agent: and is not taken over" "$out" "respawn-pane"
fi
out="$(inside mywork)"
has "start_agent: a tmux session of the person's own is taken over by renaming it" "$out" \
    "+ tmux rename-session -t mywork meta-"
hasnt "start_agent: and is not killed, so its other windows keep running" "$out" "kill-session"
NAME3="$(printf '%s' "$out" | sed -n 's/^tmux session: \(.*\)$/\1/p')"
out="$(inside "$NAME3")"
has "start_agent: a window already carrying the agent's name is reused" "$out" "+ tmux respawn-pane -k"
hasnt "start_agent: and needs no rename" "$out" "rename-session"
out="$(TMUX_SET= inside brudno-pm-1)"
hasnt "start_agent: a start outside tmux takes nothing over" "$out" "respawn-pane"
has "start_agent: and attaches as it did before" "$out" "+ tmux attach -t"

# The calls themselves. The allocation is the pane's own process, not keys typed into a
# shell that may still be reading its startup files, and the window outlives it so a
# refusal can be read (2026-11-24).
L3="$T/tmux3.log"; : > "$L3"
PATH="$T/bin3:$PATH" TMUX=/tmp/tmux-1000/default,1,0 FAKE_TMUX_SESSION=brudno-pm-1 \
    FAKE_TMUX_LOG="$L3" bash "$S" meta >/dev/null 2>&1
log="$(cat "$L3")"
has "start_agent: the window is renamed" "$log" "rename-session -t brudno-pm-1 meta-1"
has "start_agent: the allocation is the pane's own process" "$log" "respawn-pane -k srun --pty"
case "$log" in
    *send-keys*) fail "start_agent: the allocation is still typed into the window" "$log" ;;
    *) ok "start_agent: nothing is typed into the window, so no keys can be lost" ;;
esac
case "$log" in
    *kill-session*|*new-session*) fail "start_agent: a session was killed or opened beside the one taken over" "$log" ;;
    *) ok "start_agent: no session is killed or opened beside the one taken over" ;;
esac
# A window already named for the agent, whose allocation has ended, is the start's own:
# killing it as a stale session of that name ended the start with it (2026-12-09).
: > "$L3"
PATH="$T/bin3:$PATH" TMUX=/tmp/tmux-1000/default,1,0 FAKE_TMUX_SESSION=meta-1 FAKE_HAS=meta-1 \
    FAKE_TMUX_LOG="$L3" bash "$S" meta >/dev/null 2>&1
log="$(cat "$L3")"
hasnt "start_agent: a start in its own dead window does not kill that window" "$log" "kill-session"
has "start_agent: it starts the allocation in that window" "$log" "srun --pty"
has "start_agent: and the window stays open after it, whatever it did" "$log" "exec bash"
# A live session of the agent elsewhere is joined, and only the pane typed in goes.
: > "$L3"
PATH="$T/bin3:$PATH" TMUX=/tmp/tmux-1000/default,1,0 FAKE_TMUX_SESSION=mywork FAKE_HAS=meta-1 FAKE_SQUEUE_LIVE=meta-1 \
    FAKE_TMUX_LOG="$L3" bash "$S" meta >/dev/null 2>&1
log="$(cat "$L3")"
has "start_agent: a live session of the agent is joined" "$log" "switch-client -t meta-1"
has "start_agent: and the pane typed in closes" "$log" "kill-pane"
hasnt "start_agent: and no session is killed" "$log" "kill-session"

# --- start_agent.sh --job, the batch route: the Meta-Agent, whom the broker may not start
out="$(bash "$S" meta --job --rc Meta-job --dry-run 2>&1)"
has "--job: the job carries the session's own name, so one session per agent holds either way" "$out" "#SBATCH --job-name=meta-"
has "--job: it runs on this machine's batch partition" "$out" "#SBATCH --partition=general"
has "--job: the name for the app is passed to the launcher" "$out" "RC_NAME=Meta-job"
has "--job: the session runs under a pseudo-terminal, which Remote Control needs" "$out" "pty.spawn"
has "--job: it runs the tree's launcher with the agent alone" "$out" "launch_agent.py meta"
has "--job: its log lands in the tree's job_sessions folder" "$out" "/system/job_sessions/"
has "--job: a dry run prints the script it would submit" "$out" "+ sbatch"
out="$(bash "$S" meta --job --sign-in --dry-run 2>&1)"; st=$?
[ $st -eq 64 ] && has "--job: a sign-in cannot be a job, because nobody is there to answer it" "$out" "needs the keyboard" \
    || fail "--job --sign-in exits $st" "$out"
out="$(bash "$S" meta --job --stop --dry-run 2>&1)"; st=$?
[ $st -eq 64 ] && ok "--job: starting and stopping in one command is refused" \
    || fail "--job --stop exits $st" "$out"

# On the fixture tree, with stand-ins for Slurm: every refusal, the submission, and the
# script it wrote, which is run here to see that it starts the agent.
mkdir -p "$T/bin2"
cat > "$T/bin2/sbatch" <<'SH'
#!/usr/bin/env bash
printf '%s\n' "$@" > "$FAKE_SBATCH_LOG"
echo 9999
SH
cat > "$T/bin2/squeue" <<'SH'
#!/usr/bin/env bash
printf '%s' "${FAKE_SQUEUE_OUT:-}"
SH
cat > "$T/bin2/scancel" <<'SH'
#!/usr/bin/env bash
printf '%s\n' "$@" > "$FAKE_SCANCEL_LOG"
SH
chmod +x "$T/bin2/sbatch" "$T/bin2/squeue" "$T/bin2/scancel"
SB="$T/sbatch_args"; SC="$T/scancel_args"
sj() { AGENT_WORK_TREE="$F" PATH="$T/bin2:$T/bin:$PATH" FAKE_SBATCH_LOG="$SB" \
    FAKE_SCANCEL_LOG="$SC" bash "$S" overseer "$@" 2>&1; }

out="$(sj --job --dry-run)"
has "--job: the batch partition comes from the machine's config" "$out" "#SBATCH --partition=bigq"
has "--job: one cpu for an agent whose work is a person typing" "$out" "#SBATCH --cpus-per-task=1"
has "--job: with no --rc the session answers to the session's name" "$out" "RC_NAME=over-1-job"
[ ! -e "$SB" ] && ok "--job: a dry run submits nothing" || fail "--job: a dry run called sbatch"
has "--job: and says so, rather than reading as a session on its way" "$out" "nothing is submitted"
case "$out" in
    *"usually under a minute"*) fail "--job: a dry run promises a session in the app" "$out" ;;
    *) ok "--job: a dry run promises the app nothing, because it queued nothing" ;;
esac
has "--job: a dry run names the home with no login that would refuse the start" "$out" "holds no usable login"

home="$F/system/homes/overseer"
out="$(sj --job)"; st=$?
[ $st -ne 0 ] && has "--job: a Claude home with no login is refused before anything is queued" "$out" "holds no usable login" \
    || fail "--job: a home with no login was submitted" "$out"
has "--job: and the refusal says how to sign that home in" "$out" "--sign-in"
[ ! -e "$SB" ] && ok "--job: and nothing was submitted" || fail "--job: sbatch was called for a home with no login"

# The interactive route does not refuse a home with no login: it signs in and starts
# again. What it must say, above the session rather than after it, is that this first
# session reaches no phone (2026-11-24).
out="$(sj --dry-run)"
has "a home with no login: the first session is named as the sign-in, which reaches no phone" "$out" "reaches no phone"
has "a home with no login: and the session starts again once it is signed in" "$out" "starting the session again"

mkdir -p "$home/.claude"
echo '{"token": "x"}' > "$home/.claude/.credentials.json"
out="$(sj --dry-run)"
case "$out" in
    *"reaches no phone"*) fail "a signed-in home: the sign-in warning is printed anyway" "$out" ;;
    *) ok "a signed-in home: no sign-in warning, because Remote Control opens at this start" ;;
esac
# A login whose refresh token has expired is none to Remote Control: the session comes
# up, is signed in with /login, and never reaches the app (2026-12-09). It gets the
# sign-in and the restart, and a job is refused, as for a home with no file at all.
echo '{"claudeAiOauth": {"refreshTokenExpiresAt": 1000}}' > "$home/.claude/.credentials.json"
out="$(sj --dry-run)"
has "an expired login: the first session is named as the sign-in, which reaches no phone" "$out" "reaches no phone"
out="$(sj --job)"; st=$?
[ $st -ne 0 ] && has "--job: an expired login is refused before anything is queued" "$out" "holds no usable login" \
    || fail "--job: a home with an expired login was submitted" "$out"
echo '{"token": "x"}' > "$home/.claude/.credentials.json"
out="$(FAKE_SQUEUE_OUT="$(printf '5151 bigq RUNNING\n')" sj --job)"; st=$?
[ $st -ne 0 ] && has "--job: a session of the agent already open is refused, and the row is shown" "$out" "5151 bigq RUNNING" \
    || fail "--job: a second session was submitted" "$out"
[ ! -e "$SB" ] && ok "--job: and that one was not queued either" || fail "--job: sbatch was called while a session was open"
out="$(FAKE_SQUEUE_OUT="$(printf '5151 bigq RUNNING\n')" sj --job --dry-run)"
has "--job: a dry run names the open session that would refuse the start" "$out" "5151 bigq RUNNING"
has "--job: and says to end it" "$out" "End that session"
[ ! -e "$SB" ] && ok "--job: and queued nothing while saying it" || fail "--job: a dry run called sbatch"

out="$(sj --job --rc Over-job)"; st=$?
[ $st -eq 0 ] && has "--job: with a signed-in home and nothing running, the job is submitted" "$out" "submitted 9999" \
    || fail "--job: a submission exits $st" "$out"
has "--job: and the answer says how to stop it" "$out" "--stop"
script="$(tail -1 "$SB")"   # the stand-in records every argument; the script is the last
[ -f "$script" ] && ok "--job: the script it submitted is the one it wrote" || fail "--job: sbatch was given $script, which is not a file"
L2="$T/apptainer_job.log"
jout="$(SLURM_JOB_ID=5252 FAKE_APPTAINER_LOG="$L2" PATH="$T/bin:$PATH" bash "$script" 2>&1)"; st=$?
jlog="$(cat "$L2" 2>/dev/null || true)"
[ $st -eq 0 ] && ok "--job: running that script starts the agent" || fail "--job: the script it wrote exits $st" "$jout"
has "--job: under the name the app reaches it by" "$jlog" "Over-job"
has "--job: in the agent's own working tree" "$jlog" "$F/overseer:/overseer:rw"

# --- bashrc_agents.sh, the names a person types, which exist only in a shell that
# sourced the file ---
B="$HERE/bashrc_agents.sh"
out="$(bash "$B" 2>&1)"; st=$?
[ $st -eq 64 ] && has "bashrc_agents: run rather than sourced, it says so instead of leaving the shell without the names" "$out" "is sourced, not run" \
    || fail "bashrc_agents: running the file exits $st" "$out"
out="$(bash -c ". \"$B\" >/dev/null 2>&1; type -t meta-job" 2>&1)"
[ "$out" = "function" ] && ok "bashrc_agents: sourced, it defines the Meta-Agent's batch name" \
    || fail "bashrc_agents: sourced, meta-job is '$out'"

out="$(FAKE_SQUEUE_OUT="" sj --stop)"
has "--stop: with no batch session running, a session in a terminal is left alone" "$out" "no batch session"
out="$(FAKE_SQUEUE_OUT="$(printf '5151\n')" sj --stop)"
has "--stop: the batch session's job id is cancelled" "$(cat "$SC" 2>/dev/null || true)" "5151"

echo
if [ $FAILED -eq 0 ]; then echo "every check passed"; else echo "$FAILED check(s) failed"; fi
exit $(( FAILED > 0 ))
