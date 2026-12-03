# 2.3 Impact assessments and the AI risk register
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


# ================================================================== task 1: Residual risk status
# Write residual_status(l, i, appetite). Return "accept" if l times i is at most appetite,
# "escalate" if it is above appetite and at most twice appetite, otherwise "stop".
# Why it works: Escalate means a senior owner must decide.

def residual_status(l, i, appetite):
    s = l * i
    if s <= appetite:
        return "accept"
    return "escalate" if s <= 2 * appetite else "stop"


# ================================================================== task 2: Impact level
# Write impact_level(score, max_score). share = score / max_score. Return "IV" if share is above
# 0.75, "III" if above 0.5, "II" if above 0.25, otherwise "I".
# Why it works: Higher levels bring stronger safeguards such as human review and peer review.

def impact_level(score, max_score):
    s = score / max_score
    return "IV" if s > 0.75 else "III" if s > 0.5 else "II" if s > 0.25 else "I"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Residual risk status", [('residual_status(2, 3, 6)', 'accept'), ('residual_status(2, 4, 6)', 'escalate'), ('residual_status(4, 5, 6)', 'stop')]))
    results.append(check("Task 2: Impact level", [('impact_level(11, 15)', 'III'), ('impact_level(14, 15)', 'IV'), ('impact_level(2, 15)', 'I'), ('impact_level(5, 15)', 'II')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
