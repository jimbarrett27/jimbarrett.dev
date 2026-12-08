from advent_of_code.input import get_input
from itertools import product

def part_1():
    puzzle_input =get_input(2026, 5)

    buttons = [b[1:-1] for b in puzzle_input.split()]

    def execute_button(button, current_val):

        current_val_str = str(current_val)

        if button == 'bksp':
            return 0 if len(current_val_str) == 1 else int(current_val_str[:-1])
        elif button == 'oct':
            return int(str(oct(current_val))[2:])
        elif '->' in button:
            old, new = button.split('->')
            return int(current_val_str.replace(old, new))
        elif '/' in button:
            return current_val // int(button[1:])
        elif '*' in button:
            return current_val * int(button[1:])
        elif current_val == 0:
            return int(button)
        else:
            return int(current_val_str + button)


    all_combos = product(buttons, repeat=3)

    reached_numbers = set()
    for c in all_combos:
        num = 0
        num = execute_button(c[0], num)
        num = execute_button(c[1], num)
        num = execute_button(c[2], num)
        reached_numbers.add(num)

    return sum(reached_numbers)
    

def part_2():

    puzzle_input =get_input(2026, 5)

    buttons = [b[1:-1] for b in puzzle_input.split()]

    def execute_button(button, current_val):

        current_val_str = str(current_val)

        if button == 'bksp':
            retval =  '0' if len(current_val_str) == 1 else current_val_str[:-1]
        elif button == 'oct':
            retval =  str(oct(current_val))[2:]
        elif '->' in button:
            old, new = button.split('->')
            retval =  current_val_str.replace(old, new)
        elif '/' in button:
            retval =  str(current_val // int(button[1:]))
        elif '*' in button:
            retval =  str(current_val * int(button[1:]))
        elif current_val == 0:
            retval =  button
        else:
            retval =  current_val_str + button

        if len(retval) > 4:
            return current_val

        return int(retval)

    seen_numbers = set()
    new_numbers = {0}

    while len(new_numbers) > 0:

        next_new_numbers = set()
        for num in new_numbers:
            seen_numbers.add(num)
            for button in buttons:
                new_num = execute_button(button, num)
                if new_num not in seen_numbers:
                    next_new_numbers.add(new_num)

        new_numbers = next_new_numbers

    return sum(seen_numbers)