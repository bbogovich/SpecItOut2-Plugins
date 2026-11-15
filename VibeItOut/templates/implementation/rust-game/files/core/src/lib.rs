//! {{name}} game logic. No engine import: the simulation advances in fixed ticks, takes input as
//! plain data and is tested headless and deterministically (policy impl-game).

use glam::Vec2;

/// Simulation rate: logic always advances in steps of exactly this length.
pub const TICK: f32 = 1.0 / 60.0;
/// The most ticks one frame may run, so a long stall cannot spiral.
pub const MAX_TICKS_PER_FRAME: u32 = 8;

/// One tick's input, sampled by the engine adapter.
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub struct Input {
    pub direction: Vec2,
}

/// The game world.
#[derive(Debug, Clone, PartialEq)]
pub struct World {
    pub player: Vec2,
    pub speed: f32,
    pub ticks: u64,
}

impl Default for World {
    fn default() -> Self {
        Self { player: Vec2::ZERO, speed: 120.0, ticks: 0 }
    }
}

impl World {
    /// Advance exactly one tick.
    pub fn step(&mut self, input: Input) {
        self.player += input.direction.normalize_or_zero() * self.speed * TICK;
        self.ticks += 1;
    }
}

/// Fixed-timestep driver: accumulates frame time and runs whole ticks; rendering interpolates
/// with the returned alpha.
#[derive(Debug, Default)]
pub struct Clock {
    accumulator: f32,
}

impl Clock {
    /// Run as many ticks as `frame_dt` covers (capped); returns the interpolation alpha in [0, 1).
    pub fn advance(&mut self, world: &mut World, frame_dt: f32, input: Input) -> f32 {
        self.accumulator += frame_dt.max(0.0);
        let mut ran = 0;
        while self.accumulator >= TICK && ran < MAX_TICKS_PER_FRAME {
            world.step(input);
            self.accumulator -= TICK;
            ran += 1;
        }
        if ran == MAX_TICKS_PER_FRAME {
            self.accumulator = self.accumulator.min(TICK);
        }
        self.accumulator / TICK
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_second_is_sixty_ticks() {
        let (mut w, mut c) = (World::default(), Clock::default());
        for _ in 0..60 {
            c.advance(&mut w, TICK, Input::default());
        }
        assert_eq!(w.ticks, 60);
    }

    #[test]
    fn long_stalls_are_capped() {
        let (mut w, mut c) = (World::default(), Clock::default());
        c.advance(&mut w, 5.0, Input::default());
        assert_eq!(w.ticks, u64::from(MAX_TICKS_PER_FRAME));
    }
}
