from advent_of_code.input import get_input
from itertools import combinations_with_replacement, cycle

def part_1():
    puzzle_input = get_input(2026, 4)
    puzzle_input = """rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???
"""

    tot = 0
    for line in puzzle_input.splitlines():

        line = line.strip('?')

        if len(line) <= 1:
            tot += 1

        all_letters_present = set(line)

        done = False
        for window_size in range(len(all_letters_present), len(line) + 1):
            all_possibilities = (c for c in combinations_with_replacement(all_letters_present, window_size) if c[0] == line[0])

            for possibility in all_possibilities:
                if all(c1 == c2 or c1 == '?' for c1, c2 in zip(line, possibility)):
                    done = True
                    break

            if done:
                break

        print(line, possibility)
        tot += len(possibility)
                    
    return tot




def part_2():
    pass
