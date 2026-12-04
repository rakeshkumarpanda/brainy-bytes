# 1.1 Test data: CSV files, functions and counters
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


# ================================================================== task 1: Which line does each thread read?
# Write assign(n_lines, threads, loops, recycle) for sharing mode All threads, where reads happen
# loop by loop and thread by thread in order. Return a list of line numbers (from 1) in reading
# order. When the file ends and recycle is False, use 0 for <EOF>.
# Why it works: In a real run the order of threads can vary, but the count of lines read is the
# same.

def assign(n_lines, threads, loops, recycle):
    out, ptr = [], 0
    for _ in range(loops * threads):
        if ptr >= n_lines:
            if recycle:
                ptr = 0
            else:
                out.append(0)
                continue
        ptr += 1
        out.append(ptr)
    return out


# ================================================================== task 2: Size the data file
# Write lines_needed(threads, loops, per_iteration). If per_iteration is True every iteration needs
# a new line, else each thread needs one line. Return the number of lines.
# Why it works: Plan the data before the test, not during it.

def lines_needed(threads, loops, per_iteration):
    return threads * loops if per_iteration else threads


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which line does each thread read?", [('assign(5, 3, 2, True)', [1, 2, 3, 4, 5, 1]), ('assign(3, 2, 2, False)', [1, 2, 3, 0]), ('assign(2, 1, 3, True)', [1, 2, 1])]))
    results.append(check("Task 2: Size the data file", [('lines_needed(200, 15, True)', 3000), ('lines_needed(200, 15, False)', 200), ('lines_needed(1, 1, True)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
