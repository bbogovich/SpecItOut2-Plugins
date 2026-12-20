#!/usr/bin/env python3
"""Source of VibeItOut's skills: one entry per skill, written to skills/<name>/SKILL.md.

Skills are short: the rules live in policies/ (each rule once, loaded with `vio-policy need`), and every
action two skills share is a command (`vio run|commit|health|graduate` in scripts/vibe.py, and the clients
copied from ../shared). A skill names the policies its step needs, the commands, and what to report.
The vault skills come from the SIO-Vault plugin.

    python3 src/skills.py      (build_vibeitout.py runs it)
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ("Tools: `vio`, `vio-docs`, `vio-policy` and `vio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the SIO-Vault plugin "
         "(on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).")
COST = "`vio-cost mark <task> --issue <n>` first; `vio-cost record --issue <n>` last (policy `cost`)."

S = {}
# Extra front matter per skill. A forked skill starts without the conversation: its body takes its subject from $ARGUMENTS.
X = {"vibe-status": {"context": "fork", "model": "haiku", "effort": "low"}}

S["vibe-init"] = ("Use to start a new prototype with VibeItOut: one repository with code on main, the definition, design (with a UI), specification and implementation site on a docs worktree, and an issues branch.",
"""1. `vio-policy need impl-common dependencies issues-client forge`.
2. Ask only for what is missing: name, parent directory, kind (app, library, cli, service, other),
   language and platform, and a paragraph describing the product (stored verbatim as SRC-1; say so).
3. With a kind: `vio templates match --kind K [--platform P] [--language L]`.
4. Dry run: `vio init --name N --layout prototype --dir D [--impl-kind K --lang L --platform P
   --template ID] [--mockup-pack ID if named] --description "<paragraph>"`. Show the plan. It has a design tier unless the kind
   is library, cli or service; `--design yes|no` if the developer says otherwise. On confirmation, `--apply`.
5. `vio issues forge` in the new repository. `can_create` (no remote; gh or gt signed in): ask which
   forge, owner, name and visibility, then `vio issues forge --create …`, or `--decline`. `undecided`:
   ask, migrate or `--decline` (policy forge).
6. Report the repository, docs worktree and template; pass the paragraph to `vibe-change` as the first
   prompt, from inside the new repository.""")

S["vibe-change"] = ("Use for every request to build, change, fix or refactor something in a VibeItOut prototype: defines, designs, specifies and queues it as issues for the queue to build. Never writes code.",
f"""1. `vio-policy need vibe-flow definition spec-format change-control conventions cost versioning issues-client`, and
   `design-format` with a `design/` tier. {COST}
2. Classify the prompt as vibe-flow says; answer a question in conversation; ask now if ambiguous.
3. In the docs worktree, as drafts and records: define, design (a mockup or exemption per screen or dialog
   changed), then specify, as vibe-flow says; `vio-docs release --bump minor` per tier.
4. Queue: `vio-docs order <R-IDs>`, then one issue per buildable step in that order (`forge_undecided`: `vio-policy need forge`, ask):
   `vio issues create --type feature|bug --title … --body "<the prompt, verbatim> …" --spec-ref … --depends-on … --label ready`,
   then `vio issues enqueue <ids…> --action implement --plan`. On `mockups_missing`, draw or exempt the named
   screens and retry; never use `triage`.
5. `vio commit <first issue> --summary "define, design and specify: …" --docs <item folders>` (documents only).
6. Report items, versions, issues and `vio run status`.""")

S["vibe-plan"] = ("Use to turn existing documents (proposals, specs, PDFs, notes, a codebase to port) into a staged implementation plan for a VibeItOut prototype, forming a new issue queue or amending the current one.",
f"""1. `vio-policy need vibe-flow vibe-queue definition spec-format change-control issues-client cost`. {COST}
2. `vio source ingest --file F [--file F …] --title T` → `ING-n`.
3. Delegate `prototype-planner` with `ING-n`; it writes `definition/sources/ING-n.plan.md` (stages, issue
   drafts with their screens, amendments, reuse, questions). Ask its questions; revise.
4. Per stage, in order: define, design (a mockup or exemption per screen it adds) and specify its features
   as `vibe-change` step 3 does; then
   `vio issues create … --spec-ref … --depends-on … --milestone "S<k>: <name>" --priority … --label ready`.
   Existing code that differs stands. Amend open issues with `vio issues edit` plus a reason comment; never rewrite
   a body or close one.
5. `vio issues enqueue <ids…> --action implement --plan` in stage order; `vio commit <first issue> --summary "plan ING-n"`.
6. Report stages, issues, amendments, `vio run status`.""")

S["vibe-run"] = ("Use to build a VibeItOut prototype's queue, or one issue: plays the queue, giving each ready issue to a fresh prototype-implementer, until it is empty, paused or stopped.",
"""1. `vio-policy need vibe-queue issues-client`.
2. `vio run play`. If it says to resume, `vio issues resume --project .` and recover the held issue as
   vibe-queue says.
