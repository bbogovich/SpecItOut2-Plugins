---
id: R-PLUG-021
title: External delegation runs
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 21
source: [F-PLUG-5]
constrained_by: [A-PLUG-5, M-PLUG-4, M-PLUG-5]
requires: [R-PLUG-020]
reverse_engineered: true
hash: 4b9525099734
pins: [specification@0.5.1]
---

C1: `sio-delegate run FUNCTION --prompt-file F [--input F…] [--issue N] [--requirements R,…] [--timeout S]` MUST create `.specitout/delegations/<YYYYmmdd-HHMMSS>-<function>/` in the nearest folder at or above the working directory that holds `.specitout` (else the working directory), and add `delegations/` to `.specitout/.gitignore` when it is not there.
C2: The delegation runner MUST write `prompt.md` as the prompt file, each input file after a `--- <file> ---` line, the peer-review stance for `peer-review`, and the result contract naming the run's `result.md`, `question.md` and folder.
C3: The delegation runner MUST run the harness's `command` from `harnesses.<harness>` of the configuration, else its default (`claude -p --model <model> --output-format json --permission-prompts none --allowedTools <tools>` with the prompt on standard input, `qwen -m <model> -p <prompt>`, `opencode run -m <model> <prompt>`), the Claude tools being `Read Grep Glob`, `WebSearch WebFetch` for web access, and `Write` and `Edit` limited to the run folder.
C4: A harness that is not installed MUST end the run `failed` with `<command> is not installed`.
C5: The final state MUST be the `status` of `result.md` when it is `done`, `needs-input` or `failed`; otherwise `failed` for a non-zero exit and `done` for zero, and a `done` run without `result.md` MUST become `failed` with `the delegate wrote no result.md`.
C6: For harness `claude`, the delegation runner MUST take `session_id` and token usage from the JSON output, and write a JSON `result` to `result.md` (summary `returned inline`) when the delegate wrote none.
C7: `--background` MUST start the run detached and print `id`, `state` `queued`, `folder` and `next` `sio-delegate wait <id>`; `wait ID [--timeout S]` MUST poll every two seconds while the state is `queued` or `running`, up to the timeout (default 1800 s).
C8: `sio-delegate answer ID --answer-file F` MUST exit 2 unless the run's state is `needs-input`; otherwise it MUST write `answer.md` and resume: Claude with `--resume <session>`, other harnesses with the prompt followed by `## Your earlier question` and `## The answer`.
C9: Every execution MUST append one cost record with task `delegate:<function>` to the project's costs file.
C10: An unknown run ID MUST exit 2 with `no delegation run <id>`; `status`, `wait` and `answer` MUST exit 1 when the run's state is `failed`.
C11: `--dry-run` MUST print the run's `id`, `folder`, `command`, `stdin` and `prompt_chars` and create nothing.
