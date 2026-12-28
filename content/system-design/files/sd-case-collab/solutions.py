# 8.4 Collaborative editing and offline sync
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


# ================================================================== task 1: What to do with each file
# Write plan(agreed, laptop, server). Each is a dictionary from file name to version. Return a
# dictionary with an entry for every file that needs an action: "download", "upload", "delete here"
# (on the laptop), "delete there" (on the server) or "keep both". If one side deleted a file and the
# other one changed it, the changed one wins and is copied to the other side. Leave out files that
# need nothing.
# Why it works: The question “which side is still at the last agreement” answers almost everything.
# A missing file is treated as a version too, as None, and so new and deleted files need no special
# cases until the text of the answer is chosen. The last test is easy to miss: both sides changed
# the file to the same version, for example because somebody copied it by hand, and then there is
# nothing to do.

def plan(agreed, laptop, server):
    out = {}
    for name in agreed.keys() | laptop.keys() | server.keys():
        a, l, s = agreed.get(name), laptop.get(name), server.get(name)
        if l == s:
            continue
        if l == a:
            out[name] = "delete here" if s is None else "download"
        elif s == a:
            out[name] = "delete there" if l is None else "upload"
        elif l is None:
            out[name] = "download"
        elif s is None:
            out[name] = "upload"
        else:
            out[name] = "keep both"
    return out


# ================================================================== task 2: A deletion that was split
# A deletion now covers a range: (start, length). Another person has inserted n letters at place q,
# and the deletion was counted without them. Write rewrite(start, length, q, n) that returns the
# list of ranges to delete, so that the inserted letters stay. Return the ranges in such a way that
# they can be used one after the other from left to right, each counted in the text that the one
# before has left. If the insertion lies inside the range, two ranges are needed.
# Why it works: In the last case the first deletion removes the part to the left of the new letters.
# After it the new letters begin at start and end at start + n, and there the second part begins. If
# you return the second range counted in the text before the first deletion, you delete too far to
# the right. And if you keep one range of the old length, you delete letters which Ben has just
# written, and break the promise that only deleted things disappear.

def rewrite(start, length, q, n):
    if q <= start:
        return [(start + n, length)]
    if q >= start + length:
        return [(start, length)]
    left = q - start
    return [(start, left), (start + n, length - left)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: What to do with each file", [('plan({"a": 1}, {"a": 1}, {"a": 2})', {'a': 'download'}), ('plan({"a": 1, "b": 1}, {"a": 1}, {"b": 1})', {'a': 'delete here', 'b': 'delete there'}), ('plan({}, {"n": 1}, {"m": 1})', {'n': 'upload', 'm': 'download'}), ('plan({"p": 1}, {"p": 2}, {"p": 3})', {'p': 'keep both'}), ('plan({"p": 1, "q": 1}, {"p": 2}, {"q": 2})', {'p': 'upload', 'q': 'download'}), ('plan({"s": 1}, {"s": 5}, {"s": 5})', {})]))
    results.append(check("Task 2: A deletion that was split", [('rewrite(5, 3, 2, 4)', [(9, 3)]), ('rewrite(5, 3, 8, 4)', [(5, 3)]), ('rewrite(5, 3, 5, 1)', [(6, 3)]), ('rewrite(5, 3, 6, 2)', [(5, 1), (7, 2)]), ('rewrite(0, 10, 9, 1)', [(0, 9), (1, 1)])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
