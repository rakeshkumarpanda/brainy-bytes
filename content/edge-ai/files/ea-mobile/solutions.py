# 1.1 Android and iOS: putting models inside apps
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


# ================================================================== task 1: Does the frame fit?
# Write fits(fps, steps) where steps is a list of milliseconds. Return True if their sum is at most
# 1000 / fps.
# Why it works: Every camera feature starts with this check.

def fits(fps, steps):
    return sum(steps) <= 1000 / fps


# ================================================================== task 2: Pick a delivery mode
# Write mode(mb, at_launch, few_users) returning "split" if mb is over 1500, else "install-time" if
# at_launch, else "on-demand" if few_users, else "fast-follow".
# Why it works: The order of the checks matters.

def mode(mb, at_launch, few_users):
    if mb > 1500:
        return "split"
    if at_launch:
        return "install-time"
    if few_users:
        return "on-demand"
    return "fast-follow"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Does the frame fit?", [('fits(30, [3, 16, 2, 4])', True), ('fits(30, [3, 42, 2, 4])', False), ('fits(60, [16.7])', False)]))
    results.append(check("Task 2: Pick a delivery mode", [('mode(8, True, False)', 'install-time'), ('mode(900, False, True)', 'on-demand'), ('mode(300, False, False)', 'fast-follow'), ('mode(2400, True, True)', 'split')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
