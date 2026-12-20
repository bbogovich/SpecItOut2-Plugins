#!/usr/bin/env python3
"""Source of the plugin's skills: one entry per skill, written to skills/<name>/SKILL.md.

Skills are short by design. The rules live in policies/ (loaded on demand by `sio-policy need`),
and every action two skills share is a script (scripts/lifecycle.py, lib/sio_docs.py, bin/*). A skill says
which policies its step needs, which commands to run, and what to hand back.

    python3 src/skills.py      (build_plugin.py runs it)
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ("Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the SIO-Vault plugin "
         "(on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).")

COST = "Record cost (`sio-cost mark` / `sio-cost record`, policy `cost`)."

S = {}

S["specitout-setup"] = ("Use when installing, enabling, configuring or checking SpecItOut — `~/.claude/specitout.json` (delegation, models, pricing), a host's setup (its context block, Qwen Code and OpenCode only) — or when its skills, agents or commands seem missing.",
"""1. `sio-policy need setup`.
2. `${CLAUDE_PLUGIN_ROOT}/scripts/check_setup.sh --host <claude|qwen|opencode> [project]` and
   `sio config check`. Report each problem with the exact command that fixes it.
3. To enable SpecItOut in this project only: `claude plugin enable specitout@specitout-plugins --scope project`.
4. A configuration change the developer asks for: `sio config show`, then
   `sio config set delegation.<function> '{"harness": …, "model": …}'` (or `null`), or
   `sio config set models.<agent> '"sonnet"'` (an alias, or `null` for the agent's default), or
   `sio config set pricing.<model> '{"input": …, "output": …, "cache_read": …, "cache_write": …}'`;
   show the dry run, then `--apply`. An absent delegation takes its default; `sio-delegate list` confirms both.
5. Run `check_setup.sh --repair` only when the developer asks.""")

S["sdd-init"] = ("Use when starting a new product or bringing a repository under SpecItOut: places the definition, design, specification and implementation (federated, consolidated or standalone), interviews for the implementation, and creates them.",
"""1. `sio-policy need lifecycle docs-sites impl-common dependencies issues-client forge`. A prototype is VibeItOut's
   (`vibe-init`); a production project built from one starts with `vibe-graduate` there.
2. Ask for a brief first (a description or design brief: what, for whom, its main flows). Interview for
   what is missing (or delegate to `project-initializer`): name, parent directory, layout (lifecycle
   policy: a named one, `custom --group …`, or `--design-repo` to join a shared design), whether it has a
   UI, existing repositories, then the implementation questions `impl-common` lists.
3. `sio templates match --kind K --platform P [--framework F] [--language L]`; `sio templates show <id>`.
4. Dry run `sio init --name N --layout L --dir D --impl-kind K --lang L --platform P[,P] [--framework F]
   --targets T[,T] [--deps a,b] [--template ID] [--design yes|no] [--mockup-pack ID] [--brief F]`; show the plan
   (a design tier names the `base` mockup pack unless the developer names one: `--mockup-pack`); on
   confirmation, `--apply`.
5. `sio-docs check` in each repository. A brief: `sdd-ingest` on the batch init made.
6. In each repository: `sio issues forge`. `can_create` (no remote; gh or gt signed in): ask which forge,
   owner, name and visibility, then `sio issues forge --create …`, or `--decline`. `undecided`: ask,
   `sio issues migrate --apply` or `--decline` (issues-client policy). Capture the layout (`vault-capture`).""")

S["sdd-issue-create"] = ("Use when the developer wants to file an issue in a SpecItOut project of any kind. Asks for the type first, then title, description and what that type must cite; files it as the developer.",
"""1. `sio-policy need issues-client lifecycle`.
2. `sio env` for the project's kinds; offer only the issue types valid there (lifecycle policy). If
   create refuses with `forge_undecided`, ask the developer as the issues-client policy says, then retry.
3. Ask for type, title, description, and its citations (`--spec-ref` in the citation grammar).
4. `sio issues create --project <p> --actor human:<alias> --type … --title … --body … [--spec-ref …]`.
5. Report the new issue's number and label. Filing only: never draft wording.""")

S["sdd-review-issues"] = ("Use when the developer asks to review a project's issues — listed ids or all at triage, under-review or feedback-provided — or what to work on next. Plans the queue, then reviews each issue in order.",
"""1. `sio-policy need issues-client lifecycle agent-contract forge delegation`.
2. `sio issues sync --project <p>`; `sio plan` (waves, cycles, `next`). Asked only what is next: report
   `next` with its wave and stop. More than a handful open: delegate ordering to `queue-analyst`.
3. Collect the open issues at `triage`, `feedback-provided` or `under-review`. Queue one review run: `sio issues enqueue <ids…> --action review` and note the run id.
4. If `sio-delegate which triage` names a delegate, it takes the first pass (duplicates, missing
   information). For each issue in queue order: `sio issues start <id> --run <run>`; delegate
   `issue-reviewer` with the id and run (it triages every type and diagnoses bugs). Model: when
   no override is listed and the issue is not a bug, start it on `sonnet`; a listed override wins;
   `sio issues finish <id> --run <run> --result done --outcome <label>`.
5. Report each issue's label and the reviewer's one-line summary; bugs above the code continue in `sdd-correct`.""")

S["sdd-define"] = ("Use when a feature, change request or persona must be drafted in a definition project, or source documents ingested: brief to feature with acceptance criteria and use cases, for the Product Owner to approve.",
f"""1. `sio-policy need definition change-control issues-client cost`.
2. Documents to ingest go through `sdd-ingest` first; each accepted feature or change request continues here.
3. With a design tier, delegate `ux-designer` for the goal-level use cases (clarification with the
   stakeholders); then `definition-author` with the issue number: it records the request as a source, drafts
   the criteria from the use cases' outcomes, records the change, and comments open questions.
4. Delegate `definition-reviewer` with the issue; on a failure, back to `definition-author` once.
5. Set the issue `ready` and report; the PO approves.
6. {COST}""")

S["sdd-ingest"] = ("Use when documents — Markdown, PDF, Word, PowerPoint, Excel, Pages, Keynote, Numbers, screenshots, SVG — must populate or change a definition or a design: a new feature's brief, a design brief with UI, stakeholder notes.",
f"""1. `sio-policy need definition design-format issues-client cost`.
2. One issue holds the batch: the new feature (`sio issues create --type feature`, or `change-request` in a
   standalone project), or the existing issue.
3. `sio source ingest --file F… --title T --issue <n> [--tier design]` (`--convert` for Apple files).
4. Delegate `ingest-analyst` with the batch: definition candidates, and design candidates mapped to the
   existing design items they would change (`sio-docs locate`).
5. The sitting: the PO decides definition candidates, the designer design ones. Accepted: `sdd-define`; new
   design items: `sdd-design`; a change to an existing design item: a `design` issue in the design tier's
   project citing the item, for the designer to approve first.
6. Report the decisions on the batch's issue. {COST}""")

S["sdd-design-triage"] = ("Use when a design issue or a UI bug report is loose — a description, an annotated screenshot — and must be mapped onto the design items it is about, with a revision proposed for the designer.",
f"""1. `sio-policy need design-format issues-client cost lifecycle`.
2. `sio issues show <n>`; read every attached screenshot.
3. Delegate `design-triager` with the issue: it locates the items (`sio-docs locate`), and comments the
   mapping (item, clauses, confidence), a proposed revision (clause changes, before and after as
   `mockitdown` blocks) and its questions.
4. The designer confirms or corrects the mapping on the issue; then `sdd-design` drafts the revision.
   A bug whose fault is the design is filed there first (`sio correct file --layer design`).
5. {COST}""")

S["sdd-design"] = ("Use when a feature needs its use cases, flows, screens or components designed, a design item revised, or design drafts made in MockItOut adopted, in the project holding the design tier.",
f"""1. `sio-policy need design-format change-control issues-client cost`.
2. Drafts made in MockItOut: `sio change drafts`, then `sio change start <issue> <IDs…>` adopts them
   (kept as they are). Otherwise delegate `ux-designer` with the issue number (a handed-off `design` issue
   lists its suspect items; a `design-request` goes through `sdd-design-triage` first). A suspect needing
   no change: `sio-docs repin <ID>`, reason on the issue.
3. Each screen or dialog the change adds or changes has a mockup in the tier's pack (`sio-docs mockups`) or
   `mockup: none — <reason>`; `sio-docs check` passes before the design is recorded. A tier with many
   screens still lacking both is migrated as `design-format` says, not item by item.
4. Delegate `ux-reviewer` (one revision round on failure), then `verdict-drafter` for the feasibility
   verdict, including architectural impact (none · local · global).
5. Set the issue `ready` and report; the Architect's verdict and the PO decide.
6. {COST}""")

S["sdd-adopt-prototype"] = ("Use in a project graduated from a VibeItOut prototype (`graduated_from` in its manifest) to analyse the frozen prototype and plan the production rebuild: evidence, candidates, architecture first, then features, design and requirements citing `Proto:ID@version`.",
f"""1. `sio-policy need adoption review-policy definition issues-client cost`.
2. `sio proto status`; fix what it reports missing. File one `spike` issue, "Adopt prototype <name>", and
   one `clarification` issue per known gap it lists.
3. Delegate `prototype-analyst` with the spike: it reads `sio proto evidence` and the prototype at its tags,
   and comments the candidates (architecture decisions, features, design, requirements, drops).
4. The owner's sitting: accept, merge or drop each candidate; each drop or merge, with its reason, is a
   comment on the spike.
5. Architecture first (`sdd-architect`), then features (`sdd-define`), design (`sdd-design`) and requirements
   (`sdd-specify`), each citing `source: [Proto:ID@version]` or `[new]`; kept prototype test cases become
   characterization tests (`sdd-test-plan`).
6. `sio proto coverage` in each repository after each sitting; close the spike when nothing is left to adopt.
7. {COST}""")

S["sdd-architect"] = ("Use when a feature change has local or global architectural impact, an `architecture` issue exists, elements, entities, decisions or views change, or drafts made in ArchItOut must be adopted.",
f"""1. `sio-policy need architecture change-control issues-client cost`.
2. Drafts made in ArchItOut: `sio change drafts`, then `sio change start <issue> <IDs…>` adopts them.
   Otherwise delegate `architecture-author` with the issue number: it drafts, promotes where a second
   requirement needs an item, records, and comments the impact.
3. Delegate `architecture-reviewer`; one revision round on failure.
4. `sio-docs suspects` lists requirements to revisit; set the issue `ready` and report.
5. {COST}""")

S["sdd-specify"] = ("Use when a new requirement must be drafted in a specification project — from intake, a requirement issue, or behaviour the specification does not cover yet. New requirements only; changes are sdd-revise.",
f"""1. `sio-policy need spec-format change-control issues-client cost`.
2. Delegate `spec-author` with the issue number: clauses, prose, test cases, placement.
3. Delegate `spec-reviewer` (independent; also checks clauses and prose agree); one revision round.
4. New items need no change record (they are drafts until released). Set the issue `ready`.
5. {COST}""")

S["sdd-revise"] = ("Use on a revision, correction or clarification issue in a specification or definition project, to draft the changed wording of each item it cites, with its impact, for a person to approve.",
f"""1. `sio-policy need change-control spec-format conventions issues-client cost`.
2. `sio context <issue>` and `sio-docs lens <ID>` for each cited item; `sio-docs suspects` for what cites them.
3. `sio change start <issue> <IDs…>`; edit each draft — clauses and prose together, labels kept.
4. Comment the impact: items citing the changed ones, and downstream projects that will receive intake.
5. `sio change record <issue> --kind <revision|correction|clarification> --summary …`, then
   `sio change validate`; then delegate the reviewer of the tier — `definition-reviewer` for a definition item,
   `ux-reviewer` for a design item, `spec-reviewer` for a specification item; set `ready`.
6. {COST}""")

S["sdd-apply"] = ("Use when a definition or specification change issue is approved and must be released: records released, version bumped, site rebuilt and checked, branch merged, issue closed.",
f"""1. `sio-policy need change-control versioning review-policy cost`.
2. Confirm the issue carries `approved` (or the review preset makes the gate automatic); otherwise stop.
3. `sio change validate` must report `ok`.
4. `sio change apply <issue> --bump <patch|minor> --summary "<what changed, citing the issue>"`
   (major only on the developer's direction).
5. Then run `sdd-handoff`, then `sdd-capture`.
6. {COST}""")

S["sdd-handoff"] = ("Use after a definition, design or specification release, to push the changed items to the downstream project as stamped intake issues.",
"""1. `sio-policy need versioning issues-client lifecycle`.
2. `sio handoff --to <downstream> --from <last handed-off version> [--tier T]` — review the dry run. A
   definition release goes to the project holding the design tier first (design issues, and requirement
   issues depending on them when the specification is there too), then to a separate specification.
3. `--file` to create the issues. Report the issue numbers.""")

S["sdd-reconcile"] = ("Use in an implementation or specification project when its upstream has moved: an issue at spec-drift, a spec-sync, a pin to advance, a bug waiting on an upstream correction, or suspected divergence.",
f"""1. `sio-policy need versioning issues-client conventions lifecycle cost`.
2. `sio reconcile` — what moved upstream since the pin, as clause operations per item (dry run).
3. For each item: already satisfied (comment the evidence; set `in-review` for the developer's
   sign-off), needs work (`--file` creates spec-sync issues), or the upstream is wrong (file a
   correction upstream). Labels and comments only.
4. `sio correct status --release`: bugs at `spec-gap` whose correction is approved return to `diagnosed`.
5. Move the pin only when every item is accounted for: edit `specVersion`/`upstream.<name>.pin` in one
   commit (`conventions`).
6. {COST}""")

S["sdd-decompose"] = ("Use when an approved requirement or feature change is to be built: cuts it into implementation issues, one per coherent slice, citing the clauses each implements.",
"""1. `sio-policy need issues-client conventions change-control lifecycle`.
2. `sio context <issue>`; `sio-docs lens <R-ID>` for each requirement.
3. Create the branch `work/<item>` from `main` (`conventions`).
4. One issue per slice: `sio issues create --type feature --spec-ref <R-ID.Cn>… --spec-version <v> --depends-on …`,
   at `ready`. Every `C` and `V` clause lands in exactly one issue.
5. Delegate `queue-analyst` to order them; report the work list from `sio plan`.""")

S["sdd-implement"] = ("Use to build one ready implementation issue, or a diagnosed bug: tests from the specification first, then code, edge tests, docs and the ledger.",
f"""1. `sio-policy need issues-client docs-sites cost delegation`.
2. Queue the run: `sio issues enqueue <id> --action implement`; note the run id.
3. Delegate `implementer` with the issue id and run id. It holds the entry, records the ledger,
   builds on `issue/<id>` red → green → expand, updates the site pages and finishes the entry.
   If `sio-delegate which docs-page` answers `external`, tell the implementer to draft pages there; otherwise it writes them itself (it cannot start agents).
4. A `failed` result with an ambiguity comment (`issues-client`): stop and report it.
5. {COST}""")

S["sdd-verify"] = ("Use when implemented work must be checked against its requirements before a person signs it off, and to merge it once they have.",
"""1. `sio-policy need test-first review-policy issues-client docs-sites conventions`.
2. `sio context <id>`; run the tests; confirm every cited clause has a passing test and that the
   `docs-sites` conditions for `verified` hold.
3. Delegate `challenger` with the issue id (it never sees the implementer's session).
4. Comment the result with a sources block; set `in-review`. Stop for the person's decision.
5. After a person applies `approved`: merge `issue/<id>` into `work/<item>` (`conventions`), set
   `verified`, then `sdd-capture`.""")

S["sdd-review"] = ("Use when the code review queue has a work item ready: assembles the review pack (change map, cited requirements, knowledge pack, checklist) for the reviewer.",
"""1. `sio-policy need review-policy agent-contract conventions`.
2. Delegate `review-packer` with the work item; it compares `work/<item>` with `main` and gathers the
   challenger's reports.
3. Present the pack; the reviewer decides. On acceptance, merge `work/<item>` into `main`.""")

S["sdd-test-plan"] = ("Use when the last issue of a work item has merged, or test results or the Product Owner's acceptance must be recorded: verification and acceptance items created, run, decided and accepted.",
f"""1. `sio-policy need test-first issues-client cost`.
2. Delegate `test-planner` with the work item: it files the verification issue (type `test`) and adds
   the items with `sio items add`.
3. Delegate `tester` with the work item: it runs each item, records observations with
   `sio items result`, and files a bug for each failure (`--bug`); bugs continue in `sdd-correct`.
4. Report `sio items status --work-item <W>`. QA and the PO decide each item: record their word as
   `SPECITOUT_ACTOR=human:<alias> sio items result <V-n.k> --outcome pass|fail|skip`, never your own.
5. When every acceptance item has passed, the PO accepts:
   `SPECITOUT_ACTOR=human:<po> sio items accept --work-item <W>`.
6. {COST}""")

S["sdd-correct"] = ("Use when a bug is reported or a verification or acceptance item fails: diagnosis, routing to the layer at fault, the upstream correction, and the fix with its regression item.",
f"""1. `sio-policy need lifecycle issues-client test-first cost`.
2. Delegate `issue-reviewer` with the bug: it reproduces it, names the layer at fault and records spec
   references. Code → `diagnosed`. Above the code it runs `sio correct file <bug> --layer <layer>`,
   which files the correction upstream and holds the bug at `spec-gap`.
3. Upstream, in that project: `sdd-revise` (specification), `sdd-architect` (architecture),
   `sdd-design` or `sdd-define` (design, definition); then `sdd-apply` and `sdd-handoff`.
4. Here: `sio correct status --release`; a bug back at `diagnosed` goes to `sdd-implement` (failing
   test first). It is verified only after its correction is applied.
5. A failed item gets its regression item: `sio items add … --replaces <V-n.k>`; QA decides it.
6. `sdd-capture` (a trouble note for every diagnosed bug). {COST}""")

S["sdd-capture"] = ("Use right after an issue reaches verified, at the end of a batch or a release, or when asked to wrap up: vault capture, daily log, deferred follow-ups.",
"""1. `sio-policy need issues-client` (the vault policies are in context from SIO-Vault).
2. Capture what the work taught and log the outcomes, abandoned approaches included (`vault-capture`).
3. File deferred follow-ups as issues.
4. Leave the issue open — closing is the developer's sign-off (`issues-client`).""")

S["sdd-deliver"] = ("Use when a release is to be cut or shipped: candidate and readiness report, release notes, the Product Owner's go/no-go, the permanent record, tag, published sites and post-release capture.",
f"""1. `sio-policy need release versioning docs-sites review-policy cost delegation`.
2. `sio release check`; report each failing check and fix it (reconcile, test, publish) before notes.
3. `sio-delegate which changelog`: a delegate drafts the notes; otherwise delegate `release-scribe`
   with the candidate. The notes go to a file, for the PO.
4. Present the readiness report and the notes; the PO decides go/no-go.
5. After go: `sio release record <version> --notes-file <F> --go-by human:<po> --tag`; commit the
   site; `git push origin v<version>`; `publish-pages` for every site that moved.
6. `sdd-capture` (the release in the daily log). {COST}""")

# Extra front matter per skill. A forked skill starts without the conversation: its body takes its subject from $ARGUMENTS.
FORK = {"context": "fork", "model": "haiku", "effort": "low"}
X = {"sdd-trace": FORK, "sdd-build": FORK}

S["sdd-trace"] = ("Use to answer where an ID comes from or goes to, what changed between versions, which items are suspect, where coverage has gaps, or what requirements cost.",
"""Your subject is `$ARGUMENTS`: an ID, two versions, or a question. You start without the conversation; report compactly.
1. `sio-policy need conventions`.
2. `sio-docs lens <ID>` (stands on, realized by, owns) · `sio-docs show <ID> --history` · `sio-docs changes <from> <to>`
   · `sio-docs suspects` · `sio-vault context "<ID>" --keyword <project>` for the knowledge around it.
3. Coverage: `sio coverage --gaps [--area A]` — untested clauses, requirements with no test, not
   implemented, outdated, issues with no spec reference.
4. Cost: `sio-cost report --by requirement|issue|task|model`; `sio coverage --by-cost 10` puts tokens
   beside change count and ledger status. Costly with many changes points at the requirement (unclear,
   unstable); with few, at the code. Propose a revision or refactor as an issue; never decide it.
5. Answer with IDs and versions; no prose summaries of what the items already say.""")

S["sdd-research"] = ("Use for a research spike in a definition or domain project: one question, answered by a context page with sources and open questions.",
"""1. `sio-policy need agent-contract issues-client`.
2. Delegate `researcher` with the spike issue: vault and specification first, then the web.
3. The result is an uncommitted context page; the developer's save is the decision. Comment the citation on
   each originating issue.""")

S["sdd-issue-sync"] = ("Use when a forge-backed project has sync conflicts, refused changes, writes stuck pending, or the developer asks to sync issues with the forge.",
"""1. `sio-policy need issues-client forge`.
2. `sio issues sync --project <p>`; read the report.
3. Delegate conflicts needing judgement to `issue-sync-resolver`; a body or `approved` conflict goes to
   the developer.""")

S["sdd-build"] = ("Use after any change to a definition or specification tree, before committing, or when asked to build, preview or check the site. Compiles Tier A into the site tree (mkdocs.yml, built with Zensical) and verifies it.",
"""Your subject is `$ARGUMENTS`: the tier or project to build (empty: this project's trees). You start without the conversation; report compactly.
1. `sio-docs build` — regenerates `docs/`, `mkdocs.yml` and `primer/map.md`.
2. `sio-docs check` — replay, hashes, slots, references, navigation, freshness. A failure is real: never edit
   `CR-*.md`, `base.md` or `docs/` to make it pass.
3. Optional: `zensical build` (or `mkdocs build --strict` for a site kept on MkDocs). A past version: `sio-docs build --at <v> --out <dir>`.""")

S["publish-pages"] = ("Use when asked to publish or refresh a project's documentation site, or after documentation changes have landed and the published site should catch up.",
"""1. `sio-policy need docs-sites`.
2. `sio-docs build && sio-docs check` for a definition or specification; the implementation site is built from its `docs` branch.
3. From the project directory: `${CLAUDE_PLUGIN_ROOT}/scripts/publish_pages.sh --if-changed` builds the site and
   pushes the HTML to the forge's pages branch (`gh-pages` on GitHub, `pages` otherwise). Report the URL.""")

AGENTS = [a["name"] for a in json.loads((ROOT / "src" / "agents" / "registry.json").read_text())["agents"]]


def render() -> dict:
    """skills/<name>/SKILL.md text per skill."""
    out = {}
    for name, (desc, body) in S.items():
        uses = [ag for ag in AGENTS if re.search(rf"`{re.escape(ag)}`", body)]
        models = (f"\n\nAgents: start {', '.join(f'`{ag}`' for ag in uses)} pass the `model` the session start lists "
                  "as that agent's override, else none.") if uses else ""
        extra = "".join(f"{k}: {v}\n" for k, v in X.get(name, {}).items())
        out[name] = f"---\nname: {name}\ndescription: {desc}\n{extra}---\n\n# {name}\n\n{body}{models}\n\n{TOOLS}\n"
    return out


def main() -> None:
    for name, text in render().items():
        d = ROOT / "skills" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(text)
    keep = set(S)
    for d in (ROOT / "skills").iterdir():
        if d.is_dir() and d.name not in keep:
            raise SystemExit(f"skills/{d.name} is not in src/skills.py")
    print(f"{len(S)} skills")


if __name__ == "__main__":
    main()
