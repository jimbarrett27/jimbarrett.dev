"""Sum Square Difference"""


def solve():

    top_num = 100

    return (sum(range(1, top_num+1))**2) - sum(x**2 for x in range(1, top_num+1))
