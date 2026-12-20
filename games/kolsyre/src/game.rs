//! Game state and turn logic. Nothing in here knows about drawing or input
//! devices, so it runs the same natively, in the browser and in tests.

use crate::map::{Map, Pos};
use crate::mapgen::{self, BspConfig};
use crate::rng::Rng;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    Player,
    /// Steps in a random direction each turn.
    Wanderer,
    /// Steps greedily towards the player. No pathfinding yet, so walls stop it.
    Chaser,
}

#[derive(Clone, Debug)]
pub struct Actor {
    pub kind: Kind,
    pub pos: Pos,
    pub health: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    Move(i32, i32),
    Wait,
    NewGame,
}

pub struct Game {
    pub map: Map,
    /// The player is always `actors[0]`.
    pub actors: Vec<Actor>,
    pub turn: u32,
    rng: Rng,
    config: BspConfig,
}

const N_WANDERERS: usize = 6;
const N_CHASERS: usize = 4;
/// Monsters don't start within this many steps of the player.
const SAFE_RADIUS: i32 = 8;

impl Game {
    pub fn new(seed: u64) -> Game {
        let mut game = Game {
            map: Map::filled(1, 1, crate::map::Tile::Wall),
            actors: Vec::new(),
            turn: 0,
            rng: Rng::new(seed),
            config: BspConfig::default(),
        };
        game.new_level();
        game
    }

    pub fn player(&self) -> &Actor {
        &self.actors[0]
    }

    fn new_level(&mut self) {
        self.map = mapgen::generate_bsp(&self.config, &mut self.rng);
        self.turn = 0;
        let floor = self.map.floor_positions();
        let start = *self.rng.choose(&floor).expect("map has no floor");
        self.actors = vec![Actor {
            kind: Kind::Player,
            pos: start,
            health: 100,
        }];

        let spawns: Vec<Pos> = floor
            .into_iter()
            .filter(|p| p.manhattan(start) > SAFE_RADIUS)
            .collect();
        let kinds = std::iter::repeat_n(Kind::Wanderer, N_WANDERERS)
            .chain(std::iter::repeat_n(Kind::Chaser, N_CHASERS));
        for kind in kinds {
            // A handful of tries; on a tiny map some monsters just don't spawn.
            for _ in 0..20 {
                let Some(&pos) = self.rng.choose(&spawns) else {
                    break;
                };
                if self.actor_at(pos).is_none() {
                    self.actors.push(Actor {
                        kind,
                        pos,
                        health: 20,
                    });
                    break;
                }
            }
        }
    }

    pub fn actor_at(&self, pos: Pos) -> Option<usize> {
        self.actors.iter().position(|a| a.pos == pos)
    }

    fn can_enter(&self, pos: Pos) -> bool {
        self.map.is_walkable(pos) && self.actor_at(pos).is_none()
    }

    /// Applies the player's action. Returns whether a turn passed.
    pub fn act(&mut self, action: Action) -> bool {
        match action {
            Action::NewGame => {
                self.new_level();
                false
            }
            Action::Wait => {
                self.end_turn();
                true
            }
            Action::Move(dx, dy) => {
                let target = self.actors[0].pos.offset(dx, dy);
                if !self.can_enter(target) {
                    // Bumping into a wall or a monster costs nothing, for now.
                    return false;
                }
                self.actors[0].pos = target;
                self.end_turn();
                true
            }
        }
    }

    fn end_turn(&mut self) {
        let player = self.actors[0].pos;
        for i in 1..self.actors.len() {
            let me = self.actors[i].pos;
            let steps = match self.actors[i].kind {
                Kind::Chaser => towards(me, player),
                Kind::Wanderer | Kind::Player => {
                    let dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)];
                    vec![*self.rng.choose(&dirs).unwrap()]
                }
            };
            if let Some(&(dx, dy)) = steps
                .iter()
                .find(|&&(dx, dy)| self.can_enter(me.offset(dx, dy)))
            {
                self.actors[i].pos = me.offset(dx, dy);
            }
        }
        self.turn += 1;
    }
}

/// Single steps that close the distance to `target`, best first.
fn towards(from: Pos, target: Pos) -> Vec<(i32, i32)> {
    let dx = (target.x - from.x).signum();
    let dy = (target.y - from.y).signum();
    let horizontal = (dx, 0);
    let vertical = (0, dy);
    let mut steps = if (target.x - from.x).abs() >= (target.y - from.y).abs() {
        vec![horizontal, vertical]
    } else {
        vec![vertical, horizontal]
    };
    steps.retain(|&s| s != (0, 0));
    steps
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::map::Tile;

    #[test]
    fn everyone_starts_on_floor_and_apart() {
        for seed in 0..50 {
            let game = Game::new(seed);
            for (i, a) in game.actors.iter().enumerate() {
                assert!(game.map.is_walkable(a.pos), "seed {seed}");
                assert_eq!(game.actor_at(a.pos), Some(i), "seed {seed}: overlap");
            }
            assert_eq!(game.player().kind, Kind::Player);
        }
    }

    #[test]
    fn walls_block_the_player() {
        let mut game = Game::new(1);
        game.map = Map::filled(5, 5, Tile::Wall);
        game.map.set(Pos::new(2, 2), Tile::Floor);
        game.map.set(Pos::new(3, 2), Tile::Floor);
        game.actors.truncate(1);
        game.actors[0].pos = Pos::new(2, 2);

        assert!(!game.act(Action::Move(0, -1)));
        assert_eq!(game.player().pos, Pos::new(2, 2));
        assert!(game.act(Action::Move(1, 0)));
        assert_eq!(game.player().pos, Pos::new(3, 2));
        assert_eq!(game.turn, 1);
    }

    #[test]
    fn chaser_closes_in_on_an_open_floor() {
        let mut game = Game::new(1);
        game.map = Map::filled(20, 20, Tile::Floor);
        game.actors.truncate(1);
        game.actors[0].pos = Pos::new(2, 2);
        game.actors.push(Actor {
            kind: Kind::Chaser,
            pos: Pos::new(10, 7),
            health: 20,
        });
        for _ in 0..12 {
            game.act(Action::Wait);
        }
        // Stops adjacent: it can't walk into the player.
        assert_eq!(game.actors[1].pos.manhattan(game.player().pos), 1);
    }

    #[test]
    fn same_seed_same_game() {
        let a = Game::new(99);
        let b = Game::new(99);
        let pa: Vec<Pos> = a.actors.iter().map(|x| x.pos).collect();
        let pb: Vec<Pos> = b.actors.iter().map(|x| x.pos).collect();
        assert_eq!(pa, pb);
    }
}
