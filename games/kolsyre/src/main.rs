//! The window: input, camera and drawing. Game rules live in the library.

mod sprites;

use kolsyre::game::{Action, Game};
use kolsyre::map::Pos;
use macroquad::prelude::*;
use sprites::{Sprite, Sprites};

/// On-screen size of one tile, in pixels.
const TILE: f32 = 32.0;
/// Holding a movement key repeats it after this long, then at this interval.
const REPEAT_DELAY: f64 = 0.25;
const REPEAT_INTERVAL: f64 = 0.08;

fn window_conf() -> Conf {
    Conf {
        window_title: "Kolsyre".to_owned(),
        window_width: 960,
        window_height: 640,
        high_dpi: true,
        ..Default::default()
    }
}

const BINDINGS: [(&[KeyCode], Action); 6] = [
    (&[KeyCode::W, KeyCode::Up, KeyCode::K], Action::Move(0, -1)),
    (&[KeyCode::S, KeyCode::Down, KeyCode::J], Action::Move(0, 1)),
    (
        &[KeyCode::A, KeyCode::Left, KeyCode::H],
        Action::Move(-1, 0),
    ),
    (
        &[KeyCode::D, KeyCode::Right, KeyCode::L],
        Action::Move(1, 0),
    ),
    (&[KeyCode::Space, KeyCode::Period], Action::Wait),
    (&[KeyCode::Enter], Action::NewGame),
];

/// Turns key presses into actions, repeating movement while a key is held.
struct Input {
    held: Option<(KeyCode, Action)>,
    next_repeat: f64,
}

impl Input {
    fn poll(&mut self) -> Option<Action> {
        let now = get_time();
        for (keys, action) in BINDINGS {
            for &key in keys {
                if is_key_pressed(key) {
                    if matches!(action, Action::Move(..)) {
                        self.held = Some((key, action));
                        self.next_repeat = now + REPEAT_DELAY;
                    }
                    return Some(action);
                }
            }
        }
        if let Some((key, action)) = self.held {
            if !is_key_down(key) {
                self.held = None;
            } else if now >= self.next_repeat {
                self.next_repeat = now + REPEAT_INTERVAL;
                return Some(action);
            }
        }
        None
    }
}

fn draw(game: &Game, sprites: &Sprites) {
    clear_background(BLACK);

    // Keep the player in the middle of the screen.
    let centre = game.player().pos;
    let origin_x = (screen_width() / 2.0 - TILE / 2.0).floor();
    let origin_y = (screen_height() / 2.0 - TILE / 2.0).floor();
    let to_screen = |p: Pos| {
        (
            origin_x + (p.x - centre.x) as f32 * TILE,
            origin_y + (p.y - centre.y) as f32 * TILE,
        )
    };

    let half_w = (screen_width() / TILE / 2.0).ceil() as i32 + 1;
    let half_h = (screen_height() / TILE / 2.0).ceil() as i32 + 1;
    for y in centre.y - half_h..=centre.y + half_h {
        for x in centre.x - half_w..=centre.x + half_w {
            let p = Pos::new(x, y);
            if !game.map.in_bounds(p) {
                continue;
            }
            let (sx, sy) = to_screen(p);
            sprites.draw(Sprite::for_tile(game.map.get(p)), sx, sy, TILE);
        }
    }

    // Player last, so it's on top.
    for actor in game.actors.iter().rev() {
        let (sx, sy) = to_screen(actor.pos);
        sprites.draw(Sprite::for_actor(actor.kind), sx, sy, TILE);
    }

    let hud = format!(
        "turn {}   move: WASD / arrows / hjkl   wait: space   new map: enter",
        game.turn
    );
    draw_rectangle(
        0.0,
        0.0,
        screen_width(),
        28.0,
        Color::new(0.0, 0.0, 0.0, 0.7),
    );
    draw_text(&hud, 10.0, 20.0, 20.0, LIGHTGRAY);
}

#[macroquad::main(window_conf)]
async fn main() {
    let sprites = Sprites::load().await;
    let seed = (macroquad::miniquad::date::now() * 1000.0) as u64;
    let mut game = Game::new(seed);
    let mut input = Input {
        held: None,
        next_repeat: 0.0,
    };

    loop {
        if let Some(action) = input.poll() {
            game.act(action);
        }
        draw(&game, &sprites);
        next_frame().await;
    }
}
