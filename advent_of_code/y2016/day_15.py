from advent_of_code.input import get_input


def part_1():

    puzzle_input = get_input(2016, 15)

    disk_to_n_positions = {}
    disk_to_current_position = {}
    for row in puzzle_input.splitlines():
        words = row.split()
        disk_number = int(words[1].replace('#', ''))
        disk_to_n_positions[disk_number] = int(words[3])
        disk_to_current_position[disk_number] = int(words[-1].replace('.',''))


    start_time = 0
    while True:

        print(start_time)

        success = True
        for disk in range(1,len(disk_to_current_position) + 1):
            time_at_disk = start_time + disk

            if (time_at_disk + disk_to_current_position[disk]) % disk_to_n_positions[disk] != 0:
                success = False
                break


        if success:
            break

        start_time += 1

    return start_time

def part_2():

    puzzle_input = get_input(2016, 15)

    disk_to_n_positions = {}
    disk_to_current_position = {}
    for row in puzzle_input.splitlines():
        words = row.split()
        disk_number = int(words[1].replace('#', ''))
        disk_to_n_positions[disk_number] = int(words[3])
        disk_to_current_position[disk_number] = int(words[-1].replace('.',''))


    disk_to_n_positions[disk_number + 1] = 11
    disk_to_current_position[disk_number + 1] = 0

    start_time = 0
    while True:

        print(start_time)

        success = True
        for disk in range(1,len(disk_to_current_position) + 1):
            time_at_disk = start_time + disk

            if (time_at_disk + disk_to_current_position[disk]) % disk_to_n_positions[disk] != 0:
                success = False
                break


        if success:
            break

        start_time += 1

    return start_time
