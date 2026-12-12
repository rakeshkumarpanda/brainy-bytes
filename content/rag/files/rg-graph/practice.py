# 6.5 Graph based retrieval
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Neighbours within k hops
# Write within(edges, start, k). edges is a list of (src, rel, dst). Return a sorted list of every
# node reachable from start in 1 to k hops, following edges forward, without the start itself.
# Hint: Keep a frontier set and grow it k times.

def within(edges, start, k):
    # your code here
    pass


# ================================================================== task 2: A relation path
# Write rel_path(edges, start, goal) that returns the list of relation names along a shortest
# forward path from start to goal, using breadth first search, or None if there is none. Visit edges
# in list order.
# Hint: Store the relations taken so far with each queued node.

from collections import deque

def rel_path(edges, start, goal):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Neighbours within k hops", [('within([("a", "r", "b"), ("b", "r", "c"), ("c", "r", "d")], "a", 2)', ['b', 'c']), ('within([("a", "r", "b")], "b", 3)', []), ('within([("a", "r", "b"), ("b", "r", "a")], "a", 5)', ['b'])]))
    results.append(check("Task 2: A relation path", [('rel_path([("p", "has part", "b"), ("b", "made by", "v")], "p", "v")', ['has part', 'made by']), ('rel_path([("p", "x", "q")], "q", "p")', None), ('rel_path([("a", "r", "b")], "a", "a")', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
