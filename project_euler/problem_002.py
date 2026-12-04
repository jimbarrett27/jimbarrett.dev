"""Even Fibonacci Numbers"""

from project_euler.lib.sequences import fib_gen

def solve():

    tot = 0
    for fib in fib_gen():

        if fib > 4000000:
            break

        if fib % 2 == 0:
            tot += fib

    return tot 
        
