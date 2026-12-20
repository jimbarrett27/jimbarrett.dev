"""Distinct Powers"""

def solve():

    max_power = 100

    all_results = set()
    for a in range(2, max_power+1):
        for b in range(2, max_power+1):
            all_results.add(a**b)

    return len(all_results)