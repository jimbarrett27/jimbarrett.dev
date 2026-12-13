from advent_of_code.input import get_input
from collections import defaultdict

def part_1():
    puzzle_input = get_input(2026, 6)
#     puzzle_input = """7-8
# 6-9,8
# 1-4,6
# 5-7,6,2
# 9-2,4
# 3-1
# 8-3
# """

    light_to_connected = defaultdict(set)
    all_nodes = set()
    for line in puzzle_input.splitlines():
        start, targets = line.split('-')

        for target in targets.split(','):
            light_to_connected[start].add(target)
            light_to_connected[target].add(start)
            all_nodes.add(start)
            all_nodes.add(target)

    corner_nodes = {n for n in light_to_connected if len(light_to_connected[n]) == 2}
    edge_nodes = {n for n in light_to_connected if len(light_to_connected[n]) == 3}

    first_node = corner_nodes.pop()
    first_row = [first_node, list(light_to_connected[first_node])[0]]

    used_nodes = set(first_row)

    next_node = -1
    while next_node not in corner_nodes:
        potential_next_nodes = (light_to_connected[first_row[-1]] - used_nodes) & (edge_nodes | corner_nodes)

        next_node = potential_next_nodes.pop()
        used_nodes.add(next_node)
        first_row.append(next_node)

    grid = [first_row]
    grid_len = len(first_row)
    for i in range(1, grid_len):
        new_row = []
        potential_first_node = light_to_connected[grid[i-1][0]] - used_nodes

        first_node = list(potential_first_node)[0]
        used_nodes.add(first_node)
        new_row.append(first_node)

        for j in range(1, grid_len):
            potential_next_nodes = (light_to_connected[new_row[-1]] & light_to_connected[grid[i-1][j]]) - used_nodes

            next_node = list(potential_next_nodes)[0]
            used_nodes.add(next_node)
            new_row.append(next_node)

        grid.append(new_row)
    
    return grid[grid_len // 2][grid_len // 2]

def part_2():

    puzzle_input = get_input(2026, 6)
    fixed_coords = {1: (47,30), 2: (29,59), 3: (56,35)}
    target_coord = 2026

    light_to_connected = defaultdict(set)
    all_nodes = set()
    for line in puzzle_input.splitlines():
        start, targets = line.split('-')

        for target in targets.split(','):
            light_to_connected[start].add(target)
            light_to_connected[target].add(start)
            all_nodes.add(start)
            all_nodes.add(target)

    corner_nodes = {n for n in light_to_connected if len(light_to_connected[n]) == 2}
    edge_nodes = {n for n in light_to_connected if len(light_to_connected[n]) == 3}

    first_node = corner_nodes.pop()
    first_row = [first_node, list(light_to_connected[first_node])[0]]

    used_nodes = set(first_row)

    next_node = -1
    while next_node not in corner_nodes:
        potential_next_nodes = (light_to_connected[first_row[-1]] - used_nodes) & (edge_nodes | corner_nodes)


        next_node = potential_next_nodes.pop()
        used_nodes.add(next_node)
        first_row.append(next_node)

    grid = [first_row]
    grid_len = len(first_row)
    for i in range(1, grid_len):
        new_row = []
        potential_first_node = light_to_connected[grid[i-1][0]] - used_nodes

        first_node = list(potential_first_node)[0]
        used_nodes.add(first_node)
        new_row.append(first_node)

        for j in range(1, grid_len):
            potential_next_nodes = (light_to_connected[new_row[-1]] & light_to_connected[grid[i-1][j]]) - used_nodes

            next_node = list(potential_next_nodes)[0]
            used_nodes.add(next_node)
            new_row.append(next_node)

        grid.append(new_row)

    for _ in range(4):
        new_grid = []
        for i in range(grid_len):
            old_col = [row[i] for row in grid]
            new_grid.append(old_col[::-1])

        node_to_coord = {}
        node_to_coord_trans = {}
        for i in range(grid_len):
            for j in range(grid_len):
                node_to_coord[new_grid[i][j]] = (i,j)
                node_to_coord_trans[new_grid[i][j]] = (j,i)

        for g in node_to_coord, node_to_coord_trans:
            current_1_pos = g['1']
            translation = fixed_coords[1][0] - current_1_pos[0], fixed_coords[1][1] - current_1_pos[1]

            resultant_2_pos = g['2'][0] + translation[0], g['2'][1] + translation[1]
            resultant_3_pos = g['3'][0] + translation[0], g['3'][1] + translation[1]

            if resultant_2_pos == fixed_coords[2] and resultant_3_pos == fixed_coords[3]:
                ans = g[str(target_coord)][0] + translation[0], g[str(target_coord)][1] + translation[1]
                return str(ans)[1:-1].replace(' ','')

        grid = new_grid