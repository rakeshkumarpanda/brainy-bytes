# 3.5 Replication
# Example "crdt" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

from itertools import permutations

def merge(a, b):                               # the larger number in each place
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in sorted(a.keys() | b.keys())}

# three phones counted alone. Likes and withdrawn likes are kept apart.
plus  = [{"a": 5}, {"b": 2}, {"c": 4}]
minus = [{"a": 1}, {}, {"c": 1}]

results = set()
for order in permutations([0, 1, 2, 0]):       # phone 0 even sends its state twice
    p, m = {}, {}
    for i in order:
        p, m = merge(p, plus[i]), merge(m, minus[i])
    results.add(sum(p.values()) - sum(m.values()))
print("counter, all orders give:", results)

# a shopping basket: every added thing gets a tag of its own, a removal lists the tags that it has seen
class Basket:
    def __init__(self):
        self.added, self.removed = set(), set()

    def add(self, thing, tag):
        self.added.add((thing, tag))

    def remove(self, thing):
        self.removed |= {pair for pair in self.added if pair[0] == thing}

    def merge(self, other):
        self.added |= other.added
        self.removed |= other.removed

    def things(self):
        return sorted({thing for thing, tag in self.added - self.removed})

phone, laptop = Basket(), Basket()
phone.add("milk", "p1"); phone.add("tea", "p2")
laptop.merge(phone)
print("both see:", laptop.things())
phone.remove("milk")                           # on the phone, without a network
laptop.add("milk", "l1")                       # at the same time on the laptop
laptop.remove("tea")
phone.merge(laptop); laptop.merge(phone)
print("phone: ", phone.things(), " laptop:", laptop.things())
phone.remove("milk"); laptop.merge(phone)
print("after one more removal:", laptop.things(), " tags kept:", len(laptop.added), "added,", len(laptop.removed), "removed")
