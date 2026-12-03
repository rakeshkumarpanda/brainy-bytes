# 2.3 Careers in AI security and responsible AI, and revision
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


# ================================================================== task 1: Best fitting role
# Write best_role(roles, me). roles maps a role name to a dict of skill needs, me maps skills to
# your levels (missing means 0). The gap for a role is the sum of max(0, need minus yours). Return
# the role with the smallest gap, ties broken by name.
# Why it works: A small gap is a good place to start.

def best_role(roles, me):
    def gap(need):
        return sum(max(0, v - me.get(k, 0)) for k, v in need.items())
    return min(sorted(roles), key=lambda r: gap(roles[r]))


# ================================================================== task 2: Score a project write up
# Write writeup_score(sections). sections is a set of section names. Each of "problem", "threat
# model", "controls", "tests", "results", "limits" present scores 1. Return the score out of 6 as a
# whole number.
# Why it works: Aim for all six.

def writeup_score(sections):
    need = {"problem", "threat model", "controls", "tests", "results", "limits"}
    return len(need & sections)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Best fitting role", [('best_role({"a": {"x": 5}, "b": {"x": 2}}, {"x": 3})', 'b'), ('best_role({"z": {"x": 1}, "y": {"x": 1}}, {})', 'y'), ('best_role({"r": {"x": 4, "y": 4}}, {"x": 4})', 'r')]))
    results.append(check("Task 2: Score a project write up", [('writeup_score({"problem", "tests", "limits"})', 3), ('writeup_score(set())', 0), ('writeup_score({"problem", "threat model", "controls", "tests", "results", "limits", "extra"})', 6)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
