---
id: TC-1
title: Edit, write and patch inputs
verifies: [C1, C2, C3, C5, C6]
---

`SpecItOut/tests/`: the shipped `server.ts`, loaded with a stand-in host in a fixture project. `edit` and `write` of a generated page are refused with `path`, with `filePath` with a relative path and with a path under `~`, while the host process runs in another folder; a `patch` whose second file is a generated page, and one that moves a file onto it, are refused; the same three tools on an ordinary file whose policies are loaded are allowed. The raised message is the guard's reason.
