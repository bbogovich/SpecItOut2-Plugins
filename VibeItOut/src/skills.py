#!/usr/bin/env python3
"""Source of VibeItOut's skills: one entry per skill, written to skills/<name>/SKILL.md.

Skills are short: the rules live in policies/ (each rule once, loaded with `sio-policy need`), and every
action two skills share is a command (`sio run|commit|health|graduate` in scripts/vibe.py, and the clients
copied from ../shared). A skill names the policies its step needs, the commands, and what to report.
The vault skills come from the SIO-Vault plugin.

    python3 src/skills.py      (build_vibeitout.py runs it)
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ("Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the SIO-Vault plugin "
         "(on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).")
COST = "`sio-cost mark <task> --issue <n>` first; `sio-cost record --issue <n>` last (policy `delegation`)."

S = {}

S["vibe-init"] = ("Use to start a new prototype with VibeItOut: one repository with code on main, the definition, design (with a UI), specification and implementation site on a docs worktree, and an issues branch.",
"""1. `sio-policy need impl-common dependencies`.
2. Ask only for what is missing: name, parent directory, kind (app, library, cli, service, other),
   language and platform, and a paragraph describing the product. Say that the paragraph is stored
   verbatim in the repository (SRC-1).
3. With a kind: `sio templates match --kind K [--platform P] [--language L]`.
4. Dry run: `sio init --name N --layout prototype --dir D [--impl-kind K --lang L --platform P
   --template ID] --description "<paragraph>"`. Show the plan, including whether it has a design tier:
   yes unless the kind is library, cli or service; `--design yes|no` when the developer says otherwise
   (a CLI with a full-screen interface, an app driven only by another program). On confirmation, rerun
   with `--apply`.
5. Report the repository, the docs worktree and the template, then pass the paragraph to `vibe-change`
   as the first prompt, from inside the new repository.""")

S["vibe-change"] = ("Use for every request to build, change, fix or refactor something in a VibeItOut prototype: defines, designs, specifies and queues it as issues for the queue to build. Never writes code.",
f"""1. `sio-policy need vibe-flow definition spec-format change-control conventions delegation`, and
   `design-format` when the docs worktree has `design/`. {COST}
2. Classify the prompt as vibe-flow says; answer a question in conversation; ask now if ambiguous.
3. In the docs worktree, as drafts and records: define, design (with `design/`), then specify, as
   vibe-flow says; `sio-docs release --bump minor` per tier changed.
4. Queue: `sio-docs order <R-IDs>`, then one issue per buildable step in that order:
   `sio issues create --type feature|bug --title … --body "<the prompt, verbatim> …" --spec-ref … --depends-on …`,
   `sio issues label <id> --set ready`, and `sio issues enqueue <ids…> --action implement --plan`.
5. `sio commit <first issue> --summary "define, design and specify: …"` (documents only).
6. Report the items, versions and issues, and `sio run status`.""")

S["vibe-plan"] = ("Use to turn existing documents (proposals, specs, PDFs, notes, a codebase to port) into a staged implementation plan for a VibeItOut prototype, forming a new issue queue or amending the current one.",
f"""1. `sio-policy need vibe-flow vibe-queue definition spec-format change-control issues-client delegation`. {COST}
2. `sio source ingest --file F [--file F …] --title T` → `ING-n`.
3. Delegate `prototype-planner` with `ING-n`; it writes `definition/sources/ING-n.plan.md` (stages, issue
   drafts, amendments, reuse, questions). Ask its questions; revise until the developer confirms.
4. Per stage, in order: define, design and specify its features as `vibe-change` step 3 does; then
   `sio issues create … --spec-ref … --depends-on … --milestone "S<k>: <name>" --priority …` and
   `sio issues label <id> --set ready`. Amend open issues with `sio issues edit` plus a reason comment; never rewrite
   a body or close one.
5. `sio issues enqueue <ids…> --action implement --plan` in stage order; `sio commit <first issue> --summary "plan ING-n"`.
6. Report stages, issues, amendments and `sio run status`.""")

S["vibe-run"] = ("Use to build a VibeItOut prototype's queue, or one issue: plays the queue, giving each ready issue to a fresh prototype-implementer, until it is empty, paused or stopped.",
"""1. `sio-policy need vibe-queue issues-client`.
2. `sio run play`. If it says to resume, `sio issues resume --project .` and recover the held issue as
   vibe-queue says.
