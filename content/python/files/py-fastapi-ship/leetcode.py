# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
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


# ================================================================== 2406. Divide Intervals Into Minimum Number of Groups (Medium)
# https://leetcode.com/problems/divide-intervals-into-minimum-number-of-groups/
# Pattern: How many workers are needed at once
# Idea: Every interval is a request, and two that overlap need two places. The answer is the largest
# number that run at the same moment, so count up at each start and down after each end.

def minGroups(intervals):
    events = []
    for a, b in intervals:
        events.append((a, 1))
        events.append((b + 1, -1))
    now = most = 0
    for _, step in sorted(events):
        now += step
        most = max(most, now)
    return most


# ================================================================== 2141. Maximum Running Time of N Computers (Hard)
# https://leetcode.com/problems/maximum-running-time-of-n-computers/
# Pattern: How long a fixed number of copies can be kept running
# Idea: Guess a time and check whether the batteries are enough for it. A battery can give at most
# this time to one computer. Whether it works only changes once, so halve the range.

def maxRunTime(n, batteries):
    low, high = 0, sum(batteries) // n
    while low < high:
        t = (low + high + 1) // 2
        if sum(min(b, t) for b in batteries) >= n * t:
            low = t
        else:
            high = t - 1
    return low


if __name__ == "__main__":
    results = []
    results.append(check("2406. Divide Intervals Into Minimum Number of Groups", [('minGroups([[5, 10], [6, 8], [1, 5], [2, 3], [1, 10]])', 3), ('minGroups([[1, 3], [5, 6], [8, 10], [11, 13]])', 1)]))
    results.append(check("2141. Maximum Running Time of N Computers", [('maxRunTime(2, [3, 3, 3])', 4), ('maxRunTime(2, [1, 1, 1, 1])', 2)]))
    if all(results):
        print("Every solution passes its tests.")
