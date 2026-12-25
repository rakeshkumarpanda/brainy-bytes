# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== task 1: Simulate a connection pool
# Write pool_times(n, size, overflow, hold, timeout). n requests arrive at time 0. At most size +
# overflow work at once, and each keeps its connection for hold seconds. The others wait in order. A
# request that would have to wait timeout seconds or longer fails. Return a list with the finish
# time of each request, or the text "timeout".
# Hint: Keep a list with the time at which each connection becomes free. The next request takes the
# smallest one. A heap gives you the smallest quickly.

def pool_times(n, size, overflow, hold, timeout):
    # remember for each connection when it becomes free
    return []


# ================================================================== task 2: A small session with an identity map
# Write a class MiniSession(table), where table is a dict from id to a dict of values. get(id)
# returns an object for the row, always the same one for the same id, or None. The object is a plain
# dict that the caller may change. flush() compares each loaded object with what was read, writes
# only changed keys into the table, and returns a sorted list of (id, changed keys sorted). sent
# counts reads and writes: a first get of a row counts 1, a changed row in flush counts 1.
# Hint: Keep two dicts: the objects you handed out, and copies of the values as they were read. The
# difference between them is the UPDATE.

class MiniSession:
    def __init__(self, table):
        self.table = table
        self.sent = 0

    def get(self, id):
        return None

    def flush(self):
        return []


def demo_session():
    table = {1: {"name": "Frank", "year": 1920}, 2: {"name": "Ursula", "year": 1929}}
    s = MiniSession(table)
    a, b, c = s.get(1), s.get(1), s.get(2)
    a["name"] = "F. Herbert"
    first = s.flush()
    return [a is b, s.get(9), first, s.flush(), s.sent, table[1]["name"], c["name"]]


# ================================================================== task 3: Put migrations in order
# Each migration is a pair (revision, down_revision), and the first one has down_revision None.
# Write upgrade_path(migrations, current). current is the revision the database is at, or None for a
# new one. Return the list of revisions to run, in order. If the chain has more than one end, return
# the text "multiple heads: " followed by the ends, sorted and joined with ", ".
# Hint: A head is a revision that no other migration names as its down_revision. Then follow the
# chain from current to the end.

def upgrade_path(migrations, current):
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Simulate a connection pool", [('pool_times(8, 8, 0, 3, 50)', [3, 3, 3, 3, 3, 3, 3, 3]), ('pool_times(8, 2, 2, 3, 50)', [3, 3, 3, 3, 6, 6, 6, 6]), ('pool_times(8, 2, 0, 3, 5)', [3, 3, 6, 6, 'timeout', 'timeout', 'timeout', 'timeout']), ('pool_times(0, 5, 10, 1, 30)', [])]))
    results.append(check("Task 2: A small session with an identity map", [('demo_session()', [True, None, [[1, ['name']]], [], 4, 'F. Herbert', 'Ursula']), ('MiniSession({}).flush()', [])]))
    results.append(check("Task 3: Put migrations in order", [('upgrade_path([("0002", "0001"), ("0001", None), ("0003", "0002")], None)', ['0001', '0002', '0003']), ('upgrade_path([("0002", "0001"), ("0001", None), ("0003", "0002")], "0002")', ['0003']), ('upgrade_path([("0001", None)], "0001")', []), ('upgrade_path([("0001", None), ("b7", "0001"), ("a4", "0001")], "0001")', 'multiple heads: a4, b7')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
