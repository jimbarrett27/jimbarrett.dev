"""Coded Triangle Numbers"""

from project_euler.lib.data import get_data

ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

def solve():

    words = get_data('0042_words.txt')[1:-1].split('","')

    letter_to_score = {letter: i+1 for i, letter in enumerate(ALPHABET)}

    word_scores = []
    for word in words:
        word_scores.append(sum(map(letter_to_score.get, word)))

    max_score = max(word_scores)
    triangle_numbers = [1]
    i = 1
    while triangle_numbers[-1] < max_score:
        i += 1
        triangle_numbers.append(((i+1)*i)//2)
    triangle_numbers= set(triangle_numbers)

    n_triangle_words = 0
    for score in word_scores:
        if score in triangle_numbers:
            n_triangle_words += 1

    return n_triangle_words