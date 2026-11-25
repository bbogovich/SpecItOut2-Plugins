#!/usr/bin/env python3
"""The build gate for a dependency-free web front end (policy impl-web). Standard library only.

Checks public/: every HTML page declares a Content-Security-Policy and has no inline <script> or
inline event handler; no JavaScript uses innerHTML/outerHTML/insertAdjacentHTML/document.write/eval;
every relative module import resolves. Exit 0 when clean, 1 with one line per problem.
"""
import re
import sys
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"
SINKS = re.compile(r"\.(innerHTML|outerHTML)\s*=|insertAdjacentHTML\(|document\.write\(|\beval\(|new Function\(")
IMPORT = re.compile(r"""(?:import|export)\s[^'"]*?from\s*['"](\.[^'"]+)['"]|import\s*['"](\.[^'"]+)['"]""")


def main() -> int:
    problems = []
    for page in sorted(PUBLIC.rglob("*.html")):
        text = page.read_text()
        rel = page.relative_to(PUBLIC)
        if "Content-Security-Policy" not in text:
            problems.append(f"{rel}: no Content-Security-Policy")
        if re.search(r"<script(?![^>]*\bsrc=)[^>]*>", text, re.I):
            problems.append(f"{rel}: inline <script>")
        if re.search(r"\son[a-z]+\s*=", text, re.I):
            problems.append(f"{rel}: inline event handler")
    for js in sorted(PUBLIC.rglob("*.js")):
        text = js.read_text()
        rel = js.relative_to(PUBLIC)
        for m in SINKS.finditer(text):
            problems.append(f"{rel}: forbidden sink {m.group(0).strip()}")
        for m in IMPORT.finditer(text):
            target = (js.parent / (m.group(1) or m.group(2))).resolve()
            if not target.exists():
                problems.append(f"{rel}: import {m.group(1) or m.group(2)} does not resolve")
    for p in problems:
        print(p)
    print(f"check: {'OK' if not problems else f'{len(problems)} problem(s)'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
