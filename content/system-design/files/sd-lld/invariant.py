# 8.14 The low level design round
# Example "invariant" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Random cars come and go. After every step we check the rule that must always be true.
import random

class Lot:
    def __init__(self, names): self.all, self.free, self.used = set(names), list(names), {}
    def enter(self, plate):
        if plate in self.used or not self.free: return False
        self.used[plate] = self.free.pop()
        return True
    def leave(self, plate):
        if plate not in self.used: return False
        self.free.append(self.used.pop(plate))
        return True

class ForgetfulLot(Lot):                           # one check is missing
    def enter(self, plate):
        if not self.free: return False
        self.used[plate] = self.free.pop()
        return True

def broken(lot):
    places = lot.free + list(lot.used.values())
    if len(places) != len(set(places)): return "a spot is there twice"
    if set(places) != lot.all: return "a spot is lost"

def first_fault(kind, seed, steps=1000):
    dice, lot = random.Random(seed), kind(["S1", "M1", "L1"])
    for n in range(1, steps + 1):
        what, plate = dice.choice(("enter", "leave")), dice.choice("ABCD")
        getattr(lot, what)(plate)
        if broken(lot): return f"step {n}, {what} {plate}: {broken(lot)}"
    return f"{steps} steps without a fault"

for kind in (Lot, ForgetfulLot):
    print(f"{kind.__name__:13s}", first_fault(kind, seed=7))
