# 1.1 Model risk management: inventory, tiers and independent validation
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


# ================================================================== task 1: Tier a model
# Write model_tier(impact, autonomy, opacity). impact is 1 to 3, autonomy and opacity are 0 to 3.
# Score = impact × 2 + autonomy + opacity. Return 1 if score is 9 or more, 2 if 6 or more, otherwise
# 3.
# Why it works: Real frameworks add more factors, but the idea is the same.

def model_tier(impact, autonomy, opacity):
    score = impact * 2 + autonomy + opacity
    return 1 if score >= 9 else 2 if score >= 6 else 3


# ================================================================== task 2: Find overdue validations
# Write overdue(models, today). models is a list of dicts with "name", "tier" and "age_days" (days
# since last validation, or None if never). Limits are 365 days for tier 1, 730 for tier 2, 1095 for
# tier 3. Return the sorted names that were never validated or are over their limit.
# Why it works: Report overdue items to the committee.

def overdue(models, today=None):
    limit = {1: 365, 2: 730, 3: 1095}
    return sorted(m["name"] for m in models if m["age_days"] is None or m["age_days"] > limit[m["tier"]])


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Tier a model", [('model_tier(3, 2, 2)', 1), ('model_tier(2, 1, 1)', 2), ('model_tier(1, 1, 0)', 3)]))
    results.append(check("Task 2: Find overdue validations", [('overdue([{"name": "a", "tier": 1, "age_days": 400}, {"name": "b", "tier": 2, "age_days": 400}])', ['a']), ('overdue([{"name": "z", "tier": 3, "age_days": None}])', ['z']), ('overdue([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
