#!/usr/bin/env python3
"""Write the plugin's agents in another host's agent format.

    host_agents.py --host opencode --out <project>/.opencode/agents [--check]

Qwen Code reads Claude Code agent files as they are (its converter installs them with the plugin), so
OpenCode is the only target. The body is unchanged; the front matter keeps the description, becomes
`mode: subagent`, and turns the Claude Code tool list into OpenCode permissions: an agent without
Edit or Write may not edit. Files are regenerated whole on every run, so they never drift from the
plugin; --check reports stale or missing files without writing.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def convert(text: str) -> str:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    fm, body = m.group(1), text[m.end():]
    get = lambda k: (re.search(rf"^{k}:\s*(.*)$", fm, re.M) or [None, ""])[1].strip()
    tools = {t.strip() for t in get("tools").split(",") if t.strip()}
    out = ["---", f"description: {get('description')}", "mode: subagent", "permissions:"]
    if not tools & {"Edit", "Write", "MultiEdit"}:
        out += ['  - {action: edit, resource: "*", effect: deny}']
    if "Bash" not in tools:
        out += ['  - {action: shell, resource: "*", effect: deny}']
    if len(out) == 4:
        out.pop()
    out += [f"# generated from the SpecItOut plugin's agents/{get('name')}.md by scripts/host_agents.py — do not edit", "---"]
    return "\n".join(out) + "\n" + body


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True, choices=["opencode"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    stale = []
    for src in sorted((ROOT / "agents").glob("*.md")):
        dst, new = out / src.name, convert(src.read_text())
        if dst.exists() and dst.read_text() == new:
            continue
        stale.append(dst.name)
        if not a.check:
            out.mkdir(parents=True, exist_ok=True)
            dst.write_text(new)
    print(f"{'stale' if a.check else 'written'}: {len(stale)} of {len(list((ROOT / 'agents').glob('*.md')))}")
    return 1 if a.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
