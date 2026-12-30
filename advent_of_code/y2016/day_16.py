from advent_of_code.input import get_input


def part_1():

    initial_str = get_input(2016, 16).strip()
    length_to_fill = 272

    def generate_next(s: str):
        return f"{s}0{''.join('1' if c == '0' else '0' for c in s[::-1])}"

    def checksum(s):

        while len(s) % 2 == 0:
            new_s = ''
            for c1, c2 in zip(s[::2], s[1::2]):
                new_s += '1' if c1 == c2 else '0'
            s = new_s
        return s

    s = initial_str
    while len(s) < length_to_fill:
        s = generate_next(s)

    return checksum(s[:length_to_fill])

def part_2():

    initial_str = get_input(2016, 16).strip()
    length_to_fill = 35651584

    def generate_next(s: str):
        return f"{s}0{''.join('1' if c == '0' else '0' for c in s[::-1])}"

    def checksum(s):

        while len(s) % 2 == 0:
            new_s = ''
            for c1, c2 in zip(s[::2], s[1::2]):
                new_s += '1' if c1 == c2 else '0'
            s = new_s
        return s

    s = initial_str
    while len(s) < length_to_fill:
        s = generate_next(s)

    return checksum(s[:length_to_fill])
