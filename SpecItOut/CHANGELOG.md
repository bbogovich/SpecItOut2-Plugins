# Changelog

## 2.0.0-proposal.65 — 2026-12-20
- **Feature** (issue #30, F-DOCS-12, R-LIFE-029). `sio init` writes `"mockups": {"pack": "<id>"}` into the new design tier's `.specitout/docs.json` entry (never `sdd.json`): `<id>` is `--mockup-pack <id>`, else `base`. `--mockup-pack` is refused, with nothing written, when the init creates no design tier (`--design no`, a kind without a UI, or `--design-repo`, which joins a design that names its own pack) and for an id that is not lower-case letters, digits and hyphens (R-DOCS-030.C1). The code is `mockup_pack` and `tier_config` in `lifecycle_init.py`, which `vibe_init.py` calls too. The `vibe-init` and `sdd-init` skills pass `--mockup-pack` when the developer names a pack. The prototype Pages workflow installs `requirements.txt` as written and sets no mockitdown variable (unchanged, now tested). `publish_pages.sh` prints `mockitdown[markdown]>=0.5,<0.6` (or `pip install -r requirements.txt`) before failing for a missing zensical or mkdocs when `requirements.txt` names mockitdown and no `mockitdown` package imports. Consequence: a new project with a design tier names its pack from the start, so `check` fails and `ready`/enqueue refuse (issue #29) for any screen added without a mockup or `mockup: none — <reason>`; an empty new tier passes. Existing projects are not touched. Design steps come with issues #31 to #33.
- Tests: `tests/test_init_design.py` (pack in consolidated, federated and standalone layouts, `fluent`, no design tier, three refusals), `tests/test_vibe_pack.py` (new: `vio init` pack, refusals, Pages workflow text), `tests/test_vibe.py` (the design-tier test's screen now carries `mockup: none`), `tests/test_launchers.py` (the publish hint).

## 2.0.0-proposal.63 — 2026-12-20
- **Feature** (issue #29, F-ISSUE-10, R-ISSUE-032). The issue client refuses to ready or queue an implementation issue that cites a screen with neither a mockup nor an exemption, once the design tier names a mockup pack. The design tier is found through the manifest: the first of its `tiers` whose repository has a `.specitout/docs.json` with a page-plan tier that has a `screens` collection. The screens an issue cites are the `SCR-` and `DLG-` bases of its spec-refs (a clause citation such as `DLG-X-02.E3` cites `DLG-X-02`; a reference qualified by another project, `Lib:SCR-X`, is ignored) and those in the `design` front matter of each requirement it cites; a retired or removed screen is not counted. Refused, with exit 1 and `issue #<n> cites screens with neither a mockup nor an exemption: <ID> (via <R-ID>), …; draw each in the <pack> pack or exempt it (vio-docs mockups exempt <ID> --reason "…" --issue <n>), then retry — nothing was changed`, details `mockups_missing` (`issue`, `screen`, `via`) and `pack`: `issues create … --label ready` (no issue is created), `issues label --set ready` (labels unchanged) and `issues enqueue … --action implement`, with or without `--plan` (no issue of the batch is queued; the details list every refused issue). There is no flag to bypass it, and `vio issues`, `sio issues` and the HTTP API refuse alike (the PATCH label, the POST of an issue and the POST of the queue). Nothing is refused when the project has no `tiers`, no design tier or a design tier that names no pack, and the documents library is not even imported then. When the design tier names a pack but cannot be read (the library is missing or the tier does not load), nothing is refused and the result carries `"design_gate": "unavailable: <reason>"`. The queue runner is never stranded: `start`, `finish`, `dispatch` and `cancel` are not gated; the run that holds an issue's queue entry may still set `ready` (a review finishing with `--outcome ready`, or a build put back); `--set ready` on an issue already at `ready` is not a move; entries planned before the pack was named stay planned and can be dispatched (an enqueue that would start one is gated). The code is in the new `runtime/specitout/issues/design_gate.py`, called by `create`, `label` and `enqueue`. Init and the design steps come with issues #30 to #33.
- Tests: new `runtime/tests/test_issues_design_gate.py` (R-ISSUE-032 C1 to C8: each refusal through the API, the CLI and the HTTP server, nothing created, relabelled or queued, projects with no tiers, no design tier and no pack, an unavailable library or tier, and the runner's own moves); the others unchanged.

## 2.0.0-proposal.62 — 2026-12-20
- **Feature** (issue #28, F-DOCS-12, R-DOCS-032). A site with a design tier (a page-plan tier with a `screens` collection) renders mockitdown mockups. `sio-docs build` adds to the generated site configuration the Markdown extension `mockitdown` with `default_pack: <the tier's pack, else base>` and the custom fence `mockitdown` under `pymdownx.superfences` `custom_fences` (beside any other fence such as `mermaid`; `pymdownx.superfences` and `markdown_extensions` are added when the site file has none), editing the site file's text line by line so nothing else changes. A site file that already mentions `mockitdown` is copied as written (no second extension, fence or option), and `coverage` warns `site.yml: mockitdown default_pack <x> differs from the design tier's pack <pack>` when a named pack differs. When the file writes `markdown_extensions` or the superfences options inline, it is left as written and `coverage` says to add the extension and fence by hand. The first `requirements.txt` of such a site contains `mockitdown[markdown]>=0.5,<0.6` (from PyPI; no environment variable, no machine path); an existing `requirements.txt` is never changed, and when it names no `mockitdown`, `coverage` warns `requirements.txt does not name mockitdown: add the line mockitdown[markdown]>=0.5,<0.6 (policy docs-sites)`. A site without a design tier changes in nothing. The code is in the new shared `lib/sio_mockitdown_site.py`; `build_site_config` and `write_site_requirements` in `sio_build.py` call it, and `Site.coverage` adds its warnings. Init and the design steps come with issues #29 to #33. Not checked here: a real `zensical build` with mockitdown installed (the sandbox cannot install it; TC-M1).
- Tests: `tests/test_design_tier.py` extended (R-DOCS-032 TC-1 and TC-2: the extension and fence in each shape of site file, a site configuring mockitdown itself, an inline list, a site without a design tier, the first `requirements.txt`, no absolute path with `HOME` set, an existing `requirements.txt` left unchanged).

## 2.0.0-proposal.61 — 2026-12-20
- **Feature** (issue #27, F-DOCS-12, R-DOCS-031). `sio-docs mockups` lists every screen of the design tier (the tier with a `screens` collection, or `--tier`) as JSON: `tier`, `pack` (null when none is named), `screens` (`id`, `state` drawn, exempt or missing, and `file` or `reason`; retired and removed screens left out) and `counts`. `mockups exempt (<ID>… | --missing) --reason <text> --issue <n>` writes `mockup: none — <text>` on each named screen, or on every missing one: a released screen is changed and recorded as `draft` and `record` would (kind `editorial`, summary `mockup exemption: <text> (#<n>)`), an open draft is edited and recorded, a never-released screen is edited in place. It checks every item first and refuses, writing nothing, an empty or multi-line reason, a missing `--issue`, IDs together with `--missing`, an ID that is not a live screen, a screen with a mockup, and (never overwriting) a screen that already has an exemption, an invalid `mockup:` value, or a mockup or `mockup:` key in its open draft; re-running `--missing` changes nothing. It releases nothing: the caller runs `release --bump patch --tier <tier>`, so a 131-screen tier is one release. `mockups pack <id>` writes `"mockups": {"pack": "<id>"}` into the tier's `.specitout/docs.json` entry (other keys kept, two-space indentation), refuses while any screen is missing (listing them and naming the `exempt --missing` command) and an invalid id, and, when `mockitdown` can be imported, a pack it does not have (listing its packs); otherwise it writes the pack and reports `"pack_checked": false`. A tier that names no pack behaves as in #26 (warnings only). The code is in the new shared `lib/sio_mockups_cmd.py`; `sio_docs.py` only parses and dispatches. The `ready`/enqueue gate, site configuration, init and the design steps come with issues #28 to #33.
- Tests: new `tests/test_mockups_cmd.py` (R-DOCS-031 C1 to C7: the list, every refusal with nothing written, a 131-screen tier of released, never-released, open-draft, drawn and exempt screens, one release, a re-run that changes nothing, the pack with and without `mockitdown`); the others unchanged.

## 2.0.0-proposal.60 — 2026-12-20
- **Feature** (issue #26, F-DOCS-12, R-DOCS-030). The design tier's page-plan check requires a mockup or an exemption per screen. A screen (`SCR-`, `DLG-`) is drawn when `{{mockup}}` renders one (a `mockup.html`, a `.mockitdown` file or a top-level image), exempt when its front matter says `mockup: none — <reason>`. The pack is read from the tier's `.specitout/docs.json` entry (`"mockups": {"pack": "<id>"}`): with a pack named, a screen with neither fails `check` (`<ID>: no mockup and no exemption — …`); with none named (every existing tier) the same finding is only a `coverage` warning, plus one warning per tier, so no existing design tier starts failing. A malformed `mockups` value or `mockup:` key is an error. `coverage` also warns about a stale exemption, an `E` clause the mockup does not tag, and a mockup drawn in another pack, and prints `mockups: <a> drawn, <b> exempt, <c> missing of <n> screens`. The code is in the new shared `lib/sio_mockups.py`. The commands that name the pack, the `ready`/enqueue gate, site configuration and init come with issues #27 to #33.
- Tests: `tests/test_design_tier.py` extended (R-DOCS-030 TC-1 to TC-3, and a 131-screen tier with no pack that must keep passing `check`); `test_design_tier.py` and `tests/test_vibe.py` now match the "no use case" warning instead of any warning naming a screen, since a screen without a mockup is now named too. `vio-docs coverage` counts neither the `mockups:` nor the `maturity:` line as a warning, and the graduation check ignores the `mockups:` line.

## 2.0.0-proposal.59 — 2026-12-16
- **Refactor** (issue #25, A-ISSUE-2, A-VAULT-3, A-LIFE-1; no behaviour change). The two facades stop re-exporting names nobody reaches through them: `issues/api.py` drops 24 private names (`_Unset`, `_commit_msg`, `_queue_guard`, `_push_issue`, `_settle`, `SETTLE_ACTOR` and the like) and `vault/query.py` drops 43 (private helpers, constants and shared names such as `_Scope`, `_rerank`, `HOP_DECAY`, `TYPE_BOOST`); every public function stays, and so do the private names a test or an eval script uses (`api._mutate_local`, `query._entity_list`, `query._passage`, `query._hybrid_seeds`). `lifecycle.py` and `sio_docs.py` no longer import each sibling twice (star and explicit list); the stale `query.py` reference in a `capture.py` comment now names `query_graph.py`; unused imports are gone from `vectors.py` (`struct`), `policy.py` (`subprocess`) and `capture_eval.py`.
- Tests: unchanged.

## 2.0.0-proposal.58 — 2026-12-14
- **Refactor** (issue #20, A-VAULT-3; no behaviour change). The docstring of the bundled runtime's `specitout/vault/query.py` no longer quotes the hybrid label's source text; the label is built in `query_search.py`, and its test now reads that module.
- **Refactor** (issue #18, A-PLUG-1, A-PLUG-2; no shipped change). The build scripts `build_plugin.py` and `build_vibeitout.py` share `shared/scripts/build_common.py` (front matter, agent generation, agent checks, runtime bundle); it is removed with the build scripts and never shipped. Generated agents, skills and all other files are byte-identical to 2.0.0-proposal.57 apart from the version strings.
- Tests: one test changed on purpose (`HybridLabelTests` asserted where the code sits in the source, not what it does); the rest unchanged.

## 2.0.0-proposal.57 — 2026-12-14
- **Refactor** (issue #17, A-VAULT-3; no behaviour or output change). The bundled runtime's `specitout/vault/query.py` (1805 lines) is split: `query_util.py` (leaf: `with_db`, option and JSON helpers, keyword lists), `query_search.py` (scope, full-text passes, recency and coverage, the vector candidate list), `query_read.py` (inventories, note reads, stats, doctor, path resolution), `query_context.py` (neighborhood, hybrid seeds, rerank, `context`) and `query_graph.py` (path, route); `query.py` (115 lines) re-exports every name its importers use. Imports run one way (util, then search and read, then context and graph).
- Tests: unchanged; retrieval output verified byte-identical against the previous SIO-Vault build on a copy of the real index (context, search, neighborhood, node, read, path, route, recent, keywords, tags, area, projects, stats, with and without `--brief`, `--keyword`, `--project`).

## 2.0.0-proposal.56 — 2026-12-14
- **Refactor** (issue #16, A-ISSUE-2, A-ISSUE-7; no behaviour, output, option, route, stored-file, commit-message or error-text changes). The bundled issue client's `runtime/specitout/issues/api.py` (1414 lines) is split: `_ctx.py` (`Context` and the helpers the others share), `issue_write.py` (create, comment, label, edit, edit_comment, close, reopen), `queue_api.py` (the work queue: queue, queue_check, enqueue, dispatch, start, finish, cancel, resume) and `notes.py` (page notes); `api.py` (275 lines) keeps the reads, label provisioning and sync and re-exports every name it had, so `sio.py`, the HTTP server, `migrate.py` and the tests call `api.<name>` unchanged. The imports run one way (`_ctx` to `issue_write` to `queue_api` and `notes` to `api`); no module imports `api`.
- Tests: unchanged; verified against the previous build by running both clients on copies of an issues branch (outputs and branch contents identical).

## 2.0.0-proposal.55 — 2026-12-14
- **Refactor** (issue #19, A-LIFE-1; no behaviour, output, option or exit-code changes). The helpers `lifecycle_init.py`, `lifecycle_change.py` and `lifecycle_sources.py` share (`ROOT`, `TT`, `SIO`, `TEMPLATES`, `run`, `docs`, `sio`, `find_project`, `env`, `tier_roots`, `docs_root`, `is_prototype`) move to `scripts/lifecycle_common.py`, which imports no sibling. The temporary `sys.modules['lifecycle']` stand-in in `lifecycle.py` is gone; `lifecycle.py` still re-exports every name.
- Tests: unchanged.

## 2.0.0-proposal.54 — 2026-12-14
- **Refactor** (issue #15, A-LIFE-1; no behaviour, output, option or exit-code changes). `scripts/lifecycle.py` (998 lines) is split by command: `lifecycle_init.py` (`sio init`: layouts, tier configuration, implementation plan), `lifecycle_change.py` (`sio change`, `handoff`, `reconcile`, with the approval gate `pending_tiers` and `change_gate`, moved verbatim) and `lifecycle_sources.py` (`sio source`, the document extractors). `lifecycle.py` keeps `main`, the shared helpers (`run`, `docs`, `sio`, `find_project`, `env`, `tier_roots`, `docs_root`, `is_prototype`) and `cmd_context`, and re-exports every name of the new modules, so `bin/sio`, `stages.py`, `promote.py` and the tests that import or load it work as before.
- Tests: unchanged.

## 2.0.0-proposal.53 — 2026-12-14
- **Refactor** (issue #14, A-DOCS-1..4; no behaviour, output, file format or hash changes). `lib/sio_docs.py` (2165 lines) is split along its section banners: `sio_items.py` (front matter, clauses, State/Item, bundle), `sio_changes.py` (change records), `sio_tiers.py` (tiers, pins, item loading, replay, change sets), `sio_build.py` (rendering, page plan, diagrams, build, check) and `sio_ledger.py` (the implementation ledger). `sio_docs.py` keeps the authoring and release commands, the parser and `main`, and re-exports the public names of the others, so `sio-docs`, `lifecycle.py` and `promote.py` are called as before.
- Tests: unchanged.
## 2.0.0-proposal.52 — 2026-12-14
- **Shared policies** (issue #11): `agent-contract` rule 10 (a reviewer's second failure) and `issues-client`'s `implemented-by` starting-label sentence are now marked as SpecItOut-only passages; the text SpecItOut ships is unchanged apart from line breaks.

## 2.0.0-proposal.51 — 2026-12-14
- **Shared policies read right in each plugin** (issue #10, R-PLUG-003 C6 C7, R-LIFE-028 C6 C7). The release builder ships a passage between `<!-- only: specitout -->` / `<!-- only: vibeitout -->` and `<!-- /only -->` in a shared Markdown file only in the named plugin, without the marker lines (an unknown name, a nested, stray or unclosed marker fails staging). `agent-contract` (rules 2 and 3, how agents are invoked), `change-control` (branch, validate, approve, apply, never), `conventions` (branches), `issues-client` (lifecycle labels, closing, planning, review policy), `spec-format` (folder name, the architecture policy), `delegation` (`config set`, agents of the other plugin) and `versioning` (patch for as-built corrections in a prototype) use them. `definition` says areas, not families. The shared test `tests/test_commands.py` checks every command, option, policy topic and skill the shipped text names against the plugin's own parsers.
- **Skills and setup.** `sdd-revise` records and validates before its review and delegates the reviewer of the tier (R-LIFE-024 C14); the shared result block says an agent's own result shape replaces it (R-LIFE-024 C15).
- **`sio config --set-token`** reaches the client (R-PLUG-011 C5). **No context block for Claude Code** (R-PLUG-013 C6, R-LIFE-025 C5 C7, R-LIFE-021 C3): `check_setup.sh` and `sio config check` leave `~/.claude/CLAUDE.md` alone; Qwen Code and OpenCode keep the block; the template names no personal path. `setup.md` and `specitout-setup` mention `models` and the default delegations.
- Tests: `tests/test_launchers.py` (parts 4, 5), `test_stages.py`, shared `test_commands.py`; the builder's `tests/test_build.py`.

## 2.0.0-proposal.50 — 2026-12-14
- **Starting label** (issue #9, R-ISSUE-008 C3 C12). Every issue opens at `triage`, whoever files it; in an implementation project an agent's issue with an `implemented-by` link still opens at `implemented`, and `--label ready` still moves a complete issue on at creation. `under-review` stays a valid label for issues that carry it. `issues create --milestone M` sets the milestone as `issues edit --milestone` does. Tests that stated the old rule now expect `triage`: `runtime/tests` `test_issues_tiers`, `test_issues_spec14`, `test_issues_priority`, `test_issues_spec22`, `test_issues_local`, `test_issues_forge`.
- **Approval gate of `sio change apply`** (R-LIFE-012 C2 C3). The review policy is taken for each tier holding a pending record or a new item (`review.define`, `review.design`, `review.specify`, else `review.default`, else the preset's) and the strictest wins; an unknown value, or a change whose tier cannot be told, counts as required (`policies/review-policy.md` names the keys).
- **`sdd-review-issues`** also collects open issues at `under-review` (R-LIFE-024 C16). The `issues-client` policy states the starting label.
- Tests: `tests/test_change_gate.py` (R-LIFE-012 TC-2, R-LIFE-024 TC-4, R-ISSUE-008 TC-8)

## 2.0.0-proposal.49 — 2026-12-14
- **Policy guard** (issue #8, R-PLUG-015 C7, R-PLUG-016 C3 C8, R-PLUG-017 C6, R-PLUG-018 C2 C3 C6 C9 C10, R-PLUG-019 C8).
  - Only a simple command that is itself `sio-policy need|show …` is exempt from the guard and marks; the rest of the line is judged as if it were absent, so `sio-policy need x; sio issues comment …` no longer passes for a command x does not cover, and quoted text that mentions a load neither exempts nor marks. A line that loads a topic and runs a command that topic governs is refused with "run the load on its own".
  - A subagent's marks older than the newest `compact_boundary` record in its transcript (`<transcript>/subagents/agent-<id>.jsonl`) no longer count; the file is searched from the end and only a line that parses as such a record is taken (100 MB: 0.13 s). A session start with source `compact` drops only the main context's marks.
  - `profiles` in `need` and `show` stands for the manifest's `implementation.profiles`. An edit in the folder of a tier named in `docs.json` asks for no `impl-*` topic.
  - The session start gives the model rule once: the configured overrides by agent, or that there are none. Skills and the delegation policy no longer ask for an `sio-delegate model` lookup before a spawn (the command stays); `sdd-review-issues` routing reads "when no override is listed".
  - Topics `cost` (from `delegation`; guards `sio-cost mark|record`) and `forge` (from `issues-client`; guards `sio issues forge|migrate|sync`); skills and agents point at them.
  - The policy audit reports each skill or agent that uses a governed command as an instruction without requesting its topic; every report is fixed with the smallest topic (`cost` in the skills that record cost, `forge`, `delegation`, `lifecycle`, `vibe-flow` for the auditors that commit).
- Tests: `tests/test_policy_guard.py` (R-PLUG-015 TC-3, R-PLUG-016 TC-3, R-PLUG-017 TC-3, R-PLUG-018 TC-3, R-PLUG-019 TC-2, R-LIFE-028 TC-2), `tests/test_build.py` (R-LIFE-024 C2, R-VIBE-024 C3)

## 2.0.0-proposal.48 — 2026-12-14
- First build of the issue #8 changes (superseded by .49, which adds the tests and the registry fixes).

## 2.0.0-proposal.47 — 2026-12-14
- **Cost record finds its own command** (issue #5, R-PLUG-022 C5 and C16, TC-4). Inside Claude Code (`CLAUDECODE` set) and without `--transcript`, `sio-cost record` reads the transcripts again every 0.25 s for up to ten seconds until a pending record command with the same `--issue` and `--dry-run` is there (another agent's pending record for a different issue is not this call's); a match still missing exits 1 with an `error` telling to run it again, appending nothing. `sio-cost mark` and `record` count only where the command stands at the start of a simple command (after a newline, `;`, `&&`, `||`, `|` or `(`, with `VAR=value` assignments and a folder prefix allowed), so `grep "sio-cost record"` and `echo sio-cost mark a` move no boundary and start no task.
- **Delegation policy and `sdd-implement`** (issue #7, R-PLUG-020, R-LIFE-024). Policy delegation: `setup` is no longer listed on sonnet, triage that is not a bug (`issue-reviewer`, `sdd-review-issues`) is, the ad-hoc agents paragraph is reworded (always pass `model`; one task per agent), and an agent without the Agent tool does a function itself. `sdd-implement` tells the implementer to draft pages in an `external` `docs-page` delegate, else it writes them itself.
- Tests: `tests/test_cost.py` (R-PLUG-022 TC-4), `tests/test_delegate.py`.
## 2.0.0-proposal.46 — 2026-12-14
- **Delegation defaults** (issue #4, R-PLUG-020 C2, C7, C8). With harness `claude`, `summarize` and `commit-message` default to a `general-purpose` subagent on `haiku`, `docs-page`, `test-scaffold` and `review-lint` on `sonnet`; any other function has no default. An absent `delegation` key takes the default, a configured `null` turns it off (the runner tells the two apart), and `vio-delegate which` and `list` print `source` (`config`, `default` or null).
- **Model overrides are aliases** (R-LIFE-021 C3, C4). `sio config set models.<agent>` accepts only null or `opus`, `sonnet`, `haiku`, `fable`, and `config check` reports any other value (`inherit` and full model ids are no longer accepted); `config show` lists the effective delegate of every function.
- **Rules for ad-hoc agents** in policy delegation (general-purpose, Explore, Plan: haiku for search and extraction, sonnet for implementation and analysis, opus for judgement; one level up for complex work), which also shortens the policy and points to vibe-queue for the `prototype-implementer`. A session-start line says to spawn each agent on the model `sio-delegate model` prints.
- Tests: `tests/test_delegate.py` (R-PLUG-020 TC-3, R-LIFE-021 TC-2).

## 2.0.0-proposal.45 — 2026-12-14
- **Model, effort and context cap per agent** (issue #3, R-LIFE-024 C8-C11, R-PLUG-008 C2 and C10). Every agent of `src/agents/registry.json` now has an `effort`, and `implementer` an `autoCompactWindow` of 160000; the build writes both into the agent's front matter and fails on an unknown model or effort or a window under 100000. Models follow the table: `design-triager` moves to `sonnet`, `review-packer`, `test-planner` and `project-initializer` to `haiku` (`spec-reader` stays `haiku`); the authors, reviewers, `prototype-analyst`, `verdict-drafter`, `issue-reviewer` and `challenger` run `opus` at `high`, the rest `sonnet` at `medium`.
- **Forked script skills** (R-LIFE-024 C12). `sdd-trace` and `sdd-build` run with `context: fork`, `model: haiku`, `effort: low` (`src/skills.py` takes extra front matter from a small dict) and take their subject from `$ARGUMENTS`, since a forked skill starts without the conversation.
- **`sdd-review-issues` routing** (R-LIFE-024 C13). When `sio-delegate model issue-reviewer` reports `source` `agent default`, an issue that is not a bug is reviewed on `sonnet`; a configured model always wins.
- Tests: `tests/test_build.py` (R-PLUG-008 TC-2, R-LIFE-024 TC-3).

## 2.0.0-proposal.44 — 2026-12-14
- **A subagent's token cost is recorded once** (issue #2, R-PLUG-022 C5, C6, C10-C15). `sio-cost` read marks and records from the session's own transcript only, so a record run inside a subagent moved no boundary and the next one counted everything again (one prototype's ledger held the same 265162 output tokens in dozens of rows). Now a record finds the transcript command it was called from (the newest `record` with no result yet; with several subagents pending, the one naming the same `--issue`) and covers that agent's own events since the later of its previous successful record and the session's; the session's record covers its own events and each subagent's that no record of that subagent covers. A failed, `--dry-run` or `--help` record moves no boundary. A forked subagent's replay of its parent's requests is counted once, for the parent, so the records never add up to more than the session. Commands are read from every transcript, several to a command string.
- **Each record carries `agent`** (`main`, or the `agentType` of the subagent's meta file, `unknown` without one) and `sio-cost report --by agent` totals it (a record without one under `(none)`). Policy delegation's Cost paragraph names both.
- **`sio-cost` finds the calling session's transcript** by `CLAUDE_CODE_SESSION_ID` (set in Claude Code's shells, subagents' too) when that file exists, else the newest file of the project folder as before; the newest file could belong to another session running in the same project.
- Tests: `tests/test_cost.py` (R-PLUG-022 TC-2 and TC-3) on scratch transcripts.

## 2.0.0-proposal.43 — 2026-11-29
- **Generated component diagrams render.** Labels taken from `uses` clauses and titles no longer carry backticks or double quotes (Mermaid read a backtick as a Markdown string and failed the whole diagram), and a long label is cut at a word with an ellipsis instead of mid-word.
- **`<!-- diagram: components page -->`** draws only the elements placed on that page and the elements they use; `<!-- diagram: components -->` still draws the whole tier. Policy docs-sites names both.

## 2.0.0-proposal.42 — 2026-11-29
- **`sio source add|ingest` works in a VibeItOut prototype.** It refused everywhere with "this repository holds no document tier", because a prototype's definition tier is on the docs worktree, not the main one; `source_dir` now accepts the manifest's `docs.worktree` (from either worktree).
- A Zensical site's generated `requirements.txt` pins `pymdown-extensions>=10,<14`: Zensical 0.1.4 itself requires 13.x, and the former `<11` could not be installed.

## 2.0.0-proposal.41 — 2026-11-29
- **A new item's first release keeps it replayable** (issue #3). Change records made while an item was still pending (`sio-docs new`, or `sio change start --new`, then `record`) are dropped by its first release, so it is new at that version. Before, the release changed `status` from draft to active, which no change record can carry: `check` failed with drift and a hash mismatch forever, and every commit was blocked.
- **`sio-docs collapse <ID>`** repairs an item released that way by an older version. It refuses unless the history starts from the pending item, every record carries one version, and the files differ from the replay only in `status`. The drift failure in `check` names the command.
- **Zensical is the default site generator** (policy docs-sites). A new site's `requirements.txt` names `zensical` (it reads the generated `mkdocs.yml`; Python 3.11+); `"generator": "mkdocs"` in `.specitout/docs.json` keeps MkDocs. The implementation-site template follows.
- `publish_pages.sh` builds a site whose `requirements.txt` names Zensical with `zensical build` and pushes it to the pages branch as one commit; MkDocs sites still use `mkdocs gh-deploy`.

## 2.0.0-proposal.40 — 2026-11-29
- Bundled runtime follows SIO-Vault 0.13.0 (arctic-embed-m vectors, enrichment keys, the sio-ref package); no change to this plugin's own commands.

## 2.0.0-proposal.39 — 2026-11-27
- A lifecycle label refused at creation again says how the starting label is chosen (from the actor), and that an agent may file a complete issue at `ready`.

## 2.0.0-proposal.38 — 2026-11-27
- **Suspects within a tier settle without a cascade.** `sio-docs repin <ID>` now also pins the item to its own tier's current version, so a reviewed same-tier citation (`requires`, `constrained_by` …) clears without a change record, and nothing citing the item becomes suspect in turn. `repin --all [--tier T]` re-baselines every suspect citer at once.
- **`constrains` and `constrained_by` are one link.** Only the constrained item can be suspect: a change to it never makes its constraint suspect, and a pair declared on both sides raises one suspect, not two. A `constrains` declared on one side only is checked on the constrained item.
- **`sio-docs release` no longer guesses the tier.** Without `--tier`, it releases the only tier, or the only tier with pending content; with several pending it refuses and names them. `--pending` releases each tier with pending content (`sio change apply` uses it).
- **`sio change start` in a prototype** drafts in the docs worktree and opens no change branch. The change commands find the project from a prototype's docs worktree too. A failed draft is reported, not shown as "already drafted".
- **Agents may file a complete issue at `ready`** (`issues create --label ready`, with a body). The move from the starting label is checked like `issues label --set`; `approved` is still never set at creation.
- **The forge token falls back to the signed-in CLI** (`gh auth token`, `gt auth token`) after the `tokenEnv` variable and `sio config --set-token`. `SPECITOUT_NO_CLI_TOKEN=1` turns the fallback off.

## 2.0.0-proposal.37 — 2026-11-27
- **Area-coded feature IDs.** Features are `F-AREA-n` (`F-SYNC-3`), the code from the new `definition/areas.md` (init writes it with `GEN`), as requirements and design items already are. `sio-docs new` and `check` refuse an area code missing from a tier's `areas.md`.
- **`sio-docs rename OLD NEW [--text]`** gives an item a new ID. It is an editorial change record (`renamed: OLD`) that adds OLD to `aliases`, so other tiers' citations of OLD still resolve, and it raises no suspect. It rewrites the tier's front-matter citations through editorial records. Mentions in clause, prose and narrative text are listed for review, since they may be examples of the ID format; `--text` rewrites them as well. `check` fails a citation of an old ID inside the tier itself.
- The design tier's default screen template says "To draw." for a screen without a mockup (it named the old `--8<--` snippet path).
- The issue client's forge commands (`migrate`, `forge --decline`, `forge --create`) change only the forge keys of sdd.json as it is on disk. VibeItOut's prototype view (`kind: implementation`, `prototype: true`) was written back by `migrate --apply`.

## 2.0.0-proposal.36 — 2026-11-27
- **Choosing the forge, and migrating onto it.** The issue client reads `remote.origin.url` through git. When a local project (`forge: none`, no `forgeChoice`) has an origin on github.com or on a Gitea host listed in `forges.gitea` of `~/.claude/specitout.json`, the forge is *undecided*. `sio issues create` refuses with `forge_undecided` and names the choice; sync reports it. Nothing switches silently. A forge named without `owner`/`repo` takes them from the remote.
  - `sio issues forge [--decline]` shows the choice and the detected forge. `--decline` records `forgeChoice: declined`, so nobody is asked again.
  - `sio issues migrate [--to github|gitea] [--owner --repo --api-base] [--apply]` provisions the labels, then creates every local issue (closed ones too) in id order with the same number and body block as `create`. It records the forge baseline on each issue file and only then names the forge in sdd.json; a sync pushes metadata comments, states and comments. It refuses a repository whose numbers are already used (issues or pull requests) or local ids with gaps, and resumes its own interrupted run. On GitHub it waits 1 s between creations.
  - **A new repository on a forge.** With no origin remote, `sio issues forge` lists `can_create`: the accounts `gh` (GitHub) and `gt` (Gitea) are signed in to. `sio issues forge --create github|gitea [--owner O] [--name N] [--public] [--host URL]` creates the repository with that CLI (private by default, named after the folder), adds it as origin, pushes the current branch, and names the forge in sdd.json through `migrate`.
  - The init skills ask, after init, which forge (if any) holds a new project's repository, or whether to use the detected one; the issues-client policy has a "Choosing the forge" section, and `issues migrate` is guarded by it.

## 2.0.0-proposal.35 — 2026-11-27
- VibeItOut's commands are now `vio`, `vio-docs`, … (VibeItOut 0.1.0-proposal.32). `scripts/route.sh` sends `sio`, `sio-docs`, … in a prototype project to VibeItOut's `vio`, `vio-docs`, …; the issue client's refusal of a prototype names `vio`; the adoption policy and `sio proto` name `vio graduate --to`.
- `build.py` gives each plugin's copy of `shared/` its own command names (`sio` for SpecItOut, unchanged).

## 2.0.0-proposal.34 — 2026-11-27
- **P79 phase 2: pins and suspects across tiers.**
  - A tier names the tiers it cites in `docs.json` `upstream`: in place, or `{"tier", "repository"}` in another repository. `sio init` writes them for the design (definition) and the specification (definition, design) in every layout.
  - Each item records derived `pins`: the upstream tiers' versions when it last changed (on `record`, and on a new item's first `release`). Content hashes are unchanged.
  - `sio-docs suspects` lists cross-tier citations whose upstream item changed after the pin; a clause citation is suspect only when that clause changed; `--json`. `sio-docs repin ID` resolves a suspect that needs no change.
  - `sio-docs check` fails a specification citation of an upstream ID that does not exist once the upstream can be read.
  - `sio handoff --tier definition` lists, in each design issue, the design items the change makes suspect.
- **Scoped and qualified citations.** `serves: [F-12, F-13 (E5 I3)]` scopes a feature to the item's own clauses (suspects name the parts). A design shared by several products cites their features qualified (`Calendar:F-3`); coverage lists each product's features qualified.
- **Initialization.**
  - `sio init --layout custom --group definition,design --group specification,implementation` groups tiers into repositories freely.
  - `--design-repo PATH` joins an existing shared design repository, which gains the new definition as a named upstream.
  - `--brief FILE` ingests a project or design brief into the new definition.
  - A specification sharing the code repository no longer gets a docs prefix (its nav failed the check).
- **Ingest.**
  - New formats: XLSX (sheets as tables), HTML and SVG text are extracted, and images embedded in DOCX, PPTX and XLSX are copied out. PPTX slides list their images.
  - Assets: screenshots and other images are kept as image assets. Apple Pages, Keynote and Numbers keep their preview, and `--convert` exports a PDF through the app.
  - `--tier design` ingests into a design repository's sources.
  - New skill `sdd-ingest`, for both levels. `ingest-analyst` proposes design candidates, including changes to existing design items, which need the designer's approval as design issues.
- **Design triage.**
  - New issue type `design-request`, for a design change no feature drives.
  - `sio-docs locate TEXT` ranks the items a loose description is about.
  - New skill `sdd-design-triage` and agent `design-triager`: they map a report or an annotated screenshot to items and clauses and propose the revision, with before and after as `mockitdown` blocks.
- **mockitdown is the mockup standard.** Elements are tagged `.id("E3")` (older `@E3` still accepted). `.ref(...)` citations are checked, and there is no version line. `design-format` is updated to match: the use-case bridge (goal-level use cases written during clarification, criteria drawn from them, flows in design), scoped and qualified `serves`, `design-request`, and pins and suspects.
- `sdd-define` delegates goal-level use cases to `ux-designer`; `sdd-init` asks for a brief and offers the custom and shared-design layouts.
- Tests: `tests/test_pins.py`, `tests/test_init_layouts.py`.

## 2.0.0-proposal.33 — 2026-11-26
- `sio-docs ledger page` links a requirement to its ledger page only when the ledger is inside the site; a ledger kept outside it (VibeItOut's `implementation/ledger/`) is never built, so the status page lists plain IDs instead of links that are broken on the published site.

## 2.0.0-proposal.32 — 2026-11-26
- **Adopting a graduated VibeItOut prototype.** New `sio proto` (scripts/promote.py) reads the frozen prototype at its tags, never its worktrees: `status` (the `Proto` reference, `graduated_from`, tags, versions, SRC-1..4, preset), `evidence` (every item with its change records, as-built corrections and reverse-engineering; unstable items; bugs per requirement; refactor commits; deferred issues; the health snapshot and known gaps recorded at freeze; test cases) and `coverage` (each prototype item against the `source: [Proto:ID@version]` citations of this repository's items: carried, not carried, unresolved, pinned to another version, marked new).
- New skill `sdd-adopt-prototype` (status, an adoption spike and one clarification per known gap, `prototype-analyst`, the owner's sitting, architecture first, then features, design and requirements, coverage) and agent `prototype-analyst` (candidates per evidence class, each citing `Proto:ID@version`). New policy topic `adoption` (evidence classes, order, trace and characterization tests), guarded on `sio proto`.

## 2.0.0-proposal.31 — 2026-11-26
- **The Design stage works in the design tier (P79).** `sio init --design auto|yes|no` places a design tier in every layout: its own `<name>-Design` repository (federated), beside the definition and specification (consolidated; the site's Design section comes from `design/outline.md`), or with the code. When there is one, the definition loses its old `design` (UX-n) collection and the specification may cite design IDs.
- **The `standalone` layout is back**, for a product too small for separate document repositories: definition, design, specification and code in one repository, following the standard process (unlike a VibeItOut prototype, whose requirements come from its code). `sio graduate --to … --layout standalone` in VibeItOut uses it.
- `sio handoff --tier definition` into the project holding the design tier files a `design` issue per changed item with a UI (a feature saying `design: none — <reason>` gets none) and, when the specification is there too, a requirement issue that depends on it (D78). `--tier` picks the tier of a multi-tier repository.
- `design-author` is now `ux-designer` and drafts design items; `ux-reviewer` checks criteria coverage, use cases, states, callouts, accessibility and usability; `spec-author` cites `design:`. `sdd-design`, `sdd-init` and `sdd-handoff` updated. The `design-objects` policy is replaced by the shared `design-format` (which keeps the mockitdown labelling rules and covers older `UX-n` objects).
- `sio correct file --layer design` files in the design tier's project (the definition's when the project has none).
- **The issue client knows every tier**: `kind` may be `definition`, `design`, `specification`, `implementation` or a list of them (until now only the last two worked, so definition projects and the multi-tier repositories `sio init` makes were refused). Definition types (feature, change-request, correction, clarification, spike) and design types (design, revision, correction, clarification) follow the document lifecycle; in a repository holding several tiers each issue takes its type's tier, and `feature` is the implementation's when the code is there. `architecture` is a specification type.
- `tests/test_init_design.py`; `runtime/tests/test_issues_tiers.py`.

## 2.0.0-proposal.30 — 2026-11-26
- Shared files updated for VibeItOut's design step: the `design-format` policy topic (the design tier's kinds, clause letters, relations, mockups and callouts, page plans and checks; guarded on `design/` item and plan paths). SpecItOut's own `design-objects` topic is unchanged until its design stage (P79 phase 2).
- `sio-docs`: a design tier that shares a site with its upstream definition links `serves`, `persona` and other definition IDs to their pages; `# outline: <tier>` in a `site.yml` nav places that tier's outline there, under its docs prefix; `sio-docs coverage` warns about features no design item serves (P79 §16; a feature with no UI says `design: none — <reason>`).
- The use case template prints **Serves** (and **Satisfies**) when the use case has them.

## 2.0.0-proposal.29 — 2026-11-26
- Design tier screens take an optional `used_by` field, a scope no use case list can carry ("every gate"); the screen template prints it before the use cases that cite the screen.

## 2.0.0-proposal.28 — 2026-11-25
- **The design tier's format and tooling (P79 phase 0).** `sio-docs` builds a tier whose `docs.json` entry says `"pages": "plans"` from an outline and page plans (new `lib/sio_pages.py`): `outline.md` generates the nav; page plans place items with `each`, `list`, `include` and `diagram` directives and `{{area …}}`/`{{count …}}` placeholders; per-kind render templates (`templates/design/templates/`, overridable in the tier) render clause groups, links, reverse relations (`^screens`) and stub text. `templates/docs.design.json` declares the eleven design kinds (use cases, flows, screens and dialogs, journeys, app structure, patterns, state models, UX requirements, tokens, components, libraries, decisions, questions) with their clause letters and ID prefixes; `templates/design/` is the tier skeleton.
- Mockups: `mockup.html`, a `*.mockitdown` file (emitted as a `mockitdown` fence for the site's extension) or an image with marker positions in `callouts.md`; callouts render as the callout list. Flows render their `N` clauses as a flowchart, or a hand-drawn `chart.mmd` that the check holds to the clauses.
- `sio-docs check` on such a tier adds P79 §16's errors: unresolved and downstream references, clause letters a kind does not allow, alternatives citing missing steps, markers without callouts and the reverse, callouts and flow nodes citing missing clauses, items rendered in full twice or never, outline and page plans out of step. `sio-docs coverage` prints the warnings (unreached screens, incomplete use cases, maturity counts).
- Tracked files are configurable per tier (`tracked`, `tracked_binary`); a binary (an image mockup) is versioned by its hash and copied through drafts and records. Existing tiers keep tracking `.md` only, so their hashes are unchanged.
- `tests/test_design_tier.py`.

## 2.0.0-proposal.27 — 2026-11-25
- **SpecItOut's legacy prototype mode is removed; VibeItOut is the prototyping workflow.** Gone: the `sdd-prototype` skill, the `prototype` policy topic, the `prototype` review preset, and the `standalone` and `prototype` init layouts (`sio init` makes `federated` or `consolidated`). A prototype starts with VibeItOut's `vibe-init`; a production project built from one comes from `vibe-graduate` and is rebuilt under `fast-track`.
- Shared `lifecycle.py` keeps the `prototype` kind and preset handling that VibeItOut's own manifests use.

## 2.0.0-proposal.26 — 2026-11-25
- `route.sh`: a docs worktree (only `.specitout/docs.json`) takes its kind from the `sdd.json` of the repository it is a git worktree of, so commands run inside a VibeItOut prototype's docs worktree route to VibeItOut (they went to SpecItOut: `sio-policy need vibe-flow` failed and `sio-docs check` used SpecItOut's freshness rules). A `docs.json` with no resolvable repository stops the search and routes to SpecItOut.

## 2.0.0-proposal.25 — 2026-11-25
- Built for distribution by the repository's `build.py` into `release/specitout/<version>/` (git-ignored). The `SpecItOut/` folder now holds only SpecItOut's own sources: the shared files (from `../shared`), the bundled runtime (`lib/specitout`) and the generated skills and agents are added only in the release. `shared.json` and `build-stamp.json` are gone; the version-bump rule is enforced against the released version.
- `policies/registry.json` in the source lists only SpecItOut's own topics; the released one merges the shared topics (`origin: shared`) and marks SpecItOut's `origin: specitout`.
- `route.sh` finds VibeItOut in the release layout (`…/vibeitout/current`, the newest version, or the staging sibling) and in the plugin cache.
- `check_setup.sh` names the release folder as the marketplace to add.

## 2.0.0-proposal.24 — 2026-11-25
- The files SpecItOut and VibeItOut both ship (launchers, `sio_docs.py`, `policy.py`, `lifecycle.py`, `templates.py`, `cost.py`, `delegate.py`, the guard hooks, the shared agent blocks, `templates/`, the 27 shared policy topics, `LICENSE`, `.gitignore`) moved to the repository's `shared/` folder, laid out like a plugin. `sync_shared.py` copies them into both plugins and records their hashes in `shared.json`; an edited copy is refused. Contents are unchanged.
- `policies/registry.json` is merged: shared topics (`origin: shared`) from `shared/policies/registry.json`, SpecItOut's own topics marked `origin: specitout`.
- The build checks the shared copies (`sync_shared.py --check`). `tests/test_sync_shared.py` covers the sync.

## 2.0.0-proposal.23 — 2026-11-25
- Every `bin/` launcher resolves its own symlinks before sourcing `_py.sh`, so `sio-docs`, `sio-policy`, `sio-cost` and `sio-delegate` work when linked into `~/.local/bin` (they failed with `_py.sh: No such file or directory`).
- `scripts/route.sh <command>`: picks VibeItOut's launcher when the nearest `.specitout/sdd.json` has `"kind": "prototype"`, SpecItOut's otherwise. `check_setup.sh --repair` now writes the same wrapper (running `route.sh`) for `sio`, `sio-docs`, `sio-policy` and `sio-cost`, and reports any other `~/.local/bin` entry under those names as stale on every host.
- The issue client names the fix when it meets a prototype manifest (use VibeItOut's `sio`) instead of only rejecting the kind.
- `tests/test_launchers.py`: every launcher of every plugin runs through a symlink; routing and `check_setup --repair` are covered.

## 2.0.0-proposal.17 — 2026-11-15
- Bundled runtime: vault vector retrieval and coverage ranking (see VaultItOut 0.3.0); `runtime/eval/` retrieval and capture evaluation harness.

## 2.0.0-proposal.16 — 2026-11-15
- Policy `docs-sites`: every MkDocs site keeps a `requirements.txt` beside `mkdocs.yml` naming its Python dependencies; `sio-docs build` writes a first one if missing (from the theme, extensions and plugins it uses), the `docs-site` template ships one, and `publish-pages` refuses a site without it.
- Runtime tests that checked the 1.x skill documents removed (`test_sdd_init`, `test_skills_queue`, `test_skills_sync`); the runtime suite passes.

## 2.0.0-proposal.15 — 2026-11-15
- The vault moved out: skills `vault-query`, `vault-capture`, `vault-maintain`, agents `vault-librarian`, `vault-scribe`, `vault-curator`, policies `vault-retrieval`, `vault-capture`, `bin/sio-vault`, the session-start vault line and the end-of-turn nudge now live only in VaultItOut, which SpecItOut requires. The guard no longer gates `sio-vault`; agents load vault policies with `vault-policy`.

## 2.0.0-proposal.14 — 2026-11-15
- Moved into the SpecItOut-Plugins repository; the Python runtime is now `../runtime` (default of `build_plugin.py`, no `--runtime` needed); the frozen SpecItOut repository is no longer used.
- One marketplace for all three plugins: `specitout-plugins` (repository root).

## 2.0.0-proposal.11 — 2026-11-15
- Implementation projects (P75): `sio init --impl-kind … --lang … --platform … --framework … --targets … --deps … --template …`;
  `sio templates list|show|match`; 11 bootstrap templates (libraries include a reference app with integration tests);
  the implementation site on a `docs` worktree with the ledger and costs.
- Twelve policy topics: `impl-common`, `impl-app`, `impl-library`, `impl-headless`, `impl-macos`, `impl-windows`,
  `impl-linux`, `impl-mobile`, `impl-electron`, `impl-positron` (provisional), `impl-qt`, `delegation`. The guard
  requires a project's profiles before its first source edit.
- `sio-delegate` (P76) and `sio-cost` (P77).
- Skills and agents cleaned up: contradictions resolved, repeated rules moved into one policy each, stale names fixed;
  author, tester, implementer and initializer agents wired to their skills; three unused agents removed.
- Folder renamed from `AI/` to `Plugin/`; `LICENSE`, `CHANGELOG.md`, `icon.svg`, `.gitignore`; strict validation passes.
- `sio-docs`: `ledger` (P74), `order` and `requires` (P72), `additive` records for definitions; release stamps new items.

## 2.0.0-proposal.1–10
- The plugin architecture (P70), the policy guard, host adapters for Qwen Code and OpenCode, and the rename of the
  clients to `sio-*`.
