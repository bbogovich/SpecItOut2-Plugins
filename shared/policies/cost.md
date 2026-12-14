# Token cost

**Cost.** A skill that changes documents or code marks its major tasks (`sio-cost mark <task>`) and records at
the end (`sio-cost record --issue <n> --requirements <R-IDs>`); delegated runs record themselves (task
`delegate:<function>`). A subagent records its own tokens, the session's record adds what none covered; each
record names its `agent` (`sio-cost report --by agent`). Tokens are facts; money is an estimate, shown only with
`pricing` configured.
