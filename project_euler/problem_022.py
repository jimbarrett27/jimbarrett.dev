"""<Problem title>"""

from project_euler.lib.data import get_data
from string import ascii_lowercase

def solve():

    data = get_data("0022_names.txt")

    letter_to_score = {letter: i+1 for i, letter in enumerate(ascii_lowercase)}

    names = [n.lower() for n in sorted(data[1:-2].split('","'))]

    total = 0
    for i, name in enumerate(names):
        name_score = sum(letter_to_score[l] for l in name) * (i+1)
        total += name_score

    return total
