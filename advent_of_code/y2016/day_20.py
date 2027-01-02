from advent_of_code.input import get_input


def part_1():
    puzzle_input = get_input(2016, 20)

    ip_ranges = []
    for row in puzzle_input.splitlines():
        ip_ranges.append(tuple(list(map(int, row.split('-')))))
        
    ip_ranges = sorted(ip_ranges, key=lambda x: x[0])

    max_max = 0
    for i in range(1, len(ip_ranges)):
        min_ip, _ = ip_ranges[i]
        _, prev_max = ip_ranges[i-1]

        if prev_max > max_max:
            max_max = prev_max

        if min_ip > max_max + 1:
            break
            
    return max_max + 1


def part_2():
    pass