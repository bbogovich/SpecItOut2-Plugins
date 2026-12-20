The developer decided that a screen with neither a mockup nor an exemption refuses `ready` and the queue for
the issues that cite it, and that the refusal names the screens (issue #6). An issue cites a screen directly
(vibe-flow puts the design items a requirement implements among the issue's spec-refs) or through a
requirement's `design:` key; both are followed, so an issue that cites only its requirement is still gated.

There is no `--allow-red`-style override. `--allow-red` lets a developer run features past a code-health
signal for one run, leaving nothing behind; a mockup gate with such a flag would recreate the silent hole the
issue reports. The exemption is the override: it is a one-line reason recorded on the screen, visible on the
site and to the design audit.

The gate lives in the issue operations rather than in the skills, so no path around it exists: the CLI of
both plugins and the app's HTTP API all call the same functions. It reads the documents with the shared
library the plugins ship beside the issue client (`lib/sio_tiers.py`, `lib/sio_pages.py`); the client stays
usable, and says the gate was not applied, where that library is not present. Entries already planned before
a pack was named are not cancelled: the gate applies to new transitions, and `check` already fails on the
screens themselves.
