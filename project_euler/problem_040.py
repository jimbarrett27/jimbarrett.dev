"""Champernowne's Constant"""


def solve():

    fractional_str = ''
    i = 1
    while len(fractional_str) < 1_000_000:
        fractional_str += str(i)
        i+=1

    res = 1
    for ind in [1,10,100, 1000, 10000, 100000, 1000000]:
        res *= int(fractional_str[ind-1])

    return res