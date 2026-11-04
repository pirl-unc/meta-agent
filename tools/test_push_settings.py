#!/usr/bin/env python3
"""Checks for push_settings.py: both settings on in every home, nothing else touched.

What they pin is the fault the tool exists for: a home whose settings were never opened
with `/config` pushes into nothing while the session reports that it asked.
"""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import push_settings as ps

FAILED = []


def expect(cond, what):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        FAILED.append(what)


def home(root, name, doc=None):
    h = root / name
    h.mkdir(parents=True)
    if doc is not None:
        (h / ".claude").mkdir()
        (h / ".claude" / "settings.json").write_text(json.dumps(doc, indent=2) + "\n")
    return h


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    both = home(tmp, "has_both", {"agentPushNotifEnabled": True, "inputNeededNotifEnabled": True})
    one = home(tmp, "has_one", {"model": "claude-opus-5", "theme": "dark",
                                "agentPushNotifEnabled": True})
    none = home(tmp, "has_none", {"model": "claude-opus-5"})
    bare = home(tmp, "has_no_file")
    broken = home(tmp, "unreadable", None)
    (broken / ".claude").mkdir()
    (broken / ".claude" / "settings.json").write_text("{not json")

    what, _ = ps.update(both)
    expect(what is None, f"a home with both on is left alone and reported as nothing: {what}")

    what, _ = ps.update(one)
    doc = json.loads((one / ".claude" / "settings.json").read_text())
    expect(doc["inputNeededNotifEnabled"] is True and doc["agentPushNotifEnabled"] is True
           and doc["model"] == "claude-opus-5" and doc["theme"] == "dark",
           f"the missing setting is added and the home's own settings stay: {doc}")

    ps.update(none)
    doc = json.loads((none / ".claude" / "settings.json").read_text())
    expect(all(doc.get(k) is True for k in ps.KEYS) and doc["model"] == "claude-opus-5",
           f"a home with neither gets both: {doc}")

    ps.update(bare)
    f = bare / ".claude" / "settings.json"
    expect(f.is_file() and all(json.loads(f.read_text()).get(k) is True for k in ps.KEYS),
           "a home with no settings.json gets one holding both")

    what, _ = ps.update(broken)
    expect(what and "unreadable" in what
           and (broken / ".claude" / "settings.json").read_text() == "{not json",
           f"a settings.json that cannot be read is reported and left exactly as it was: {what}")

    what, _ = ps.update(home(tmp, "dry"), dry_run=True)
    expect(what and what.startswith("would set")
           and not (tmp / "dry" / ".claude" / "settings.json").exists(),
           f"a dry run says what it would set and writes nothing: {what}")

    code = ps.main(["--homes", str(tmp / "no_such_folder")])
    expect(code == 64, f"a folder that is no folder of homes is refused: exit {code}")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
