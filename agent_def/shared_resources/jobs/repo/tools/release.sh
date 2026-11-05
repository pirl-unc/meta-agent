#!/usr/bin/env bash
# Release the job system, whose source is one folder of the repository that holds it.
#
#   cd <jobs>; bash release [--yes]
#
# `release` runs versions/current/tools/release_host.sh, which runs this file from the
# same released version inside a checked image. The Meta-Agent writes its changes in the
# source folder and commits them to the repository that holds it; versions/ it sees
# read-only, so the copy the host runs is one no agent can write.
#
# The release is a write barrier, not a review: the broker runs on the host and computes
# every bind, so the file it executes must be one no agent can write. What is worth
# reading is which agents' writable binds a release changed, which tools/bind_diff.py
# reports and the broker pushes an alert for.
#
# This script prints everything that changes between the released version and the source
# folder as the repository has it committed, and asks. Nothing uncommitted is released.
# On yes it tags, exports the committed source folder into versions/vX.Y.Z, checks the
# registry there, installs the three location files, creates each agent's request folder,
# moves versions/current, and removes every released copy but the new one and the one it
# replaces. The running broker sees the move, exits, and its successor starts on the new
# version.
#
# The review is a file-by-file comparison against the released copy, so it reads the same
# whether or not the history behind that copy still exists: a released copy names the
# commit it was exported from, and a commit that no longer resolves is reported rather
# than failing the release.
set -euo pipefail
yes=0; JOBS=""; keep_all=0
while (( $# )); do
    case "$1" in
        --yes) yes=1 ;;
        --jobs) JOBS="$2"; shift ;;
        --keep-all) keep_all=1 ;;   # leave every older released copy on disk
        *) echo "unknown argument $1" >&2; exit 2 ;;
    esac
    shift
done
[[ -n "$JOBS" ]] || { echo "run this through 'bash release' in the jobs folder" >&2; exit 2; }
JOBS="$(cd "$JOBS" && pwd)"

# The source folder: `source/` where it has been renamed, `repo/` while it still carries
# the name it had as a repository of its own.
SOURCE=""
for cand in source repo; do
    [[ -d "$JOBS/$cand" ]] && { SOURCE="$JOBS/$cand"; break; }
done
[[ -n "$SOURCE" ]] || { echo "no source folder in $JOBS (source/ or repo/)" >&2; exit 1; }
[[ -d "$JOBS/versions" ]] || { echo "no versions/ folder in $JOBS" >&2; exit 1; }

# Git must be able to read the repository that holds the source folder before any of its
# answers are trusted: an empty `git status` from a Git that cannot read the repository
# looks exactly like a clean working tree.
TOP="$(git -C "$SOURCE" rev-parse --show-toplevel 2>/dev/null || true)"
[[ -n "$TOP" ]] || { echo "Git cannot read a repository at $SOURCE from here; run 'bash release' on the host, which uses the image" >&2; exit 1; }
REL="${SOURCE#"$TOP"/}"
[[ "$REL" != "$SOURCE" ]] || { echo "$SOURCE is the root of its repository, not a folder inside one" >&2; exit 1; }

# What is released is what the repository has committed for that one folder. A change
# left uncommitted is not in the export, so it would be released silently absent.
DIRTY="$(git -C "$TOP" status --porcelain --untracked-files=normal -- "$REL")"
[[ -z "$DIRTY" ]] || { echo "the source folder has uncommitted changes; commit them in $TOP first:" >&2; echo "$DIRTY" >&2; exit 1; }

VERSION="v$(git -C "$TOP" show "HEAD:$REL/VERSION" | tr -d '[:space:]')"
[[ "$VERSION" != v ]] || { echo "$REL/VERSION is empty in the commit being released" >&2; exit 1; }
TAG="jobs-$VERSION"
[[ ! -e "$JOBS/versions/$VERSION" ]] || { echo "$JOBS/versions/$VERSION already exists; raise VERSION in $REL" >&2; exit 1; }
! git -C "$TOP" rev-parse -q --verify "refs/tags/$TAG" >/dev/null || { echo "$TAG is already tagged; raise VERSION in $REL" >&2; exit 1; }
HEADC="$(git -C "$TOP" rev-parse HEAD)"

SNAP="$(mktemp -d)"; trap 'rm -rf "$SNAP"' EXIT
NEW="$SNAP/export"; mkdir -p "$NEW"
git -C "$TOP" archive "HEAD:$REL" | tar -x -C "$NEW"
# The three location files say where things are on this host and which agents exist here.
# They are not committed with the code, so the release takes them from the working folder,
# as it did when the source was a repository of its own.
[[ -f "$SOURCE/site.yaml" ]] || { echo "$SOURCE/site.yaml is missing (site.example.yaml shows its shape)" >&2; exit 1; }
for f in site.yaml mirror.yaml notify.yaml; do
    [[ -f "$SOURCE/$f" ]] && cp "$SOURCE/$f" "$NEW/$f"
done

