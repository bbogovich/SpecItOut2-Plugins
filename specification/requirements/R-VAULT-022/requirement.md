---
id: R-VAULT-022
title: "Projects: inventory, scope, inference and backfill"
status: active
version: 0.10.10
rev: 3
page: VAULT.1
slot: reqs
order: 22
source: [F-VAULT-7]
constrained_by: [A-VAULT-2, A-VAULT-4]
reverse_engineered: true
hash: 6e6919742a62
---

C1: The indexer MUST take a note's projects, as slugs, from its `projects:` list, else its legacy `project:` value, else the folder it is filed under (`<projectsDir>/<X>/…` or `<memoryDir>/<x>/…`), and store them in the `projects` table and in `nodes.projects`.
C2: The project inventory MUST be the table `| id | name | aliases | description |` in `<projectsDir>/projects.md` (default `Projects/projects.md`), whose ids, names and aliases each resolve to the id.
C3: The working directory's project MUST be found by walking up from `CLAUDE_PROJECT_DIR` (or the current directory) toward the home folder, matching at each folder its `.specitout/sdd.json` project name and the folder name, each with and without a `-Specification`, `-Definition` or `-Prototype` suffix, against the inventory; a repository folder that matches nothing MUST be reported as unmatched.
C4: `sio-vault projects` MUST list the inventory with each project's note count, the ids notes carry that it does not define (`unregistered`), and a hint when the inventory is missing or incomplete.
C5: `sio-vault projects backfill [--out FILE]` MUST write no note and return, for every note whose `projects:` would change, the proposed ids and the reasons (writing the plan to `FILE` when given).
C6: `sio-vault projects backfill --apply FILE` MUST write `projects:` from the reviewed plan, drop the legacy `project:` unless an entry sets `dropLegacy` false, skip missing, read-only, unchanged and front-matter-less notes with the reason, and re-index what it wrote.
C7: `sio-vault doctor` MUST count and sample the inbox notes without a project.
C8: An index from before the `projects` column MUST have its projects derived once from the stored `project` value and folder, so unchanged notes need no re-index.
C9: The inventory MAY name, for a project, `predecessor` and `related` project ids (columns of its table, read by the header's names); `--project <id>` MUST then also keep seeds from those projects (one step, not their own predecessors or related projects), list the named projects in `scope.projects` and those followed in `scope.projects_followed`, and `--project-strict` MUST scope to the named projects alone.
C10: `sio-vault doctor` MUST report each project id that notes carry and the inventory does not define (`unregistered_projects`), with its note count and up to three sample paths.
C11: Without a `projects:` or legacy `project:` value, the indexer MUST take as projects the note's tags that are inventory ids, followed by the folder's project.
C12: `sio-vault keywords backfill [--out FILE]` MUST write no note and return, for every note under the inbox without keywords or without projects, the proposed keywords (from its projects' most used keywords and its link targets' keywords) and projects (from its link targets), with the reasons.
C13: `sio-vault keywords backfill --apply FILE` MUST write only the reviewed plan's entries, skip missing, read-only and changed notes with a reason each, and re-index the notes it wrote.
