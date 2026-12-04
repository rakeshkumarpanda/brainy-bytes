# 1.1 Install Java and JMeter on Windows, macOS and Linux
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


# ================================================================== task 1: Do the checksums match?
# Write same(a, b) that returns True when two checksum strings match. Ignore case and spaces at the
# ends.
# Why it works: Tools print hashes in upper or lower case, so compare them carefully.

def same(a, b):
    return a.strip().lower() == b.strip().lower()


# ================================================================== task 2: Pick a heap size
# Write heap_gb(ram_gb) that returns a JMeter heap in whole GB: half of the RAM, rounded down, but
# at least 1 and at most 16.
# Why it works: Leaving half the memory to the system keeps the load generator healthy.

def heap_gb(ram_gb):
    return max(1, min(16, ram_gb // 2))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Do the checksums match?", [('same("ABC123", "abc123")', True), ('same(" abc ", "abc")', True), ('same("abc", "abd")', False)]))
    results.append(check("Task 2: Pick a heap size", [('heap_gb(8)', 4), ('heap_gb(1)', 1), ('heap_gb(64)', 16), ('heap_gb(5)', 2)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
