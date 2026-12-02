# 1.4 Deception: honeypots, honeytokens and honey accounts that catch intruders early
# Example "odds" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# If an intruder looks at m of N hosts at random and d of them are decoys, what is the chance they touch at least one?
from math import comb

N = 200                      # hosts on the network, decoys included
for d in (0, 2, 5, 10):
    row = []
    for m in (5, 20, 50):
        p_miss = comb(N - d, m) / comb(N, m)       # every visited host is a real one
        row.append(f"m={m:2}: {1 - p_miss:6.1%}")
    print(f"{d:2} decoys  ", "   ".join(row))
