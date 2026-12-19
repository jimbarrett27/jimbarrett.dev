"""Number Spiral Diagonals"""

def solve():

    side_length = 1001

    pos_to_num = {}
    current_pos = (0,0)
    dirs = [(1,0), (0,-1), (-1, 0), (0, 1)]
    dist = 1
    i=0
    turns = 0
    while i < side_length ** 2:

        current_dir = dirs[turns % 4]
        for _ in range(dist):
            pos_to_num[current_pos] = i+1
            current_pos = (current_pos[0] + current_dir[0], current_pos[1] + current_dir[1])
            i+=1

        if turns % 2 == 1:
            dist += 1 

        turns += 1

    tot = 0
    for p, num in pos_to_num.items():
        if abs(p[0]) == abs(p[1]):
            tot += num

    return tot
