---
title: SpecItOut Plugins
---

# SpecItOut Plugins

Three Claude Code plugins for AI-driven software development, built from one repository
([source on GitHub](https://github.com/bbogovich/SpecItOut2-Plugins)):

- **SpecItOut**: spec-driven development. A product is defined, designed and specified in versioned
  documents (features, requirements, architecture), and changes go through change records, review and
  release before the code is built from them.
- **VibeItOut**: prompt-driven prototyping. The developer prompts; agents define, specify and queue the
  work, build it one issue at a time, and keep the documents in line with the code as built.
- **SIO-Vault**: the knowledge vault both plugins use. Agents query it before deriving a fact and
  capture what they learn, through the `sio-vault` client. The vault is a linked Markdown note graph with
  hybrid full-text and vector retrieval. `sio-ref` adds search over a book library.

This site documents the plugins themselves, in the formats they define. It is kept by the VibeItOut
workflow: the code is the truth, and the documents are revised as the implementation progresses.

| Part | What it holds |
|---|---|
| [Definition](definition/index.md) | Features: what a developer or an agent can do with the plugins, with acceptance criteria |
| [Specification](specification/index.md) | Requirements with test cases, architecture elements, stored entities and decisions |
| [Implementation](implementation/index.md) | How the code realizes the specification: modules, data flow, build and test |
