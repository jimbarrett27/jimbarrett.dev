from advent_of_code.input import get_input
from dataclasses import dataclass
from itertools import combinations

@dataclass(frozen=True, order=True)
class Thing:

    current_floor: int
    element: str
    thing: str


def degenerate_position(things):

    element_to_ind = {}
    current_ind = 0
    degenerate_things = []
    for thing in sorted(things):
        if thing.element not in element_to_ind:
            element_to_ind[thing.element] = current_ind
            current_ind += 1

        degenerate_things.append(Thing(thing.current_floor, str(element_to_ind[thing.element]), thing.thing))

    return tuple(degenerate_things)

def validate_position(position):
    things = position[1]
    for floor in range(4):
        chips_on_floor = {thing.element for thing in things if thing.current_floor == floor and thing.thing == 'microchip'}
        gens_on_floor = {thing.element for thing in things if thing.current_floor == floor and thing.thing == 'generator'}

        if len(gens_on_floor) == 0:
            continue
        if len(chips_on_floor) == 0:
            continue

        chips_with_generators = gens_on_floor & chips_on_floor
        if len(chips_on_floor) > len(chips_with_generators):
            return False

    return True


def part_1():

    puzzle_input = get_input(2016, 11)

    setup = []
    for i, line in enumerate(puzzle_input.splitlines()):

        words = line.split()
        for j, word in enumerate(words):

            if "microchip" in word:
                setup.append(Thing(i, words[j-1].replace('-compatible', ''), "microchip"))
            elif "generator" in word:
                setup.append(Thing(i, words[j-1], "generator"))


    starting_pos = (0, degenerate_position(setup))
    target_pos = (3, degenerate_position(([Thing(3, thing.element, thing.thing) for thing in setup])))

    seen_positions = {starting_pos}
    current_positions = {starting_pos}

    steps = 0
    while target_pos not in seen_positions:
        
        new_positions = set()
        for position in current_positions:

            elevator_floor = position[0]
            things = position[1]
            things_to_move = [thing for thing in things if thing.current_floor == elevator_floor]

            for move_thing in things_to_move:
                other_things = [thing for thing in things if thing != move_thing]

                if elevator_floor > 0:
                    new_floor = elevator_floor - 1
                    new_thing = Thing(new_floor, move_thing.element, move_thing.thing)
                    new_pos = (new_floor, degenerate_position(other_things + [new_thing]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)

                if elevator_floor < 3:
                    new_floor = elevator_floor + 1
                    new_thing = Thing(new_floor, move_thing.element, move_thing.thing)
                    new_pos = (new_floor, degenerate_position(other_things + [new_thing]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)

            for thing1, thing2 in combinations(things_to_move, 2):
                other_things = [thing for thing in things if thing not in {thing1, thing2}]

                if elevator_floor > 0:
                    new_floor = elevator_floor - 1
                    new_thing1 = Thing(new_floor, thing1.element, thing1.thing)
                    new_thing2 = Thing(new_floor, thing2.element, thing2.thing)

                    new_pos = (new_floor, degenerate_position(other_things + [new_thing1, new_thing2]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)

                if elevator_floor < 3 :
                    new_floor = elevator_floor + 1
                    new_thing1 = Thing(new_floor, thing1.element, thing1.thing)
                    new_thing2 = Thing(new_floor, thing2.element, thing2.thing)
                    new_pos = (new_floor, degenerate_position(other_things + [new_thing1, new_thing2]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)


        current_positions = new_positions
        seen_positions.update(new_positions)

        steps += 1

    return steps

def part_2():

    puzzle_input = get_input(2016, 11)
    
    setup = []
    setup.append(Thing(0, 'elerium', 'generator'))
    setup.append(Thing(0, 'elerium', 'microchip'))
    setup.append(Thing(0, 'dilithium', 'generator'))
    setup.append(Thing(0, 'dilithium', 'microchip'))
    
    for i, line in enumerate(puzzle_input.splitlines()):

        words = line.split()
        for j, word in enumerate(words):

            if "microchip" in word:
                setup.append(Thing(i, words[j-1].replace('-compatible', ''), "microchip"))
            elif "generator" in word:
                setup.append(Thing(i, words[j-1], "generator"))


    starting_pos = (0, degenerate_position(setup))
    target_pos = (3, degenerate_position(([Thing(3, thing.element, thing.thing) for thing in setup])))

    seen_positions = {starting_pos}
    current_positions = {starting_pos}

    steps = 0
    while target_pos not in seen_positions:
        
        new_positions = set()
        for position in current_positions:

            elevator_floor = position[0]
            things = position[1]
            things_to_move = [thing for thing in things if thing.current_floor == elevator_floor]

            for move_thing in things_to_move:
                other_things = [thing for thing in things if thing != move_thing]

                if elevator_floor > 0:
                    new_floor = elevator_floor - 1
                    new_thing = Thing(new_floor, move_thing.element, move_thing.thing)
                    new_pos = (new_floor, degenerate_position(other_things + [new_thing]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)

                if elevator_floor < 3:
                    new_floor = elevator_floor + 1
                    new_thing = Thing(new_floor, move_thing.element, move_thing.thing)
                    new_pos = (new_floor, degenerate_position(other_things + [new_thing]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)

            for thing1, thing2 in combinations(things_to_move, 2):
                other_things = [thing for thing in things if thing not in {thing1, thing2}]

                if elevator_floor > 0:
                    new_floor = elevator_floor - 1
                    new_thing1 = Thing(new_floor, thing1.element, thing1.thing)
                    new_thing2 = Thing(new_floor, thing2.element, thing2.thing)

                    new_pos = (new_floor, degenerate_position(other_things + [new_thing1, new_thing2]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)

                if elevator_floor < 3 :
                    new_floor = elevator_floor + 1
                    new_thing1 = Thing(new_floor, thing1.element, thing1.thing)
                    new_thing2 = Thing(new_floor, thing2.element, thing2.thing)
                    new_pos = (new_floor, degenerate_position(other_things + [new_thing1, new_thing2]))

                    if new_pos not in seen_positions and validate_position(new_pos):
                        new_positions.add(new_pos)


        current_positions = new_positions
        seen_positions.update(new_positions)

        steps += 1

    return steps
