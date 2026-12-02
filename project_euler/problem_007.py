"""10 001st Prime"""
from project_euler.lib.primes import Primes

def solve():

    nth = 10_001

    primes = Primes(10_000_000)
    prime_gen = primes.prime_gen()
    for _ in range(nth-1):
        next(prime_gen)

    return next(prime_gen)