3. Loop: `vio run next` names the next issue whose dependencies are done, or why there is none
   (paused, stopped, empty, blocked). Delegate `prototype-implementer` with the issue number and the run
   id; its model: policy vibe-queue (`sonnet` for a refactor, only when no override is listed); read its result line. A failed issue stays failed; `vio run next` moves on.
4. When it returns no issue, stop the loop. On `held_by_health`, report the held features and suggest
   `vibe-audit` or a refactor; pass `--allow-red` only when the developer asked for it. If `vio health`
   reports `audit_due`, suggest `vibe-audit`.
5. Report the issues done, failed and waiting on a question.""")

S["vibe-answer"] = ("Use when a VibeItOut prototype has questions waiting (issues at needs-clarification) or the developer answers one: records the answer and re-queues the issue.",
"""1. `vio-policy need vibe-queue issues-client`.
2. `vio issues list --project . --label needs-clarification`; for each, show the question and its options
   (`vio issues comments <id>`), most blocking first.
3. Record the developer's answer as a comment (actor `human:<alias>` when they dictate it), label it
   `feedback-provided`, then `ready`, and `vio issues enqueue <id> --action implement --plan`.
4. When the answer changes what a feature or requirement says, run `vibe-change` with it instead.
5. Report what was re-queued and what still waits.""")

S["vibe-audit"] = ("Use when `vio health` reports audit_due, before graduation, or on request: runs the auditors and queues refactors.",
f"""1. `vio-policy need vibe-flow vibe-audit cost`. {COST} The code is the truth: the audit brings the
   documents in line with it.
2. `vio health`; keep its JSON. File one audit issue (`feature`, label `refactor`, an A- spec-ref); every
   auditor gets its number.
3. Delegate with the JSON and that number: `code-auditor` (reads only) alongside the rest; the others
   one after another: `definition-auditor`, `design-auditor` (only when the docs worktree has `design/`),
   `specification-auditor`, `site-auditor`. Each commits with `vio commit … --docs <its paths>`.
4. Close the audit issue. `vio-docs suspects` should be empty; `vio health --mark-audit`.
5. Answer the auditors' questions yourself where the code or the documents settle them. Report per
   auditor: fixed, queued (refactor and bug issues), and only the product-intent questions for the developer.""")

S["vibe-status"] = ("Use when the developer asks how a VibeItOut prototype stands: queue, run state, questions, health, versions, and what changed since they last looked.",
"""`$ARGUMENTS`: the versions last seen (empty: none). You start without the conversation; report compactly.
1. `vio run status` — run state, queue counts, questions, versions, issues since the last audit.
2. `vio health` — status and advice.
3. Since the developer last looked (the versions they name, or the last `vio run status` they saw):
   `vio-docs changes <from> <to> --tier definition`, `--tier design` (when there is one) and
   `--tier specification` in the docs worktree.
4. Report in five lines or fewer: state, queue, questions waiting, health, what changed.""")

S["vibe-graduate"] = ("Use when the developer decides a VibeItOut prototype is ready to become a product: checks readiness, freezes it and initializes the SpecItOut repositories for the rebuild.",
f"""1. `vio-policy need graduation cost vibe-queue`. {COST}
2. The decision is the developer's: confirm it, then record it as the graduation policy says.
3. `vio graduate --check`; show the failing points. For each, the developer fixes it (`vibe-change`,
   `vibe-audit`) or accepts it as a known gap.
4. `vio run stop`; `vio graduate --freeze`, then `--apply`.
5. Ask for the directory, product name and layout; `vio graduate --to D --name N --layout
   federated|consolidated|standalone` (standalone: a product small enough to keep every tier with the code); on confirmation, `--apply`.
6. Report the repositories and the next step in the new SpecItOut project.""")



def _agents() -> list:
    import json as _j
    names = []
    for f in (Path(__file__).resolve().parent / "agents" / "registry.json",):
        if f.exists():
            names += [a["name"] for a in _j.loads(f.read_text())["agents"]]
    return names + ["vault-librarian", "vault-scribe"]   # SIO-Vault's agents, delegated by name

def render() -> dict:
    """skills/<name>/SKILL.md text per skill."""
    out = {}
    for name, (desc, body) in S.items():
        uses = [ag for ag in _agents() if re.search(rf"`{re.escape(ag)}`", body)]
        models = (f"\n\nAgents: start {', '.join(f'`{ag}`' for ag in uses)} pass the `model` the session start lists "
                  "as that agent's override, else none.") if uses else ""
        extra = "".join(f"{k}: {v}\n" for k, v in X.get(name, {}).items())
        out[name] = f"---\nname: {name}\ndescription: {desc}\n{extra}---\n\n# {name}\n\n{body}{models}\n\n{TOOLS}\n"
    return out


def main() -> None:
    skills = S
    for name, text in render().items():
        d = ROOT / "skills" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(text)
    for d in (ROOT / "skills").iterdir():
        if d.is_dir() and d.name not in skills:
            raise SystemExit(f"skills/{d.name} is not in src/skills.py")
    print(f"{len(skills)} skills")


if __name__ == "__main__":
    main()
