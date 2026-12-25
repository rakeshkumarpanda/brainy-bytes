# 2.2 Caching patterns and failures
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Replay a day through LRU
# Write lru_hits(reads, size). reads is a list of keys in the order in which they are read. The
# cache has room for size keys and evicts the least recently used one. Every key that is read and
# not found is stored. Return the number of hits. A size of 0 gives no hits.
# Why it works: The second test is the list of the animation, with 3 hits. The third test shows the
# worst case of LRU. Two keys take turns in a cache of one place, and each one throws out the other
# just before it is needed. A circle of N + 1 keys does the same to any LRU cache with N places.
# Throwing out a random key would do better there.

from collections import OrderedDict

def lru_hits(reads, size):
    if size == 0:
        return 0
    cache = OrderedDict()
    hits = 0
    for key in reads:
        if key in cache:
            hits += 1
            cache.move_to_end(key)
        else:
            if len(cache) == size:
                cache.popitem(last=False)
            cache[key] = True
    return hits


# ================================================================== task 2: A copy with two limits
# Write decide(age, soft, hard, lock_free, db_ok). age is the age of the copy in seconds, or None if
# there is no copy. Return one of these words. "fresh": a copy exists and age < soft. "old": soft ≤
# age < hard, and the lock is taken or the database is not ok, so give out the old copy. "old and
# renew": the same age, with the lock free and the database ok. "build": no usable copy, lock free
# and database ok. "wait": no usable copy, the database is ok and the lock is taken. "error": no
# usable copy and the database is not ok.
# Why it works: The third test is the gift of the hard limit. The database is down, and the shop
# still shows a page that is 90 seconds old. The last test looks at the border: with an age of
# exactly 600 the copy is already gone. If the code asked for the lock before it looked at the age,
# fresh copies would cause work, which is a common mistake.

def decide(age, soft, hard, lock_free, db_ok):
    if age is not None and age < soft:
        return "fresh"
    if age is not None and age < hard:
        return "old and renew" if lock_free and db_ok else "old"
    if not db_ok:
        return "error"
    return "build" if lock_free else "wait"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Replay a day through LRU", [("lru_hits(list('ABCADEA'), 3)", 2), ("lru_hits(list('AABABCDABEFAB'), 3)", 3), ("lru_hits(list('ABAB'), 1)", 0), ("lru_hits(list('AAAA'), 0)", 0)]))
    results.append(check("Task 2: A copy with two limits", [('decide(10, 60, 600, True, True)', 'fresh'), ('decide(90, 60, 600, True, True)', 'old and renew'), ('decide(90, 60, 600, True, False)', 'old'), ('decide(None, 60, 600, False, True)', 'wait'), ('decide(700, 60, 600, True, False)', 'error'), ('decide(600, 60, 600, True, True)', 'build')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
