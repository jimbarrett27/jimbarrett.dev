"""Integer Right Triangles"""


def solve():

    max_per = 1000

    max_solution_length = 0
    max_solution_p = None
    for p in range(max_per +1):

        solutions = set()
        for c in range(1, max_per // 2):
            for b in range(1,c):
                a = p - c - b

                if a < 0:
                    continue

                if (a**2) + (b**2) == (c**2):
                    solutions.add(tuple(sorted([a,b,c])))

        
        if len(solutions) > max_solution_length:
            max_solution_length = len(solutions)
            max_solution_p = p

    return max_solution_p