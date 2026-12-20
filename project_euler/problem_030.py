"""Digit Fifth Powers"""

def solve():

    power = 5

    tot = 0
    digits_to_their_powers = {str(i): i**power for i in range(10)}
    current_pow_len = 1
    i = 2
    while True:

        num_str = str(i)
        if len(num_str) > current_pow_len:
            current_pow_len = len(num_str)
            if current_pow_len * (9**power) < i:
                break
        
        if sum(map(digits_to_their_powers.get, str(i))) == i:
            tot += i

        i += 1

    return tot

