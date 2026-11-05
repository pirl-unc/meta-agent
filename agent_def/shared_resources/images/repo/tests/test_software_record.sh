#!/usr/bin/env bash
# Self-test of agent_software_record.py, run inside any agent image: the record
# parses as YAML, names the image, lists packages, and two runs give the same bytes.
# Writes into a fresh temporary directory and leaves it.
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"; fail=0
python3 agent_software_record.py test_image "$tmp/a.yaml" >/dev/null || { echo "FAIL script exit"; fail=1; }
python3 agent_software_record.py test_image "$tmp/b.yaml" >/dev/null
cmp -s "$tmp/a.yaml" "$tmp/b.yaml" && echo "ok   two runs identical" || { echo "FAIL two runs differ"; fail=$((fail+1)); }
python3 - "$tmp/a.yaml" <<'PY' || fail=$((fail+1))
import sys, yaml
d = yaml.safe_load(open(sys.argv[1]))
assert d["image"] == "test_image", d.get("image")
assert d["python_packages"] and d["node_packages"], "empty package lists"
if "r" in d:
    assert d["r_packages"], "R present but no packages"
print(f"ok   parses: python {d['python']}, node {d['node']}" + (f", R {d['r']}" if "r" in d else ""))
PY
grep -q 'built_at\|date' "$tmp/a.yaml" && { echo "FAIL record carries a time"; fail=$((fail+1)); }
echo "$fail expectation(s) failed"; exit $fail
