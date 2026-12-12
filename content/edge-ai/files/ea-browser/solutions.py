# 2.2 AI in the web browser: ONNX Runtime Web, WebGPU and WebNN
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


# ================================================================== task 1: First visit time
# Write first_visit(model_mb, runtime_mb, mbps) that returns the seconds to download both files,
# rounded to 1 decimal. 1 MB is 8 megabits.
# Why it works: Show a progress bar for anything over a second or two.

def first_visit(model_mb, runtime_mb, mbps):
    return round((model_mb + runtime_mb) * 8 / mbps, 1)


# ================================================================== task 2: Shrink a drawing
# Write shrink(img, k) where img is a square list of lists and k divides its size. Return the
# smaller picture where each value is the average of a k by k block, rounded to 2 decimals.
# Why it works: The live demo does this with 20 by 20 blocks of the canvas.

def shrink(img, k):
    n = len(img) // k
    out = []
    for r in range(n):
        row = []
        for c in range(n):
            s = sum(img[r * k + i][c * k + j] for i in range(k) for j in range(k))
            row.append(round(s / (k * k), 2))
        out.append(row)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: First visit time", [('first_visit(14, 15, 10)', 23.2), ('first_visit(0.01, 15, 100)', 1.2), ('first_visit(700, 15, 100)', 57.2)]))
    results.append(check("Task 2: Shrink a drawing", [('shrink([[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 1]], 2)', [[1.0, 0.0], [0.0, 0.75]]), ('shrink([[4]], 1)', [[4.0]])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
