//! The engine adapter: samples input, drives the fixed-timestep clock, draws. No game rules here.

use macroquad::prelude::*;
use {{pkg}}_core::{Clock, Input, World};

mod platform;

fn sample_input() -> Input {
    let mut d = glam::Vec2::ZERO;
    if is_key_down(KeyCode::Left) || is_key_down(KeyCode::A) { d.x -= 1.0; }
    if is_key_down(KeyCode::Right) || is_key_down(KeyCode::D) { d.x += 1.0; }
    if is_key_down(KeyCode::Up) || is_key_down(KeyCode::W) { d.y -= 1.0; }
    if is_key_down(KeyCode::Down) || is_key_down(KeyCode::S) { d.y += 1.0; }
    Input { direction: d }
}

#[macroquad::main("{{name}}")]
async fn main() {
    platform::init();
    let (mut world, mut clock) = (World::default(), Clock::default());
    loop {
        let previous = world.player;
        let alpha = clock.advance(&mut world, get_frame_time(), sample_input());
        let p = previous.lerp(world.player, alpha);
        clear_background(BLACK);
        draw_rectangle(screen_width() / 2.0 + p.x - 8.0, screen_height() / 2.0 + p.y - 8.0, 16.0, 16.0, WHITE);
        draw_text("{{name}}", 16.0, 32.0, 28.0, GRAY);
        next_frame().await;
    }
}
