The cost recorder reads Claude Code's transcript format; marks are the commands themselves, so nothing is
stored between calls.

A subagent has its own transcript file beside the session's, with its own marks and records; before 0.3.0 those
were ignored, so each subagent's record counted the whole session since its last record again.

A shell of Claude Code, a subagent's included, has `CLAUDE_CODE_SESSION_ID`; the recorder prefers that session's file to the newest
file of the folder, which another session running in the same project may have written to since.

The record command a call was made from is found in the transcripts: the one with no result yet. With several subagents
recording in parallel, the call's `--issue` narrows them; a forked subagent's transcript replays its parent's messages with
their request IDs, so a request found in the session's own file is counted once, for the session.
