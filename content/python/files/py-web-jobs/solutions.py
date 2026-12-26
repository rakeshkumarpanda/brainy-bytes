# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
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


# ================================================================== task 1: The waits of a backoff
# Write waits(retries, base, cap). It returns the list of waits in seconds before each retry. The
# first is base, each next one is twice as long, and none is longer than cap.
# Why it works: In production add chance to each wait. Celery takes a random value between 0 and the
# wait, which spreads the retries of many jobs.

def waits(retries, base, cap):
    return [min(cap, base * 2 ** i) for i in range(retries)]


# ================================================================== task 2: A queue with leases
# Write the class LeaseQueue. add(key) returns False if the key was ever added before, otherwise
# True. take(now) returns the oldest key that is waiting, or whose lease has ended (lease end <=
# now), and lends it for lease seconds. If there is none it returns None. done(key) finishes a job.
# demo_lease() must return [True, True, False, "a", "b", None, "a", None].
# Why it works: A waiting job is a job whose lease has already ended. This one idea makes the code
# for a crash disappear, because nothing special has to happen.

class LeaseQueue:
    def __init__(self, lease):
        self.lease = lease
        self.until = {}              # key -> end of the lease, 0 = waiting, None = done

    def add(self, key):
        if key in self.until:
            return False
        self.until[key] = 0
        return True

    def take(self, now):
        for key, end in self.until.items():
            if end is not None and end <= now:
                self.until[key] = now + self.lease
                return key
        return None

    def done(self, key):
        self.until[key] = None


def demo_lease():
    q = LeaseQueue(lease=10)
    out = [q.add("a"), q.add("b"), q.add("a")]
    out.append(q.take(now=0))        # a, lent until 10, and its worker dies
    out.append(q.take(now=1))        # b
    q.done("b")
    out.append(q.take(now=9))        # a is still lent
    out.append(q.take(now=10))       # a comes back
    q.done("a")
    out.append(q.take(now=99))
    return out


# ================================================================== task 3: A worker that survives a crash
# Each job is a pair (key, amount). Write run_jobs(jobs, crash_before, crash_after). Take jobs from
# the front of the queue. The two sets hold keys whose first run dies: before the charge, or after
# it. A job whose run died goes to the end of the queue. Otherwise the job is done. A key may be
# charged only once, also if the job was sent twice. A run that finds its key already used stops
# before the crash. Return [ledger, runs]: the list of keys in the order in which they were charged,
# and the number of runs.
# Why it works: If you kept a separate set of used keys and filled it before the charge, a crash
# between the two would lose the charge. That is the row key_first of the program.

from collections import deque


def run_jobs(jobs, crash_before, crash_after):
    queue = deque(jobs)
    ledger, died, runs = [], set(), 0
    while queue:
        key, amount = queue.popleft()
        runs += 1
        if key in ledger:                    # the key is used: this job is finished
            continue
        first = key not in died
        if first and key in crash_before:
            died.add(key)
            queue.append((key, amount))
            continue
        ledger.append(key)                   # charge and key in one step
        if first and key in crash_after:
            died.add(key)
            queue.append((key, amount))
    return [ledger, runs]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The waits of a backoff", [('waits(4, 1, 60)', [1, 2, 4, 8]), ('waits(7, 2, 60)', [2, 4, 8, 16, 32, 60, 60]), ('waits(0, 5, 10)', []), ('waits(2, 30, 10)', [10, 10])]))
    results.append(check("Task 2: A queue with leases", [('demo_lease()', [True, True, False, 'a', 'b', None, 'a', None])]))
    results.append(check("Task 3: A worker that survives a crash", [('run_jobs([("a", 5), ("b", 7)], set(), set())', [['a', 'b'], 2]), ('run_jobs([("a", 5), ("b", 7)], {"a"}, set())', [['b', 'a'], 3]), ('run_jobs([("a", 5), ("b", 7)], set(), {"a"})', [['a', 'b'], 3]), ('run_jobs([("a", 5), ("a", 5), ("c", 1)], {"c"}, {"a"})', [['a', 'c'], 5])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
