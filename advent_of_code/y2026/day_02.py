from advent_of_code.input import get_input
from itertools import cycle
from copy import deepcopy

def part_1():
    puzzle_input = get_input(2026, 2).strip()

    rainbow = cycle('roygbv')

    total_dist = 0
    current_instruction = next(rainbow)
    for instruction in puzzle_input:
        dist = 0
        while (current_instruction != instruction) or (dist == 0):
            current_instruction = next(rainbow)
            dist += 1

        total_dist += dist

    return total_dist

def part_2():

    puzzle_input = get_input(2026, 2).strip()

    remaining_instructions = list(puzzle_input)

    total_dist = 0

    rainbow = cycle('roygbv')
    current_instruction = next(rainbow)

    while len(remaining_instructions) > 0: 

        best_instruction = None
        best_dist = 0
        best_state = None
        for instruction in set(remaining_instructions):

            current_state = deepcopy(rainbow)

            dist = 0
            while (current_instruction != instruction) or (dist == 0):
                current_instruction = next(current_state)
                dist += 1
            
            if dist > best_dist:
                best_dist = dist
                best_instruction = instruction
                best_state = current_state

        remaining_instructions.remove(best_instruction)
        rainbow = best_state
        total_dist += best_dist

    return total_dist