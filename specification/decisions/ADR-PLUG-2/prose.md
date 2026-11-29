**Context.** The plugins run inside whatever Python a developer's host provides, on several hosts.

**Decision.** Standard library only, stated in every module's docstring.

**Consequences.** Parsing (front matter, JSONL transcripts, harness output) is written by hand.
