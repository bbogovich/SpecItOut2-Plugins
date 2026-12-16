---
id: R-VIBE-023
title: Output, exit codes and project discovery
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 23
source: [F-VIBE-10]
constrained_by: [A-VIBE-1]
reverse_engineered: true
hash: ebff8bf6af56
pins: [specification@0.7.1]
---

C1: Every `scripts/vibe.py` command other than `hook` MUST print exactly one JSON document on standard output.
C2: A refusal or a failed step MUST print `{"error": "<message>"}` and exit 1.
C3: Bad usage (an unknown verb, option or choice, or a missing required option) MUST print `{"error": "<message>"}` and exit 2.
C4: A copied script's exit with a message MUST become `{"error": <message>}` with exit 1, and `--help` MUST print the help text and exit 0.
C5: The commands MUST find the prototype as the nearest folder, from the current one upward, holding `.specitout/sdd.json` with `kind: "prototype"`, or else, in another worktree such as the docs worktree, as the repository's main working tree when its manifest has that kind.
C6: Outside a prototype the commands MUST be refused, naming `vio init --layout prototype`.
C7: The docs worktree MUST be the manifest's `docs.worktree` resolved against main (default `../<main folder>.docs`), and the docs branch `docs.branch` (default `docs`).
