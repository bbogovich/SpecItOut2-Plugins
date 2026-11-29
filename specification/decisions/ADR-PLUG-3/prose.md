**Context.** The earlier specification (SRC-17) had five requirements R-MCP-001 to R-MCP-005 that allowed MCP
servers for resources, tools and prompts but never for skills, agents or hooks, and required every capability
to be reachable from the CLIs.

**Decision.** No MCP at all. What replaced it: the plugin delivers skills, agents and hooks, and the
command-line clients are the only front door to each store.

**Consequences.** R-MCP-001 to R-MCP-005 are superseded by this decision, not migrated as requirements.
