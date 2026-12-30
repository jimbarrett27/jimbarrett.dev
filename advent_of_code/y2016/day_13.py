from advent_of_code.input import get_input


def part_1():

    favourite_number = int(get_input(2016, 13))

    target = (31,39)
    # target = (7,4)

    position_to_is_open = {(1,1): True}

    def _get_is_open(pos):
        x, y = pos
        val = (x*x) + (3*x) + (2*x*y) + y + (y*y) + favourite_number
        bin_string = bin(val)[2:]
        return sum(map(int, bin_string)) % 2 == 0

    current_positions = [(1,1)]
    possible_moves = [(1,0), (-1,0), (0, 1), (0, -1)]
    n_steps = 0
    while True:
        n_steps += 1
        new_positions = []
        for position in current_positions:
            for move in possible_moves:
                new_position = (position[0] + move[0], position[1] + move[1])

                if new_position == target:
                    return n_steps

                if min(new_position) < 0:
                    continue

                if new_position in position_to_is_open:
                    continue

                is_open = _get_is_open(new_position)
                position_to_is_open[new_position] = is_open

                if is_open:
                    new_positions.append(new_position)

        current_positions = new_positions




def part_2():

    favourite_number = int(get_input(2016, 13))
    
    position_to_is_open = {(1,1): True}

    def _get_is_open(pos):
        x, y = pos
        val = (x*x) + (3*x) + (2*x*y) + y + (y*y) + favourite_number
        bin_string = bin(val)[2:]
        return sum(map(int, bin_string)) % 2 == 0

    current_positions = [(1,1)]
    possible_moves = [(1,0), (-1,0), (0, 1), (0, -1)]
    n_steps = 0
    while True:
        n_steps += 1
        new_positions = []
        for position in current_positions:
            for move in possible_moves:
                new_position = (position[0] + move[0], position[1] + move[1])

                if min(new_position) < 0:
                    continue

                if new_position in position_to_is_open:
                    continue

                is_open = _get_is_open(new_position)
                position_to_is_open[new_position] = is_open

                if is_open:
                    new_positions.append(new_position)

        current_positions = new_positions

        if n_steps == 50:
            break

    return sum(position_to_is_open.values())
