# 2.1 Open models and running LLMs locally
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Quantize weights
# Write quantize(ws, bits). levels = 2bits − 1 − 1. scale = the largest absolute weight / levels.
# Return the list of round(w / scale) for each weight.
# Hint: Find the scale from the biggest absolute weight first.

def quantize(ws, bits):
    # your code here
    pass


# ================================================================== task 2: Does it fit?
# Write fits(billions, bits, vram_gb) that returns True if billions × bits / 8 × 1.2 is at most
# vram_gb, else False.
# Hint: One line with the memory formula.

def fits(billions, bits, vram_gb):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Quantize weights", [('quantize([0.12, -0.53, 0.91, -0.07], 8)', [17, -74, 127, -10]), ('quantize([0.5, -1.0, 0.25], 4)', [4, -7, 2]), ('quantize([2.0, -2.0], 2)', [1, -1])]))
    results.append(check("Task 2: Does it fit?", [('fits(8, 4, 8)', True), ('fits(8, 16, 8)', False), ('fits(70, 4, 24)', False), ('fits(3, 8, 4)', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
