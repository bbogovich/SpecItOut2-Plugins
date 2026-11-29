---
id: R-LIFE-005
title: Template rendering
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-2]
reverse_engineered: true
hash: b730d5736c39
---

C1: Rendering MUST fill `{{key}}` placeholders in file paths and contents from the context `name`, `ident`, `lower`, `pkg`, `env`, `bundle`, `bundle_path`, `title`, `kind`, `language`, `platforms_text`, `targets_text`, `framework_text`, `build`, `test` and `profiles_text`, and MUST leave an unknown placeholder unchanged.
C2: `ident` MUST be the name in PascalCase, prefixed `App` when it would start with a digit; `pkg` MUST be the lower-case name with `_` separators; `bundle` MUST be `<--bundle-prefix or com.example>.<pkg without _>`.
C3: Rendering MUST skip `.DS_Store` and `Thumbs.db`.
C4: A project's `.gitignore` MUST be `common`'s, followed by a comment `# <id>: build outputs and tool state` and the template's `gitignore` entries, adding only lines not already present; merging twice MUST change nothing.
C5: A project's `.claude/settings.json` MUST be `common`'s (the plugin enabled, `Bash(sio:*)`, `Bash(sio-docs:*)`, `Bash(sio-vault:*)`, `Bash(sio-policy:*)`, `Bash(sio-cost:*)`, `Bash(sio-delegate:*)` allowed) plus `Bash(<command>:*)` for the template's `build`, `test` and each `allow` entry, an entry already of the form `Tool(…)` taken as is, without duplicates.
C6: The template's `.specitout/sdd.json` and `.specitout/docs.json` MUST be merged under the values init computes: the computed value MUST win key by key, and keys only the template has MUST be kept.
