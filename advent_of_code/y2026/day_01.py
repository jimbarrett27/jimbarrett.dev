from advent_of_code.input import get_input
from collections import Counter

def part_1():
    
    puzzle_input = get_input(2026, 1)

    numbers = map(int, puzzle_input.splitlines())
    counts = Counter(numbers)
    most_common = counts.most_common(3)

    return most_common[0][0] * most_common[1][0] * most_common[2][0]  

def part_2():

    puzzle_input = get_input(2026, 1)
    
    numbers = map(int, puzzle_input.splitlines())
    counts = Counter(numbers)

    sorted_keys = sorted(counts.keys(), key=lambda x: counts.get(x))

    return sorted_keys[0] * sorted_keys[1] * sorted_keys[2]
