from advent_of_code.input import get_input


def part_1():


    puzzle_input = get_input(2026, 3)

    grid = []
    for row in puzzle_input.splitlines():
        grid_row = []
        for char in row:
            if char == '#':
                grid_row.append(True)
            else:
                grid_row.append(False)
        grid.append(grid_row)

    square_count = 0
    for i in range(len(grid)):
        for j in range(len(grid[i])):

            if not grid[i][j]:
                continue

            for k in range(1,len(grid[i]) - j):
                if not grid[i][j+k]:
                    continue

                if (i + k < len(grid)) and (j + k < len(grid[i])) and grid[i+k][j] and grid[i+k][j+k]:
                    # print((i,j), (i, j+k), (i+k, j), (i+k, j+k))
                    square_count += 1

    return square_count


test_inputs = [
    r"""#...#
.....
.....
.....
#...#
""",
    r""".#...
....#
.....
#....
...#.
""",
    r"""..#..
.....
#...#
.....
..#..
""",
    r"""....#..
.......
#......
.......
......#
.......
..#....
""",
    r"""#..#..#
.......
.......
#..#..#
.......
.......
#..#..#
""",
    r"""..#....
....#..
.#....#
...#...
#....#.
..#....
....#..
""",
    r"""#.###
.##.#
##.##
.#.#.
.##.#
""",
    r"""#######
#######
#######
#######
#######
#######
#######
"""
]

def part_2():

    puzzle_input = get_input(2026, 3)

    points = set()
    for i, row in enumerate(puzzle_input.splitlines()):
        for j, char in enumerate(row):
            if char == '#':
                points.add((i,j))

    all_squares = set()
    for p1 in points:
        for p2 in points:

            if p1 == p2:
                continue
            vec = (p2[0]-p1[0], p2[1]- p1[1])
            rot_vec = (-1*vec[1], vec[0])

            p3 = (p1[0] + rot_vec[0], p1[1] + rot_vec[1])
            p4 = (p3[0] + vec[0], p3[1] + vec[1])

            potential_square = tuple(sorted([p1,p2,p3,p4])) 
            if all(p in points for p in [p1, p2, p3, p4]):
                all_squares.add(potential_square)

    return len(all_squares)
