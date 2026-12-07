from advent_of_code.input import get_input
from itertools import combinations

def part_1():
    
    puzzle_input = get_input(2025, 9)

#     puzzle_input = """7,1
# 11,1
# 11,7
# 9,7
# 9,5
# 2,5
# 2,3
# 7,3"""

    pairs = [tuple(map(int, row.split(','))) for row in puzzle_input.splitlines()]

    max_area = 0
    for p1, p2 in combinations(pairs, 2):
        area = (abs(p1[0]-p2[0])+1) * (abs(p1[1]-p2[1])+1)
        if area > max_area:
            max_area = area

    return max_area

def part_2():
    
    pass
    