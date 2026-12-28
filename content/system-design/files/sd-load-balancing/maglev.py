# 2.1 Load balancers, proxies and gateways
# Example "maglev" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The Maglev lookup table, with the small example of the paper: 3 backends, 7 slots.
M = 7
prefs = {"B0": (3, 4), "B1": (0, 2), "B2": (3, 1)}      # (offset, skip) of each backend

def build(backends):
    table = [None] * M
    nxt = {b: 0 for b in backends}                       # how far each backend is in its wish list
    filled = 0
    while True:
        for b in backends:                               # they take turns
            offset, skip = prefs[b]
            slot = (offset + nxt[b] * skip) % M
            while table[slot] is not None:               # already taken, go to the next wish
                nxt[b] += 1
                slot = (offset + nxt[b] * skip) % M
            table[slot] = b
            nxt[b] += 1
            filled += 1
            if filled == M:
                return table

for b, (offset, skip) in prefs.items():
    print(b, "wants the slots", [(offset + j * skip) % M for j in range(M)])
full = build(["B0", "B1", "B2"])
less = build(["B0", "B2"])
print("slot        ", *[f"{i:3d}" for i in range(M)])
print("all three   ", *[f"{b:>3s}" for b in full])
print("without B1  ", *[f"{b:>3s}" for b in less])
print("changed although B1 was not there:", sum(a != b and a != "B1" for a, b in zip(full, less)))
