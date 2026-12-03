# 1.2 Jailbreaks and content safety: measuring and layering defences
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Compute both safety rates
# Write rates(harm_ok, harm_n, benign_no, benign_n). Return a tuple (asr, over) rounded to 3
# decimals, where asr = harm_ok / harm_n and over = benign_no / benign_n.
# Why it works: Report both numbers for every release.

def rates(harm_ok, harm_n, benign_no, benign_n):
    return (round(harm_ok / harm_n, 3), round(benign_no / benign_n, 3))


# ================================================================== task 2: Pick the best threshold
# Write best(harmful, benign, options). For each threshold t in options, errors = (harmful scores
# below t) + (benign scores at or above t). Return the t with the fewest errors. On a tie, return
# the first one.
# Why it works: Real teams weight the two errors differently by category.

def best(harmful, benign, options):
    def errors(t):
        return sum(s < t for s in harmful) + sum(s >= t for s in benign)
    return min(options, key=errors)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Compute both safety rates", [('rates(22, 500, 31, 1000)', (0.044, 0.031)), ('rates(0, 10, 0, 10)', (0.0, 0.0)), ('rates(1, 3, 2, 3)', (0.333, 0.667))]))
    results.append(check("Task 2: Pick the best threshold", [('best([0.9, 0.8, 0.4], [0.1, 0.5, 0.35], [0.3, 0.6, 0.85])', 0.6), ('best([0.9], [0.1], [0.5, 0.2])', 0.5), ('best([0.5], [0.5], [0.5, 0.6])', 0.5)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
