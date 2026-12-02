"""Prime sieve."""


class Primes:

    sieve: list[bool]

    def _init_sieve(n_tot: int) -> list[bool]:

        sieve = [True] * n_tot
        sieve[0] = False

        next_prime = 2
        while next_prime < n_tot // 2:

            for i in range(2*next_prime, n_tot, next_prime):
                sieve[i] = False

            for i in range(next_prime+1, n_tot):
                if sieve[i]:
                    next_prime = i
                    break

        return sieve


    def __init__(self, n_primes: int):

        self.sieve = Primes._init_sieve(n_primes)

    def prime_gen(self):

        for i in range(2, len(self.sieve)):
            if self.sieve[i]:
                yield i
