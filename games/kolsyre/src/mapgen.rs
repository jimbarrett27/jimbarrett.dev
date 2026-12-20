//! Map generation.
//!
//! Binary space partitioning, ported from the original kolsyre: the map is
//! split recursively into rectangles, each leaf becomes a room, and rooms share
//! one-tile walls. Unlike the original, the split is a tree rather than a bag of
//! boxes, so every split gets a door in its dividing wall. That makes the whole
//! map reachable, which the original's 50% random doors couldn't promise.
//! (The half-built concentric-circle Voronoi "city" generator was not ported.)

use crate::map::{Map, Pos, Tile};
use crate::rng::Rng;

#[derive(Clone, Debug)]
pub struct BspConfig {
    pub width: i32,
    pub height: i32,
    /// Smallest room, measured wall to wall (so the floor is two less).
    pub min_room: i32,
    /// Rooms whose longer side is at most this may stop splitting early.
    pub max_room: i32,
    /// Chance a room that could still split stays as it is.
    pub stop_chance: f64,
}

impl Default for BspConfig {
    fn default() -> BspConfig {
        BspConfig {
            width: 80,
            height: 50,
            min_room: 6,
            max_room: 16,
            stop_chance: 0.3,
        }
    }
}

/// A rectangle of tiles, `x..x + w` by `y..y + h`, including its walls.
#[derive(Clone, Copy, Debug)]
struct Rect {
    x: i32,
    y: i32,
    w: i32,
    h: i32,
}

pub fn generate_bsp(config: &BspConfig, rng: &mut Rng) -> Map {
    let mut map = Map::filled(config.width, config.height, Tile::Wall);
    let whole = Rect {
        x: 0,
        y: 0,
        w: config.width,
        h: config.height,
    };
    split(whole, config, rng, &mut map);
    map
}

fn split(r: Rect, config: &BspConfig, rng: &mut Rng, map: &mut Map) {
    // Neighbouring rooms share their dividing wall, so two rooms of the
    // minimum size need 2 * min_room - 1 tiles.
    let min_split = 2 * config.min_room - 1;
    let can_split_x = r.w >= min_split;
    let can_split_y = r.h >= min_split;
    let small_enough = r.w.max(r.h) <= config.max_room;

    if !(can_split_x || can_split_y) || (small_enough && rng.chance(config.stop_chance)) {
        carve_room(r, map);
        return;
    }

    // Split across the longer side, so rooms don't get too thin.
    let vertical = match (can_split_x, can_split_y) {
        (true, false) => true,
        (false, true) => false,
        _ if r.w > r.h => true,
        _ if r.h > r.w => false,
        _ => rng.chance(0.5),
    };

    if vertical {
        // The dividing wall sits on column `s`, shared by both halves.
        let s = rng.range(r.x + config.min_room - 1, r.x + r.w - config.min_room + 1);
        let left = Rect {
            w: s - r.x + 1,
            ..r
        };
        let right = Rect {
            x: s,
            w: r.x + r.w - s,
            ..r
        };
        split(left, config, rng, map);
        split(right, config, rng, map);
        let doors: Vec<Pos> = (r.y + 1..r.y + r.h - 1)
            .map(|y| Pos::new(s, y))
            .filter(|p| map.is_walkable(p.offset(-1, 0)) && map.is_walkable(p.offset(1, 0)))
            .collect();
        carve_door(&doors, rng, map);
    } else {
        let s = rng.range(r.y + config.min_room - 1, r.y + r.h - config.min_room + 1);
        let top = Rect {
            h: s - r.y + 1,
            ..r
        };
        let bottom = Rect {
            y: s,
            h: r.y + r.h - s,
            ..r
        };
        split(top, config, rng, map);
        split(bottom, config, rng, map);
        let doors: Vec<Pos> = (r.x + 1..r.x + r.w - 1)
            .map(|x| Pos::new(x, s))
            .filter(|p| map.is_walkable(p.offset(0, -1)) && map.is_walkable(p.offset(0, 1)))
            .collect();
        carve_door(&doors, rng, map);
    }
}

fn carve_room(r: Rect, map: &mut Map) {
    for y in r.y + 1..r.y + r.h - 1 {
        for x in r.x + 1..r.x + r.w - 1 {
            map.set(Pos::new(x, y), Tile::Floor);
        }
    }
}

fn carve_door(candidates: &[Pos], rng: &mut Rng, map: &mut Map) {
    // There is always a candidate: each half's rooms touch the dividing wall
    // somewhere along it, though only where their inner walls don't meet it.
    if let Some(&p) = rng.choose(candidates) {
        map.set(p, Tile::Floor);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::{HashSet, VecDeque};

    fn reachable_from(map: &Map, start: Pos) -> HashSet<Pos> {
        let mut seen = HashSet::from([start]);
        let mut queue = VecDeque::from([start]);
        while let Some(p) = queue.pop_front() {
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
                let q = p.offset(dx, dy);
                if map.is_walkable(q) && seen.insert(q) {
                    queue.push_back(q);
                }
            }
        }
        seen
    }

    #[test]
    fn every_floor_tile_is_reachable() {
        for seed in 0..200 {
            let map = generate_bsp(&BspConfig::default(), &mut Rng::new(seed));
            let floor = map.floor_positions();
            assert!(!floor.is_empty(), "seed {seed}: no floor");
            let reached = reachable_from(&map, floor[0]);
            assert_eq!(reached.len(), floor.len(), "seed {seed}: unreachable floor");
        }
    }

    #[test]
    fn border_is_wall() {
        let config = BspConfig::default();
        let map = generate_bsp(&config, &mut Rng::new(7));
        for x in 0..config.width {
            assert_eq!(map.get(Pos::new(x, 0)), Tile::Wall);
            assert_eq!(map.get(Pos::new(x, config.height - 1)), Tile::Wall);
        }
        for y in 0..config.height {
            assert_eq!(map.get(Pos::new(0, y)), Tile::Wall);
            assert_eq!(map.get(Pos::new(config.width - 1, y)), Tile::Wall);
        }
    }

    #[test]
    fn mostly_floor() {
        let map = generate_bsp(&BspConfig::default(), &mut Rng::new(3));
        let floor = map.floor_positions().len() as f64;
        let total = (map.width * map.height) as f64;
        assert!(
            floor / total > 0.5,
            "only {:.0}% floor",
            100.0 * floor / total
        );
    }
}
