"""Digit Cancelling Fractions"""

from project_euler.lib.fractions import simplify_fraction

def solve():

    examples = set()
    for denominator in range(10, 100):
        for numerator in range(10, denominator):

            num_str = str(numerator)
            den_str = str(denominator)

            if num_str.endswith('0') and den_str.endswith('0'):
                continue

            digits_in_common = set(num_str) & set(den_str)
            if len(digits_in_common) == 0:
                continue

            for d in digits_in_common:
                new_num_str = num_str.replace(d, '')
                new_den_str = den_str.replace(d, '')

                if len(new_num_str) == 0 or len(new_den_str) == 0 or new_den_str == '0' or new_num_str == '0':
                    continue

                if  int(new_num_str) / int(new_den_str) == numerator / denominator:
                    examples.add((numerator,denominator))
    num_prod = 1
    den_prod = 1
    for num, den in examples:
        num_prod *= num
        den_prod *= den

    return simplify_fraction(num_prod, den_prod)[1]