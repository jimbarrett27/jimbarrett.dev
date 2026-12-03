"""Summation of Primes"""

from project_euler.lib.primes import Primes

def solve():

    up_to = 2_000_000
    primes = Primes(up_to)
    return sum(primes.prime_gen())
