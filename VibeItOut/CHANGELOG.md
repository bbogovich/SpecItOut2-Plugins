# Changelog

## 0.1.0-proposal.66 — 2026-12-20
- **Feature** (issue #31, F-DOCS-12, R-VIBE-025). When the docs worktree has a design tier (a tier with a `screens` collection), `vio health` adds two keys: `mockups` (`drawn`, `exempt`, `missing` counts and `pack`, null when the tier names none) and `screens_without_mockup` (the sorted IDs of the screens whose state is `missing`; retired and removed screens are not counted). The numbers come from `vio-docs mockups` (R-DOCS-031), so health and the design check agree. With at least one missing screen `advice` gains `<n> screen(s) without a mockup or exemption: draw them or run vio-docs mockups exempt`, and, when no pack is named, `design tier names no mockup pack: vio-docs mockups pack <id>` (not when every screen has a mockup or exemption). Both are document signals: amber at most, never red, and they do not hold the queue (ADR-VIBE-3; the refusal of `ready` and enqueue is the issue client's, issue #29). A project without a design tier, or without a docs worktree, gets no new key at all and its output is unchanged. When a design tier exists but cannot be read (the documents library fails, times out or prints something unreadable, or the tier does not load), health still prints its JSON with every existing key and adds only `mockups_unavailable: <reason>`, with no signal. The code is `mockup_signals` in `vibe_health.py`; `vio graduate` reads health as before and its frozen health summary is unchanged.
- Tests: new `tests/test_vibe_health_mockups.py` (no design tier: exactly the existing keys; an empty tier; drawn, exempt and missing screens with the pack named; a 131-screen tier with no pack, a retired screen left out; the signal gone after `mockups exempt --missing`; an unreadable `docs.json`; no docs worktree; library failures simulated in-process); the others unchanged.

## 0.1.0-proposal.65 — 2026-12-20
- **Feature** (issue #30, F-DOCS-12, R-LIFE-029). `vio init` writes `"mockups": {"pack": "<id>"}` into the new design tier's `.specitout/docs.json` entry (never `sdd.json`): `<id>` is `--mockup-pack <id>`, else `base`. `--mockup-pack` is refused, with nothing written, when the init creates no design tier (`--design no`, a kind without a UI, or `--design-repo`, which joins a design that names its own pack) and for an id that is not lower-case letters, digits and hyphens (R-DOCS-030.C1). The code is `mockup_pack` and `tier_config` in `lifecycle_init.py`, which `vibe_init.py` calls too. The `vibe-init` and `sdd-init` skills pass `--mockup-pack` when the developer names a pack. The prototype Pages workflow installs `requirements.txt` as written and sets no mockitdown variable (unchanged, now tested). `publish_pages.sh` prints `mockitdown[markdown]>=0.5,<0.6` (or `pip install -r requirements.txt`) before failing for a missing zensical or mkdocs when `requirements.txt` names mockitdown and no `mockitdown` package imports. Consequence: a new project with a design tier names its pack from the start, so `check` fails and `ready`/enqueue refuse (issue #29) for any screen added without a mockup or `mockup: none — <reason>`; an empty new tier passes. Existing projects are not touched. Design steps come with issues #31 to #33.
- Tests: `tests/test_init_design.py` (pack in consolidated, federated and standalone layouts, `fluent`, no design tier, three refusals), `tests/test_vibe_pack.py` (new: `vio init` pack, refusals, Pages workflow text), `tests/test_vibe.py` (the design-tier test's screen now carries `mockup: none`), `tests/test_launchers.py` (the publish hint).

## 0.1.0-proposal.63 — 2026-12-20
- **Feature** (issue #29, F-ISSUE-10, R-ISSUE-032). The issue client refuses to ready or queue an implementation issue that cites a screen with neither a mockup nor an exemption, once the design tier names a mockup pack. The design tier is found through the manifest: the first of its `tiers` whose repository has a `.specitout/docs.json` with a page-plan tier that has a `screens` collection. The screens an issue cites are the `SCR-` and `DLG-` bases of its spec-refs (a clause citation such as `DLG-X-02.E3` cites `DLG-X-02`; a reference qualified by another project, `Lib:SCR-X`, is ignored) and those in the `design` front matter of each requirement it cites; a retired or removed screen is not counted. Refused, with exit 1 and `issue #<n> cites screens with neither a mockup nor an exemption: <ID> (via <R-ID>), …; draw each in the <pack> pack or exempt it (vio-docs mockups exempt <ID> --reason "…" --issue <n>), then retry — nothing was changed`, details `mockups_missing` (`issue`, `screen`, `via`) and `pack`: `issues create … --label ready` (no issue is created), `issues label --set ready` (labels unchanged) and `issues enqueue … --action implement`, with or without `--plan` (no issue of the batch is queued; the details list every refused issue). There is no flag to bypass it, and `vio issues`, `sio issues` and the HTTP API refuse alike (the PATCH label, the POST of an issue and the POST of the queue). Nothing is refused when the project has no `tiers`, no design tier or a design tier that names no pack, and the documents library is not even imported then. When the design tier names a pack but cannot be read (the library is missing or the tier does not load), nothing is refused and the result carries `"design_gate": "unavailable: <reason>"`. The queue runner is never stranded: `start`, `finish`, `dispatch` and `cancel` are not gated; the run that holds an issue's queue entry may still set `ready` (a review finishing with `--outcome ready`, or a build put back); `--set ready` on an issue already at `ready` is not a move; entries planned before the pack was named stay planned and can be dispatched (an enqueue that would start one is gated). The code is in the new `runtime/specitout/issues/design_gate.py`, called by `create`, `label` and `enqueue`. Init and the design steps come with issues #30 to #33.
- Tests: new `runtime/tests/test_issues_design_gate.py` (R-ISSUE-032 C1 to C8: each refusal through the API, the CLI and the HTTP server, nothing created, relabelled or queued, projects with no tiers, no design tier and no pack, an unavailable library or tier, and the runner's own moves); the others unchanged.

## 0.1.0-proposal.62 — 2026-12-20
- **Feature** (issue #28, F-DOCS-12, R-DOCS-032). A site with a design tier (a page-plan tier with a `screens` collection) renders mockitdown mockups. `vio-docs build` adds to the generated site configuration the Markdown extension `mockitdown` with `default_pack: <the tier's pack, else base>` and the custom fence `mockitdown` under `pymdownx.superfences` `custom_fences` (beside any other fence such as `mermaid`; `pymdownx.superfences` and `markdown_extensions` are added when the site file has none), editing the site file's text line by line so nothing else changes. A site file that already mentions `mockitdown` is copied as written (no second extension, fence or option), and `coverage` warns `site.yml: mockitdown default_pack <x> differs from the design tier's pack <pack>` when a named pack differs. When the file writes `markdown_extensions` or the superfences options inline, it is left as written and `coverage` says to add the extension and fence by hand. The first `requirements.txt` of such a site contains `mockitdown[markdown]>=0.5,<0.6` (from PyPI; no environment variable, no machine path); an existing `requirements.txt` is never changed, and when it names no `mockitdown`, `coverage` warns `requirements.txt does not name mockitdown: add the line mockitdown[markdown]>=0.5,<0.6 (policy docs-sites)`. A site without a design tier changes in nothing. The code is in the new shared `lib/sio_mockitdown_site.py`; `build_site_config` and `write_site_requirements` in `sio_build.py` call it, and `Site.coverage` adds its warnings. Init and the design steps come with issues #29 to #33. Not checked here: a real `zensical build` with mockitdown installed (the sandbox cannot install it; TC-M1).
- Tests: `tests/test_design_tier.py` extended (R-DOCS-032 TC-1 and TC-2: the extension and fence in each shape of site file, a site configuring mockitdown itself, an inline list, a site without a design tier, the first `requirements.txt`, no absolute path with `HOME` set, an existing `requirements.txt` left unchanged).

## 0.1.0-proposal.61 — 2026-12-20
- **Feature** (issue #27, F-DOCS-12, R-DOCS-031). `vio-docs mockups` lists every screen of the design tier (the tier with a `screens` collection, or `--tier`) as JSON: `tier`, `pack` (null when none is named), `screens` (`id`, `state` drawn, exempt or missing, and `file` or `reason`; retired and removed screens left out) and `counts`. `mockups exempt (<ID>… | --missing) --reason <text> --issue <n>` writes `mockup: none — <text>` on each named screen, or on every missing one: a released screen is changed and recorded as `draft` and `record` would (kind `editorial`, summary `mockup exemption: <text> (#<n>)`), an open draft is edited and recorded, a never-released screen is edited in place. It checks every item first and refuses, writing nothing, an empty or multi-line reason, a missing `--issue`, IDs together with `--missing`, an ID that is not a live screen, a screen with a mockup, and (never overwriting) a screen that already has an exemption, an invalid `mockup:` value, or a mockup or `mockup:` key in its open draft; re-running `--missing` changes nothing. It releases nothing: the caller runs `release --bump patch --tier <tier>`, so a 131-screen tier is one release. `mockups pack <id>` writes `"mockups": {"pack": "<id>"}` into the tier's `.specitout/docs.json` entry (other keys kept, two-space indentation), refuses while any screen is missing (listing them and naming the `exempt --missing` command) and an invalid id, and, when `mockitdown` can be imported, a pack it does not have (listing its packs); otherwise it writes the pack and reports `"pack_checked": false`. A tier that names no pack behaves as in #26 (warnings only). The code is in the new shared `lib/sio_mockups_cmd.py`; `sio_docs.py` only parses and dispatches. The `ready`/enqueue gate, site configuration, init and the design steps come with issues #28 to #33.
- Tests: new `tests/test_mockups_cmd.py` (R-DOCS-031 C1 to C7: the list, every refusal with nothing written, a 131-screen tier of released, never-released, open-draft, drawn and exempt screens, one release, a re-run that changes nothing, the pack with and without `mockitdown`); the others unchanged.

## 0.1.0-proposal.60 — 2026-12-20
- **Feature** (issue #26, F-DOCS-12, R-DOCS-030). The design tier's page-plan check requires a mockup or an exemption per screen. A screen (`SCR-`, `DLG-`) is drawn when `{{mockup}}` renders one (a `mockup.html`, a `.mockitdown` file or a top-level image), exempt when its front matter says `mockup: none — <reason>`. The pack is read from the tier's `.specitout/docs.json` entry (`"mockups": {"pack": "<id>"}`): with a pack named, a screen with neither fails `check` (`<ID>: no mockup and no exemption — …`); with none named (every existing tier) the same finding is only a `coverage` warning, plus one warning per tier, so no existing design tier starts failing. A malformed `mockups` value or `mockup:` key is an error. `coverage` also warns about a stale exemption, an `E` clause the mockup does not tag, and a mockup drawn in another pack, and prints `mockups: <a> drawn, <b> exempt, <c> missing of <n> screens`. The code is in the new shared `lib/sio_mockups.py`. The commands that name the pack, the `ready`/enqueue gate, site configuration and init come with issues #27 to #33.
- Tests: `tests/test_design_tier.py` extended (R-DOCS-030 TC-1 to TC-3, and a 131-screen tier with no pack that must keep passing `check`); `test_design_tier.py` and `tests/test_vibe.py` now match the "no use case" warning instead of any warning naming a screen, since a screen without a mockup is now named too. `vio-docs coverage` counts neither the `mockups:` nor the `maturity:` line as a warning, and the graduation check ignores the `mockups:` line.

## 0.1.0-proposal.59 — 2026-12-16
- **Refactor** (issue #25, A-ISSUE-2, A-VAULT-3, A-LIFE-1; no behaviour change). The two facades stop re-exporting names nobody reaches through them: `issues/api.py` drops 24 private names (`_Unset`, `_commit_msg`, `_queue_guard`, `_push_issue`, `_settle`, `SETTLE_ACTOR` and the like) and `vault/query.py` drops 43 (private helpers, constants and shared names such as `_Scope`, `_rerank`, `HOP_DECAY`, `TYPE_BOOST`); every public function stays, and so do the private names a test or an eval script uses (`api._mutate_local`, `query._entity_list`, `query._passage`, `query._hybrid_seeds`). `lifecycle.py` and `sio_docs.py` no longer import each sibling twice (star and explicit list); the stale `query.py` reference in a `capture.py` comment now names `query_graph.py`; unused imports are gone from `vectors.py` (`struct`), `policy.py` (`subprocess`) and `capture_eval.py`.
- Tests: unchanged.

## 0.1.0-proposal.58 — 2026-12-15
- **Feature** (issue #21, F-VIBE-6 AC7 and AC8, R-VIBE-014 C5, C10, C11, C12, R-VIBE-016 C1). `vio health` gets `dup_exclude` (a list of globs, default `[]`, in `health.thresholds` or directly under `health`): a matching source file is left out of the duplicate count and its examples only; every other signal still reads it. Import lines (`import …`, `from … import …`, `#include`, `#import`, `@import`, `using <name>;`, `use <path>;`, one line each) no longer count as meaningful lines of a duplicated block; a C# `using (…)` block and lines that merely start with those letters are code.
- Tests: `test_10_health_thresholds_from_manifest` extended (TC-4), `test_10b_import_lines_are_not_duplicated_code` added (TC-5).

## 0.1.0-proposal.57 — 2026-12-14
- **Refactor** (issue #20, A-VAULT-3; no behaviour change). The docstring of the bundled runtime's `specitout/vault/query.py` no longer quotes the hybrid label's source text; the label is built in `query_search.py`, and its test now reads that module.
- **Refactor** (issue #18; no shipped change). Its build step shares `build_common.py` with SpecItOut's; see SpecItOut 2.0.0-proposal.58. Generated agents and skills are byte-identical apart from the version strings.
- Tests: one test changed on purpose (`HybridLabelTests` asserted where the code sits in the source, not what it does); the rest unchanged.

## 0.1.0-proposal.56 — 2026-12-14
- **Refactor** (issue #17, A-VAULT-3; no behaviour or output change). The bundled runtime's `specitout/vault/query.py` (1805 lines) is split: `query_util.py` (leaf: `with_db`, option and JSON helpers, keyword lists), `query_search.py` (scope, full-text passes, recency and coverage, the vector candidate list), `query_read.py` (inventories, note reads, stats, doctor, path resolution), `query_context.py` (neighborhood, hybrid seeds, rerank, `context`) and `query_graph.py` (path, route); `query.py` (115 lines) re-exports every name its importers use. Imports run one way (util, then search and read, then context and graph).
- Tests: unchanged; retrieval output verified byte-identical against the previous SIO-Vault build on a copy of the real index (context, search, neighborhood, node, read, path, route, recent, keywords, tags, area, projects, stats, with and without `--brief`, `--keyword`, `--project`).

## 0.1.0-proposal.55 — 2026-12-14
- **Refactor** (issue #16, A-ISSUE-2, A-ISSUE-7; no behaviour, output, option, route, stored-file, commit-message or error-text changes). The bundled issue client's `runtime/specitout/issues/api.py` (1414 lines) is split: `_ctx.py` (`Context` and the helpers the others share), `issue_write.py` (create, comment, label, edit, edit_comment, close, reopen), `queue_api.py` (the work queue: queue, queue_check, enqueue, dispatch, start, finish, cancel, resume) and `notes.py` (page notes); `api.py` (275 lines) keeps the reads, label provisioning and sync and re-exports every name it had, so `sio.py`, the HTTP server, `migrate.py` and the tests call `api.<name>` unchanged. The imports run one way (`_ctx` to `issue_write` to `queue_api` and `notes` to `api`); no module imports `api`.
- Tests: unchanged; verified against the previous build by running both clients on copies of an issues branch (outputs and branch contents identical).

## 0.1.0-proposal.54 — 2026-12-14
- **Refactor** (issue #19, A-LIFE-1; no behaviour change). The shared `scripts/lifecycle.py` gets `lifecycle_common.py` for the helpers its modules share, in place of a `sys.modules` stand-in; see SpecItOut 2.0.0-proposal.55.
- Tests: `tests/test_vibe.py` unchanged.

## 0.1.0-proposal.53 — 2026-12-14
- **Refactor** (issue #15, A-LIFE-1; no behaviour, output or command line changes). The shared `scripts/lifecycle.py` is split into `lifecycle_init.py`, `lifecycle_change.py` and `lifecycle_sources.py`, with `lifecycle.py` as the entry point (`bin/vio`) and re-exporting their names (`vibe_init.py` and `vibe_graduate.py` import it as before); see SpecItOut 2.0.0-proposal.54.
- Tests: `tests/test_vibe.py` unchanged.

## 0.1.0-proposal.52 — 2026-12-14
- **Refactor** (issue #14, A-DOCS-1..4; no behaviour, output, file format or hash changes). The shared `lib/sio_docs.py` (2165 lines) is split into `sio_items.py`, `sio_changes.py`, `sio_tiers.py`, `sio_build.py` and `sio_ledger.py`, with `sio_docs.py` as the entry point (`vio-docs`); see SpecItOut 2.0.0-proposal.53.
- Tests: `tests/test_vibe.py` unchanged.
## 0.1.0-proposal.51 — 2026-12-14
- **Refactor** (issue #13, A-VIBE-1; no behaviour, output or command line changes). `scripts/vibe.py` (1270 lines) is split along its command seams: `vibe_init.py` (`vio init`, its templates), `vibe_health.py` (`vio health`, the code signals, `since_audit`), `vibe_graduate.py` (`vio graduate`) and `vibe_common.py` (errors, `emit`, git and tool helpers, `Proto`, `find_proto`, `dirty`, `source_record`). `vibe.py` keeps run control, `commit`, the hooks and the parser. `bin/vio` and the hooks still call `scripts/vibe.py`.
- Tests: `tests/test_vibe.py` unchanged.

## 0.1.0-proposal.50 — 2026-12-14
- **Audit workflow** (issue #11, R-VIBE-024 C12). `vibe-audit` files one audit issue and gives its number to every auditor; none files its own (`definition-auditor` and `design-auditor` no longer say to). `code-auditor` only reads code and runs alongside the others; the four that commit share one docs worktree and run one after another: definition, design, specification, site. The skill closes the issue at the end; the policy no longer says the auditors run in parallel and names the `patch` release of an audit's corrections (versioning).
- **Prototype-only wording**: `issues-client` no longer mentions the `implemented-by` link opening at `implemented`, and `agent-contract` rule 10 says a prototype has no reviewer agents.
- Tests: `tests/test_vibe.py` (R-VIBE-024 TC-4).

## 0.1.0-proposal.49 — 2026-12-14
- **Shared policies read right in each plugin** (issue #10, R-PLUG-003 C6 C7, R-LIFE-028 C6 C7). The release builder ships a passage between `<!-- only: specitout -->` / `<!-- only: vibeitout -->` and `<!-- /only -->` in a shared Markdown file only in the named plugin, without the marker lines (an unknown name, a nested, stray or unclosed marker fails staging). `agent-contract` (rules 2 and 3, how agents are invoked), `change-control` (branch, validate, approve, apply, never), `conventions` (branches), `issues-client` (lifecycle labels, closing, planning, review policy), `spec-format` (folder name, the architecture policy), `delegation` (`config set`, agents of the other plugin) and `versioning` (patch for as-built corrections in a prototype) use them. `definition` says areas, not families. The shared test `tests/test_commands.py` checks every command, option, policy topic and skill the shipped text names against the plugin's own parsers.
- **Result block**: the shared result block says an agent's own result shape replaces it (R-LIFE-024 C15).
- `definition-auditor` says areas, not families.
- Tests: shared `test_commands.py`.

## 0.1.0-proposal.48 — 2026-12-14
- **Starting label** (issue #9, R-ISSUE-008 C3 C12). Every issue opens at `triage`, whoever files it; in an implementation project an agent's issue with an `implemented-by` link still opens at `implemented`, and `--label ready` still moves a complete issue on at creation. `under-review` stays a valid label for issues that carry it. `issues create --milestone M` sets the milestone as `issues edit --milestone` does. Tests that stated the old rule now expect `triage`: `runtime/tests` `test_issues_tiers`, `test_issues_spec14`, `test_issues_priority`, `test_issues_spec22`, `test_issues_local`, `test_issues_forge`.
- **Red health holds features** (R-VIBE-007 C8, R-VIBE-008 C9-C11, R-VIBE-015 C4 C9, R-VIBE-016 C4 C5). `vio health` reports `code_status` (the code signals alone) and `audit_due` (`audit_every` issues since the last audit, or code signals worse than at the last audit; document signals never make it due), and `--mark-audit` records `code_status`. While `code_status` is red, `vio run next` passes over features not labelled `refactor` and returns the next bug or refactor; with only features ready it returns none with `held_by_health`, `signals` and the override, and runs no tests. `vio run play --allow-red` is the developer's override for that run id.
- Policies `vibe-queue` and `vibe-audit` and the skills `vibe-run` and `vibe-audit` say the same (R-VIBE-024 C13 C14); `vibe-run` never passes `--allow-red` unasked. The `approval gate` of `change apply` (R-LIFE-012 C2) is shared.
- Tests: `tests/test_vibe.py` (R-VIBE-007 TC-4, R-VIBE-008 TC-3, R-VIBE-015 TC-4, R-VIBE-016 TC-4, R-VIBE-024 TC-4).

## 0.1.0-proposal.47 — 2026-12-14
- **Policy guard** (issue #8, R-PLUG-015 C7, R-PLUG-016 C3 C8, R-PLUG-017 C6, R-PLUG-018 C2 C3 C6 C9 C10, R-PLUG-019 C8).
  - Only a simple command that is itself `vio-policy need|show …` is exempt from the guard and marks; the rest of the line is judged as if it were absent, so `vio-policy need x; vio commit …` no longer passes for a command x does not cover, and quoted text that mentions a load neither exempts nor marks. A line that loads a topic and runs a command that topic governs is refused with "run the load on its own".
  - A subagent's marks older than the newest `compact_boundary` record in its transcript (`<transcript>/subagents/agent-<id>.jsonl`) no longer count; the file is searched from the end and only a line that parses as such a record is taken (100 MB: 0.13 s). A session start with source `compact` drops only the main context's marks.
  - `profiles` in `need` and `show` stands for the manifest's `implementation.profiles`. An edit in the folder of a tier named in `docs.json` asks for no `impl-*` topic.
  - The session start gives the model rule once: the configured overrides by agent, or that there are none. Skills and the delegation policy no longer ask for an `vio-delegate model` lookup before a spawn (the command stays); `vibe-run` routing reads "when no override is listed".
  - Topics `cost` (from `delegation`; guards `vio-cost mark|record`) and `forge` (from `issues-client`; guards `vio issues forge|migrate|sync`); skills and agents point at them.
  - The policy audit reports each skill or agent that uses a governed command as an instruction without requesting its topic; every report is fixed with the smallest topic (`cost` in the skills that record cost, `forge`, `delegation`, `lifecycle` (`vio-policy need` in the skills; the auditors that commit load `vibe-flow`)).
- Tests: `tests/test_policy_guard.py` (R-PLUG-015 TC-3, R-PLUG-016 TC-3, R-PLUG-017 TC-3, R-PLUG-018 TC-3, R-PLUG-019 TC-2, R-LIFE-028 TC-2), `tests/test_build.py` (R-LIFE-024 C2, R-VIBE-024 C3)
- **`prototype-implementer` policies** (R-VIBE-024 C11). It loads `vibe-flow`, `agent-contract`, `issues-client`, `spec-format`, `change-control`, `docs-sites`, `cost`, `versioning` and `profiles`, and `design-format` only when the docs worktree has a design tier (`policies_if` in its registry entry). VibeItOut's session-start line no longer repeats the model rule.
- Tests: `tests/test_vibe.py` (R-VIBE-024 TC-4 C3 and C11, R-PLUG-018 TC-3).

## 0.1.0-proposal.46 — 2026-12-14
- First build of the issue #8 changes (superseded by .47, which adds the tests and the registry fixes).

## 0.1.0-proposal.45 — 2026-12-14
- **Cost record finds its own command** (issue #5, R-PLUG-022 C5 and C16, TC-4). Inside Claude Code (`CLAUDECODE` set) and without `--transcript`, `vio-cost record` reads the transcripts again every 0.25 s for up to ten seconds until a pending record command with the same `--issue` and `--dry-run` is there (another agent's pending record for a different issue is not this call's); a match still missing exits 1 with an `error` telling to run it again, appending nothing. `vio-cost mark` and `record` count only where the command stands at the start of a simple command (after a newline, `;`, `&&`, `||`, `|` or `(`, with `VAR=value` assignments and a folder prefix allowed), so `grep "vio-cost record"` and `echo vio-cost mark a` move no boundary and start no task.
- **Delegation policy and `sdd-implement`** (issue #7, R-PLUG-020, R-LIFE-024). Policy delegation: `setup` is no longer listed on sonnet, triage that is not a bug (`issue-reviewer`, `sdd-review-issues`) is, the ad-hoc agents paragraph is reworded (always pass `model`; one task per agent), and an agent without the Agent tool does a function itself.
- Tests: `tests/test_cost.py` (R-PLUG-022 TC-4), `tests/test_delegate.py`.
## 0.1.0-proposal.44 — 2026-12-14
- **Delegation defaults** (issue #4, R-PLUG-020 C2, C7, C8). With harness `claude`, `summarize` and `commit-message` default to a `general-purpose` subagent on `haiku`, `docs-page`, `test-scaffold` and `review-lint` on `sonnet`; any other function has no default. An absent `delegation` key takes the default, a configured `null` turns it off (the runner tells the two apart), and `vio-delegate which` and `list` print `source` (`config`, `default` or null).
- **Rules for ad-hoc agents** in policy delegation (general-purpose, Explore, Plan: haiku for search and extraction, sonnet for implementation and analysis, opus for judgement; one level up for complex work), which also shortens the policy and points to vibe-queue for the `prototype-implementer`. A session-start line says to spawn each agent on the model `vio-delegate model` prints. Overrides in `models` are aliases only (the config commands are SpecItOut's).

## 0.1.0-proposal.43 — 2026-12-14
- **Model, effort and context cap per agent** (issue #3, R-VIBE-024 C5 and C9, R-PLUG-009 C3 and C8). `prototype-planner` runs `opus` at `high`, `prototype-implementer` `opus` at `medium` with `autoCompactWindow` 160000, the auditors `sonnet` at `medium`; the build writes `effort` and `autoCompactWindow` into each agent's front matter and fails on an unknown model or effort or a window under 100000.
- **`vibe-status` runs forked** (R-VIBE-024 C10): `context: fork`, `model: haiku`, `effort: low`; its body takes the versions last seen from `$ARGUMENTS`. `src/skills.py` takes extra front matter from a small dict.
- **`vibe-run` routing** (R-VIBE-024 C8). Only when `vio-delegate model prototype-implementer` reports `source` `agent default`: `sonnet` for a `refactor` issue, `opus` for one that is complex or failed before for a reason other than a question; a configured model wins. The detail is in policy vibe-queue.
- Tests: `tests/test_build.py` (R-PLUG-009 TC-2, R-VIBE-024 TC-3).

## 0.1.0-proposal.42 — 2026-12-14
- **A subagent's token cost is recorded once** (issue #2, R-PLUG-022 C5, C6, C10-C15). `vio-cost` read marks and records from the session's own transcript only, so a record run inside a subagent moved no boundary and the next one counted everything again. A record now finds the transcript command it was called from (the newest `record` with no result yet; with several subagents pending, the one naming the same `--issue`) and covers that agent's own events since the later of its previous successful record and the session's; the session's record covers its own events and each subagent's that no record of that subagent covers. A failed, `--dry-run` or `--help` record moves no boundary, and a forked subagent's replay of its parent's requests is counted once, for the parent.
- **Each record carries `agent`** (`main`, or the subagent's `agentType`, `unknown` without one) and `vio-cost report --by agent` totals it.
- **`vio-cost` finds the calling session's transcript** by `CLAUDE_CODE_SESSION_ID` when that file exists, else the newest file of the project folder.

## 0.1.0-proposal.41 — 2026-12-14
- **`vio commit` with one side named commits only that side** (issue #1, R-VIBE-012 C6 and R-VIBE-010 C5). `--docs` alone also committed every changed code file, and `--code` alone every changed document. Now `--docs` alone commits no code and `--code` alone no document; the other side's changes stay and are listed in `left_uncommitted`. `--code` alone is refused without `--no-doc-change`, and the message says to name the documents with `--docs`. With neither option the default is unchanged: every changed file of both worktrees. Option helps, the module docstring, policy vibe-flow and the site-auditor and planning texts follow.

## 0.1.0-proposal.40 — 2026-11-29
- **Generated component diagrams render.** Labels taken from `uses` clauses and titles no longer carry backticks or double quotes (Mermaid read a backtick as a Markdown string and failed the whole diagram), and a long label is cut at a word with an ellipsis instead of mid-word.
- **`<!-- diagram: components page -->`** draws only the elements placed on that page and the elements they use; `<!-- diagram: components -->` still draws the whole tier. Policy docs-sites names both.

## 0.1.0-proposal.39 — 2026-11-29
- **`vio source add|ingest` works in a VibeItOut prototype.** It refused everywhere with "this repository holds no document tier", because a prototype's definition tier is on the docs worktree, not the main one; `source_dir` now accepts the manifest's `docs.worktree` (from either worktree).
- A Zensical site's generated `requirements.txt` pins `pymdown-extensions>=10,<14`: Zensical 0.1.4 itself requires 13.x, and the former `<11` could not be installed.
- The docs branch's Pages workflow sends `/` to the first tier when the site has no `docs/index.md`.

## 0.1.0-proposal.38 — 2026-11-29
- **A new item's first release keeps it replayable** (issue #3). Change records made while an item was still pending (`vio-docs new`, or `vio change start --new`, then `record`) are dropped by its first release, so it is new at that version. Before, the release changed `status` from draft to active, which no change record can carry: `check` failed with drift and a hash mismatch forever, and every commit was blocked.
- **`vio-docs collapse <ID>`** repairs an item released that way by an older version. It refuses unless the history starts from the pending item, every record carries one version, and the files differ from the replay only in `status`. The drift failure in `check` names the command.
- **Zensical is the default site generator** (policy docs-sites). A new site's `requirements.txt` names `zensical` (it reads the generated `mkdocs.yml`; Python 3.11+); `"generator": "mkdocs"` in `.specitout/docs.json` keeps MkDocs. The implementation-site template follows.
- **`vio init --existing`** adopts a repository that already has code: `--dir` is the repository, which must be clean and have no `docs` branch. Only `.specitout/sdd.json`, `CLAUDE.md` (the VibeItOut section appended), `.claude/settings.json` (merged; refused if it enables SpecItOut) and `.gitignore` are written, on its current branch; no template files or scaffold. The docs worktree goes at `../<folder>.docs`. `--build` and `--test` set the manifest's commands.
- `vio init` writes `.github/workflows/pages.yml` on the docs branch when the forge or origin is GitHub: a Zensical build published to GitHub Pages (Actions source).

## 0.1.0-proposal.37 — 2026-11-29
- Bundled runtime follows SIO-Vault 0.13.0 (arctic-embed-m vectors, enrichment keys, the sio-ref package); no change to this plugin's own commands.

## 0.1.0-proposal.36 — 2026-11-27
- A lifecycle label refused at creation again says how the starting label is chosen (from the actor), and that an agent may file a complete issue at `ready`.

## 0.1.0-proposal.35 — 2026-11-27
- **Suspects within a tier settle without a cascade.** `vio-docs repin <ID>` now also pins the item to its own tier's current version, so a reviewed same-tier citation (`requires`, `constrained_by` …) clears without a change record, and nothing citing the item becomes suspect in turn. `repin --all [--tier T]` re-baselines every suspect citer at once.
- **`constrains` and `constrained_by` are one link.** Only the constrained item can be suspect: a change to it never makes its constraint suspect, and a pair declared on both sides raises one suspect, not two. A `constrains` declared on one side only is checked on the constrained item.
- **`vio-docs release` no longer guesses the tier.** Without `--tier`, it releases the only tier, or the only tier with pending content; with several pending it refuses and names them. `--pending` releases each tier with pending content (`vio change apply` uses it).
- **`vio change start` in a prototype** drafts in the docs worktree and opens no change branch. The change commands find the project from a prototype's docs worktree too. A failed draft is reported, not shown as "already drafted".
- **Agents may file a complete issue at `ready`** (`issues create --label ready`, with a body). The move from the starting label is checked like `issues label --set`; `approved` is still never set at creation.
- **The forge token falls back to the signed-in CLI** (`gh auth token`, `gt auth token`) after the `tokenEnv` variable and `vio config --set-token`. `SPECITOUT_NO_CLI_TOKEN=1` turns the fallback off.
- **The code is the truth once built.** vibe-flow now says which way things flow: a prompt sets intent; after the build the definition, design and specification are brought in line with the code, as built by implementers and in bulk at audits. No clause gates code it describes, except the `TC-n` tests an issue builds. Issues planned from documents keep existing code that differs. The direction is in every agent's instructions.
- **Document bookkeeping never stops the work.** Suspect citations are no longer an implementer floor. `vio health` turns red only on code signals (failing tests, large files, duplication, TODOs); suspects, unstable items, untested requirements and an overdue audit are amber at most, so the queue never pauses for them.
- **Audits settle suspects in one release.** Each auditor reviews its tier's suspects, corrects the citers that no longer hold, releases, then runs `vio-docs repin --all --tier <tier>`. Auditors correct documents to the code (the specification auditor files a `bug` only where code contradicts a prompt, no more `spec-sync` issues), take measurable bars and wording from what is built, and ask the developer at most three product-intent questions. vibe-audit answers the rest itself.
- Implementers record as-built corrections once per item per issue and add nothing to the items citing it.
- **`vio commit --code PATH --docs PATH`** commits only the named paths (the compiled site goes with the documents); without them it takes every changed file. `.claude/`, `.specitout/costs.jsonl` and `.specitout/run.json` are never committed; what is left is listed in `left_uncommitted`. Parallel auditors and implementers no longer sweep in each other's edits.
- vibe-change, vibe-plan and code-auditor file complete issues straight at `ready` (`--label ready`).

## 0.1.0-proposal.34 — 2026-11-27
- **Area-coded feature IDs.** Features are `F-AREA-n` (`F-SYNC-3`), the code from the new `definition/areas.md` (init writes it with `GEN`), as requirements and design items already are. `vio-docs new` and `check` refuse an area code missing from a tier's `areas.md`.
- **`vio-docs rename OLD NEW [--text]`** gives an item a new ID. It is an editorial change record (`renamed: OLD`) that adds OLD to `aliases`, so other tiers' citations of OLD still resolve, and it raises no suspect. It rewrites the tier's front-matter citations through editorial records. Mentions in clause, prose and narrative text are listed for review, since they may be examples of the ID format; `--text` rewrites them as well. `check` fails a citation of an old ID inside the tier itself.
- The design tier's default screen template says "To draw." for a screen without a mockup (it named the old `--8<--` snippet path).
- The issue client's forge commands (`migrate`, `forge --decline`, `forge --create`) change only the forge keys of sdd.json as it is on disk. VibeItOut's prototype view (`kind: implementation`, `prototype: true`) was written back by `migrate --apply`.
- `vio run play` and `vio run next` hand planned entries off with an actor (`$SPECITOUT_ACTOR`, else `agent:vibe-run`) and up to 15 minutes for a forge's writes. Before, a missing actor or a long queue on a forge dispatched nothing, and `run next` reported the queue empty. A failed hand-off is now reported as `dispatch_error`.

## 0.1.0-proposal.33 — 2026-11-27
- **Choosing the forge, and migrating onto it.** The issue client reads `remote.origin.url` through git. When a local project (`forge: none`, no `forgeChoice`) has an origin on github.com or on a Gitea host listed in `forges.gitea` of `~/.claude/specitout.json`, the forge is *undecided*. `vio issues create` refuses with `forge_undecided` and names the choice; sync reports it. Nothing switches silently. A forge named without `owner`/`repo` takes them from the remote.
  - `vio issues forge [--decline]` shows the choice and the detected forge. `--decline` records `forgeChoice: declined`, so nobody is asked again.
  - `vio issues migrate [--to github|gitea] [--owner --repo --api-base] [--apply]` provisions the labels, then creates every local issue (closed ones too) in id order with the same number and body block as `create`. It records the forge baseline on each issue file and only then names the forge in sdd.json; a sync pushes metadata comments, states and comments. It refuses a repository whose numbers are already used (issues or pull requests) or local ids with gaps, and resumes its own interrupted run. On GitHub it waits 1 s between creations.
  - **A new repository on a forge.** With no origin remote, `vio issues forge` lists `can_create`: the accounts `gh` (GitHub) and `gt` (Gitea) are signed in to. `vio issues forge --create github|gitea [--owner O] [--name N] [--public] [--host URL]` creates the repository with that CLI (private by default, named after the folder), adds it as origin, pushes the current branch, and names the forge in sdd.json through `migrate`.
  - The init skills ask, after init, which forge (if any) holds a new project's repository, or whether to use the detected one; the issues-client policy has a "Choosing the forge" section, and `issues migrate` is guarded by it.

## 0.1.0-proposal.32 — 2026-11-27
- **VibeItOut's commands are `vio`, `vio-docs`, `vio-policy`, `vio-cost` and `vio-delegate`** (they were `sio`, …, the same names as SpecItOut's). The build renames the shared launchers and substitutes the command names in every shared file this plugin ships (policies, scripts, guard patterns, agent texts); the shared project templates keep SpecItOut's names, since graduation writes them into SpecItOut repositories, and `vio init --layout prototype` substitutes its own copies. The issue client's module is still `specitout.sio`; its usage line says `vio`.
- New prototypes allow `Bash(vio:*)`, `Bash(vio-docs:*)`, `Bash(vio-policy:*)` and `Bash(vio-cost:*)`. An existing prototype's `.claude/settings.json` still allows the `sio` names: add the `vio` ones. SpecItOut's `~/.local/bin` wrappers (`route.sh`) still route `sio …` typed in a prototype to the matching `vio` launcher.

## 0.1.0-proposal.31 — 2026-11-27
- Shared files updated (SpecItOut 2.0.0-proposal.34): cross-tier pins and suspects in `sio-docs` (a design item records the definition version it was written against; `suspects` reports definition changes since; `repin`); scoped `serves` (`F-13 (E5 I3)`); mockitdown `.id("E3")` tags; `sio-docs locate`; the `design-request` issue type; ingest of XLSX, HTML, SVG, embedded Office images and Apple iWork previews; the `design-format` and `definition` policies.

## 0.1.0-proposal.30 — 2026-11-27
- `sio health`: `large_file_limits` (`{"<glob>": lines}` in `health.thresholds`) gives files that are large by nature, such as per-theme stylesheets, their own line limit; requirements without a `TC-n` file are listed as `untested_requirements` and flagged amber (`untested_amber`).
- Test cases are part of specifying: vibe-flow requires `TC-n` files covering every `C` clause, an as-built (reverse-engineered) requirement gets them in the same issue, and the specification auditor backfills the ones `sio health` lists.

## 0.1.0-proposal.29 — 2026-11-26
- `sio-docs ledger page` links a requirement to its ledger page only when the ledger is inside the site; a ledger kept outside it (VibeItOut's `implementation/ledger/`) is never built, so the status page lists plain IDs instead of links that are broken on the published site.

## 0.1.0-proposal.28 — 2026-11-26
- `sio graduate --freeze` also tags the issues branch (`proto-v<def>-issues`), records a health snapshot, and takes `--known-gap "<point>"` (repeatable) for the readiness points the developer accepts. `--to` writes them into the new projects' `graduated_from` and sets the `fast-track` preset; its `next` names SpecItOut's `sdd-adopt-prototype`.
- The graduation policy's analysis rules moved to SpecItOut's `adoption` policy, where the analysis happens.

## 0.1.0-proposal.27 — 2026-11-26
- `sio graduate --to` accepts `--layout standalone`, and gives the new project a design tier when the prototype had one.
- Shared files updated: `sio init` design tier and standalone layout, handoff into the design tier, the issue client's tier kinds, the `design-format` policy (mockitdown rules, older UX-n objects), `spec-format`'s `design:` key.

## 0.1.0-proposal.26 — 2026-11-26
- **The design step (P79 for prototypes).** A prototype with a UI keeps a design tier: `sio init --design auto|yes|no` (auto: yes unless the kind is library, cli or service) adds `design/` to the docs worktree, its section to the one site (nav from `design/outline.md`), and drops the definition's old `design` (UX-n) collection. The flow is prompt → define → design → specify → queue → build; `vibe-change` and `vibe-plan` design what a prompt changes; the implementer records built screens as built (a screenshot as `mockup.png`); the new `design-auditor` fills stubs from the built app and clears coverage gaps.
- `sio graduate --check` adds design coverage; `--freeze` records the design version; `--to` writes SRC-4 for the design and `design_version` on the `Proto` reference. `sio run status`, `sio commit` and the session line report every tier's version. The worktree guard knows `design/`.
- Shared files updated: the `design-format` policy; `sio-docs` cross-tier links, the `# outline:` nav marker and feature coverage.

## 0.1.0-proposal.25 — 2026-11-26
- Shared files updated: the design tier's screen template prints an optional `used_by` scope.

## 0.1.0-proposal.24 — 2026-11-25
- Shared files updated: `sio-docs` supports the design tier (P79 phase 0: page plans, per-kind templates, mockups, flows, checks); `templates/docs.design.json` and the `templates/design/` skeleton. VibeItOut does not create a design tier yet (step 2).

## 0.1.0-proposal.23 — 2026-11-25
- Shared files updated: `lifecycle.py` no longer offers SpecItOut's old `standalone`/`prototype` layouts (VibeItOut's own `init --layout prototype` is unchanged); `issues-client` and `docs-sites` policies describe VibeItOut prototypes instead of the old preset and standalone layout.

## 0.1.0-proposal.22 — 2026-11-25
- Built for distribution by the repository's `build.py` into `release/vibeitout/<version>/` (git-ignored). The `VibeItOut/` folder now holds only VibeItOut's own sources; shared files, the bundled runtime and the generated skills and agents are added only in the release. `shared.json` and `build-stamp.json` are gone.
- `policies/registry.json` in the source lists only VibeItOut's own topics and its `extend` rules.

## 0.1.0-proposal.21 — 2026-11-25
- Shared files now come from the repository's `shared/` folder (via `sync_shared.py`) instead of being copied out of SpecItOut; shared policy topics carry `origin: shared`. Contents are unchanged.
- The build bundles `lib/specitout` from `../runtime` directly (`--runtime`); `--from` and the unused `src/shared-skills.json` are gone.

## 0.1.0-proposal.20 — 2026-11-25
- Re-copied from SpecItOut 2.0.0-proposal.23: launchers resolve their symlinks before sourcing `_py.sh`; `bin/sio` (VibeItOut's own) does the same.

## 0.1.0-proposal.8 — 2026-11-15
- Re-copied from SpecItOut 2.0.0-proposal.17 (runtime update).

## 0.1.0-proposal.7 — 2026-11-15
- Re-copied from SpecItOut 2.0.0-proposal.16 (MkDocs `requirements.txt` rule).

## 0.1.0-proposal.6 — 2026-11-15
- No longer copies the vault skills, agents, policies or `sio-vault` from SpecItOut; they come from VaultItOut, which VibeItOut requires.

## 0.1.0-proposal.5 — 2026-11-15
- Skill `vibe-plan` and agent `prototype-planner`: ingest documents into a staged implementation plan (stages as milestones) that forms or amends the queue.
- Moved into SpecItOut-Plugins; `build_vibeitout.py` copies from `../SpecItOut` by default; marketplace `specitout-plugins`.

## 0.1.0-proposal.4 — 2026-11-15
- Re-copied the shared files from SpecItOut-Plugin 2.0.0-proposal.13 (refreshed bundled runtime).

## 0.1.0-proposal.1 — 2026-11-15
- First build of the VibeItOut plugin (proposal P71, `SpecItOut-VibeItOut.pdf`, sections 3–10 and 13).
- `sio init --layout prototype`: one repository — code on `main`, the definition, specification and
  implementation tiers on an orphan `docs` branch checked out at `../<name>.docs`, an orphan `issues` branch.
- `sio run play|pause|stop|status|next`, `sio commit`, `sio health`, `sio graduate --check|--freeze|--to`
  (scripts/vibe.py); `tests/test_vibe.py`.
- Skills `vibe-init`, `vibe-change`, `vibe-run`, `vibe-answer`, `vibe-audit`, `vibe-status`, `vibe-graduate`,
  plus the shared `vault-query` and `vault-capture`. Agents `prototype-implementer`, `definition-auditor`,
  `specification-auditor`, `code-auditor`, `site-auditor`, plus the shared `vault-librarian` and `vault-scribe`.
- Policies `vibe-flow`, `vibe-queue`, `vibe-audit`, `graduation`; shared topics copied from SpecItOut
  2.0.0-proposal.11 (see `shared.json`).
