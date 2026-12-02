"""Number Letter Counts"""

NUMBER_TO_NAME = {
    0: '',
    1: 'one',
    2: 'two',
    3: 'three',
    4: 'four',
    5: 'five',
    6: 'six',
    7: 'seven',
    8: 'eight',
    9: 'nine',
    10: 'ten',
    11: 'eleven',
    12: 'twelve',
    13: 'thirteen',
    14: 'fourteen',
    15: 'fifteen',
    16: 'sixteen',
    17: 'seventeen',
    18: 'eighteen',
    19: 'nineteen',
    20: 'twenty',
    30: 'thirty',
    40: 'forty',
    50: 'fifty',
    60: 'sixty',
    70: 'seventy',
    80: 'eighty',
    90: 'ninety',
    1000: 'onethousand'
}

def solve():

    number_to_length = {}

    tot = 0
    old_tot = tot
    for i in range(1, 1001):

        if i in NUMBER_TO_NAME:
            tot += len(NUMBER_TO_NAME[i])
        
        elif 21 <= i < 100:

            ones = i % 10
            tens = i - ones

            tot += len(NUMBER_TO_NAME[ones])
            tot += len(NUMBER_TO_NAME[tens])

        elif 100 <= i:

            ones = i % 10
            tens = i % 100 - ones
            hundreds = i - tens - ones

            if tens + ones in NUMBER_TO_NAME:
                tot += len(NUMBER_TO_NAME[tens + ones])
            else:
                tot += len(NUMBER_TO_NAME[ones])
                tot += len(NUMBER_TO_NAME[tens])
            
            tot += len(NUMBER_TO_NAME[hundreds // 100]) + len('hundred')

            if i % 100 != 0:
                tot += 3

        number_to_length[i] = tot - old_tot
        old_tot = tot 
          
    return tot
        
