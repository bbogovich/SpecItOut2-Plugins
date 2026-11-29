---
id: R-VAULT-003
title: Every command prints one JSON object
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 3
source: [F-VAULT-2, F-VAULT-3, F-VAULT-5]
constrained_by: [A-VAULT-1]
reverse_engineered: true
hash: 6e7374f1f642
---

C1: Every `sio-vault` command except `help`, `watch` and `serve` MUST write exactly one JSON object to stdout, followed by a newline, and nothing else; diagnostics and progress go to stderr.
C2: An error MUST be printed as a JSON object with an `error` member, and the command MUST then exit with code 2.
C3: `watch` and `serve` MUST write one JSON object per line.
C4: `--pretty` MUST indent the JSON; output is otherwise compact.
C5: `sio-vault` with no command MUST print the help text and exit 1; `sio-vault help`, or any command with `--help`, MUST print it and exit 0.
C6: An unknown command MUST be the error `Unknown command: <command>. Run `vg help` for the list.`
C7: The write commands `capture`, `memory`, `trouble`, `log`, `link`, `unlink`, `meta`, `move`, `delete`, `merge` and `relink` MUST refuse, before writing anything, a flag they do not define, with the error `unknown flag --<flag> for <command> (did you mean --<near>?). Nothing was written. Run `vg help` for the flags.` (the suggestion only when a defined flag is close); `--vault`, `--db`, `--config`, `--port`, `--pretty` and `--help` MUST be accepted by every command.
C8: A repeated flag MUST collect its values into a list, `--flag=value` and `--flag value` MUST be equivalent, and a flag with no value MUST read as true; the switches `--replace`, `--allow-dangling`, `--allow-similar`, `--none`, `--absent`, `--brief`, `--entity-links`, `--keep-links` and `--neighbours` MUST never take the next argument as their value.
C9: The launchers `SIO-Vault/bin/sio-vault`, its alias `vg` and `sio-ref` MUST work when called through a symbolic link, and MUST run the package bundled at `<plugin>/lib/specitout` (or, in a development checkout, `SPECITOUT_SRC`) with `SPECITOUT_PYTHON`, else the `python3` on the `PATH`.
