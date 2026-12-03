"""Highly Divisible Triangular Number"""

from project_euler.lib.factors import get_all_proper_factors

def triangle_gen():

    i = 1
    tot = 1
    while True:
        yield tot
        i += 1
        tot += i 

def solve():

    n_factors = 500
    for num in triangle_gen():

        all_factors = {1,num}
        i = 2
        ceiling = num // 2
        while i < ceiling:
            if num % i == 0:
                all_factors.update({i, num //i})
                ceiling = num // i

            i += 1
        if len(all_factors) > n_factors:
            break

    return num
