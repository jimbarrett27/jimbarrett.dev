"""Factorial Digit Sum"""
from math import factorial

def solve():
    return sum(map(int, str(factorial(100))))
