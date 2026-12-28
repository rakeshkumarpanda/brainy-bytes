# 6.9 Testing distributed systems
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


# ================================================================== task 1: Make the finding small
# Write shrink(numbers, fails). fails is a function that takes a list and returns True if the
# program under test is wrong for it. Go through the list from left to right and try to leave out
# one number at a time. If the shorter list still fails, keep it and look at the number that has
# moved to the same place. If not, go to the next one. Return the list that remains.
# Hint: Only move on when leaving out the number did not work.

def shrink(numbers, fails):
    # your code here
    return numbers


# ================================================================== task 2: The examiner
# Write examine(history, final). history is a list of pairs of a key and an answer, "ok", "refused"
# or "unknown". final is the list of the keys that were found at the end. Return a dict with three
# sorted lists: "lost", confirmed and not there. "invented", there although it was refused or never
# sent. "double", there more than once.
# Hint: What may an unknown key do? It may be there or not.

def examine(history, final):
    # your code here
    return {}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Make the finding small", [('shrink([17, 4, 23, 9, 4, 12], lambda l: len(l) != len(set(l)))', [4, 4]), ('shrink([1, 30, 2, 40], lambda l: any(x > 20 for x in l))', [40]), ('shrink([5, 6], lambda l: sum(l) == 11)', [5, 6]), ('shrink([1, 2, 3], lambda l: True)', [])]))
    results.append(check("Task 2: The examiner", [('examine([(1, "ok"), (2, "unknown"), (3, "ok")], [1, 3])', {'lost': [], 'invented': [], 'double': []}), ('examine([(1, "ok"), (2, "unknown"), (3, "ok")], [1, 2])', {'lost': [3], 'invented': [], 'double': []}), ('examine([(1, "refused"), (2, "ok")], [1, 2, 2, 9])', {'lost': [], 'invented': [1, 9], 'double': [2]}), ('examine([], [])', {'lost': [], 'invented': [], 'double': []})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
