# 3.2 Benchmarking on devices: latency, heat, energy and accuracy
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


# ================================================================== task 1: Steady percentiles
# Write steady(times, warm, q) that drops the first warm runs, sorts the rest and returns the value
# at index int(q / 100 × (n - 1)).
# Why it works: Real tools interpolate, but this is the idea.

def steady(times, warm, q):
    s = sorted(times[warm:])
    return s[int(q / 100 * (len(s) - 1))]


# ================================================================== task 2: Energy from samples
# Write energy_mj(samples_w, idle_w, dt_s): the sum of (sample - idle) for samples above idle, times
# dt in seconds, in millijoules, rounded to 1 decimal.
# Why it works: External power monitors give samples like these.

def energy_mj(samples_w, idle_w, dt_s):
    return round(sum(max(0.0, s - idle_w) for s in samples_w) * dt_s * 1000, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Steady percentiles", [('steady([40, 20, 9, 10, 9, 11, 30], 2, 50)', 10), ('steady([40, 20, 9, 10, 9, 11, 30], 2, 100)', 30), ('steady([5, 1, 2, 3], 1, 0)', 1)]))
    results.append(check("Task 2: Energy from samples", [('energy_mj([0.9, 2.9, 2.9, 0.9], 0.9, 0.001)', 4.0), ('energy_mj([1.0, 1.0], 1.0, 0.01)', 0.0), ('energy_mj([3.0] * 45, 1.0, 0.001)', 90.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
