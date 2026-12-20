"""Circular Primes"""

from project_euler.lib.primes import Primes

def solve():

    max_num = 1_000_000

    primes = Primes(max_num)
    all_primes = {p for p in primes.prime_gen()}

    circular_prime_count = 0
    for prime in all_primes:

        prime_str = str(prime)

        if all(int(prime_str[i:] + prime_str[:i]) in all_primes for i in range(len(prime_str))):
            circular_prime_count += 1

    return circular_prime_count