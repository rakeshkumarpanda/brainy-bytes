# 4.5 Isolation anomalies and distributed transactions
# Example "percolator" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Transactions over a plain key value store. No coordinator remembers anything, the cells remember it all.
class Store:
    """Each key has three columns: data (by start time), lock, and write (commit time -> start time)."""
    def __init__(self):
        self.data, self.lock, self.write, self.clock = {}, {}, {}, 0

    def now(self):                             # the oracle: every number once, always larger
        self.clock += 1
        return self.clock

    def get(self, key, at):
        if key in self.lock and self.lock[key][0] <= at:
            self.clean(key)                    # somebody left a lock behind, find out what became of it
        times = [c for c in self.write.get(key, {}) if c <= at]
        return self.data[key, self.write[key][max(times)]] if times else None

    def clean(self, key):
        start, primary = self.lock[key]
        done = [c for c, s in self.write.get(primary, {}).items() if s == start]
        if done:                               # the primary was committed: roll forward
            self.write.setdefault(key, {})[done[0]] = start
            print(f"   (a reader finishes {key} for a dead client)")
        else:                                  # not committed: take everything back
            print(f"   (a reader takes back the lock on {key})")
            if self.lock.get(primary, (0,))[0] == start:
                del self.lock[primary]
        self.lock.pop(key, None)

class Client:
    def __init__(self, store):
        self.s, self.start, self.new = store, store.now(), {}

    def commit(self, dies=None):
        keys = list(self.new)
        for k in keys:                         # phase 1: lock and write, but nobody sees it
            newer = any(c > self.start for c in self.s.write.get(k, {}))
            if newer or k in self.s.lock:
                for u in keys:
                    if self.s.lock.get(u, (0,))[0] == self.start:
                        del self.s.lock[u]
                return "conflict, try again"
            self.s.lock[k] = (self.start, keys[0])
            self.s.data[k, self.start] = self.new[k]
        if dies == "before":
            return "client dies before the commit point"
        at = self.s.now()
        for i, k in enumerate(keys):           # phase 2: the first key decides everything
            self.s.write.setdefault(k, {})[at] = self.start
            del self.s.lock[k]
            if i == 0 and dies == "after":
                return "client dies right after the commit point"
        return f"committed at {at}"

s = Store()
def transfer(amount, dies=None):
    t = Client(s)
    a, b = s.get("asha", t.start), s.get("bilal", t.start)
    t.new = {"asha": a - amount, "bilal": b + amount}
    return t.commit(dies)
def look():
    at = s.now()
    return f"asha {s.get('asha', at)}, bilal {s.get('bilal', at)}"

first = Client(s); first.new = {"asha": 100, "bilal": 100}
print("open accounts:", first.commit(), "|", look())
print("transfer 30:  ", transfer(30), "|", look())
print("transfer 20:  ", transfer(20, "before")); print("  ", look())
print("transfer 10:  ", transfer(10, "after")); print("  ", look())
x, y = Client(s), Client(s)
x.new, y.new = {"asha": 1}, {"asha": 2}
print("two at once:  ", x.commit(), "and", y.commit())
