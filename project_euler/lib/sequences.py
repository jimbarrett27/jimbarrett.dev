def fib_gen():
    num = 1
    prev = 1
    while True:
        yield num
        new = num + prev
        prev = num
        num = new