3. Loop: `sio run next` names the next issue whose dependencies are done, or why there is none
   (paused, stopped, empty, blocked). Delegate `prototype-implementer` with the issue number and the run
   id; read its result line. A failed issue stays failed; `sio run next` moves on.
4. When it returns no issue, stop the loop. If `sio health` is amber or red, or an audit is due,
   suggest `vibe-audit`.
5. Report the issues done, failed and waiting on a question.""")

S["vibe-answer"] = ("Use when a VibeItOut prototype has questions waiting (issues at needs-clarification) or the developer answers one: records the answer and re-queues the issue.",
"""1. `sio-policy need vibe-queue issues-client`.
2. `sio issues list --project . --label needs-clarification`; for each, show the question and its options
   (`sio issues comments <id>`), most blocking first.
3. Record the developer's answer as a comment (actor `human:<alias>` when they dictate it), label it
   `feedback-provided`, then `ready`, and `sio issues enqueue <id> --action implement --plan`.
4. When the answer changes what a feature or requirement says, run `vibe-change` with it instead.
5. Report what was re-queued and what still waits.""")

S["vibe-audit"] = ("Use when a VibeItOut prototype's audit is due, its health is amber or red, before graduation, or on request: runs the auditors and queues refactors.",
f"""1. `sio-policy need vibe-audit delegation`. {COST}
2. `sio health`; keep its JSON for the auditors.
3. Delegate in parallel, each with the health JSON: `definition-auditor`, `design-auditor` (only when
   the docs worktree has `design/`), `specification-auditor`, `code-auditor`, `site-auditor`. Each commits its own fixes with `sio commit` and files issues.
4. `sio health --mark-audit`.
5. Report per auditor: fixed, queued (refactor and spec-sync issues), questions for the developer.""")

S["vibe-status"] = ("Use when the developer asks how a VibeItOut prototype stands: queue, run state, questions, health, versions, and what changed since they last looked.",
"""1. `sio run status` — run state, queue counts, questions, versions, issues since the last audit.
2. `sio health` — status and advice.
3. Since the developer last looked (the versions they name, or the last `sio run status` they saw):
   `sio-docs changes <from> <to> --tier definition`, `--tier design` (when there is one) and
   `--tier specification` in the docs worktree.
4. Report in five lines or fewer: state, queue, questions waiting, health, what changed.""")

S["vibe-graduate"] = ("Use when the developer decides a VibeItOut prototype is ready to become a product: checks readiness, freezes it and initializes the SpecItOut repositories for the rebuild.",
f"""1. `sio-policy need graduation delegation`. {COST}
2. The decision is the developer's: confirm it, then record it as the graduation policy says.
3. `sio graduate --check`; show the failing points. For each, the developer fixes it (`vibe-change`,
   `vibe-audit`) or accepts it as a known gap.
4. `sio run stop`; `sio graduate --freeze`, then `--apply`.
5. Ask for the directory, product name and layout; `sio graduate --to D --name N --layout
   federated|consolidated|standalone` (standalone: a product small enough to keep every tier with the code); on confirmation, `--apply`.
6. Report the repositories and the next step in the new SpecItOut project.""")



def _agents() -> list:
    import json as _j
    names = []
    for f in (Path(__file__).resolve().parent / "agents" / "registry.json",):
        if f.exists():
            names += [a["name"] for a in _j.loads(f.read_text())["agents"]]
    return names + ["vault-librarian", "vault-scribe"]   # SIO-Vault's agents, delegated by name

def main() -> None:
    skills = S
    for name, (desc, body) in skills.items():
        d = ROOT / "skills" / name
        d.mkdir(parents=True, exist_ok=True)
        uses = [ag for ag in _agents() if re.search(rf"`{re.escape(ag)}`", body)]
        models = (f"\n\nAgents: start {', '.join(f'`{ag}`' for ag in uses)} with the model `sio-delegate model <agent>` "
                  "returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).") if uses else ""
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n\n{body}{models}\n\n{TOOLS}\n")
    for d in (ROOT / "skills").iterdir():
        if d.is_dir() and d.name not in skills:
            raise SystemExit(f"skills/{d.name} is not in src/skills.py")
    print(f"{len(skills)} skills")


if __name__ == "__main__":
    main()
