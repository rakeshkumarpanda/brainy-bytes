# 1.1 AI red teaming: authorised testing to find failures first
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


# ================================================================== task 1: Check a test against scope
# Write in_scope(target, hour, targets, start, end). Return True only if target is in the set
# targets and start is at most hour and hour is less than end.
# Why it works: Automated tools should refuse to run when this is False.

def in_scope(target, hour, targets, start, end):
    return target in targets and start <= hour < end


# ================================================================== task 2: Rank findings by severity
# Write rank_findings(findings). findings is a list of (id, impact, repro). Return ids sorted by
# impact times repro, highest first, ties broken by id.
# Why it works: Fix the top of the list first.

def rank_findings(findings):
    return [f[0] for f in sorted(findings, key=lambda f: (-f[1] * f[2], f[0]))]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a test against scope", [('in_scope("stage", 10, {"stage"}, 9, 18)', True), ('in_scope("prod", 10, {"stage"}, 9, 18)', False), ('in_scope("stage", 18, {"stage"}, 9, 18)', False)]))
    results.append(check("Task 2: Rank findings by severity", [('rank_findings([("F1", 5, 0.8), ("F2", 3, 0.2), ("F3", 4, 0.6)])', ['F1', 'F3', 'F2']), ('rank_findings([("B", 2, 1.0), ("A", 4, 0.5)])', ['A', 'B']), ('rank_findings([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
