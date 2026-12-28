# 3.2 Django 6 in production: settings, static files, CSP, migrations
# LeetCode solutions for this chapter. Try each problem on leetcode.com before you read its answer.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== 2192. All Ancestors of a Node in a Directed Acyclic Graph (Medium)
# https://leetcode.com/problems/all-ancestors-of-a-node-in-a-directed-acyclic-graph/
# Pattern: What must have run before a step
# Idea: Migrations depend on each other in the same way. Start at each node, walk forward along the
# arrows, and write the start into the list of every node that you reach. If the starts come in
# rising order, the lists are sorted by themselves.

def getAncestors(n, edges):
    after = [[] for _ in range(n)]
    for a, b in edges:
        after[a].append(b)
    ancestors = [[] for _ in range(n)]
    for start in range(n):
        seen, stack = {start}, [start]
        while stack:
            for node in after[stack.pop()]:
                if node not in seen:
                    seen.add(node)
                    ancestors[node].append(start)
                    stack.append(node)
    return ancestors


# ================================================================== 986. Interval List Intersections (Medium)
# https://leetcode.com/problems/interval-list-intersections/
# Pattern: When two versions run at the same time
# Idea: One list has the times of the old copies, the other those of the new ones. The overlap of
# two spans begins at the later start and ends at the earlier end. Then move on in the list whose
# span ended first.

def intervalIntersection(firstList, secondList):
    i = j = 0
    both = []
    while i < len(firstList) and j < len(secondList):
        start = max(firstList[i][0], secondList[j][0])
        end = min(firstList[i][1], secondList[j][1])
        if start <= end:
            both.append([start, end])
        if firstList[i][1] < secondList[j][1]:
            i += 1
        else:
            j += 1
    return both


if __name__ == "__main__":
    results = []
    results.append(check("2192. All Ancestors of a Node in a Directed Acyclic Graph", [('getAncestors(5, [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]])', [[], [0], [0], [0, 1, 2], [0, 1, 2, 3]]), ('getAncestors(3, [[2, 0], [2, 1]])', [[2], [2], []])]))
    results.append(check("986. Interval List Intersections", [('intervalIntersection([[0, 2], [5, 10], [13, 23], [24, 25]], [[1, 5], [8, 12], [15, 24], [25, 26]])', [[1, 2], [5, 5], [8, 10], [15, 23], [24, 24], [25, 25]]), ('intervalIntersection([[1, 3], [5, 9]], [])', [])]))
    if all(results):
        print("Every solution passes its tests.")
