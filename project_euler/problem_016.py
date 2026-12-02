"""Power Digit Sum"""


def solve():

    exp = 1000
    tot = 2**exp
    tot_str = str(tot)
    return sum(map(int, tot_str))
