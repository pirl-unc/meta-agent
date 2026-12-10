#!/usr/bin/env bash
# Add the folder names to RStudio, by putting one line in the user's ~/.Rprofile.
#
# On a login node, on the machine that runs RStudio:
#
#     cd /vast/som/bgvincentlab/users/dbortone/agent_work/meta/tools
#     bash add_rstudio_names.sh
#
# This exists because the line it writes is longer than a terminal window: pasted, it
# wraps mid-command and the shell runs half of it. A short command the user types cannot
# break that way.
#
# It adds nothing twice, and copies ~/.Rprofile beside itself before changing it, because
# that file is the user's and no repository holds it.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_file="$here/rprofile_agents.R"
profile="${HOME}/.Rprofile"
line="if (interactive()) try(source('$source_file'))"

if [ ! -f "$source_file" ]; then
    echo "no folder names were added: there is no $source_file" >&2
    exit 66
fi

if [ -f "$profile" ] && grep -q "rprofile_agents.R" "$profile"; then
    echo "$profile already loads the folder names; nothing was changed."
    echo "Restart R (Session, Restart R) if you have not since it was added."
    exit 0
fi

if [ -f "$profile" ]; then
    backup="$profile.bak.$(date +%Y%m%d_%H%M%S)"
    cp -p "$profile" "$backup" || exit 70
    echo "kept what $profile was, as $backup"
fi

printf '%s\n' "$line" >> "$profile" || exit 70
echo "added to $profile:"
echo "  $line"
echo "Restart R (Session, Restart R), then type places() for the list."