prev="$(readlink "$JOBS/versions/current" 2>/dev/null || true)"
REVIEW="$SNAP/review.txt"
{
    echo "Release $VERSION of the job system, from $TOP at $HEADC"
    echo "  source:   $REL"
    if [[ -n "$prev" && -d "$JOBS/versions/$prev" ]]; then
        echo "  replaces: $prev, the version running now"
        echo
        prevc="$(tr -d '[:space:]' < "$JOBS/versions/$prev/RELEASE_COMMIT" 2>/dev/null || true)"
        if [[ -n "$prevc" ]] && git -C "$TOP" cat-file -e "$prevc^{commit}" 2>/dev/null; then
            echo "== Commits touching $REL since $prev"
            git -C "$TOP" --no-pager log --reverse --format='%h %s' "$prevc..$HEADC" -- "$REL"
        else
            echo "== Commits: $prev names commit ${prevc:-none}, which this repository does"
            echo "   not have, so there is no commit list. Every change is in the comparison"
            echo "   below, which is read file by file and does not need the history."
        fi
        echo
        echo "== Every difference between $prev and what is about to be released"
        diff -ru -x RELEASE_COMMIT -x __pycache__ "$JOBS/versions/$prev" "$NEW" || true
    else
        echo "  first release from this folder; the whole of it:"
        ( cd "$NEW" && find . -type f | sort )
        echo
        echo "== site.yaml (where things are, which agents exist)"
        cat "$NEW/site.yaml"
    fi
    for f in mirror.yaml notify.yaml; do
        [[ -f "$NEW/$f" ]] || continue
        echo
        echo "== $f (installed into the jobs folder)"
        diff -u "$JOBS/$f" "$NEW/$f" 2>/dev/null || [[ -f "$JOBS/$f" ]] || cat "$NEW/$f"
    done
} > "$REVIEW"
if [[ -t 0 && -t 1 ]] && command -v less >/dev/null 2>&1; then
    echo "The changes open in a pager: space pages, q returns here to answer."
    # `LESSOPEN=`: the login node points it at a preprocessor that is not there, so the
    # pager printed an error right where the reader is being asked to read every line.
    LESSOPEN= less -R "$REVIEW"
else
    cat "$REVIEW"
fi
echo
if (( ! yes )); then
    read -r -p "Release $VERSION and move versions/current to it? [y/N] " ok
    [[ "$ok" == y ]] || { echo "not released; nothing was changed"; exit 1; }
fi

# The tag goes first: it is the one step undone with a single command if anything below
# refuses, and it is what names this release in the repository that holds several.
export GIT_COMMITTER_NAME="${GIT_COMMITTER_NAME:-$(git -C "$TOP" log -1 --format=%an)}"
export GIT_COMMITTER_EMAIL="${GIT_COMMITTER_EMAIL:-$(git -C "$TOP" log -1 --format=%ae)}"
git -C "$TOP" tag -a "$TAG" -m "jobs $VERSION" "$HEADC"
undo() { git -C "$TOP" tag -d "$TAG" >/dev/null 2>&1 || true; rm -rf "$JOBS/versions/$VERSION"; }

mkdir "$JOBS/versions/$VERSION"
cp -a "$NEW/." "$JOBS/versions/$VERSION/"
echo "$HEADC" > "$JOBS/versions/$VERSION/RELEASE_COMMIT"
echo "the registry, in the released copy:"
if ! python3 "$JOBS/versions/$VERSION/registry.py" --jobs "$JOBS" check; then
    undo
    echo "the registry does not load; not released, nothing was changed" >&2
    exit 1
fi
for f in mirror.yaml notify.yaml; do
    if [[ -f "$JOBS/versions/$VERSION/$f" ]]; then cp "$JOBS/versions/$VERSION/$f" "$JOBS/$f"; fi
done
# Every agent the registry names gets its request folder, with the guard's sentinel. The
# release is where an agent starts existing, and `session.py` writes a request into that
# folder rather than creating it: a new agent's first session was refused with nothing but
# the missing path. Nothing is removed here; a folder that already holds requests is left
# exactly as it is.
python3 - "$JOBS/versions/$VERSION" "$JOBS/spool" "$JOBS" <<'SPOOL'
import os, sys, yaml
code, spool, jobs = sys.argv[1:4]
made = []
agents = list(yaml.safe_load(open(os.path.join(code, "site.yaml"))).get("agents") or {})
try:
    sys.path.insert(0, code)
    import registry
    agents = sorted(set(agents) | set(registry.Registry(code, jobs).agents))
except Exception as e:
    print(f"  the registry does not load here ({type(e).__name__}); request folders for site.yaml's agents only")
for agent in agents:
    d = os.path.join(spool, agent)
    if not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
        made.append(agent)
    open(os.path.join(d, ".allow_agent_work"), "a").close()
if made:
    print("  request folders created: " + ", ".join(sorted(made)))
SPOOL
ln -sfn "$VERSION" "$JOBS/versions/current.new"
mv -T "$JOBS/versions/current.new" "$JOBS/versions/current"
# The next release runs the code of this one.
ln -sfn versions/current/tools/release_host.sh "$JOBS/release.new"
mv -T "$JOBS/release.new" "$JOBS/release"
# One front door for starting an agent from the login node, released the same way, so the
# host runs a copy the user has read rather than one an agent can write.
ln -sfn versions/current/tools/agent_host.sh "$JOBS/agent.new"
mv -T "$JOBS/agent.new" "$JOBS/agent"
echo "released $VERSION; versions/current -> $VERSION"

# Two released copies are kept, the one running and the one it replaced, which is what the
# repository's own history held before the fold. Nothing pins a job system version: it is
# the harness, and no analysis output comes out of it.
if (( ! keep_all )); then
    gone=()
    for d in "$JOBS"/versions/v*; do
        [[ -d "$d" ]] || continue
        b="$(basename "$d")"
        [[ "$b" == "$VERSION" || "$b" == "$prev" ]] && continue
        rm -rf "$d"; gone+=("$b")
    done
    (( ${#gone[@]} )) && echo "removed the released copies older than $prev: ${gone[*]}" || true
fi
