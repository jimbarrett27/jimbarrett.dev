"""Truncatable Primes"""

from project_euler.lib.primes import Primes

def solve():
    
    primes = Primes(1_000_000)
    all_primes = {p for p in primes.prime_gen()}
    truncatable_primes = set()
    for p in all_primes:

        prime_str = str(p)

        is_truncatable = True
        for i in range(1,len(prime_str)):

            if int(prime_str[i:]) not in all_primes:
                is_truncatable = False
                break
            if int(prime_str[:-i]) not in all_primes:
                is_truncatable = False
                break

        if not is_truncatable:
            continue

        truncatable_primes.add(p)

    truncatable_primes -= {2,3,5,7}

    return sum(truncatable_primes)
