//! Sprites: one PNG per thing, in `assets/sprites/`.
//!
//! To change how something looks, replace its PNG (any square size; it is
//! scaled to the tile size with nearest-neighbour filtering, so pixel art stays
//! crisp). If a file is missing or broken the game still runs and draws a
//! coloured block with a letter in its place, so a new sprite can be added to
//! `Sprite` before its art exists.

use macroquad::prelude::*;

use kolsyre::game::Kind;
use kolsyre::map::Tile;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Sprite {
    Wall,
    Floor,
    Player,
    Wanderer,
    Chaser,
}

impl Sprite {
    pub const ALL: [Sprite; 5] = [
        Sprite::Wall,
        Sprite::Floor,
        Sprite::Player,
        Sprite::Wanderer,
        Sprite::Chaser,
    ];

    /// The file under `assets/sprites/`.
    fn file(self) -> &'static str {
        match self {
            Sprite::Wall => "wall.png",
            Sprite::Floor => "floor.png",
            Sprite::Player => "player.png",
            Sprite::Wanderer => "wanderer.png",
            Sprite::Chaser => "chaser.png",
        }
    }

    /// What to draw if the PNG can't be loaded.
    fn fallback(self) -> (Color, Option<&'static str>) {
        match self {
            Sprite::Wall => (Color::from_rgba(70, 64, 80, 255), None),
            Sprite::Floor => (Color::from_rgba(28, 26, 34, 255), None),
            Sprite::Player => (Color::from_rgba(230, 200, 90, 255), Some("@")),
            Sprite::Wanderer => (Color::from_rgba(90, 170, 110, 255), Some("w")),
            Sprite::Chaser => (Color::from_rgba(200, 80, 80, 255), Some("c")),
        }
    }

    pub fn for_tile(tile: Tile) -> Sprite {
        match tile {
            Tile::Wall => Sprite::Wall,
            Tile::Floor => Sprite::Floor,
        }
    }

    pub fn for_actor(kind: Kind) -> Sprite {
        match kind {
            Kind::Player => Sprite::Player,
            Kind::Wanderer => Sprite::Wanderer,
            Kind::Chaser => Sprite::Chaser,
        }
    }
}

pub struct Sprites {
    textures: Vec<Option<Texture2D>>,
}

impl Sprites {
    pub async fn load() -> Sprites {
        let mut textures = Vec::new();
        for sprite in Sprite::ALL {
            let path = format!("assets/sprites/{}", sprite.file());
            let texture = match load_texture(&path).await {
                Ok(t) => {
                    t.set_filter(FilterMode::Nearest);
                    Some(t)
                }
                Err(e) => {
                    warn!("sprite {path} not loaded, using a placeholder: {e:?}");
                    None
                }
            };
            textures.push(texture);
        }
        Sprites { textures }
    }

    pub fn draw(&self, sprite: Sprite, x: f32, y: f32, size: f32) {
        let index = Sprite::ALL.iter().position(|&s| s == sprite).unwrap();
        match &self.textures[index] {
            Some(texture) => draw_texture_ex(
                texture,
                x,
                y,
                WHITE,
                DrawTextureParams {
                    dest_size: Some(vec2(size, size)),
                    ..Default::default()
                },
            ),
            None => {
                let (color, glyph) = sprite.fallback();
                draw_rectangle(x, y, size, size, color);
                if let Some(glyph) = glyph {
                    let font_size = size * 0.9;
                    let dims = measure_text(glyph, None, font_size as u16, 1.0);
                    draw_text(
                        glyph,
                        x + (size - dims.width) / 2.0,
                        y + (size + dims.offset_y) / 2.0,
                        font_size,
                        BLACK,
                    );
                }
            }
        }
    }
}
