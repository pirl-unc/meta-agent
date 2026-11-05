#!/usr/bin/env bash
# Self-test of agent_deny_hook.sh: commands it must refuse (exit 2) and commands it
# must let through (exit 0). Ends with "N expectation(s) failed".
cd "$(dirname "$0")/.."
fail=0; n=0
check() { # expected_rc command
    n=$((n+1))
    jq -cn --arg c "$2" '{tool_name:"Bash",tool_input:{command:$c}}' | bash agent_deny_hook.sh >/dev/null 2>&1
    rc=$?
    if [ "$rc" -eq "$1" ]; then echo "ok   $2"; else echo "FAIL $2 (exit $rc, expected $1)"; fail=$((fail+1)); fi
}
for c in 'rm -rf artifacts' 'rm -r x' 'rm -Rf x' 'rm -fr x' 'rm -f -r x' 'rm --recursive x' \
         'cd /workspace && rm -rf artifacts' 'ls; rm -rf .' 'rmdir x' 'find . -name "*.rds" -delete' \
         'find . -exec rm {} \;' 'git clean -fdx' 'git -C /workspace reset --hard HEAD~3' \
         'git push --force origin main' 'git push -f' 'git branch -D main' 'git checkout -- .' \
         'python3 -c "import shutil; shutil.rmtree(\"artifacts\")"' \
         'Rscript -e "unlink(\"artifacts\", recursive=TRUE)"' 'Rscript -e "file.remove(list.files())"' \
         $'python3 - <<EOF\nimport os\nos.remove("x")\nEOF'; do check 2 "$c"; done
for c in 'ls -la' 'rm tmp.txt' 'rm -f /tmp/x.log' 'git status' 'git commit -am "x"' 'git push' \
         'git reset HEAD~1' 'git branch -d topic' 'Rscript scripts/08_structure.R' \
         'Rscript -e "rm(list=ls()); x <- 1"' 'mv artifacts .trash/' 'grep -r rm docs/' \
         'python3 tools/system_state.py' 'find . -name "*.py"' 'git checkout main' 'rmarkdown::render'; do check 0 "$c"; done
# The .trash/ exception (D-86). The hook is what tells an agent to move deletions
# into the workspace's .trash/, so emptying that one directory is allowed. The
# cases below are the boundary: the first three must pass and every other must
# still be refused, because each names a path outside the trash, climbs out of it
# with `..`, chains a second command, or removes the directory itself rather than
# its contents.
for c in 'rm -rf /workspace/.trash/*' 'rm -rf /workspace/.trash/a /workspace/.trash/b' \
         'rm -r /workspace/.trash/onedir'; do check 0 "$c"; done
for c in 'rm -rf /workspace/.trash/x /workspace/artifacts' 'rm -rf /workspace/.trash/../artifacts' \
         'rm -rf /workspace/.trash/* ; rm -rf /workspace/artifacts' \
         'rm -rf /workspace/.trash/* && rm -rf /workspace/scripts' \
         'rm -rf $(echo /workspace/.trash)/../artifacts' 'rm -rf /workspace/.trash' \
         'rm -rf /workspace' 'rm -rf /' 'rm -rf /project/.trash/*' \
         'cd /workspace && rm -rf .trash/*' 'rm -rf' 'rmdir /workspace/.trash/x' \
         'find /workspace/.trash -delete' 'echo rm -rf /workspace/.trash/*'; do check 2 "$c"; done
jq -cn '{tool_name:"Write",tool_input:{file_path:"x"}}' | bash agent_deny_hook.sh >/dev/null 2>&1 && echo "ok   a non-Bash tool passes" || { echo "FAIL non-Bash tool"; fail=$((fail+1)); }
python3 -c "import json; json.load(open('managed-settings.json'))" && echo "ok   managed-settings.json parses" || { echo "FAIL managed-settings.json"; fail=$((fail+1)); }
echo "$fail expectation(s) failed"
[ "$fail" -eq 0 ]
