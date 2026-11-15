# Games

Applies to game projects (`rust-game`, or any project whose framework is a game engine). Language rules
come from the language's profile (`impl-rust`).

**Engine.** macroquad 0.4 with its matching glam is the default for 2D and simple 3D; Bevy (MIT/Apache-2.0)
is the alternative for large entity-component-system games, chosen by a recorded decision. Engine and
math crates are pinned to exact versions and upgraded together, deliberately, with the whole suite run.

**Simulation apart from rendering.** Game rules live in a core crate with no engine dependency. The
simulation advances in fixed ticks (60 Hz unless a requirement says otherwise) from an accumulator, with
a cap on ticks per frame so a stall cannot spiral; rendering interpolates between the last two states.
Input is sampled by the adapter into a plain data structure and handed to the tick. Randomness comes
from a seeded generator owned by the world, never from a global or the clock.

**Deterministic tests.** The same seed and input sequence produce the same world on every run and
whatever the frame timing; headless tests assert this, alongside the rules themselves. A requirement's
acceptance test replays a scripted input sequence and checks the resulting state. Rendering is checked
by running the game, not by unit tests.

**Assets.** Everything under `assets/`, loaded by relative path. Each asset's origin and licence are
recorded in `assets/LICENSES.md` when it is added; only licences that allow redistribution in a
commercial build; no asset taken from another game. Large binaries go through Git LFS once they pass a
few megabytes. Source files (layered images, project files) live beside their exports or in a separate
art repository, never only on one machine.

**Platform code.** Each platform's code lives in its own file (`src/platform/<os>.rs`); shared code calls
in through a one-line `cfg` hook. Ports to other targets stay upstream-friendly: they add files and hooks,
not edits scattered through the game.

**Performance.** Frame time is measured, not guessed: a debug overlay with frame and tick times, and a
release build profiled before an optimisation is merged. Development builds keep enough optimisation to
be playable (`opt-level = 1`, dependencies at 3).

**Packaging.** Desktop builds are bundled by a standard-library Python script in `tools/` (an
ad-hoc-signed `.app` for local macOS runs); distribution signing and notarization follow the platform
policy.
