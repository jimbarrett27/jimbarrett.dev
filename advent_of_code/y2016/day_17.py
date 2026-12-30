from advent_of_code.input import get_input
from hashlib import md5

def part_1():

    password = get_input(2016, 17).strip()

    letter_to_move = {
        'U': (0, -1),
        'L': (-1, 0),
        'D': (0, 1),
        'R': (1, 0)
    }

    path_to_current_position = {'': (0,0)}

    while True:

        new_path_to_position = {}
        for path, current_position in path_to_current_position.items():

            if current_position == (3,3):
                return path

            hash = md5(f'{password}{path}'.encode('utf-8')).hexdigest()
            
            available_directions = []
            for c, direction in zip(hash[:4], list('UDLR')):
                if c in 'bcdef':
                    available_directions.append(direction)

            if len(available_directions) == 0:
                continue

            for direction in available_directions:
                new_path = path + direction
                move = letter_to_move[direction]
                new_pos = current_position[0] + move[0], current_position[1] + move[1]

                if 0 <= new_pos[0] <= 3 and 0 <= new_pos[1] <= 3:
                    new_path_to_position[new_path] = new_pos 
        
        path_to_current_position = new_path_to_position

def part_2():

    password = get_input(2016, 17).strip()
    
    letter_to_move = {
        'U': (0, -1),
        'L': (-1, 0),
        'D': (0, 1),
        'R': (1, 0)
    }

    path_to_current_position = {'': (0,0)}

    path_lengths = []

    while len(path_to_current_position) > 0:

        new_path_to_position = {}
        for path, current_position in path_to_current_position.items():

            if current_position == (3,3):
                path_lengths.append(len(path))
                continue

            hash = md5(f'{password}{path}'.encode('utf-8')).hexdigest()
            
            available_directions = []
            for c, direction in zip(hash[:4], list('UDLR')):
                if c in 'bcdef':
                    available_directions.append(direction)

            if len(available_directions) == 0:
                continue

            for direction in available_directions:
                new_path = path + direction
                move = letter_to_move[direction]
                new_pos = current_position[0] + move[0], current_position[1] + move[1]

                if 0 <= new_pos[0] <= 3 and 0 <= new_pos[1] <= 3:
                    new_path_to_position[new_path] = new_pos 
        
        path_to_current_position = new_path_to_position

    return max(path_lengths)