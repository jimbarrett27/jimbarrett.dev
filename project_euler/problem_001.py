"""Multiples of 3 or 5"""


def solve():
    return sum(filter(lambda x: (x%3 == 0) or (x % 5 ==0),range(1000)))
