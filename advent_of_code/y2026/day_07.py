from advent_of_code.input import get_input
import matplotlib.pyplot as plt
from collections import Counter

def part_1():
    puzzle_input = get_input(2026, 7)
#     puzzle_input = """A is at 10606,13707
# B is +17,-161 from A
# C is -91,+60 from D
# E is at 10379,13888
# G is +0,-0 from H
# SHOVEL is between F and C
# F is at 9960,13817
# D is between E and B
# """

    location_to_coord = {}
    while 'SHOVEL' not in location_to_coord.keys():

        print(len(location_to_coord))

        for line in puzzle_input.splitlines():
            components = line.split()
            location = components[0]
            if location in location_to_coord:
                continue

            if "is at" in line:
                coords = tuple(map(int, components[3].split(',')))
                location_to_coord[location] = coords

            elif "from" in line:
                other_location = components[-1]
                if other_location not in location_to_coord:
                    continue

                translation_vector = tuple(map(int, components[2].split(',')))
                other_coord = location_to_coord[other_location]
                location_to_coord[location] = (other_coord[0] + translation_vector[0], other_coord[1] + translation_vector[1])

            elif "between" in line:
                other_location_1 = components[-3]
                other_location_2 = components[-1]

                if (other_location_1 not in location_to_coord) or (other_location_2 not in location_to_coord):
                    continue

                other_coord_1 = location_to_coord[other_location_1]
                other_coord_2 = location_to_coord[other_location_2]

                translation_vector = ((other_coord_2[0] - other_coord_1[0])//2, (other_coord_2[1] - other_coord_1[1]) //2 )
                
                location_to_coord[location] = (other_coord_1[0] + translation_vector[0], other_coord_1[1] + translation_vector[1])

    return str(location_to_coord['SHOVEL'])[1:-1].replace(' ', '')

def part_2():

    pass

    