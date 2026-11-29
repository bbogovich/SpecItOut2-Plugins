---
title: SpecItOut Plugins Definition
def_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: HOME
---

# SpecItOut Plugins Definition

What the three plugins (SpecItOut, VibeItOut, SIO-Vault) let a developer and their agents do. Each feature
states its goal, its capabilities and measurable acceptance criteria; the specification refines them into
requirements. The features were written from the built code (`reverse_engineered: true`) and from the
earlier definition where it still holds; new ones come from prompts and the proposals (the
[sources](https://github.com/bbogovich/SpecItOut2-Plugins/tree/docs/definition/sources)).

| Area | Features |
|---|---|
| `VAULT` | [SIO-Vault knowledge vault](features/vault.md): the vault index, retrieval, capture, feedback and curation, and the `sio-vault` client |
| `REF` | [Book references (sio-ref)](features/references.md): search over a local book library's tables of contents |
| `ISSUE` | [Issue client](features/issues.md): issues on the `issues` branch, lifecycle labels, the work queue and forge sync |
| `DOCS` | [Documents tool (sio-docs)](features/documents.md): Tier A items, change records, releases, checks and the compiled site |
| `LIFE` | [SpecItOut lifecycle and workflows](features/lifecycle.md): project initialization, change control, sources, templates and the SpecItOut skills and agents |
| `VIBE` | [VibeItOut prototyping](features/vibe.md): the prototype repository, run control, linked commits, health and graduation |
| `PLUG` | [Plugin packaging and shared infrastructure](features/packaging.md): the build, the marketplace, launchers, policies, delegation and cost logging |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-11-29 | Initialized |
| 0.2.0 | 2026-11-29 | First content, reverse-engineered from the code and migrated from the earlier specification and definition |
