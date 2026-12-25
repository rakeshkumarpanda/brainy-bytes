# 8.16 Mock interviews and the final exam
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


# ================================================================== task 1: Close the month
# Write bills(reports, wait). Each report is a tuple: id, customer, month of use, calls, and how
# many days after the end of that month it arrived (0 if it came in time). The same id can appear
# several times, and only its first appearance counts. Reports that arrive at most wait days late go
# on the bill of their own month. Later ones go on the bill of the following month. Return a sorted
# list of lists [customer, month of the bill, sum of calls].
# Why it works: In the third test the late 500 calls of March stand on the bill of April, together
# with the 70 of April itself. A real bill would show them as two lines. The sum over all bills is
# always the sum over all different ids, and this is the sentence that you can check after each run.

def bills(reports, wait):
    seen, out = set(), {}
    for id_, customer, month, calls, late in reports:
        if id_ in seen:
            continue
        seen.add(id_)
        key = (customer, month if late <= wait else month + 1)
        out[key] = out.get(key, 0) + calls
    return sorted([customer, month, calls] for (customer, month), calls in out.items())


# ================================================================== task 2: The first bad version
# Write first_bad(n, is_bad). The versions 1 to n were released one after the other. From some
# version on all are bad. is_bad(v) tells you whether version v is bad, and each call is expensive.
# Return a pair: the first bad version, or 0 if none is bad, and the number of calls that you
# needed. In each step ask about the middle, (low + high) // 2, of the versions that can still be
# the first bad one, and count the case that none is bad as version n + 1.
# Why it works: If the middle is bad, the first bad one is the middle or lies before it. If it is
# good, it lies behind it. The case that none is bad is simply one more possible answer, and that is
# why 8 versions can need 4 questions, since there are 9 answers. The tool git bisect works on the
# history of a program in the same way.

def first_bad(n, is_bad):
    low, high, calls = 1, n + 1, 0
    while low < high:
        middle = (low + high) // 2
        calls += 1
        if is_bad(middle):
            high = middle
        else:
            low = middle + 1
    return (low if low <= n else 0), calls


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Close the month", [('bills([("a", "Kaya", 3, 500, 0), ("a", "Kaya", 3, 500, 1), ("b", "Kaya", 3, 200, 9)], 3)', [['Kaya', 3, 500], ['Kaya', 4, 200]]), ('bills([("a", "Kaya", 3, 500, 2), ("b", "Ortiz", 3, 100, 0), ("c", "Kaya", 4, 50, 0)], 3)', [['Kaya', 3, 500], ['Kaya', 4, 50], ['Ortiz', 3, 100]]), ('bills([("a", "Kaya", 3, 500, 5), ("b", "Kaya", 4, 70, 0)], 0)', [['Kaya', 4, 570]]), ('bills([], 3)', [])]))
    results.append(check("Task 2: The first bad version", [('first_bad(8, lambda v: v >= 6)', [6, 3]), ('first_bad(1000, lambda v: v >= 731)', [731, 10]), ('first_bad(8, lambda v: False)', [0, 3]), ('first_bad(8, lambda v: True)', [1, 4]), ('first_bad(1, lambda v: True)', [1, 1])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
