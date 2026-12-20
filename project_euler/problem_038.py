"""<Problem title>"""


def solve():

    all_digits = {str(i) for i in range(1,10)}

    valid_vals = set()
    for n in range(9, 0, -1):

        for i in range(10000):

            the_str = ''.join(str(i*k) for k in range(1,n))


            if len(the_str) != 9:
                continue

            if set(the_str) != all_digits:
                continue

            print(the_str)


            valid_vals.add(the_str)

    return max(valid_vals)

