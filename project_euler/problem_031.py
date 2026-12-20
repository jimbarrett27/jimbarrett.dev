"""Coin Sums"""


def solve():

    coin_vals = {1,2,5,10,20,50, 100}

    sequences = [(v,) for v in coin_vals]
    seen_sequences = set()
    valid_sequences = set((200,))

    while len(sequences) > 0:

        print(len(sequences))

        next_sequences = []
        for seq in sequences:
            seq_list = list(seq)
            for coin in coin_vals:
                new_seq = tuple(sorted(seq_list + [coin]))
                if new_seq in seen_sequences:
                    continue

                seen_sequences.add(new_seq)

                if sum(new_seq) == 200:
                    valid_sequences.add(new_seq)
                elif sum(new_seq) > 200:
                    continue
                else:
                    next_sequences.append(new_seq)

        next_sequences = list(set(next_sequences))
        sequences = list(map(list, next_sequences))

    return len(valid_sequences)