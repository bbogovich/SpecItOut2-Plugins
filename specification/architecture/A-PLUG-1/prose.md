`build.py` at the repository root, with `build.sh` as its shell entry. It knows the three plugins, their source
folders, whether they take `shared/`, and their build-step scripts (`PLUGINS`), and the command prefix of each
plugin's copy of shared/ (`COMMANDS`).
`strip` removes every `scripts/build_*.py` from each staged plugin once its build step and tests have run; that is why the helper the SpecItOut and VibeItOut steps share is named `shared/scripts/build_common.py` and not otherwise.
