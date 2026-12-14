---
id: R-PLUG-016
title: Guarding commands
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 16
source: [F-PLUG-4]
constrained_by: [A-PLUG-4, M-PLUG-2]
requires: [R-PLUG-018]
reverse_engineered: true
hash: ab4ca947c0fd
---

C1: The policy guard MUST allow every call whose working directory has neither `.specitout/sdd.json` nor `.specitout/docs.json` in it or a folder above it.
C2: The policy guard MUST deny a shell command that matches a `bash` pattern of a topic not marked for the context, with `SpecItOut policy guard: this command is governed by <topics>, which this context has not loaded. Run \`sio-policy need <topics>\`, read it, then retry the command.`
C3: The policy guard MUST allow a command containing `policy need …` or `policy show …` (also `policy.py`), except a `need` whose registered topics are all marked already, which it MUST deny with `Already in this context: <topics>. Do not reload; continue with the task.`
C4: Marks MUST be kept per session and per agent, so that a subagent never inherits its parent's marks.
C5: The policy guard MUST treat the tool names `run_shell_command`, `shell` and `bash` as `Bash`, `write_file` and `write` as `Write`, `replace`, `edit` and `patch` as `Edit`, and `multiedit` as `MultiEdit`, and take the edited path from the first of `file_path`, `notebook_path`, `filePath`, `path` and `absolute_path`.
C6: `sio-policy guard (--bash CMD | --edit PATH) --session S [--agent A] [--cwd DIR]` MUST print `{"decision": "allow"|"deny", "reason": …}` and exit 0 to allow or 3 to deny; without `--bash` or `--edit` it MUST print its usage and exit 2.
C7: Through the Claude Code pre-tool hook, a denial MUST be printed as `hookSpecificOutput` with `permissionDecision` `deny` and the reason; an allowed call prints nothing.
<!-- file: TC-1.md -->
---
id: TC-1
title: Commands through the hooks
verifies: [C1, C2, C3, C4, C7]
---

`SpecItOut/tests/test_policy_guard.py`: "governed command denied until its policy loads", "allowed once
loaded", "repeated need refused (no second copy in context)", "a subagent does not inherit the parent's
policies", "ungoverned command passes", "dependency install needs the dependencies policy", "outside a
SpecItOut project the guard is silent".
<!-- file: TC-2.md -->
---
id: TC-2
title: Host-neutral guard and other hosts
verifies: [C5, C6]
---

`SpecItOut/tests/test_policy_guard.py`: "guard refuses with exit 3", "guard allows once loaded, exit 0",
"guard keeps agents apart", "qwen shell is guarded", "opencode edit of docs/ is refused", "qwen write_file of
docs/ is refused". The usage exit 2: no automated test yet.
<!-- file: prose.md -->
In VibeItOut the messages name `vio-policy`, as its copy is renamed (R-PLUG-003).
