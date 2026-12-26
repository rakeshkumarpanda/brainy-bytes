# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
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


# ================================================================== 1282. Group the People Given the Group Size They Belong To (Medium)
# https://leetcode.com/problems/group-the-people-given-the-group-size-they-belong-to/
# Pattern: Collecting rows into groups in one pass
# Idea: A prefetch does the same in memory: one pass over the rows, and a dict from the key to the
# list that is being filled. When a list has reached its size, put it away and start a new one.

def groupThePeople(groupSizes):
    open_groups, done = {}, []
    for person, size in enumerate(groupSizes):
        group = open_groups.setdefault(size, [])
        group.append(person)
        if len(group) == size:
            done.append(open_groups.pop(size))
    return done


# ================================================================== 2187. Minimum Time to Complete Trips (Medium)
# https://leetcode.com/problems/minimum-time-to-complete-trips/
# Pattern: How long several workers need together
# Idea: Guess a time. In this time bus b makes time // b trips. More time never means fewer trips,
# so halve the range until you have the smallest time that is enough.

def minimumTime(time, totalTrips):
    low, high = 1, min(time) * totalTrips
    while low < high:
        t = (low + high) // 2
        if sum(t // b for b in time) >= totalTrips:
            high = t
        else:
            low = t + 1
    return low


if __name__ == "__main__":
    results = []
    results.append(check("1282. Group the People Given the Group Size They Belong To", [('groupThePeople([3, 3, 3, 3, 3, 1, 3])', [[0, 1, 2], [5], [3, 4, 6]]), ('groupThePeople([2, 1, 3, 3, 3, 2])', [[1], [2, 3, 4], [0, 5]])]))
    results.append(check("2187. Minimum Time to Complete Trips", [('minimumTime([1, 2, 3], 5)', 3), ('minimumTime([2], 1)', 2)]))
    if all(results):
        print("Every solution passes its tests.")
