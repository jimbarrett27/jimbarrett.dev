# Kolsyre

A small roguelike in Rust with [macroquad](https://macroquad.rs), playable natively
and in the browser. It started life in its own repo (`jim/kolsyre`, Rust + SDL2);
this is a rewrite that keeps its ideas: BSP rooms with doors, wall collision, and
monsters that wander or chase.

`games/` is a Cargo workspace, so a later game, or a crate shared between games,
can sit next to this one.

## Running

Needs a Rust toolchain ([rustup](https://rustup.rs)) and, for the browser build,
`rustup target add wasm32-unknown-unknown`.

```bash
cd games/kolsyre
cargo run                  # native window
cargo test                 # game logic tests (no window needed)
./build-web.sh             # browser build into games/dist/kolsyre/
python3 -m http.server -d ../dist/kolsyre   # then open http://localhost:8000
```

Run `cargo run` from `games/kolsyre/`: sprites are loaded relative to the working
directory.

Keys: WASD, arrows or hjkl to move (hold to repeat), space to wait a turn, enter
for a new map.

## Layout

| Path | What it is |
|---|---|
| `src/lib.rs` and its modules | Game logic only, no macroquad: `map`, `mapgen` (BSP), `game` (actors and turns), `rng` (seedable, so tests are reproducible) |
| `src/main.rs` | Window, input, camera, drawing |
| `src/sprites.rs` | Loads `assets/sprites/*.png`, with a drawn fallback per sprite |
| `assets/sprites/` | One PNG per thing (placeholders for now) |
| `web/` | `index.html` for the browser build (`build-web.sh` adds miniquad's `gl.js` from the crate in use) |

## Sprites

Each sprite is its own PNG in `assets/sprites/`: `wall.png`, `floor.png`,
`player.png`, `wanderer.png`, `chaser.png`. To change one, overwrite the file. Any
square size works; it's scaled to the 32 px tile with nearest-neighbour filtering,
so 16×16 pixel art stays crisp. If a file is missing the game draws a coloured
square with a letter instead, so you can add a new entry to `Sprite` in
`src/sprites.rs` before drawing its art.

The current PNGs are 16×16 placeholders.
