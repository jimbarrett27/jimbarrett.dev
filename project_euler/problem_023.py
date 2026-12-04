"""Non-Abundant Sums"""
from project_euler.lib.factors import get_all_proper_divisors

def solve():

    limit = 28124

    abundant_numbers = set()
    for i in range(1, limit):

        factors = get_all_proper_divisors(i)

        if sum(factors) > i:
            abundant_numbers.add(i)

    possible_sums = set()
    for an1 in abundant_numbers:
        for an2 in abundant_numbers:
            possible_sums.add(an1 + an2)

    tot = 0
    for i in range(1,limit):
        if i not in possible_sums:
            tot += i


    return tot