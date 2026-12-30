from advent_of_code.input import get_input


def part_1():

    puzzle_input = get_input(2016, 18).strip()
    n_rows = 40

    last_row = puzzle_input
    total_safe = sum(c=='.' for c in last_row)
    for _ in range(n_rows-1):

        with_extras = f'.{last_row}.'
        next_row = ''
        for j in range(1,len(with_extras)-1):
            if with_extras[j-1:j+2] in {'^^.', '.^^', '^..', '..^'}:
                next_row += '^'
            else:
                next_row += '.'

        total_safe += sum(c=='.' for c in next_row)
        last_row = next_row
        
    return total_safe

def part_2():

    puzzle_input = get_input(2016, 18).strip()
    n_rows = 400_000
    
    last_row = puzzle_input
    total_safe = sum(c=='.' for c in last_row)
    for _ in range(n_rows-1):

        with_extras = f'.{last_row}.'
        next_row = ''
        for j in range(1,len(with_extras)-1):
            if with_extras[j-1:j+2] in {'^^.', '.^^', '^..', '..^'}:
                next_row += '^'
            else:
                next_row += '.'

        total_safe += sum(c=='.' for c in next_row)
        last_row = next_row
        
    return total_safe
