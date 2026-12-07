# 1.2 The chips that run edge AI: CPU, GPU, NPU and microcontrollers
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


# ================================================================== task 1: Roofline time
# Write roof_ms(ops, nbytes, tops, gbs) that returns the time in milliseconds as the larger of
# compute time (ops / (tops × 1012)) and memory time (nbytes / (gbs × 109)), rounded to 4 decimals.
# Hint: Two times, take the larger.

def roof_ms(ops, nbytes, tops, gbs):
    # your code here
    pass


# ================================================================== task 2: Inferences per battery
# Write runs(battery_wh, watts, ms) that returns how many whole inferences fit in a full battery, if
# each inference draws watts for ms milliseconds. Use integer division of joules.
# Hint: Watt hours times 3,600 gives joules.

def runs(battery_wh, watts, ms):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Roofline time", [('roof_ms(2e9, 5e8, 35, 60)', 8.3333), ('roof_ms(4e8, 2e6, 10, 50)', 0.04), ('roof_ms(1e6, 1e6, 1, 1)', 1.0)]))
    results.append(check("Task 2: Inferences per battery", [('runs(15, 1.0, 4.0)', 13500000), ('runs(10, 2.0, 10.0)', 1800000), ('runs(1, 3.0, 40.0)', 30000)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
