# 8.16 Mock interviews and the final exam
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Close the month
# Write bills(reports, wait). Each report is a tuple: id, customer, month of use, calls, and how
# many days after the end of that month it arrived (0 if it came in time). The same id can appear
# several times, and only its first appearance counts. Reports that arrive at most wait days late go
# on the bill of their own month. Later ones go on the bill of the following month. Return a sorted
# list of lists [customer, month of the bill, sum of calls].
# Hint: First throw out known ids. Then decide on which bill the report goes.

def bills(reports, wait):
    # your code here
    return []


# ================================================================== task 2: The first bad version
# Write first_bad(n, is_bad). The versions 1 to n were released one after the other. From some
# version on all are bad. is_bad(v) tells you whether version v is bad, and each call is expensive.
# Return a pair: the first bad version, or 0 if none is bad, and the number of calls that you
# needed. In each step ask about the middle, (low + high) // 2, of the versions that can still be
# the first bad one, and count the case that none is bad as version n + 1.
# Hint: Keep two borders: the first version that can still be the answer, and the last one.

def first_bad(n, is_bad):
    # your code here
    return 0, 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Close the month", [('bills([("a", "Kaya", 3, 500, 0), ("a", "Kaya", 3, 500, 1), ("b", "Kaya", 3, 200, 9)], 3)', [['Kaya', 3, 500], ['Kaya', 4, 200]]), ('bills([("a", "Kaya", 3, 500, 2), ("b", "Ortiz", 3, 100, 0), ("c", "Kaya", 4, 50, 0)], 3)', [['Kaya', 3, 500], ['Kaya', 4, 50], ['Ortiz', 3, 100]]), ('bills([("a", "Kaya", 3, 500, 5), ("b", "Kaya", 4, 70, 0)], 0)', [['Kaya', 4, 570]]), ('bills([], 3)', [])]))
    results.append(check("Task 2: The first bad version", [('first_bad(8, lambda v: v >= 6)', [6, 3]), ('first_bad(1000, lambda v: v >= 731)', [731, 10]), ('first_bad(8, lambda v: False)', [0, 3]), ('first_bad(8, lambda v: True)', [1, 4]), ('first_bad(1, lambda v: True)', [1, 1])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
