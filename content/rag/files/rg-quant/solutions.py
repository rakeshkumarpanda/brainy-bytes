# 2.1 Quantisation: smaller vectors, same answers
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Quantise a vector to int8
# Write to_int8(v). Find the largest absolute value m in v. Return each number as round(x / m *
# 127). If m is 0, return all zeros.
# Why it works: This is symmetric scalar quantisation with one scale per vector.

def to_int8(v):
    m = max((abs(x) for x in v), default=0)
    if m == 0:
        return [0 for _ in v]
    return [round(x / m * 127) for x in v]


# ================================================================== task 2: Binary quantise and compare
# Write bq_distance(a, b). Turn each vector into bits (1 when a number is above zero, else 0) and
# return the number of positions where the bits differ.
# Why it works: Zero counts as 0, the same as pgvector binary_quantize.

def bq_distance(a, b):
    return sum((x > 0) != (y > 0) for x, y in zip(a, b))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Quantise a vector to int8", [('to_int8([0.5, -1.0, 0.25])', [64, -127, 32]), ('to_int8([0, 0])', [0, 0]), ('to_int8([2.0, 1.0])', [127, 64])]))
    results.append(check("Task 2: Binary quantise and compare", [('bq_distance([0.3, -0.2, 0.9, -0.4], [0.1, 0.5, 0.7, -0.1])', 1), ('bq_distance([1, 1], [-1, -1])', 2), ('bq_distance([0, 2], [-3, 4])', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
