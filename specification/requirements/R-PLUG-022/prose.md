The cost recorder reads Claude Code's transcript format; marks are the commands themselves, so nothing is
stored between calls.

A subagent has its own transcript file beside the session's, with its own marks and records; before 0.3.0 those
were ignored, so each subagent's record counted the whole session since its last record again.
