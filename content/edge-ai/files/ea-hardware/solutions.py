# 1.2 The chips that run edge AI: CPU, GPU, NPU and microcontrollers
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


# ================================================================== task 1: Roofline time
# Write roof_ms(ops, nbytes, tops, gbs) that returns the time in milliseconds as the larger of
# compute time (ops / (tops × 1012)) and memory time (nbytes / (gbs × 109)), rounded to 4 decimals.
# Why it works: The slower side decides. That is the whole roofline idea in one line.

def roof_ms(ops, nbytes, tops, gbs):
    compute = ops / (tops * 1e12)
    memory = nbytes / (gbs * 1e9)
    return round(max(compute, memory) * 1000, 4)


# ================================================================== task 2: Inferences per battery
# Write runs(battery_wh, watts, ms) that returns how many whole inferences fit in a full battery, if
# each inference draws watts for ms milliseconds. Use integer division of joules.
# Why it works: Real phones also power the screen and radio, so the real number is smaller.

def runs(battery_wh, watts, ms):
    total = battery_wh * 3600
    each = watts * ms / 1000
    return int(round(total / each))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Roofline time", [('roof_ms(2e9, 5e8, 35, 60)', 8.3333), ('roof_ms(4e8, 2e6, 10, 50)', 0.04), ('roof_ms(1e6, 1e6, 1, 1)', 1.0)]))
    results.append(check("Task 2: Inferences per battery", [('runs(15, 1.0, 4.0)', 13500000), ('runs(10, 2.0, 10.0)', 1800000), ('runs(1, 3.0, 40.0)', 30000)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
