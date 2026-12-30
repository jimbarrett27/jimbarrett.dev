from advent_of_code.input import get_input
from hashlib import md5
from collections import defaultdict

def part_1():
    salt = get_input(2016,14).strip()

    n_keys = 0
    potential_keys_to_start_ind = defaultdict(list)

    ind = 0
    while True:
        ind += 1

        hash = md5(f'{salt}{ind}'.encode('utf-8')).hexdigest()

        new_key = None
        for i in range(len(hash)-2):
            chars = hash[i: i+3]
            if len(set(chars)) == 1:
                new_key = chars[0]
                break

        for i in range(len(hash)-4):
            chars = hash[i: i+5]

            if len(set(chars)) == 1 and chars[0] in potential_keys_to_start_ind:

                for key in potential_keys_to_start_ind[chars[0]]:
                    n_keys += 1
                
                    if n_keys == 64:
                        return key

                del potential_keys_to_start_ind[chars[0]]

        if new_key is not None:
            potential_keys_to_start_ind[new_key].append(ind)
        
        new_keys_to_start_ind = defaultdict(list)
        for key, val in potential_keys_to_start_ind.items():
            for v in val:
                if ind - v <= 1000:
                    new_keys_to_start_ind[key].append(v)

        potential_keys_to_start_ind = new_keys_to_start_ind


def part_2():

    salt = get_input(2016,14).strip()

    n_keys = 0
    potential_keys_to_start_ind = defaultdict(list)

    ind = -1
    while True:
        ind += 1

        hash = f'{salt}{ind}'
        for _  in range(2017):
            hash = md5(hash.encode('utf-8')).hexdigest()

        new_key = None
        for i in range(len(hash)-2):
            chars = hash[i: i+3]
            if len(set(chars)) == 1:
                new_key = chars[0]
                break

        for i in range(len(hash)-4):
            chars = hash[i: i+5]

            if len(set(chars)) == 1 and chars[0] in potential_keys_to_start_ind:

                for key in potential_keys_to_start_ind[chars[0]]:
                    n_keys += 1
                
                    if n_keys == 64:
                        return key

                del potential_keys_to_start_ind[chars[0]]

        if new_key is not None:
            potential_keys_to_start_ind[new_key].append(ind)
        
        new_keys_to_start_ind = defaultdict(list)
        for key, val in potential_keys_to_start_ind.items():
            for v in val:
                if ind - v <= 1000:
                    new_keys_to_start_ind[key].append(v)

        potential_keys_to_start_ind = new_keys_to_start_ind
