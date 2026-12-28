# 7.4 Changing data while the system runs
# Example "dual" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two customers change the same price. The program writes to the old store and then to the new one.
from itertools import permutations

steps = ["A old", "A new", "B old", "B new"]


def play(order):
    store = {"old": None, "new": None}
    for step in order:
        who, where = step.split()
        store[where] = who
    return store


orders = [o for o in permutations(steps) if o.index("A old") < o.index("A new") and o.index("B old") < o.index("B new")]
apart = 0
for order in orders:
    end = play(order)
    same = end["old"] == end["new"]
    apart += not same
    print(", ".join(order), "->", f"old {end['old']}, new {end['new']}", "" if same else "  DIFFERENT")
print(f"{apart} of {len(orders)} orders end apart, and nobody got an error")

crash = play(["A old"])                                        # the program dies between its two writes
print("crash after the first write:", crash)

log = [step.split()[0] for step in ("A old", "B old")]         # the old store writes its diary in its own order
copy = None
for who in log:
    copy = who
print("copied from the diary: old", log[-1] + ", new", copy)
