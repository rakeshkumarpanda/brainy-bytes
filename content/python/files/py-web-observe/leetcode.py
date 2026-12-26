# 2.2 Observability for Python web services: logs, metrics, traces, load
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


# ================================================================== 1093. Statistics from a Large Sample (Medium)
# https://leetcode.com/problems/statistics-from-a-large-sample/
# Pattern: Work with counters instead of values
# Idea: The sample is given as counts per value, exactly like a histogram. Walk through the counters
# until you have passed the middle, as you did for a percentile.

def sampleStats(count):
    n = sum(count)
    values = [i for i, c in enumerate(count) if c]
    mean = sum(i * c for i, c in enumerate(count)) / n
    mode = max(range(len(count)), key=lambda i: count[i])

    def kth(k):
        seen = 0
        for i, c in enumerate(count):
            seen += c
            if seen >= k:
                return i

    median = (kth((n + 1) // 2) + kth(n // 2 + 1)) / 2
    return [float(values[0]), float(values[-1]), mean, median, float(mode)]


# ================================================================== 1491. Average Salary Excluding the Minimum and Maximum Salary (Easy)
# https://leetcode.com/problems/average-salary-excluding-the-minimum-and-maximum-salary/
# Pattern: Take the extremes out of the mean
# Idea: One very large value pulls the mean away. Leaving out the smallest and the largest gives a
# fairer picture, which is the first step from the mean to percentiles.

def average(salary):
    return (sum(salary) - min(salary) - max(salary)) / (len(salary) - 2)


if __name__ == "__main__":
    results = []
    results.append(check("1093. Statistics from a Large Sample", [('sampleStats([0, 1, 3, 4] + [0] * 252)', [1.0, 3.0, 2.375, 2.5, 3.0]), ('sampleStats([0, 4, 3, 2, 2] + [0] * 251)', [1.0, 4.0, 2.1818181818181817, 2.0, 1.0])]))
    results.append(check("1491. Average Salary Excluding the Minimum and Maximum Salary", [('average([4000, 3000, 1000, 2000])', 2500.0), ('average([1000, 2000, 3000])', 2000.0)]))
    if all(results):
        print("Every solution passes its tests.")
