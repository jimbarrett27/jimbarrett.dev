//! The tile grid.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Tile {
    Wall,
    Floor,
}

/// A point on the map, in tiles.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Pos {
    pub x: i32,
    pub y: i32,
}

impl Pos {
    pub const fn new(x: i32, y: i32) -> Pos {
        Pos { x, y }
    }

    pub fn offset(self, dx: i32, dy: i32) -> Pos {
        Pos::new(self.x + dx, self.y + dy)
    }

    /// Steps between two points when moving in four directions.
    pub fn manhattan(self, other: Pos) -> i32 {
        (self.x - other.x).abs() + (self.y - other.y).abs()
    }
}

#[derive(Clone, Debug)]
pub struct Map {
    pub width: i32,
    pub height: i32,
    tiles: Vec<Tile>,
}

impl Map {
    pub fn filled(width: i32, height: i32, tile: Tile) -> Map {
        Map {
            width,
            height,
            tiles: vec![tile; (width * height) as usize],
        }
    }

    pub fn in_bounds(&self, p: Pos) -> bool {
        p.x >= 0 && p.y >= 0 && p.x < self.width && p.y < self.height
    }

    /// The tile at `p`; everything off the map counts as wall.
    pub fn get(&self, p: Pos) -> Tile {
        if self.in_bounds(p) {
            self.tiles[(p.y * self.width + p.x) as usize]
        } else {
            Tile::Wall
        }
    }

    pub fn set(&mut self, p: Pos, tile: Tile) {
        if self.in_bounds(p) {
            self.tiles[(p.y * self.width + p.x) as usize] = tile;
        }
    }

    pub fn is_walkable(&self, p: Pos) -> bool {
        self.get(p) == Tile::Floor
    }

    pub fn floor_positions(&self) -> Vec<Pos> {
        let mut out = Vec::new();
        for y in 0..self.height {
            for x in 0..self.width {
                let p = Pos::new(x, y);
                if self.is_walkable(p) {
                    out.push(p);
                }
            }
        }
        out
    }
}
