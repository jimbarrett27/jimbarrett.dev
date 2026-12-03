"""Maximum Path Sum II"""

from project_euler.lib.data import get_data

def solve():

    raw_triangle = get_data("0067_triangle.txt")

    triangle = list(map(lambda x: list(map(int, x.split())), raw_triangle.splitlines()))
    max_tots = list(triangle[0])
    for row in triangle[1:]:
        new_max_tots = []
        for i in range(len(row)):
            if i == 0:
                new_max_tots.append(max_tots[0] + row[0])
            elif i == len(row) - 1:
                new_max_tots.append(max_tots[-1] + row[-1])
            else:
                new_max_tots.append(max(max_tots[i-1], max_tots[i]) + row[i])

        max_tots = new_max_tots

    return max(max_tots)