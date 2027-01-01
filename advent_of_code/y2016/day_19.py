from advent_of_code.input import get_input
from collections import deque

def part_1():
    
    puzzle_input = int(get_input(2016, 19))

    elf_has_presents = [True] * puzzle_input
    current_elf = -1
    eliminate_next_elf = False
    remaining_elves = puzzle_input
    while remaining_elves > 1:
        
        current_elf = (current_elf + 1) % puzzle_input

        if not elf_has_presents[current_elf]:
            continue

        if eliminate_next_elf:
            elf_has_presents[current_elf] = False
            eliminate_next_elf = False
            remaining_elves -= 1
            continue

        eliminate_next_elf = True

    return elf_has_presents.index(True) + 1

def part_2():

    puzzle_input = int(get_input(2016, 19))

    first_half = deque(range(puzzle_input //2))
    second_half = deque(range(puzzle_input //2, puzzle_input))

    for i in range(puzzle_input - 1):

        second_half.popleft()

        if len(first_half) > 0:
            to_move = first_half[0]
            first_half.popleft()
            second_half.append(to_move)

        if len(first_half) != (puzzle_input - i - 1) // 2:
            to_move = second_half[0]
            first_half.append(to_move)
            second_half.popleft()

    if len(first_half) > 0:
        return first_half[0] + 1
    else:
        return second_half[0] + 1


