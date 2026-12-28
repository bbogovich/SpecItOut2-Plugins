---
title: "Plugin packaging and shared infrastructure"
spec_version: 0.11.3
status: draft
updated: 2026-12-28
page_id: PLUG.1
---

# Plugin packaging and shared infrastructure

The build and release of the plugins (`build.py` and each plugin's build step), the launchers and the setup
check, the client's output contract, the policy guard (`sio-policy`), delegation (`sio-delegate`), cost
recording (`sio-cost`) and the OpenCode installer. In VibeItOut every `sio…` command named here is `vio…`
(R-PLUG-003). The modules are on the architecture page (ARCH.PLUG).

### R-PLUG-001 — Build sequence and failure handling

`build.sh` only runs `build.py`. The order is fixed: the builder's own tests, staging of all three plugins,
then per plugin its build step and tests. Each subprocess is limited to 900 seconds.

---

### R-PLUG-002 — Staging a plugin from its folder and shared/

**Requires:** R-PLUG-001

A file has exactly one home. The staged plugin is the only place where a plugin's own files and the shared
ones meet. The comparison in C4 uses the shared path as the plugin ships it, after VibeItOut's renaming
(R-PLUG-003).

---

### R-PLUG-003 — VibeItOut command renaming

**Requires:** R-PLUG-002

shared/ names SpecItOut's commands; VibeItOut's copy is renamed only in its release (ADR-PLUG-4). Templates
keep `sio` because SpecItOut's init and VibeItOut's graduation write them into SpecItOut repositories.
Policy guard patterns such as `\bsio-docs\s+release\b` become `\bvio-docs\s+release\b`.
Shared policies state what both plugins share; what holds for one process only sits in a marked passage.

---

### R-PLUG-004 — Policy registry merge

**Requires:** R-PLUG-002

A plugin's source registry holds only its own topics; the release merges in the shared ones. VibeItOut uses
`extend` to add its `specification/` and `implementation/narrative/` paths to the shared `spec-format` and
`docs-sites` topics.

---

### R-PLUG-005 — Stripping and validating the staged plugins

**Requires:** R-PLUG-001

Tests and build scripts are needed in the stage and never shipped.

---

### R-PLUG-006 — Release folders, immutable versions and current links

**Requires:** R-PLUG-005

Installs are cached by version, so a released version is immutable (ADR-PLUG-5). `current` serves PATH links
such as `~/.local/bin` entries.

Migrated from R-INST-005 of the earlier specification (SRC-17): "a build MUST refuse to produce a plugin whose
contents differ from the previous build under the same version" is C3. Its clauses on a single plugin and on
`~/.claude/skills` are dropped: the code neither has one plugin nor checks those folders.

---

### R-PLUG-007 — The generated marketplace

**Requires:** R-PLUG-006

`release/` is registered as the `specitout-plugins` marketplace (`claude plugin marketplace add <repo>/release`).
The check of C3 runs after the plugin folders have been moved (see the implementation page, known debt).

---

### R-PLUG-008 — SpecItOut build step

**Requires:** R-PLUG-002

Merged from F-AGNT-1 of the earlier definition (SRC-18): agents generated from one catalogue with the
contract written once as shared blocks (C2, C3).

---

### R-PLUG-009 — VibeItOut build step

**Requires:** R-PLUG-003

The runtime is SpecItOut's: its module stays `sio`, and data such as the actor `agent:sio` is unchanged; only
its usage line and the commands its messages quote name `vio`.

---

### R-PLUG-010 — SIO-Vault build step

**Requires:** R-PLUG-002

SIO-Vault is standalone (it takes nothing from shared/) and is the only plugin that owns the vault. Its smoke
tests run the real vault client, so they need a reachable vault configured in `~/.claude/specitout.json`.

---

### R-PLUG-011 — Launchers and the sio dispatcher

Every launcher is a POSIX shell script that sources `bin/_py.sh`. Because `sio config` goes to
`scripts/stages.py`, the client's own `config` group (R-PLUG-014.C4) is reached through `python -m
specitout.sio config` only.

---

### R-PLUG-012 — Routing commands by project kind

**Requires:** R-PLUG-011

The `~/.local/bin` wrappers written by the setup check (R-PLUG-013) run `route.sh`, so one command name works
in both kinds of project. The search order of C4 covers the staging folder, the release folder and the
Claude Code plugin cache.

---

### R-PLUG-013 — Setup check and the global context block

**Requires:** R-PLUG-012

What a plugin cannot carry (PATH entries for hosts that do not add `bin/`, the global context block, a
project's enablement) is checked by one script, which repairs only when asked.

Migrated from R-INST-001, R-INST-006 and R-INST-007 of the earlier specification (SRC-17). Kept: one check
that names each fix and exits non-zero (R-INST-001.C2), report by default and repair only when asked, without
a model session (R-INST-006.C3–C6), one managed block between markers that is never rewritten when it differs
(R-INST-007.C1, C3, C4). Corrected: the check does not replace an outdated but unedited block (R-INST-007.C2);
it reports every differing block alike. Dropped: the build-age and leftover-installation checks
(R-INST-001.C5, C8), which the script does not make.

---

### R-PLUG-014 — Client output contract

An agent that parses the output must never read an empty standard output as an empty result, so usage errors
are JSON too. The command groups (`issues`, `notes`, `docs`, `spec`) are specified by the issue and document
areas; this requirement covers only the contract they share.

---

### R-PLUG-015 — Printing policies on demand

`need` is the on-demand load; `show` is what generated agents run at start. `--session` serves hosts without
a post-tool hook: the command records and de-duplicates itself.

---

### R-PLUG-016 — Guarding commands

**Requires:** R-PLUG-018

In VibeItOut the messages name `vio-policy`, as its copy is renamed (R-PLUG-003).

---

### R-PLUG-017 — Guarding edits

**Requires:** R-PLUG-016

C1 to C4 are refusals that no policy lifts: the file is written by a tool. A pending item (not yet released)
is edited in place, as VibeItOut's new items are.

---

### R-PLUG-018 — Policy markers and hooks

A cleared or compacted context may no longer hold the policy text, so its marks go with it. The hooks are in
`shared/hooks/hooks.json`, shipped by SpecItOut and VibeItOut.
Claude Code documents no hook for a subagent's own compaction, but it logs each one in the subagent's
transcript; comparing times is enough. A policy loaded just before a compaction may be loaded twice.

---

### R-PLUG-019 — Policy audit

Each rule lives in exactly one policy; the audit enforces that, and that every policy can load.

---

### R-PLUG-020 — Delegation modes and model lookup

The default models are set per agent in each plugin's `src/agents/registry.json` (opus for authoring and
review, sonnet for implementation and queue work, haiku for extraction); policy `delegation` explains when to
ask.

---

### R-PLUG-021 — External delegation runs

**Requires:** R-PLUG-020

A delegate cannot wait for input, so it asks by writing `question.md` and stopping. The instigator answers
within its own authority or asks the developer.

---

### R-PLUG-022 — Recording and reporting token cost

The cost recorder reads Claude Code's transcript format; marks are the commands themselves, so nothing is
stored between calls.

A subagent has its own transcript file beside the session's, with its own marks and records; before 0.3.0 those
were ignored, so each subagent's record counted the whole session since its last record again.

A shell of Claude Code, a subagent's included, has `CLAUDE_CODE_SESSION_ID`; the recorder prefers that session's file to the newest
file of the folder, which another session running in the same project may have written to since.

The record command a call was made from is found in the transcripts: the one with no result yet. With several subagents
recording in parallel, the call's `--issue` narrows them; a forked subagent's transcript replays its parent's messages with
their request IDs, so a request found in the session's own file is counted once, for the session.

---

### R-PLUG-023 — OpenCode installer

**Requires:** R-PLUG-011

OpenCode 2.x loads a plugin directory's `server.ts` from `plugins/`; SpecItOut's adapter relays every decision
to the host-neutral policy guard commands (R-PLUG-016.C6).

---

### R-PLUG-024 — OpenCode adapter: edits and patches reach the guard

**Requires:** R-PLUG-016, R-PLUG-017

OpenCode 2 names the edited file `path`, where OpenCode 1 named it `filePath`, and its `patch` tool carries only
the patch text. The adapter read `filePath` alone, so no edit reached the guard. The guard's own tests could not
see this, because they call `policy.py` directly; C6 tests the relay.

C4 makes the next renamed argument visible at once instead of silently turning the guard off.

OpenCode 2 runs plugins in a background service whose own folder is not the project's, so the adapter takes the
session's folder from the plugin context (C3). The same folder is used for shell commands and for recording a
policy load.

---

### R-PLUG-025 — Refusals that fail closed

**Requires:** R-PLUG-017

The guard did two jobs with one failure rule. Asking for a policy is help: when it breaks, work should go on.
Protecting generated files, the ledger and change history has no exceptions, so a broken guard must not lift it.
They become two hooks, and only the second one blocks when it fails.

Exit code 2 blocks the call in every Claude Code version; `onFailure: "block"` (2.1.295 and later) also covers a
crash or a timeout. C5 catches the ordinary ways a shell writes a file. It is not a sandbox, and C6 says so: a
script can still write anywhere, and `sio-docs check` finds a hand-edited file afterwards.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.11.3 | 2026-12-28 | as built (#45): the session's folder is the location OpenCode reports, and a leading ~ is expanded |
| 0.11.0 | 2026-12-28 | guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47); New R-PLUG-025: Refusals that fail closed |
| 0.5.1 | 2026-12-14 | audit (#12): clauses and test cases as built |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.4.0 | 2026-12-14 | A record waits for its own command and ignores mentions (SRC-19) |
| 0.3.1 | 2026-12-14 | as built (#2): the session named by CLAUDE_CODE_SESSION_ID is preferred to the newest file (C2); TC-2 automated |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.11.0 | 2026-12-28 | guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47); New R-PLUG-025: Refusals that fail closed |
| 0.5.1 | 2026-12-14 | audit (#12): clauses and test cases as built |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.4.0 | 2026-12-14 | A record waits for its own command and ignores mentions (SRC-19) |
| 0.3.1 | 2026-12-14 | as built (#2): the session named by CLAUDE_CODE_SESSION_ID is preferred to the newest file (C2); TC-2 automated |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
