# 2.2 Caching patterns and failures
# Example "lru" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# An LRU cache in a few lines. A dictionary keeps the order, the oldest entry is at the front.
from collections import OrderedDict

class LRU:
    def __init__(self, size):
        self.size = size
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)              # used just now, so it goes to the back
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.size:
            old, _ = self.data.popitem(last=False)      # the front was not used for the longest time
            return old

cache = LRU(3)
for key in "A B C A D E A".split():
    if cache.get(key) is None:
        thrown = cache.put(key, "page " + key)
        print(key, "miss", "  throws out", thrown or "nothing", "  now", " ".join(cache.data))
    else:
        print(key, "hit ", "                    now", " ".join(cache.data))
