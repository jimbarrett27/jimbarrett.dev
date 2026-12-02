"""Lattice Paths"""

from math import comb

def solve():

    grid_size = 20
    return comb(2*grid_size, grid_size)

