#!/usr/bin/env python3
"""What every agent is handed before it does anything, and what a shared skill costs.

    python3 tools/context_load.py                      # the table, per agent
    python3 tools/context_load.py --session            # what this session was handed
    python3 tools/context_load.py --skills             # per skill: size, carriers, total cost
    python3 tools/context_load.py --append FILE.tsv    # one dated row, for the weekly pass

A session starts with its rule file, every file that rule file imports with an `@` line,
and the roll-up its SessionStart hook prints. None of that is a choice the session makes,
so it is the floor of every session of that agent, and a skill a rule file imports is
paid for by every agent whose chain reaches it.

A skill merely linked into `.claude/skills/` is not in that floor. Its name and one-line
description are listed for the session and its text arrives only when the session asks
for it, which is why 154 sessions were still reading the writing rules by hand after a
hook had tried to send them (the commit that moved the rules into the import chain,
`8b7404d`). So the two are counted apart: what the chain carries, and what the session
can still call for.

What it reports is bytes and the tokens they come to at four bytes a token, which is
close enough for prose and the number the user asked to watch (D-320). What it cannot
see is how often a skill is actually read, so the one judgment it offers is narrow: a
skill carried by an agent whose own rule file never names it is a candidate to drop,
and the count of carriers times its size is what dropping it would save.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from live_sessions import COMPONENTS, find_setups          # noqa: E402

TOKENS_PER_BYTE = 1 / 4
SKILLS_REPO = pathlib.Path("/managed/agent_resources/skills/repo")


def skill_file(link: pathlib.Path) -> pathlib.Path | None:
    """The SKILL.md a link or folder in an agent's skills directory stands for.

    An agent reads the collection at `/skills/core/<name>`, which only resolves inside
    that agent's own container, so a link is followed by name into the collection this
    one can see rather than by its target path.
    """
    if link.is_symlink():
        target = pathlib.Path(os.readlink(link))
        for base in (SKILLS_REPO,):
            cand = base / target.parent.name / target.name / "SKILL.md"
            if cand.is_file():
                return cand
        return None
    f = link / "SKILL.md"
    return f if f.is_file() else None


IMPORT_RE = re.compile(r"^@(\S+)\s*$", re.M)
REGISTRY = pathlib.Path(__file__).resolve().parents[1] / "agent_registry.yaml"
# This agent's own folder is bound at /workspace, so the tree above it is not reachable
# by going up from here: the launcher passes its host path in, as it does for every tool
# of this agent that reads another agent's folder.
TREE = pathlib.Path(os.environ.get("AGENT_WORK_TREE")
                    or pathlib.Path(__file__).resolve().parents[2])
GENERAL = pathlib.Path(__file__).resolve().parents[1] / "agent_def"
DOMAIN = TREE / "analysis_agent_def"


def bind_map(registry: pathlib.Path = REGISTRY, general: pathlib.Path = GENERAL,
             domain: pathlib.Path = DOMAIN) -> dict:
    """Container path to the path this agent can read it at, from the registry's binds.

    An agent imports `/general_rules/ALL_AGENT_RULES.md`, a path that exists only inside
    that agent's container. The registry already says what is bound there, so the map is
    read from its bind lines rather than written again here.
    """
    out = {}
    if not registry.is_file():
        return out
    try:
        doc = yaml.safe_load(registry.read_text(errors="replace")) or {}
    except yaml.YAMLError:
        return out
    for agent in doc.get("agents", []) or []:
        for bind in agent.get("binds", []) or []:
            at, frm = str(bind.get("at", "")), str(bind.get("from", ""))
            if at.startswith("/") and ("{general}" in frm or "{domain}" in frm):
                out.setdefault(at, frm.replace("{general}", str(general))
                                       .replace("{domain}", str(domain)))
    return out


def resolve_import(raw: str, importer: pathlib.Path, binds: dict) -> pathlib.Path | None:
    """The file an `@` line names, at a path this agent can read.

    Three shapes occur: a path relative to the importing file, an absolute path that
    exists here, and an absolute container path that does not. The last is mapped
    through the registry's binds, and `/skills/` falls back to the collection by name
    the way `skill_file` does, because the link's own target is a host path.
    """
    if not raw.startswith("/"):
        cand = importer.parent / raw
        if cand.is_file():
            return cand.resolve()
        if cand.name == "SKILL.md" and cand.parent.is_symlink():
            return skill_file(cand.parent)
        return None
    direct = pathlib.Path(raw)
    if direct.is_file():
        return direct
    for at, frm in sorted(binds.items(), key=lambda kv: -len(kv[0])):
        if raw == at or raw.startswith(at.rstrip("/") + "/"):
            cand = pathlib.Path(frm) / raw[len(at.rstrip("/")):].lstrip("/")
            if cand.is_file():
                return cand
    if raw.startswith("/skills/"):
        cand = SKILLS_REPO / raw[len("/skills/"):]
        if cand.is_file():
            return cand
    return None


def import_chain(rules: pathlib.Path, binds: dict | None = None) -> list[dict]:
    """Every file the rule file pulls in, in the order a session reads them.

    Each row says the `@` line as written, the file it resolves to, its size, how deep
    in the chain it sits, and whether the chain has already carried that same file. A
    file reached twice is read twice, which is the fault the import chain was meant to
    remove.
    """
    binds = bind_map() if binds is None else binds
    rows, seen = [], set()
    def walk(f: pathlib.Path, depth: int):
        for raw in IMPORT_RE.findall(f.read_text(errors="replace")):
            target = resolve_import(raw, f, binds)
            key = str(target.resolve()) if target else None
            row = {"line": raw, "path": target, "depth": depth,
                   "bytes": target.stat().st_size if target else 0,
                   "repeat": key in seen if key else False}
            rows.append(row)
            if key and not row["repeat"]:
                seen.add(key)
                walk(target, depth + 1)
    if rules.is_file():
        walk(rules, 1)
    return rows


def session_hooks(ws: pathlib.Path) -> list[str]:
    """The SessionStart commands this agent's settings run, in the order they appear."""
    f = ws / ".claude" / "settings.json"
    if not f.is_file():
        return []
    try:
        settings = json.loads(f.read_text(errors="replace"))
    except json.JSONDecodeError:
        return []
    out = []
    for group in settings.get("hooks", {}).get("SessionStart", []):
        for hook in group.get("hooks", []):
            if hook.get("command"):
                out.append(hook["command"])
    return out


