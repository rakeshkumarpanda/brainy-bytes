# 6.7 Resilience: when the neighbours are in trouble
# Example "zones" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How much must run so that one zone may fail and nobody has to react?
from math import ceil
needed = 60                          # servers for the busiest hour
print("zones   per zone   in all   extra   load on a normal busy day")
for zones in (2, 3, 4, 6):
    per_zone = ceil(needed / (zones - 1))
    total = per_zone * zones
    print(f"{zones:5d} {per_zone:10d} {total:8d} {total / needed - 1:7.0%} {needed / total:12.0%}")
