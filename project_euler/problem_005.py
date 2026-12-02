"""Smallest Multiple"""


def solve():

    inc = 20
    done = False

    num = 0
    while not done:

        num += inc

        for i in range(2,inc+1):
            if not num % i == 0:
                break
        else:
            break

    return num