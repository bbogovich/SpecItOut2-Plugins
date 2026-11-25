//! The same inputs give the same world, whatever the frame timing: the simulation is deterministic.

use glam::Vec2;
use {{pkg}}_core::{Clock, Input, World, TICK};

fn run(frame_times: &[f32]) -> World {
    let (mut w, mut c) = (World::default(), Clock::default());
    let input = Input { direction: Vec2::X };
    for &dt in frame_times {
        c.advance(&mut w, dt, input);
    }
    w
}

#[test]
fn frame_timing_does_not_change_the_outcome() {
    let steady = run(&[TICK; 120]);
    let bursty = run(&[TICK * 2.0; 60]);
    assert_eq!(steady.ticks, bursty.ticks);
    assert_eq!(steady.player, bursty.player);
}
