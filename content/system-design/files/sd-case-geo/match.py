# 8.5 Design nearby search and ride hailing
# Example "match" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three riders, three drivers, and the minutes each driver would need. Greedy against the best plan.
from itertools import permutations

minutes = {"Asha": [2, 3, 9], "Bela": [1, 8, 12], "Chen": [4, 5, 6]}      # to drivers 0, 1 and 2
riders = list(minutes)

free, greedy = {0, 1, 2}, []
for r in riders:                                          # each request is served at once
    best = min(free, key=lambda d: minutes[r][d])
    free.remove(best)
    greedy.append(minutes[r][best])
print("one after the other:", greedy, "sum", sum(greedy), "longest", max(greedy))

plans = [[minutes[r][d] for r, d in zip(riders, plan)] for plan in permutations(range(3))]
best = min(plans, key=sum)                                # look at all together
print("all together:       ", best, "sum", sum(best), "longest", max(best))
print("plans compared:", len(plans))
