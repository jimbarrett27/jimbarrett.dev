"""Pandigital Products"""

def solve():

    valid_prods = set()
    digits = {str(i) for i in range(1,10)}
    for m1 in range(10000):
        for m2 in range(m1):
            nums = f'{m1}{m2}{m1*m2}'
            if len(nums) == 9 and set(nums) == digits:
                print(m1, m2, m1*m2)
                valid_prods.add(m1*m2)
    return sum(valid_prods)