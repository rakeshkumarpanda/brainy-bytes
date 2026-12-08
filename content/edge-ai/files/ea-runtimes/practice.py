# 2.3 The other runtimes: LiteRT, ExecuTorch, Core ML, TensorRT and more
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Pick a runtime
# Write pick(target) that returns "Core ML" for "ios", "LiteRT" for "android", "TensorRT" for
# "jetson", "ONNX Runtime Web" for "browser" and "ONNX Runtime" for anything else.
# Hint: A dictionary with a default.

def pick(target):
    # your code here
    pass


# ================================================================== task 2: Do two runtimes agree?
# Write agree(a, b, tol) for two lists of numbers. Return True if they have the same length and
# every pair differs by at most tol.
# Hint: Check length, then each pair.

def agree(a, b, tol):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick a runtime", [('pick("ios")', 'Core ML'), ('pick("jetson")', 'TensorRT'), ('pick("linux")', 'ONNX Runtime'), ('pick("browser")', 'ONNX Runtime Web')]))
    results.append(check("Task 2: Do two runtimes agree?", [('agree([0.4434, 0.1707], [0.4434, 0.1708], 1e-3)', True), ('agree([1.0], [1.1], 0.05)', False), ('agree([1.0], [1.0, 2.0], 0.1)', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
