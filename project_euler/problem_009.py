"""Special Pythagorean Triplet"""


def solve():

    for c in range(1,999):
        for b in range(1, 1000 - c):

            a = 1000 - c - b

            if (a**2) + (b**2) == (c**2):
                print(a,b,c)
                return a*b*c 