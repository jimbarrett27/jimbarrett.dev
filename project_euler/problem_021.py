"""Amicable Numbers"""
from project_euler.lib.factors import get_all_proper_divisors

def solve():

    amicable_numbers = set()
    number_to_divisor_sums = {}
    for a in range(1,10_000):

        divisors = get_all_proper_divisors(a)
        a_sum = sum(divisors)
        number_to_divisor_sums[a] = a_sum

        for b in range(1,a):
            b_sum = number_to_divisor_sums[b]

            if a_sum == b and b_sum == a:
                amicable_numbers.update({a, b})
                

    return sum(amicable_numbers)

