**Context.** The runtime ships inside the plugins and must run on a stock Python.

**Decision.** No third-party packages in the issue client.

**Consequences.** The forge clients are tested against stub servers; edge cases of real forge APIs are found
in use.
