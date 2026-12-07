from advent_of_code.input import get_input
from itertools import product, cycle

def part_1():
    puzzle_input = get_input(2026, 4)

    tot = 0
    for line in puzzle_input.splitlines():

        all_letters_present = list(set(line))
        
        if '?' in all_letters_present:
            all_letters_present.remove('?')

        if len(all_letters_present) <= 1:
            tot += 1
            continue

        all_letters_present = list(all_letters_present)
        done = False
        for window_size in range(len(all_letters_present), len(line) + 1):
            all_possibilities = ["".join(c) for c in product(all_letters_present, repeat=window_size)]

            for possibility in all_possibilities:
                if all(c1 == c2 or c1 == '?' for c1, c2 in zip(line, cycle(possibility))):
                    done = True
                    break

            if done:
                break

        tot += len(possibility)
                    
    return tot




def part_2():

    puzzle_input = get_input(2026, 4)

    long_barcode = ''.join(puzzle_input.splitlines())

    done = False
    sequence_length = 2
    while not done:

        print(sequence_length)

        valid = True
        for i in range(sequence_length):
            relevant_bits = long_barcode[i::sequence_length]

            all_seen = set(relevant_bits)

            if len(all_seen) > 2:
                valid = False
                break
            elif '?' not in all_seen:
                valid = False
                break

        if valid:
            return sequence_length

        sequence_length += 1