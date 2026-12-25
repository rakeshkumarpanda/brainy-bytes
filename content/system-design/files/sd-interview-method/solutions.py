# 1.5 The design interview method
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


# ================================================================== task 1: The state of a parcel
# Write state(scans). scans is a list of (event_id, scanned_at, status) in the order of arrival.
# scanned_at is a number. The same event_id can come more than once and counts once. Return a tuple
# of the number of different scans and the status with the latest scanned_at. For an empty list
# return (0, None). All scan times of different events are different.
# Why it works: The dictionary removes repeats and the maximum removes the effect of late arrival.
# Taking scans[-1] looks right in a quick test, because messages mostly come in order. It fails in
# the first and in the last test, just as it would fail on the first evening without a network.

def state(scans):
    rows = {}
    for event_id, scanned_at, status in scans:
        rows[event_id] = (scanned_at, status)
    if not rows:
        return (0, None)
    return (len(rows), max(rows.values())[1])


# ================================================================== task 2: How long until the queue is empty
# Write drain(burst_rate, burst_seconds, normal_rate, worker_rate). During the burst messages arrive
# at burst_rate, afterwards at normal_rate. The workers store worker_rate per second. Return the
# seconds after the end of the burst until the queue is empty, rounded to 1 decimal. Return 0.0 if
# nothing was left over, and None if the queue never becomes empty.
# Why it works: Check for an empty backlog first. A common mistake is to divide the backlog by
# worker_rate and forget that new messages go on arriving. For the first test that gives 140, which
# is how long the last message waits, and not how long the queue needs. With no spare rate the
# division would even give a negative or an endless time.

def drain(burst_rate, burst_seconds, normal_rate, worker_rate):
    backlog = max(0, (burst_rate - worker_rate) * burst_seconds)
    if backlog == 0:
        return 0.0
    spare = worker_rate - normal_rate
    if spare <= 0:
        return None
    return round(backlog / spare, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The state of a parcel", [('state([("a", 1, "in"), ("b", 5, "done"), ("c", 3, "moving")])', (3, 'done')), ('state([("a", 1, "in"), ("a", 1, "in")])', (1, 'in')), ('state([])', (0, None)), ('state([("z", 9, "done"), ("y", 2, "in"), ("z", 9, "done")])', (2, 'done'))]))
    results.append(check("Task 2: How long until the queue is empty", [('drain(20000, 60, 4000, 6000)', 420.0), ('drain(20000, 60, 4000, 4000)', None), ('drain(3000, 60, 1000, 5000)', 0.0), ('drain(20000, 60, 4000, 10000)', 100.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
