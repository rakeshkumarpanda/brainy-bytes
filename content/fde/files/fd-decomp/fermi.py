# 2.4 Problem decomposition
# Example "fermi" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A Fermi estimate: break a number nobody knows into numbers you can guess, keep a low and a high value for each,
# and combine them. Made up company, round numbers.
import math

parts = [
    # (factor, low, high)
    ("staff", 20000, 20000),
    ("share who use IT help in a day", 0.05, 0.15),
    ("tickets per user who asks", 1, 2),
]
low = math.prod(p[1] for p in parts)
high = math.prod(p[2] for p in parts)
mid = math.sqrt(low * high)  # the geometric mean sits in the middle of a multiplied range
for name, lo, hi in parts:
    print(f"{name:32s} {lo:>8g} to {hi:<8g}")
print(f"Tickets a day: {low:,.0f} to {high:,.0f}, best single guess about {mid:,.0f}")
peak = mid * 0.5 / (3 * 3600)  # half of the day's tickets arrive in the 3 busiest hours
print(f"Peak load: about {peak:.2f} new tickets a second, so no special scaling is needed")
