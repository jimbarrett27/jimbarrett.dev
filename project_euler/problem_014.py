"""Longest Collatz Sequence"""
from collections import defaultdict

def next_collatz(num):

    if num % 2 == 0:
        num //= 2
    else:
        num = 3*num +1

    return num

def solve():

    num_to_seq_len = defaultdict(list)
    num_to_seq_len[1] = 1

    for i in range(2, 1_000_000):

        new_seq = []
        num = i
        while num not in num_to_seq_len:
            new_seq.append(num)
            num = next_collatz(num)

        len_so_far = num_to_seq_len[num]
        for j, el in enumerate(new_seq[::-1]):
            num_to_seq_len[el] = len_so_far + j + 1

    return max(num_to_seq_len.keys(), key=num_to_seq_len.get)
        
