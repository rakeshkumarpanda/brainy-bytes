# 1.1 Quantisation from first principles: scale, zero point and integer maths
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


# ================================================================== task 1: Quantise and dequantise
# Write qdq(x, s, z, qmin, qmax) that quantises the number x with q = clamp(round(x / s) + z, qmin,
# qmax) and returns [q, x̂] with x̂ = s(q - z) rounded to 4 decimals. Use Python round.
# Why it works: The clip shows why a range that is too small loses large values.

def qdq(x, s, z, qmin, qmax):
    q = max(qmin, min(qmax, round(x / s) + z))
    return [q, round(s * (q - z), 4)]


# ================================================================== task 2: Scale and zero point from a range
# Write qparams(lo, hi, qmin, qmax). First widen the range to include 0 (lo = min(lo, 0), hi =
# max(hi, 0)). Return [s, z] with s = (hi - lo)/(qmax - qmin) rounded to 6 decimals and z = qmin -
# round(lo / s) using the unrounded s.
# Why it works: A range of 0.5 to 2 still starts at 0, so 0 stays exact.

def qparams(lo, hi, qmin, qmax):
    lo, hi = min(lo, 0.0), max(hi, 0.0)
    s = (hi - lo) / (qmax - qmin)
    z = qmin - round(lo / s)
    return [round(s, 6), z]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Quantise and dequantise", [('qdq(0.123, 0.005, 0, -127, 127)', [25, 0.125]), ('qdq(10.0, 0.005, 0, -127, 127)', [127, 0.635]), ('qdq(-0.5, 0.01, 128, 0, 255)', [78, -0.5])]))
    results.append(check("Task 2: Scale and zero point from a range", [('qparams(-1.0, 1.0, 0, 255)', [0.007843, 128]), ('qparams(0.0, 6.0, 0, 255)', [0.023529, 0]), ('qparams(0.5, 2.0, 0, 255)', [0.007843, 0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
