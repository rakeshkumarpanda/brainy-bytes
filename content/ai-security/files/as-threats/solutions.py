# 1.2 The AI threat landscape: attacks across the life of a model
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


# ================================================================== task 1: Which family fits?
# Write family(stage, goal). If stage is "train" return "poisoning". If stage is "use" and goal is
# "secrets" return "privacy". If stage is "use" and goal is "wrong answer" return "evasion".
# Otherwise return "misuse".
# Why it works: This is the NIST AI 100-2 sorting in code.

def family(stage, goal):
    if stage == "train":
        return "poisoning"
    if goal == "secrets":
        return "privacy"
    if goal == "wrong answer":
        return "evasion"
    return "misuse"


# ================================================================== task 2: Find uncovered techniques
# Write uncovered(likely, defended). Both are lists of technique names. Return the likely ones that
# are not in defended, in the order of likely, without repeats.
# Why it works: Gap lists like this drive the security roadmap.

def uncovered(likely, defended):
    out = []
    for t in likely:
        if t not in defended and t not in out:
            out.append(t)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which family fits?", [('family("train", "wrong answer")', 'poisoning'), ('family("use", "secrets")', 'privacy'), ('family("use", "wrong answer")', 'evasion'), ('family("use", "harmful text")', 'misuse')]))
    results.append(check("Task 2: Find uncovered techniques", [('uncovered(["a", "b", "c"], ["b"])', ['a', 'c']), ('uncovered(["a", "a", "b"], [])', ['a', 'b']), ('uncovered([], ["x"])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
