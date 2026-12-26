# 3.3 Logs, LSM trees and B-trees
# Example "lsm" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A small LSM tree: a memtable, sorted files, reading from new to old, and a merge.
from bisect import bisect_left

LIMIT = 4                                      # entries in the memtable
GONE = None                                    # the tombstone

class Tree:
    def __init__(self):
        self.memtable = {}
        self.files = []                        # newest first, each a sorted list of (key, value)
        self.written = 0                       # entries written to disk, for the write amplification

    def put(self, key, value):
        self.memtable[key] = value
        if len(self.memtable) == LIMIT:
            self.files.insert(0, sorted(self.memtable.items()))
            self.written += LIMIT
            self.memtable = {}

    def get(self, key):
        if key in self.memtable:
            return self.memtable[key], 0
        for looked, file in enumerate(self.files, 1):
            i = bisect_left(file, (key,))      # halving, because the file is sorted
            if i < len(file) and file[i][0] == key:
                return file[i][1], looked
        return None, len(self.files)

    def compact(self):
        newest = {}
        for file in reversed(self.files):      # oldest first, so newer values overwrite
            newest.update(file)
        alive = sorted((k, v) for k, v in newest.items() if v is not GONE)
        self.files = [alive]
        self.written += len(alive)

t = Tree()
for n, key in enumerate([5, 9, 2, 7,  5, 1, 8, 2,  9, 3, 5, 6], 1):
    t.put(key, f"v{n}")
for key in (7, 4, 6):
    t.put(key, GONE if key != 4 else "v13")
t.put(8, "v14")

for file in t.files:
    print(file)
for key in (8, 1, 7, 100):
    value, looked = t.get(key)
    print(f"get {key}: {value}, {looked} files opened")
t.compact()
print("after compaction:", t.files[0])
print("get 1:", t.get(1), " entries written for 16 puts:", t.written)
