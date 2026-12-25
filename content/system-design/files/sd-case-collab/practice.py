# 8.4 Collaborative editing and offline sync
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


# ================================================================== task 1: What to do with each file
# Write plan(agreed, laptop, server). Each is a dictionary from file name to version. Return a
# dictionary with an entry for every file that needs an action: "download", "upload", "delete here"
# (on the laptop), "delete there" (on the server) or "keep both". If one side deleted a file and the
# other one changed it, the changed one wins and is copied to the other side. Leave out files that
# need nothing.
# Hint: First ask whether the two sides are equal. Then ask which side has not moved.

def plan(agreed, laptop, server):
    # your code here
    return {}


# ================================================================== task 2: A deletion that was split
# A deletion now covers a range: (start, length). Another person has inserted n letters at place q,
# and the deletion was counted without them. Write rewrite(start, length, q, n) that returns the
# list of ranges to delete, so that the inserted letters stay. Return the ranges in such a way that
# they can be used one after the other from left to right, each counted in the text that the one
# before has left. If the insertion lies inside the range, two ranges are needed.
# Hint: Draw ten letters on paper, mark the range, and put the new letters in the middle.

def rewrite(start, length, q, n):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: What to do with each file", [('plan({"a": 1}, {"a": 1}, {"a": 2})', {'a': 'download'}), ('plan({"a": 1, "b": 1}, {"a": 1}, {"b": 1})', {'a': 'delete here', 'b': 'delete there'}), ('plan({}, {"n": 1}, {"m": 1})', {'n': 'upload', 'm': 'download'}), ('plan({"p": 1}, {"p": 2}, {"p": 3})', {'p': 'keep both'}), ('plan({"p": 1, "q": 1}, {"p": 2}, {"q": 2})', {'p': 'upload', 'q': 'download'}), ('plan({"s": 1}, {"s": 5}, {"s": 5})', {})]))
    results.append(check("Task 2: A deletion that was split", [('rewrite(5, 3, 2, 4)', [(9, 3)]), ('rewrite(5, 3, 8, 4)', [(5, 3)]), ('rewrite(5, 3, 5, 1)', [(6, 3)]), ('rewrite(5, 3, 6, 2)', [(5, 1), (7, 2)]), ('rewrite(0, 10, 9, 1)', [(0, 9), (1, 1)])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
