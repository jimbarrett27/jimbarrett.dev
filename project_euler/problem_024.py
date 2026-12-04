"""Lexicographic Permutations"""
from itertools import permutations

def solve():

    for i, p in enumerate(permutations('0123456789')):
        if i+1 == 1_000_000:
            break

    return int(''.join(p))
