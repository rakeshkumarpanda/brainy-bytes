# 1.2 A tour of the JMeter GUI: elements, order and scope
# Model solutions. Try practice.py first.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.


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


# ================================================================== task 1: Predict the run order
# Write run_order(elements). elements is a list of (name, kind) pairs in scope of one sampler, in
# tree order. kind is one of "config", "pre", "timer", "sampler", "post", "assert", "listener".
# Return the names in the order JMeter runs them. Within a kind keep tree order.
# Why it works: This is exactly the rule from the JMeter manual, written as code.

def run_order(elements):
    order = ["config", "pre", "timer", "sampler", "post", "assert", "listener"]
    out = []
    for kind in order:
        for name, k in elements:
            if k == kind:
                out.append(name)
    return out


# ================================================================== task 2: Total timer delay
# Write delay(timers) that returns the total wait in ms. timers is a list of delays in ms of every
# timer in scope.
# Why it works: Forgetting a timer at group level is a common reason a test runs slower than
# planned.

def delay(timers):
    return sum(timers)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Predict the run order", [('run_order([("A", "assert"), ("S", "sampler"), ("T", "timer")])', ['T', 'S', 'A']), ('run_order([("L", "listener"), ("P2", "post"), ("P1", "pre"), ("S", "sampler"), ("P3", "post")])', ['P1', 'S', 'P2', 'P3', 'L']), ('run_order([])', [])]))
    results.append(check("Task 2: Total timer delay", [('delay([1000, 300])', 1300), ('delay([])', 0), ('delay([5])', 5)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
