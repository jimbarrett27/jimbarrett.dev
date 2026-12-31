from advent_of_code.input import get_input


def part_1():
    
    puzzle_input = int(get_input(2016, 19))

    return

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

    pass
