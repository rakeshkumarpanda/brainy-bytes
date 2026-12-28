# 8.11 Design a distributed key value store
# Example "ring" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Six machines share 96 equal pieces of the ring. Who holds which key, and what moves when a seventh machine comes?
import hashlib

PIECES, N = 96, 3
piece = lambda key: int(hashlib.md5(key.encode()).hexdigest(), 16) % PIECES
names = ["A", "B", "C", "D", "E", "F"]
owner = [names[p % 6] for p in range(PIECES)]                 # every machine starts with 16 pieces


def homes(p):                                                 # walk clockwise until three DIFFERENT machines are found
    found = []
    while len(found) < N:
        if owner[p % PIECES] not in found:
            found.append(owner[p % PIECES])
        p += 1
    return found


for key in ("cart:mia", "cart:tom", "cart:ana"):
    print(key, "is in piece", piece(key), "with copies on", homes(piece(key)))

for i in range(PIECES // 7):                                  # G takes one piece in turn from each of the others
    giver = names[i % 6]
    owner[next(p for p in range(i * 7, PIECES * 2) if owner[p % PIECES] == giver) % PIECES] = "G"
print("pieces now:", {n: owner.count(n) for n in names + ["G"]})
print("the first copy moved for", round(100 * owner.count("G") / PIECES), "percent of the keys")
