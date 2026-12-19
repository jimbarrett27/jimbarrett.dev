"""Pandigital Prime"""

from project_euler.lib.primes import Primes

def solve():

    primes = Primes(100_000_000)

    pandigital_primes = set()
    for prime in primes.prime_gen():

        prime_str = str(prime)

        digits_present = set(prime_str)
        compare_set = {str(i+1) for i in range(len(prime_str))}

        if digits_present == compare_set:
            pandigital_primes.add(prime)

    return max(pandigital_primes)