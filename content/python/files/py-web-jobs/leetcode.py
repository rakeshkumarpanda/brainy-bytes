# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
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


# ================================================================== 2895. Minimum Processing Time (Medium)
# https://leetcode.com/problems/minimum-processing-time/
# Pattern: Longest work to whoever is free first
# Idea: Each processor has four cores. Give the four longest tasks to the processor that is free
# first, and so on. The last one to finish decides, as in a test run with several workers.

def minProcessingTime(processorTime, tasks):
    processorTime = sorted(processorTime)
    tasks = sorted(tasks, reverse=True)
    return max(free + tasks[4 * i] for i, free in enumerate(processorTime))


# ================================================================== 1353. Maximum Number of Events That Can Be Attended (Medium)
# https://leetcode.com/problems/maximum-number-of-events-that-can-be-attended/
# Pattern: A heap by the end date
# Idea: One worker, one job a day, and each job expires. On each day take the open job that expires
# first. A heap keeps them in that order.

import heapq


def maxEvents(events):
    events = sorted(events)
    heap, i, day, done = [], 0, 0, 0
    while i < len(events) or heap:
        if not heap:
            day = max(day, events[i][0])
        while i < len(events) and events[i][0] <= day:
            heapq.heappush(heap, events[i][1])
            i += 1
        while heap and heap[0] < day:
            heapq.heappop(heap)
        if heap:
            heapq.heappop(heap)
            done += 1
            day += 1
    return done


if __name__ == "__main__":
    results = []
    results.append(check("2895. Minimum Processing Time", [('minProcessingTime([8, 10], [2, 2, 3, 1, 8, 7, 4, 5])', 16), ('minProcessingTime([10, 20], [2, 3, 1, 2, 5, 8, 4, 3])', 23)]))
    results.append(check("1353. Maximum Number of Events That Can Be Attended", [('maxEvents([[1, 2], [2, 3], [3, 4]])', 3), ('maxEvents([[1, 2], [2, 3], [3, 4], [1, 2]])', 4), ('maxEvents([[1, 1], [1, 1], [5, 5]])', 2)]))
    if all(results):
        print("Every solution passes its tests.")
