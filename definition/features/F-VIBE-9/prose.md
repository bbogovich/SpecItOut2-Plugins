**Problem.** Two worktrees of one repository look alike to an agent; a file written to the wrong one is
committed to the wrong branch.

**Change.** A guard on Edit, Write, MultiEdit and NotebookEdit refuses the wrong worktree and says where the
file belongs; a session-start line gives each session the prototype's state.
