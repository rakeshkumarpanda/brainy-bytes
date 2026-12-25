# 2.4 Object and blob storage
# Example "nines" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How likely is it to lose one object in a year? All disks fail independently here, which is too kind.
from math import comb, log10

FAIL = 0.02                                                 # 2 of 100 disks die in a year


def loss(pieces, may_lose, repair_hours):
    window = FAIL * repair_hours / 8760                     # chance that one given disk dies during a repair
    first = pieces * FAIL                                   # some disk of the group dies first
    return first * comb(pieces - 1, may_lose) * window ** may_lose


print("way to store     space  repair 1 day  repair 1 hour")
for name, pieces, may_lose, space in (("one copy", 1, 0, 1.0), ("two copies", 2, 1, 2.0), ("three copies", 3, 2, 3.0),
                                      ("4 + 2 pieces", 6, 2, 1.5), ("10 + 4 pieces", 14, 4, 1.4)):
    day, hour = loss(pieces, may_lose, 24), loss(pieces, may_lose, 1)
    print(f"{name:16s} {space:5.1f}  {day:12.0e}  {hour:13.0e}   about {int(-log10(day))} nines")
