"""Double-base Palindromes"""


def solve():

    tot = 0
    for i in range(1_000_000):
        dec_str = str(i)

        if dec_str != dec_str[::-1]:
            continue

        bin_str = bin(i)[2:]

        if bin_str != bin_str[::-1]:
            continue

        tot += i

    return tot