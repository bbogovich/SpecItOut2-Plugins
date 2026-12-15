#!/usr/bin/env python3
"""Every command the shipped text names exists in this plugin (R-LIFE-028 C7).

Shared: staged into each plugin's tests/ (names renamed like the rest of shared/, so this file names no command
literally: the prefix is found from bin/), run by ../build.py against the staged plugin, removed afterwards.

It reads the policies, skills and agents of the staged plugin, takes each command the text puts in code
(`<cmd> verb [verb] --option …`, in an inline span or a fenced block) and asks the plugin's own launcher: the
verb chain and the options must appear in `<cmd> <verb…> --help`, which is the plugin's argparse parser. Where
a tool has no parser (the policy tool prints its usage text), that text is the reference. Also checked: a
policy topic named after `<policy> need|show` is one of `<policy> list`, and a skill named in code is one of
the plugin's skills. A finding per line; exit 1 when there is any.
"""
import itertools
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin"
PREFIX = next(p.name[:-len("-docs")] for p in sorted(BIN.iterdir()) if p.name.endswith("-docs"))
POLICY = f"{PREFIX}-policy"
TMP = Path(tempfile.mkdtemp())
ENV = {**os.environ, "HOME": str(TMP), "PYTHONDONTWRITEBYTECODE": "1", "SPECITOUT_ACTOR": "agent:test"}
ENV.pop("SPECITOUT_SRC", None)

CMD = re.compile(rf"(?<![\w./$-])({re.escape(PREFIX)}(?:-docs|-policy|-cost|-delegate)?)(?![\w-]|\.\w)")
SPAN = re.compile(r"`([^`\n]+)`")
STOP = re.compile(r"\s(?:\|\|?|&&|>>?)\s|;|\)|\s—\s|\s-\s|$")
WORD = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*(?:\|[a-z][a-z0-9-]*)*$")
OPTION = re.compile(r"(?<![\w-])(--[A-Za-z][\w-]*)")
SKILL = re.compile(r"`((?:sdd|vibe)-[a-z0-9-]+|specitout-setup|publish-pages)`")

_run: dict = {}


def run(cmd: str, *args: str) -> tuple[int, str]:
    key = (cmd, args)
    if key not in _run:
        r = subprocess.run([str(BIN / cmd), *args], capture_output=True, text=True, cwd=TMP, env=ENV, timeout=120)
        _run[key] = (r.returncode, r.stdout + r.stderr)
    return _run[key]


def usage_of(text: str) -> str:
    m = re.search(r"usage:(.*?)(?:\n\s*\n|\Z)", text, re.S)
    return " ".join(m.group(1).split()) if m else ""


def bare(usage: str) -> str:
    """A usage line without its optional (bracketed) parts: the positional arguments and verbs are left."""
    u = usage
    while True:
        v = re.sub(r"\[[^\[\]]*\]", "", u)
        if v == u:
            return u
        u = v


def positionals(usage: str, prog_words: int) -> bool:
    """Does the parser take a positional argument after its program name and verbs?"""
    return bool(bare(usage).split()[prog_words:])


def parser_help(cmd: str, chain: tuple, opts: tuple = ()):
    """(usage, full help) of `cmd chain` when it is an argparse parser that knows that chain, else None."""
    rc, text = run(cmd, *chain, "--help", *opts)
    use = usage_of(text)
    if rc == 0 and use and (not chain or " ".join(chain) in use):
        return use, text
    return None


def doc_help(cmd: str) -> str:
    return run(cmd, "--help")[1]


def check_phrase(cmd: str, phrase: str, where: str, found: list) -> None:
    tokens = [t.strip(",.:") for t in phrase.split()]
    words = []
    for t in tokens:
        t = t.lstrip("[(")
        if not WORD.match(t):
            break
        words.append(t)
    opts = tuple(dict.fromkeys(OPTION.findall(phrase)))
    shown = f"{cmd} {phrase.strip()}"[:90]
    top = parser_help(cmd, ())
    if top is None:                                     # no parser: its usage text is the reference
        doc = doc_help(cmd)
        if words:
            verbs = {w for alt in words[0].split("|") for w in [alt]}
            for v in verbs:
                if not re.search(rf"(?m)^\s+(?:{re.escape(cmd)}|policy\.py)\s+{re.escape(v)}\b", doc):
                    found.append(f"{where}: `{shown}` — `{v}` is not a command of {cmd}")
            if cmd == POLICY and words[0] in ("need", "show"):
                topics = {l.split()[0] for l in run(cmd, "list")[1].splitlines() if l.strip()} | {"profiles"}
                for t in words[1:]:
                    if t not in topics:
                        found.append(f"{where}: `{shown}` — no policy topic `{t}`")
        for o in opts:
            if not re.search(rf"(?<![\w-]){re.escape(o)}(?![\w-])", doc):
                found.append(f"{where}: `{shown}` — {cmd} has no option {o}")
        return
    chains = [()]
    for pos, w in enumerate(words):
        nxt = []
        for ch in chains:
            for alt in w.split("|"):
                help_ = parser_help(cmd, ch + (alt,))
                if help_ is not None:
                    nxt.append(ch + (alt,))
                    continue
                par = parser_help(cmd, ch) if ch else top
                use = par[0] if par else ""
                group = re.search(r"\{([^}]*)\}", bare(use))
                if group and alt not in group.group(1).split(","):
                    found.append(f"{where}: `{shown}` — `{' '.join(ch + (alt,))}` is not a command of {cmd}")
                elif not group and par and not positionals(use, 1 + len(ch)) and not (ch == () and pos == 0 and not use):
                    found.append(f"{where}: `{shown}` — `{' '.join(ch)}` takes no argument `{alt}`")
                elif not group and not par:
                    found.append(f"{where}: `{shown}` — `{alt}` is not a command of {cmd}")
                else:
                    nxt.append(ch)                       # a value (a task, a topic, …), not a verb
        chains = list(dict.fromkeys(nxt)) or chains
        if not nxt:
            break
    for ch in chains:
        helps = [parser_help(cmd, ch[:i], opts) or parser_help(cmd, ch[:i]) for i in range(len(ch) + 1)]
        text = "\n".join(h[1] for h in helps if h)
        for o in opts:
            if not re.search(rf"(?<![\w-]){re.escape(o)}(?![\w-])", text):
                found.append(f"{where}: `{shown}` — `{cmd}{(' ' + ' '.join(ch)) if ch else ''}` has no option {o}")


def spans(text: str):
    fenced = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            yield line
        else:
            yield from SPAN.findall(line)


def main() -> int:
    skills = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    files = [*sorted((ROOT / "policies").glob("*.md")), *sorted((ROOT / "skills").glob("*/SKILL.md")),
             *sorted((ROOT / "agents").glob("*.md"))]
    found: list = []
    n = 0
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        for span in spans(p.read_text()):
            if "→" in span:                      # prose in code font, not a command
                continue
            for m in CMD.finditer(span):
                rest = span[m.end():]
                end = STOP.search(rest)
                phrase = rest[:end.start()] if end else rest
                if phrase.strip():
                    n += 1
                    check_phrase(m.group(1), phrase, rel, found)
            for s in SKILL.findall(span):
                if s not in skills:
                    found.append(f"{rel}: `{s}` is not a skill of this plugin")
    found = list(dict.fromkeys(found))
    for f in found:
        print("FAIL", f)
    print(f"{n} command mentions in {len(files)} files, {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
