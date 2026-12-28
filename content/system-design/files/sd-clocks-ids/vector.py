# 4.2 Time, order and unique ids
# Example "vector" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Vector clocks: one counter for each participant. Now "neither knew of the other" becomes visible.
def merge(a, b):
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in sorted(a.keys() | b.keys())}

def compare(a, b):
    keys = a.keys() | b.keys()
    less = all(a.get(k, 0) <= b.get(k, 0) for k in keys)
    more = all(a.get(k, 0) >= b.get(k, 0) for k in keys)
    return "the same" if less and more else "before" if less else "after" if more else "concurrent"

class Basket:
    """One key in a store that keeps every version it cannot put in order."""
    def __init__(self):
        self.versions = []

    def read(self):
        seen = {}
        for clock, _ in self.versions:
            seen = merge(seen, clock)
        return seen, [value for _, value in self.versions]

    def write(self, me, seen, value):
        clock = dict(seen)
        clock[me] = clock.get(me, 0) + 1
        self.versions = [(c, v) for c, v in self.versions if compare(c, clock) != "before"]
        self.versions.append((clock, value))
        return clock

b = Basket()
first = b.write("phone", {}, "milk")
print("phone writes milk:            ", b.versions)
seen, _ = b.read()                                # both devices read this version
b.write("phone", seen, "milk, tea")
print("phone adds tea:               ", b.versions)
b.write("laptop", seen, "milk, rice")             # the laptop did not know of the tea
print("laptop adds rice, unaware:")
for clock, value in b.versions:
    print("    ", clock, value)
print("the two are", compare(b.versions[0][0], b.versions[1][0]))
seen, values = b.read()
b.write("phone", seen, "milk, tea, rice")         # a person or a program has put them together
print("after merging:                ", b.versions)
