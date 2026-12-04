"""1000-digit Fibonacci Number"""
from project_euler.lib.sequences import fib_gen

def solve():

    for i, fibnum in enumerate(fib_gen()):
        if len(str(fibnum)) >= 1000:
            return i + 2

