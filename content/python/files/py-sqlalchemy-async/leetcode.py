# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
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


# ================================================================== 3169. Count Days Without Meetings (Medium)
# https://leetcode.com/problems/count-days-without-meetings/
# Pattern: Sort the intervals and sweep once
# Idea: Like asking when no connection of the pool was in use: sort the busy spans by their start,
# remember how far the busy time reaches, and add up the gaps.

def countDays(days, meetings):
    free = 0
    busy_until = 0
    for start, end in sorted(meetings):
        if start > busy_until + 1:
            free += start - busy_until - 1
        busy_until = max(busy_until, end)
    return free + days - busy_until


# ================================================================== 2530. Maximal Score After Applying K Operations (Medium)
# https://leetcode.com/problems/maximal-score-after-applying-k-operations/
# Pattern: A heap that always gives the largest
# Idea: Read, change and write back the largest value, k times. A heap plays the part of the locked
# row: one operation at a time, each on the newest value.

import heapq


def maxKelements(nums, k):
    heap = [-x for x in nums]
    heapq.heapify(heap)
    score = 0
    for _ in range(k):
        x = -heap[0]
        score += x
        heapq.heapreplace(heap, -((x + 2) // 3))
    return score


if __name__ == "__main__":
    results = []
    results.append(check("3169. Count Days Without Meetings", [('countDays(10, [[5, 7], [1, 3], [9, 10]])', 2), ('countDays(5, [[2, 4], [1, 3]])', 1), ('countDays(6, [[1, 6]])', 0)]))
    results.append(check("2530. Maximal Score After Applying K Operations", [('maxKelements([10, 10, 10, 10, 10], 5)', 50), ('maxKelements([1, 10, 3, 3, 3], 3)', 17)]))
    if all(results):
        print("Every solution passes its tests.")
