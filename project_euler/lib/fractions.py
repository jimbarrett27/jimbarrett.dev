from project_euler.lib.factors import get_all_proper_divisors

def simplify_fraction(numerator: int, denominator: int) -> tuple[int, int]:

    numerator_factors = get_all_proper_divisors(numerator)
    denominator_factors = get_all_proper_divisors(denominator)
    numerator_factors.remove(1)
    denominator_factors.remove(1)

    factors_in_common = set(numerator_factors) & set(denominator_factors)

    if len(factors_in_common) == 0:
        return numerator, denominator

    for factor in factors_in_common:
        while numerator % factor == 0 and denominator % factor == 0:
            numerator //= factor
            denominator //= factor

    return numerator, denominator