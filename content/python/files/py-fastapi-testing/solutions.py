# 1.3 Testing a FastAPI service on a real database
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Put fixtures in order
# Write setup_order(needs, test). needs maps the name of a fixture to the list of fixtures that it
# asks for. test is the list of fixtures that the test names. Return the order in which they are
# built: each fixture after everything it needs, each only once, and otherwise in the order in which
# they are named.
# Why it works: This is a walk in depth over the graph of needs. The clean up simply goes through
# the list backwards.

def setup_order(needs, test):
    order = []

    def build(name):
        if name in order:
            return
        for other in needs[name]:
            build(other)
        order.append(name)

    for name in test:
        build(name)
    return order


# ================================================================== task 2: A database with savepoints
# Write the class MiniDB with insert(x), savepoint(), release(), rollback_to() and rollback().
# rollback_to() undoes everything since the newest savepoint and keeps that savepoint. release()
# forgets the newest savepoint and keeps the rows. rollback() removes all rows and all savepoints.
# demo_db() must return [1, 1, 2, 0].
# Why it works: A release throws away the number and touches no row. That is why the commit of an
# app inside a test costs nothing and changes nothing for the outer transaction.

class MiniDB:
    def __init__(self):
        self.rows = []
        self.marks = []

    def insert(self, x):
        self.rows.append(x)

    def savepoint(self):
        self.marks.append(len(self.rows))

    def release(self):
        self.marks.pop()

    def rollback_to(self):
        del self.rows[self.marks[-1]:]

    def rollback(self):
        self.rows.clear()
        self.marks.clear()


def demo_db():
    db = MiniDB()
    db.savepoint()
    db.insert("Dune")
    db.release()                 # the app commits
    a = len(db.rows)
    db.savepoint()
    db.insert("Emma")
    db.insert("Ulysses")
    db.rollback_to()             # the app rolls back
    b = len(db.rows)
    db.insert("Persuasion")      # the savepoint is still there
    c = len(db.rows)
    db.rollback_to()
    if len(db.rows) != 1:
        return "the savepoint was lost"
    db.rollback()                # the fixture ends the test
    return [a, b, c, len(db.rows)]


# ================================================================== task 3: Find the test that breaks another one
# The test victim passes alone and fails after all the others. Exactly one earlier test is guilty.
# Write find_polluter(tests, passes). passes(some) runs the tests in the list some and then the
# victim, and returns True if the victim passed. Return the guilty test. For n tests you may call
# passes at most as often as you can halve n, rounded up.
# Why it works: With 100 tests you need at most 7 runs instead of 100. The same search finds the
# commit that broke something, and git calls it bisect.

def find_polluter(tests, passes):
    while len(tests) > 1:
        half = tests[:len(tests) // 2]
        if passes(half):
            tests = tests[len(tests) // 2:]
        else:
            tests = half
    return tests[0]


def hunt(n, guilty):
    tests = [f"test_{i}" for i in range(n)]
    calls = []

    def passes(some):
        calls.append(len(some))
        return f"test_{guilty}" not in some

    found = find_polluter(tests, passes)
    limit = 0
    while 2 ** limit < n:
        limit += 1
    return [found, len(calls) <= limit]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Put fixtures in order", [('setup_order({"client": ["session", "mailer"], "session": ["tables"], "tables": [], "mailer": []}, ["client"])', ['tables', 'session', 'mailer', 'client']), ('setup_order({"client": ["session", "mailer"], "session": ["tables"], "tables": [], "mailer": []}, ["mailer", "client", "session"])', ['mailer', 'tables', 'session', 'client']), ('setup_order({"a": []}, ["a", "a"])', ['a']), ('setup_order({}, [])', [])]))
    results.append(check("Task 2: A database with savepoints", [('demo_db()', [1, 1, 2, 0])]))
    results.append(check("Task 3: Find the test that breaks another one", [('hunt(8, 5)', ['test_5', True]), ('hunt(1, 0)', ['test_0', True]), ('hunt(100, 99)', ['test_99', True]), ('hunt(37, 0)', ['test_0', True])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
