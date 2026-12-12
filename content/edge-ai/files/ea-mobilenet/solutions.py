# 1.1 Efficient networks: MobileNet, EfficientNet and depthwise separable convolutions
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


# ================================================================== task 1: Cost of a depthwise separable convolution
# Write sep_cost(DF, M, N, K) returning the multiply adds of a depthwise separable convolution: DF²
# × M × K² plus DF² × M × N.
# Why it works: Compare with DF² × M × N × K² to see the saving.

def sep_cost(DF, M, N, K):
    return DF * DF * M * K * K + DF * DF * M * N


# ================================================================== task 2: Compound scaling
# Write scale(phi) returning a list [depth, width, resolution in pixels] for EfficientNet scaling
# from B0: depth 1.2phi and width 1.1phi rounded to 2 decimals, resolution round(224 × 1.15phi).
# Why it works: The real B1 to B7 sizes were rounded a little differently by the authors.

def scale(phi):
    return [round(1.2 ** phi, 2), round(1.1 ** phi, 2), round(224 * 1.15 ** phi)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Cost of a depthwise separable convolution", [('sep_cost(56, 64, 64, 3)', 14651392), ('sep_cost(112, 32, 64, 3)', 29302784), ('sep_cost(7, 1024, 1024, 3)', 51831808)]))
    results.append(check("Task 2: Compound scaling", [('scale(0)', [1.0, 1.0, 224]), ('scale(1)', [1.2, 1.1, 258]), ('scale(3)', [1.73, 1.33, 341])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
