""""""

def get_all_proper_factors(num: int) -> set[int]:
    all_factors = {1,num}
    i = 2
    ceiling = num // 2
    while i < ceiling:
        if num % i == 0:
            all_factors.update({i, num //i})
            ceiling = num // i
        i+=1

    return all_factors