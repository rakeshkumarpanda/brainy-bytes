# 3.1 Tuning JMeter: lean plans, memory, OS limits
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Size the results file
# Write gigabytes(rate, hours, bytes_per_sample). Return the size of the results file in GB (1 GB =
# 10243 bytes), rounded to 2 decimals.
# Hint: Samples times bytes.

def gigabytes(rate, hours, bytes_per_sample):
    # your code here
    pass


# ================================================================== task 2: Threads for a heap
# Write max_threads(heap_gb, base_mb, mb_per_thread). Use 75 percent of the heap, take away the
# base, and return how many whole threads fit.
# Hint: Usable memory divided by the cost of one thread.

def max_threads(heap_gb, base_mb, mb_per_thread):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Size the results file", [('gigabytes(500, 2, 98)', 0.33), ('gigabytes(500, 2, 229)', 0.77), ('gigabytes(1000, 10, 322)', 10.8)]))
    results.append(check("Task 2: Threads for a heap", [('max_threads(1, 180, 0.236)', 2491), ('max_threads(4, 180, 0.236)', 12254), ('max_threads(2, 200, 2)', 668)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
