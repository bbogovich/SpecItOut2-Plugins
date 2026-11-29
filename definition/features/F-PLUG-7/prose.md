**Problem.** OpenCode has no plugin bundle: hooks, skills, agents and instructions each live in their own place.

**Change.** One installer, shared by the plugins, writes each part where OpenCode looks for it, and converts
Claude Code agent definitions to OpenCode's format. VibeItOut has no launcher for it yet.