def expand_vars(text: str, ws: pathlib.Path) -> str:
    """A hook script's path variables, filled in so its paths can be compared with the chain.

    Only the three forms these hooks use are filled: a default inside `${NAME:-default}`,
    and the agent folder under the two names the hooks give it.
    """
    text = re.sub(r"\$\{[A-Za-z_][A-Za-z0-9_]*:-([^}]*)\}", r"\1", text)
    text = re.sub(r"\$\{?(AGENT|CLAUDE_PROJECT_DIR)\}?", str(ws), text)
    return text


def digest(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hook_prints_chain(ws: pathlib.Path, cmd: str, chain: list[dict]) -> pathlib.Path | None:
    """The chain file a hook command prints a second copy of, where it prints one.

    A hook that prints a file the rule file already imports sends the session text it
    already has, and a long hook message is cut to a preview, so the session is told to
    read the file again. Candidate paths are compared with the chain by content, because
    the hook's copy and the imported file may sit at different paths.
    """
    by_digest = {digest(r["path"]): r["path"] for r in chain if r["path"]}
    texts = [expand_vars(cmd, ws)]
    for s in re.findall(r"/[\w./-]*\.(?:sh|py)\b", texts[0]):
        f = pathlib.Path(s)
        if f.is_file():
            texts.append(expand_vars(f.read_text(errors="replace"), ws))
    for text in texts:
        for raw in re.findall(r"/[\w./-]*\.md\b", text):
            cand = pathlib.Path(raw)
            if cand.is_file() and digest(cand) in by_digest:
                return by_digest[digest(cand)]
    return None


def workspace_of(setup: pathlib.Path) -> pathlib.Path:
    """Where the agent's rule file and skills are: a project keeps them in workspace/."""
    inner = setup / "workspace"
    return inner if (inner / "CLAUDE.md").is_file() else setup


def rollup_bytes(ws: pathlib.Path, own: bool = False) -> int:
    """The roll-up a session-start hook prints, from the agent's own folder.

    It is `rollup.md` in the agent's folder, which the agent's repository tracks
    (session-digest SDG-W13), and the agent's Claude home is read after it for an agent
    whose roll-up has not moved out of it. A session reads its own home at the container
    path it is bound at, and finds another agent's inside that agent's folder. The bound
    path is read only for the session's own agent, or every agent would be reported the
    roll-up of whoever is asking.
    """
    own_page = ws / "rollup.md"
    if own_page.is_file():
        return own_page.stat().st_size
    bases = [ws / "claude_home" / ".claude" / "projects"]
    if own:
        bases.append(pathlib.Path("/claude_home/.claude/projects"))
    for base in bases:
        for p in base.glob("*/rollup.md"):
            return p.stat().st_size
    return 0


def load_of(setup: pathlib.Path) -> dict:
    ws = workspace_of(setup)
    rules = ws / "CLAUDE.md"
    skills = {}
    d = ws / ".claude" / "skills"
    if d.is_dir():
        for link in sorted(d.iterdir()):
            f = skill_file(link)
            if f:
                skills[link.name] = f.stat().st_size
    rule_text = rules.read_text(errors="replace") if rules.is_file() else ""
    chain = import_chain(rules)
    carried = {str(r["path"].resolve()) for r in chain if r["path"]}
    on_call = {n: s for n, s in skills.items()
               if not (skill_file(d / n) and str(skill_file(d / n).resolve()) in carried)}
    return {
        "agent": setup.name,
        "setup": str(setup),
        "rules": rules.stat().st_size if rules.is_file() else 0,
        "imports": sum(r["bytes"] for r in chain if not r["repeat"]),
        "skills": sum(on_call.values()),
        "rollup": rollup_bytes(setup if (setup / "claude_home").is_dir() else ws),
        "skill_sizes": on_call,
        "unnamed": sorted(n for n in on_call if n not in rule_text),
    }


def rows(root: pathlib.Path, components=COMPONENTS):
    """Every agent under `root`, and every setup `components` names outside it.

    The components file is an argument so a check can measure a stand-in root alone;
    the default is the architecture's own list, which is what names the three setups
    that live outside /managed (`find_setups`, D-189).
    """
    return [load_of(s) for s in find_setups(root, components)]


def label(path: pathlib.Path) -> str:
    """A file's last two path parts, which is what distinguishes one SKILL.md from another."""
    return str(pathlib.Path(path.parent.name) / path.name) if path.name == "SKILL.md" else path.name


def session_report(agent_dir: pathlib.Path) -> list[str]:
    """What this session was handed, for its own session-start hook to print.

    A session cannot see which of its imports expanded, so this says what the chain
    should have carried and leaves the session to confirm it, the way the writing skill
    already asks (`META-G01`). What it can settle is the arithmetic: the floor in bytes,
    the skills that are listed but not loaded, and any hook sending a second copy of a
    file the chain already carried.
    """
    ws = workspace_of(agent_dir)
    rules = ws / "CLAUDE.md"
    chain = import_chain(rules)
    own = agent_dir == pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    rollup = rollup_bytes(agent_dir if (agent_dir / "claude_home").is_dir() else ws, own)
    loaded = (rules.stat().st_size if rules.is_file() else 0) + rollup
    loaded += sum(r["bytes"] for r in chain if not r["repeat"])

    out = [f"WHAT THIS SESSION WAS HANDED, AND WHAT IT CAN STILL CALL FOR ({agent_dir})"]
    if rules.is_file():
        out.append(f"  loaded  {rules.stat().st_size/1000:6.1f}K  CLAUDE.md")
    for r in chain:
        pad = "  " * r["depth"]
        where = label(r["path"]) if r["path"] else f"{r['line']} (does not resolve here)"
        tag = "again " if r["repeat"] else "loaded"
        tail = ", already carried above and not counted again" if r["repeat"] else ""
        out.append(f"  {tag}  {r['bytes']/1000:6.1f}K  {pad}@ {where}{tail}")
    if rollup:
        out.append(f"  loaded  {rollup/1000:6.1f}K  rollup.md, printed by a session-start hook")

    for cmd in session_hooks(ws):
        dup = hook_prints_chain(ws, cmd, chain)
        if dup:
            out.append(f"  a second copy of {label(dup)} ({dup.stat().st_size/1000:.1f}K) is printed by "
                       f"a session-start hook, which the chain above already carried")

    carried = {str(r["path"].resolve()) for r in chain if r["path"]}
    spare = {}
    d = ws / ".claude" / "skills"
    if d.is_dir():
        for link in sorted(d.iterdir()):
            f = skill_file(link)
            if f and str(f.resolve()) not in carried:
                spare[link.name] = f.stat().st_size
    out.append(f"  {loaded/1000:.1f}K in all, about {loaded * TOKENS_PER_BYTE / 1000:.0f}k tokens, "
               f"before the first turn")
    if spare:
        out.append(f"  on call {sum(spare.values())/1000:6.1f}K  {len(spare)} skill(s) listed by name and "
                   f"description only, read only when asked for: {', '.join(sorted(spare))}")
    out.append("  Where a chain file's last requirement is missing from your context, that import did "
               "not expand: say so in your first reply.")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path("/managed"))
    ap.add_argument("--components", default=COMPONENTS,
                    help="the components file naming setups outside the root")
    ap.add_argument("--skills", action="store_true",
                    help="per skill: its size, how many agents carry it, what it costs in all")
    ap.add_argument("--append", type=pathlib.Path,
                    help="append one dated row to this table, so a weekly run shows whether "
                         "the floor under every session is rising")
    ap.add_argument("--session", action="store_true",
                    help="what this session was handed: the rule file, its import chain, the "
                         "roll-up, and the skills it can still call for")
    ap.add_argument("--agent-dir", type=pathlib.Path,
                    help="the agent folder to report on; the default is this session's own")
    a = ap.parse_args(argv)
    if a.session:
        d = a.agent_dir or pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
        for line in session_report(d.resolve()):
            print(line)
        return 0
    rs = rows(a.root, a.components)
    if not rs:
        print(f"no agent setup under {a.root}")
        return 0
    total = sum(r["rules"] + r["imports"] + r["rollup"] for r in rs)
    if a.skills:
        carried: dict[str, list] = {}
        for r in rs:
            for name, size in r["skill_sizes"].items():
                carried.setdefault(name, []).append((r["agent"], size, name in r["unnamed"]))
        print(f"{'skill':34} {'KB':>6} {'agents':>7} {'KB in all':>10}  carried but not named in the rule file")
        for name, who in sorted(carried.items(), key=lambda kv: -sum(s for _, s, _ in kv[1])):
            size = who[0][1]
            unnamed = [agent for agent, _, un in who if un]
            print(f"{name:34} {size/1000:6.1f} {len(who):7} {sum(s for _, s, _ in who)/1000:10.1f}  "
                  f"{', '.join(unnamed[:4]) + (' and more' if len(unnamed) > 4 else '') if unnamed else '-'}")
        return 0
    print(f"{'agent':34} {'rules':>7} {'imports':>8} {'roll-up':>8} {'start':>9} {'on call':>9}")
    for r in sorted(rs, key=lambda r: -(r["rules"] + r["imports"] + r["rollup"])):
        start = r["rules"] + r["imports"] + r["rollup"]
        print(f"{r['agent'][:34]:34} {r['rules']/1000:6.1f}K {r['imports']/1000:7.1f}K "
              f"{r['rollup']/1000:7.1f}K {start * TOKENS_PER_BYTE / 1000:8.1f}k "
              f"{r['skills']/1000:8.1f}K")
    print(f"\n{len(rs)} agent(s); {total/1e6:.2f} MB of rule files, imported files and roll-ups in all, "
          f"about {total * TOKENS_PER_BYTE / 1000:,.0f}k tokens read before any of them does anything. "
          f"The last column is the skills each one can call for, which are listed by name and "
          f"description and read only when asked for.")
    if a.append:
        line = "\t".join(str(x) for x in (
            dt.date.today().isoformat(), len(rs),
            sum(r["rules"] for r in rs), sum(r["imports"] for r in rs),
            sum(r["rollup"] for r in rs), total,
            max(r["rules"] + r["imports"] + r["rollup"] for r in rs),
            sum(r["skills"] for r in rs)))
        head = "date\tagents\trules\timports\trollup\tbytes\theaviest\ton_call"
        new = not a.append.exists()
        a.append.parent.mkdir(parents=True, exist_ok=True)
        with a.append.open("a") as fh:
            if new:
                fh.write(head + "\n")
            fh.write(line + "\n")
        print(f"\nappended to {a.append}: {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
