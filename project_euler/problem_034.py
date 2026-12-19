"""Digit Factorials"""

from math import factorial

def solve():

    i = 3
    num_len = 1

    digit_to_factorial = {str(i): factorial(i) for i in range(10)}

    relevant_nums = []
    while True:

        if len(str(i)) > num_len:
            num_len = len(str(i))
            if num_len * digit_to_factorial['9'] < i:
                break

        factorial_sum = sum(map(digit_to_factorial.get, str(i)))

        if factorial_sum == i:
            relevant_nums.append(i)
            print(i, relevant_nums)

        i+= 1

    return sum(relevant_nums)


        
