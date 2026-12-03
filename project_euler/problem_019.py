"""Counting Sundays"""
from datetime import date

def solve():

    start = date(1901, 1, 1)
    end = date(2000, 12, 31)

    n_sundays = 0
    for day in range(start.toordinal(), end.toordinal() + 1):

        the_date = date.fromordinal(day)
        if the_date.isoweekday() == 7 and the_date.day == 1:
            print(the_date)
            n_sundays += 1

    return n_sundays