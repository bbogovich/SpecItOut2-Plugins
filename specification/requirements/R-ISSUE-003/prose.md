An agent that parses an empty standard output as "nothing found" would misread a failure as success, so even
argparse's usage errors are turned into JSON. The exit code separates a refusal (1) from a malformed call (2).

Migrated from R-ISSUE-003 of the earlier specification (SRC-17).
