# 4.5 Isolation anomalies and distributed transactions
# Example "spanner" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two shards, stamps from honest clocks, and a reader who wants one moment everywhere.
E_MS = 4                                       # each clock may be wrong by this much

class Shard:
    def __init__(self, name, value):
        self.name, self.versions, self.prepared, self.last = name, [(0, value)], None, 0

    def prepare(self, now, value):
        """Promise, and name a stamp that is later than everything this shard has given out."""
        self.last = max(self.last, now) + 1
        self.prepared = (self.last, value)
        return self.last

    def commit(self, stamp):
        self.versions.append((stamp, self.prepared[1]))
        self.prepared, self.last = None, max(self.last, stamp)

    def read(self, at):
        if self.prepared and self.prepared[0] <= at:
            return None                        # something may still get a stamp before this moment
        return [v for stamp, v in self.versions if stamp <= at][-1]

delhi, london = Shard("delhi", 100), Shard("london", 100)
true = 1000                                    # nobody knows this number exactly
p1, p2 = delhi.prepare(true + 2, 70), london.prepare(true - 3, 130)
print("proposed stamps: delhi", p1, " london", p2)
latest = true + 3 + E_MS                       # the coordinator's clock is 3 ms ahead, plus the error
stamp = max(p1, p2, latest)
print("commit stamp:", stamp)
print("a reader asks for the moment 1005 now:", delhi.read(1005), london.read(1005), "(both must wait)")
while true + 3 - E_MS <= stamp:                # commit wait
    true += 1
print("answer to the client at true time", true, "after waiting", true - 1000, "ms")
delhi.commit(stamp), london.commit(stamp)
for at in (999, 1006, 1007, 1020):
    a, b = delhi.read(at), london.read(at)
    print(f"read at {at}: delhi {a:3d}  london {b:3d}  sum {a + b}")
