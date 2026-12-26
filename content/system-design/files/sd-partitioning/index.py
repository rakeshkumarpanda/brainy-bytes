# 3.6 Partitioning and sharding
# Example "index" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# 100,000 cars on 10 machines, divided by the number of the car. The question: all red cars of the year 2020.
import random

random.seed(3)
MACHINES = 10
COLOURS = ["red", "blue", "white", "black", "green"]
cars = [(n, random.choice(COLOURS), random.randint(2001, 2025)) for n in range(100_000)]

local = [{} for _ in range(MACHINES)]          # each machine indexes only its own cars
for_all = [{} for _ in range(MACHINES)]        # one index for all, divided by its own key
home = lambda term: sum(map(ord, str(term))) % MACHINES
for n, colour, year in cars:
    local[n % MACHINES].setdefault((colour, year), []).append(n)
    for_all[home((colour, year))].setdefault((colour, year), []).append(n)

want = ("red", 2020)
a = [n for m in local for n in m.get(want, [])]
b = for_all[home(want)].get(want, [])
print("same answer:", sorted(a) == sorted(b), len(a), "cars")
print("asked with a local index:", MACHINES, "machines, with a global one: 1 for the list, then",
      len({n % MACHINES for n in b}), "for the cars")

print("chance that at least one machine is slow, if each is slow in 1 of 100 cases")
for asked in (1, 10, 100):
    print(f"  {asked:3d} machines: {1 - 0.99 ** asked:.0%}")

n, colour, year = cars[4711]                   # one car is painted, from its colour to another one
new = "blue" if colour != "blue" else "red"
machines_local = {n % MACHINES}
machines_global = {n % MACHINES, home((colour, year)), home((new, year))}
print("painting one car writes on", len(machines_local), "machine with a local index and on", len(machines_global), "with a global one")
