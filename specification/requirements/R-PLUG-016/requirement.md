---
id: R-PLUG-016
title: Guarding commands
status: active
version: 0.5.1
rev: 2
page: PLUG.1
slot: reqs
order: 16
source: [F-PLUG-4, SRC-21]
constrained_by: [A-PLUG-4, M-PLUG-2]
requires: [R-PLUG-018]
reverse_engineered: true
hash: 5cd7219434ce
---

C1: The policy guard MUST allow every call whose working directory has neither `.specitout/sdd.json` nor `.specitout/docs.json` in it or a folder above it.
C2: The policy guard MUST deny a shell command that matches a `bash` pattern of a topic not marked for the context, with `SpecItOut policy guard: this command is governed by <topics>, which this context has not loaded. Run \`sio-policy need <topics>\`, read it, then retry the command.`
C3: The policy guard MUST exempt from C2 only the simple commands that are themselves `policy need …` or `policy show …` (also `policy.py`), judging the rest of the command line as if they were absent, and MUST deny a command line that is only a `need`, together with shell preludes (`export`, `cd`, `set`, a variable assignment, `:` or `true`), whose registered topics are all marked already, with `Already in this context: <topics>. Do not reload; continue with the task.`
C4: Marks MUST be kept per session and per agent, so that a subagent never inherits its parent's marks.
C5: The policy guard MUST treat the tool names `run_shell_command`, `shell` and `bash` as `Bash`, `write_file` and `write` as `Write`, `replace`, `edit` and `patch` as `Edit`, and `multiedit` as `MultiEdit`, and take the edited path from the first of `file_path`, `notebook_path`, `filePath`, `path` and `absolute_path`.
C6: `sio-policy guard (--bash CMD | --edit PATH) --session S [--agent A] [--cwd DIR]` MUST print `{"decision": "allow"|"deny", "reason": …}` and exit 0 to allow or 3 to deny; without `--bash` or `--edit` it MUST print its usage and exit 2.
C7: Through the Claude Code pre-tool hook, a denial MUST be printed as `hookSpecificOutput` with `permissionDecision` `deny` and the reason; an allowed call prints nothing.
C8: When a command line both loads a topic and holds a command that topic governs, the policy guard MUST deny it, saying to run the load on its own, read it, then run the rest.
