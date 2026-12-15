`VibeItOut/scripts/vibe.py` is the only program `bin/vio` and the hooks call; it holds run control, `vio commit`, the hooks and
the parser, and imports its sibling modules `vibe_init.py` (`vio init`), `vibe_health.py` (`vio health`, the code signals),
`vibe_graduate.py` (`vio graduate`) and `vibe_common.py` (the plumbing they share, importing none of them). Everything
else these call is shared with SpecItOut. It holds no long-lived state of its own beyond the run state file.
