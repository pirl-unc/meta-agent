#!/usr/bin/env bash
# Turn a shared repository's linked version folders into plain copies (D-112).
#
#   bash tools/unlink_versions.sh [<resource dir> ...]
# With no argument it converts images/ and jobs/ in the agent_resources/ beside this
# repository.
#
# Run on the host, where the images and job-system repositories are writable. Works with
# the cluster's own Git, however old: the setting it cannot read is removed first.
#
# For each <dir> with repo/ and versions/:
#   - removes `relativeWorktrees` and `worktree.useRelativePaths` from repo/.git/config;
#   - writes versions/<v>/RELEASE_COMMIT (the commit of tag <v>) and deletes the
#     one-line versions/<v>/.git pointer; the released files are untouched;
#   - moves repo/.git/worktrees/ (Git's list of linked folders) to repo/.git/worktrees.unlinked.
# Nothing else in the repository changes: commits, tags, branches and remotes stay.
set -euo pipefail
if (( $# == 0 )); then
    res="$(cd "$(dirname "$0")/../../agent_resources" && pwd)"
    set -- "$res/images" "$res/jobs"
fi

for dir in "$@"; do
    repo="$dir/repo"
    [[ -d "$repo/.git" && -d "$dir/versions" ]] || { echo "skip $dir: no repo/.git or versions/"; continue; }
    cfg="$repo/.git/config"
    cp "$cfg" "$cfg.before_unlink"
    sed -i -e '/^[[:space:]]*relativeWorktrees[[:space:]]*=/Id' \
           -e '/^[[:space:]]*useRelativePaths[[:space:]]*=/Id' "$cfg"
    sed -i -e 's/^\([[:space:]]*repositoryformatversion[[:space:]]*=[[:space:]]*\)1/\10/' "$cfg"
    # Drop section headers left empty.
    awk '/^\[/{h=$0; next} h!=""{print h; h=""} {print}' "$cfg" > "$cfg.tmp" && mv "$cfg.tmp" "$cfg"

    for v in "$dir"/versions/*/; do
        v="${v%/}"
        [[ -L "$v" ]] && continue
        name="$(basename "$v")"
        if [[ -f "$v/.git" ]]; then
            git -C "$repo" rev-parse "$name^{commit}" > "$v/RELEASE_COMMIT"
            rm "$v/.git"
            echo "$dir: $name unlinked, RELEASE_COMMIT $(cut -c1-8 "$v/RELEASE_COMMIT")"
        fi
    done
    [[ -d "$repo/.git/worktrees" ]] && mv "$repo/.git/worktrees" "$repo/.git/worktrees.unlinked"
    git -C "$repo" status --short >/dev/null && echo "$dir: repository opens with $(git --version)"
done
