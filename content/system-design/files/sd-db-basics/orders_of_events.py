# 3.1 Database basics for design
# Example "orders_of_events" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two buyers, each with two steps: read the number of seats, then write the number minus one.
# We try every possible order of the four steps and look at what is left of 10 seats.
from itertools import permutations

steps = ["A reads", "A writes", "B reads", "B writes"]
good = bad = 0
for order in permutations(steps):
    if order.index("A reads") > order.index("A writes") or order.index("B reads") > order.index("B writes"):
        continue                              # a buyer always reads before writing
    seats, seen = 10, {}
    for step in order:
        who, what = step.split()
        if what == "reads":
            seen[who] = seats
        else:
            seats = seen[who] - 1
    good, bad = good + (seats == 8), bad + (seats != 8)
    print(", ".join(order), "->", seats, "left", "" if seats == 8 else "(wrong)")
print("right:", good, " wrong:", bad)
