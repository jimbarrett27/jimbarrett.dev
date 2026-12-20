"""Sub-string Divisibility"""

from itertools import permutations

def solve():

    nums = permutations(map(str, range(10)), 10)

    tot = 0
    for num in nums:

        num = ''.join(num)
        if num.startswith('0'):
            continue

        if (
            int(num[7:]) % 17 == 0
            and int(num[6:9]) % 13 == 0
            and int(num[5:8]) % 11 == 0
            and int(num[5:8]) % 11 == 0
            and int(num[4:7]) % 7 == 0
            and int(num[3:6]) % 5 == 0
            and int(num[2:5]) % 3 == 0
            and int(num[1:4]) % 2 == 0
        ):
            tot += int(num)

    return tot
