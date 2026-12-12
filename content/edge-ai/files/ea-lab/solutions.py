# 2.2 Set up your edge AI practice lab
# Model solutions. Try practice.py first.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).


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


# ================================================================== task 1: Do two outputs match?
# Write close(a, b, tol) for two lists of numbers. Return True if every pair differs by at most tol,
# else False.
# Why it works: numpy.allclose does the same with both an absolute and a relative tolerance.

def close(a, b, tol):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


# ================================================================== task 2: Run the tiny linear model by hand
# Write linear(x, W, b) where x is a list of n numbers, W a list of n rows of m numbers, b a list of
# m numbers. Return the list x times W plus b, each rounded to 4 decimals.
# Why it works: This is exactly what MatMul and Add compute in the ONNX file.

def linear(x, W, b):
    m = len(b)
    return [round(sum(x[i] * W[i][j] for i in range(len(x))) + b[j], 4) for j in range(m)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Do two outputs match?", [('close([1.0, 2.0], [1.00001, 2.0], 1e-4)', True), ('close([1.0, 2.0], [1.1, 2.0], 1e-4)', False), ('close([0.5], [0.5], 0)', True)]))
    results.append(check("Task 2: Run the tiny linear model by hand", [('linear([1.0, 2.0, 3.0], [[0.5, -1.0], [1.5, 2.0], [-0.5, 0.25]], [0.1, -0.2])', [2.1, 3.55]), ('linear([1, 0], [[2, 3], [4, 5]], [0, 1])', [2, 4])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
