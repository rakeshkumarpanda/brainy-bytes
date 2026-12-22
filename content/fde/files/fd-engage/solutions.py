# 1.2 The engagement life cycle
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Find the blocking gate
# Write blocker(gates, done). gates is a list of (phase, items) pairs in order, and done is a set of
# finished items. Return "all gates passed" when every item is done. Otherwise return the first
# phase with a missing item, a colon, a space and its missing items joined by ", " in their original
# order, for example "validate: eval set, data access".
# Why it works: A gate report that names the exact missing item turns a vague delay into a task
# someone can do today.

def blocker(gates, done):
    for phase, items in gates:
        missing = [i for i in items if i not in done]
        if missing:
            return phase + ": " + ", ".join(missing)
    return "all gates passed"


# ================================================================== task 2: The highest safe rung
# Write safe_rung(pass_rate, harm). The rungs in order are "advise" (needs 70), "propose" (85),
# "sandbox" (95) and "live" (99). The evals earn the highest rung whose need is at most pass_rate.
# harm is "low", "medium", "high" or "critical", which caps the rung at live, sandbox, propose or
# advise. Return the lower of the two rungs, or "not ready" when the pass rate is under 70.
# Why it works: Writing the autonomy policy as code lets the customer review it and makes every
# rollout decision the same.

def safe_rung(pass_rate, harm):
    rungs = [("advise", 70), ("propose", 85), ("sandbox", 95), ("live", 99)]
    earned = -1
    for i, (name, need) in enumerate(rungs):
        if pass_rate >= need:
            earned = i
    top = min(earned, {"low": 3, "medium": 2, "high": 1, "critical": 0}[harm])
    return rungs[top][0] if top >= 0 else "not ready"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the blocking gate", [('blocker([("scope", ["owner", "measure"])], {"owner", "measure"})', 'all gates passed'), ('blocker([("scope", ["owner", "measure"]), ("validate", ["eval set", "data access"])], {"owner", "measure"})', 'validate: eval set, data access'), ('blocker([("scope", ["owner", "measure"]), ("validate", ["eval set"])], {"measure"})', 'scope: owner'), ('blocker([("a", ["x"]), ("b", ["y", "z"])], {"x", "z"})', 'b: y')]))
    results.append(check("Task 2: The highest safe rung", [('safe_rung(96, "medium")', 'sandbox'), ('safe_rung(97, "low")', 'sandbox'), ('safe_rung(99.5, "low")', 'live'), ('safe_rung(99.5, "critical")', 'advise'), ('safe_rung(88, "high")', 'propose'), ('safe_rung(60, "low")', 'not ready')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
