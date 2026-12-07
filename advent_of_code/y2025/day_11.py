from advent_of_code.input import get_input
from collections import defaultdict

def part_1():
    puzzle_input = """aaa: you hhh
you: bbb ccc
bbb: ddd eee
ccc: ddd eee fff
ddd: ggg
eee: out
fff: out
ggg: out
hhh: ccc fff iii
iii: out""" 

    puzzle_input = get_input(2025, 11)

    input_to_output = defaultdict(list)
    for row in puzzle_input.splitlines():
        ins, outs = row.split(':')
        input_to_output[ins] += outs.strip().split()

    next_keys = ['you']
    n_outs = 0
    while len(next_keys) > 0:
        next_ones = sum([input_to_output[k] for k in next_keys], start=[])
        n_outs += sum(1 for x in next_ones if x == 'out')
        next_keys = [k for k in next_ones if k != 'out']

    return n_outs    


def part_2():
    
    pass