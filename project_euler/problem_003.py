"""Largest Prime Factor"""

from project_euler.lib.primes import Primes


def solve():

    num = 600851475143
    
    primes = Primes(int(num ** 0.5) + 1)

    prime_factors = []
    for prime in primes.prime_gen():

        if num % prime == 0:
            while (num % prime) == 0:
                prime_factors.append(prime)
                num /= prime

        if num == 1:
            break
    
    return max(prime_factors)
