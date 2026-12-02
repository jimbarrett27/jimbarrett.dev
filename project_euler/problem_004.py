"""Largest Palindrome Product"""


def solve():

    max_prod = 0
    for i in range(101, 1000):
        for j in range(100, i):

            prod = i*j

            if prod < max_prod:
                continue

            prod_str = str(prod)
            if prod_str == prod_str[::-1]:
                max_prod = prod


    return max_prod
        

