# 9.1 What is new in Python: from 3.12 to 3.15
# Example "wn_313" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

import copy
from dataclasses import dataclass
from itertools import batched


@dataclass(frozen=True)
class Ticket:
    seat: str
    price: int


t = Ticket("A12", 500)
print(copy.replace(t, price=450))              # 3.13: copy.replace for frozen objects
try:
    list(batched("abcde", 2, strict=True))     # 3.13: strict=True insists every group is full
except ValueError as e:
    print("ValueError:", e)


def show_locals():
    x = 1
    snapshot = locals()                        # 3.13 (PEP 667): a snapshot, the same in every Python
    x = 2
    return snapshot["x"], x


print(show_locals())
