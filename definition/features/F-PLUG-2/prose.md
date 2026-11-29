**Problem.** Copying shared files into each plugin's folder left duplicate copies of the same policies and
scripts that drifted apart.

**Change.** Sources live once (a plugin's own folder, or `shared/`), and only the release combines them. The
shared copy names SpecItOut's commands; VibeItOut's copy is renamed while it is staged (ADR-PLUG-4).
