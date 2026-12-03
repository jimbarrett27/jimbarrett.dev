from project_euler.lib.primes import Primes
import hypothesis.strategies as st
from hypothesis import given
from math import prod

@given(num=st.integers(2, 10000))
def test_primes_multiply_back_to_num(num):

    primes = Primes(10000)
    factors = primes.get_prime_factors(num)
    assert prod(factors) == num
