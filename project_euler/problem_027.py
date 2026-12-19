"""Quadratic Primes"""

from project_euler.lib.primes import Primes

def solve():

    primes = Primes(10_000_000)

    all_primes = {p for p in primes.prime_gen()}

    max_gen = 1
    max_a = 1
    max_b = 1
    for a in range(-999, 1000):
        for b in range(-1000, 1001):
            for i in range(1000000):
                if (i**2) + (a*i) + b not in all_primes:
                    break
                if i > max_gen:
                    max_gen = i
                    max_a = a
                    max_b = b

    return max_a * max_b

