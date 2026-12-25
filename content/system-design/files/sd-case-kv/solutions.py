# 8.11 Design a distributed key value store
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


# ================================================================== task 1: Which versions survive
# Write survivors(versions). Each version is a pair (seen, value), where seen is a list with the
# names of all versions behind it, including its own. A version is old if another version has seen
# everything that it has seen, and more. Return the values of all versions that are not old, sorted
# by name. The same version may arrive more than once and must appear only once.
# Why it works: The order of the names does not matter, as the second test shows, so compare sets.
# The comparison must be strict. With <= every version would be old because it contains itself, and
# nothing would be left. The third test is a delivery that came twice.

def survivors(versions):
    sets = [(frozenset(seen), value) for seen, value in versions]
    kept = {(s, v) for s, v in sets if not any(s < other for other, _ in sets)}
    return sorted(v for _, v in kept)


# ================================================================== task 2: Compare two copies through a tree
# Write compare(a, b). Both are lists of check numbers for the boxes of two copies. The length is
# the same and a power of two. Build a tree over each list. The number above two neighbours x and y
# is the text f"({x}{y})", so no hash is needed. Start at the top and go down only below numbers
# that differ. Return a pair (boxes, compared) with the positions of the different boxes and how
# many pairs of numbers were compared in all, the top included.
# Why it works: Eight boxes make four levels. One difference costs 1 + 2 + 2 + 2 = 7 comparisons,
# and two equal copies cost one. In the fourth test the paths part at the first step, so all seven
# numbers are compared. The tree helps only when the differences are few.

def compare(a, b):
    def tree(level):
        levels = [level]
        while len(level) > 1:
            level = [f"({level[i]}{level[i + 1]})" for i in range(0, len(level), 2)]
            levels.insert(0, level)
        return levels

    ta, tb = tree(a), tree(b)
    look, compared, bad = [0], 0, []
    for depth in range(len(ta)):
        compared += len(look)
        bad = [i for i in look if ta[depth][i] != tb[depth][i]]
        look = [c for i in bad for c in (2 * i, 2 * i + 1)]
    return (bad, compared)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which versions survive", [('survivors([(["C1"], "tea"), (["C1", "C2"], "tea milk"), (["C1", "C3"], "tea salt")])', ['tea milk', 'tea salt']), ('survivors([(["C1", "C2"], "tea milk"), (["C1", "C2", "C3", "C4"], "all"), (["C3", "C1"], "tea salt")])', ['all']), ('survivors([(["A1"], "x"), (["A1"], "x")])', ['x']), ('survivors([(["A1"], "x"), (["B1"], "a")])', ['a', 'x']), ('survivors([])', [])]))
    results.append(check("Task 2: Compare two copies through a tree", [('compare(list("abcdefgh"), list("abcdXfgh"))', ([4], 7)), ('compare(list("abcdefgh"), list("abcdefgh"))', ([], 1)), ('compare(list("abcd"), list("Xbcd"))', ([0], 5)), ('compare(list("abcd"), list("XbcY"))', ([0, 3], 7)), ('compare(["a"], ["b"])', ([0], 1))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
