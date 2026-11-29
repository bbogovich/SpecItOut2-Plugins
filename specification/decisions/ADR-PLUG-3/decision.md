---
id: ADR-PLUG-3
title: "No MCP: command-line clients and hooks"
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: decisions
order: 3
source: [SRC-17]
reverse_engineered: true
hash: 011c101cf393
---

D1: The plugins register no MCP server: skills, agents and hooks reach a session through the Claude Code plugin, and every operation an agent performs is a command-line call (`sio`/`vio`, `sio-docs`, `sio-policy`, `sio-delegate`, `sio-cost`, `sio-vault`/`vg`).
O1: rejected: an MCP server for the vault, the issues or the specification — a second route to the same stores, which a subagent may not have.
O2: rejected: an app-hosted MCP server — a session's behaviour would depend on the app running.
C1: The VibeItOut build step excludes anything named `mcp` from its runtime bundle (R-PLUG-009.C1).
C2: Every capability is scriptable and testable without a session.
