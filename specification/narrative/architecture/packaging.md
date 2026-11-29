---
title: "Architecture: Plugin packaging and shared infrastructure"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: ARCH.PLUG
---

# Architecture: Plugin packaging and shared infrastructure

Eight modules: the release builder and the per-plugin build steps produce the releases; the launchers, the
policy guard, the delegation runner, the cost recorder, the OpenCode installer and the client command line
ship inside them. The stored entities are the plugin manifest, the policy registry, the release folder, the
delegation run folder and the cost record.

<!-- slot: elements -->

## Stored entities

<!-- slot: entities -->

## Decisions

<!-- slot: decisions -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
