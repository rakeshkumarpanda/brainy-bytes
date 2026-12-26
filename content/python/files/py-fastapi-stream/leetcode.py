# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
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


# ================================================================== 649. Dota2 Senate (Medium)
# https://leetcode.com/problems/dota2-senate/
# Pattern: Two queues of positions
# Idea: Two queues, one for each side. The front that comes first in the round survives and goes to
# the back with a later number, like a client who gets his turn again.

from collections import deque


def predictPartyVictory(senate):
    n = len(senate)
    r = deque(i for i, c in enumerate(senate) if c == "R")
    d = deque(i for i, c in enumerate(senate) if c == "D")
    while r and d:
        a, b = r.popleft(), d.popleft()
        if a < b:
            r.append(a + n)
        else:
            d.append(b + n)
    return "Radiant" if r else "Dire"


# ================================================================== 1696. Jump Game VI (Medium)
# https://leetcode.com/problems/jump-game-vi/
# Pattern: A queue with a limit that keeps only the best
# Idea: A window of the last k results. Drop what is too old from the front and what is worse than
# the new one from the back, so the queue never grows beyond k.

from collections import deque


def maxResult(nums, k):
    best = [nums[0]]
    q = deque([0])
    for i in range(1, len(nums)):
        while q[0] < i - k:
            q.popleft()
        best.append(nums[i] + best[q[0]])
        while q and best[q[-1]] <= best[i]:
            q.pop()
        q.append(i)
    return best[-1]


if __name__ == "__main__":
    results = []
    results.append(check("649. Dota2 Senate", [('predictPartyVictory("RD")', 'Radiant'), ('predictPartyVictory("RDD")', 'Dire'), ('predictPartyVictory("DDRRR")', 'Dire')]))
    results.append(check("1696. Jump Game VI", [('maxResult([1, -1, -2, 4, -7, 3], 2)', 7), ('maxResult([10, -5, -2, 4, 0, 3], 3)', 17), ('maxResult([1, -5, -20, 4, -1, 3, -6, -3], 2)', 0)]))
    if all(results):
        print("Every solution passes its tests.")
