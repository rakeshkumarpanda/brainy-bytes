# 3.1 Edge AI case studies: phones, homes, PCs, farms and roads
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


# ================================================================== task 1: Spray saving
# Write saving(weed_share, found) returning the share of herbicide saved compared with spraying
# everything, rounded to 3 decimals, when only found weeds are sprayed.
# Why it works: Always report the misses next to the saving.

def saving(weed_share, found):
    return round(1 - weed_share * found, 3)


# ================================================================== task 2: Bandwidth per day
# Write mb_per_day(kbps, seconds) returning megabytes (1e6 bytes) for that many seconds of audio at
# kbps kilobits per second, rounded to 2 decimals.
# Why it works: Multiply by the fleet size to see why wake words run locally.

def mb_per_day(kbps, seconds):
    return round(kbps * 1000 / 8 * seconds / 1e6, 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Spray saving", [('saving(0.15, 0.95)', 0.858), ('saving(1.0, 1.0)', 0.0), ('saving(0.5, 0.8)', 0.6)]))
    results.append(check("Task 2: Bandwidth per day", [('mb_per_day(32, 86400)', 345.6), ('mb_per_day(32, 160)', 0.64), ('mb_per_day(8, 1000)', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
