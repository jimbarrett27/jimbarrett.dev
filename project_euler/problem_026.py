"""Reciprocal Cycles"""

def solve():

    max_num = 1000

    max_repeating = 0
    max_repeating_denom = None
    seen_denoms = set()
    for denom in range(2, max_num):

        while denom % 2 == 0:
            denom //= 2
        while denom % 5 == 0:
            denom //= 5
        if denom == 1 or denom in seen_denoms:
            continue

        seen_denoms.add(denom)
        
        for i in range(1,max_num):
            if (10**i) % denom == 1:
                break

        if i > max_repeating:
            max_repeating = i
            max_repeating_denom = denom

    return max_repeating_denom

