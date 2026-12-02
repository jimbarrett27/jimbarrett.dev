"""Even Fibonacci Numbers"""

def fib_gen():
    num = 1
    prev = 1
    while True:
        yield num
        new = num + prev
        prev = num
        num = new

def solve():

    tot = 0
    for fib in fib_gen():

        if fib > 4000000:
            break

        if fib % 2 == 0:
            tot += fib

    return tot 
        
