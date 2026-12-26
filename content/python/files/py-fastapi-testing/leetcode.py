# 1.3 Testing a FastAPI service on a real database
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


# ================================================================== 895. Maximum Frequency Stack (Hard)
# https://leetcode.com/problems/maximum-frequency-stack/
# Pattern: One stack for each frequency
# Idea: Clean up in the reverse order, as pytest does with fixtures: the newest of the most frequent
# leaves first. Keep a list for each count and pop from the highest.

class FreqStack:
    def __init__(self):
        self.count = {}
        self.group = {}
        self.most = 0

    def push(self, val):
        c = self.count.get(val, 0) + 1
        self.count[val] = c
        self.most = max(self.most, c)
        self.group.setdefault(c, []).append(val)

    def pop(self):
        val = self.group[self.most].pop()
        self.count[val] -= 1
        if not self.group[self.most]:
            self.most -= 1
        return val


def run(pushes, pops):
    s = FreqStack()
    for x in pushes:
        s.push(x)
    return [s.pop() for _ in range(pops)]


# ================================================================== 1894. Find the Student that Will Replace the Chalk (Medium)
# https://leetcode.com/problems/find-the-student-that-will-replace-the-chalk/
# Pattern: Remainder first, then one round
# Idea: Full rounds change nothing, so take the remainder and simulate only the last round. The same
# thought tells you how many whole rounds of tests a worker gets.

def chalkReplacer(chalk, k):
    k %= sum(chalk)
    for i, need in enumerate(chalk):
        if k < need:
            return i
        k -= need


if __name__ == "__main__":
    results = []
    results.append(check("895. Maximum Frequency Stack", [('run([5, 7, 5, 7, 4, 5], 4)', [5, 7, 5, 4]), ('run([1], 1)', [1])]))
    results.append(check("1894. Find the Student that Will Replace the Chalk", [('chalkReplacer([5, 1, 5], 22)', 0), ('chalkReplacer([3, 4, 1, 2], 25)', 1)]))
    if all(results):
        print("Every solution passes its tests.")
