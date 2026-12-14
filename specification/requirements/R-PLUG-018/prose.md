A cleared or compacted context may no longer hold the policy text, so its marks go with it. The hooks are in
`shared/hooks/hooks.json`, shipped by SpecItOut and VibeItOut.
Claude Code documents no hook for a subagent's own compaction, but it logs each one in the subagent's
transcript; comparing times is enough. A policy loaded just before a compaction may be loaded twice.
