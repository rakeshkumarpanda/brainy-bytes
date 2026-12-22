# 6.1 Handover, training and hypercare
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Bus factor of a team
# Write bus_factor(skills). skills is a dictionary from a skill name to a list of people who can do
# it. Return the smallest number of people for any one skill. A skill with an empty list counts as
# 0.
# Hint: Take the length of each list, then the minimum.

def bus_factor(skills):
    # your code here
    pass


# ================================================================== task 2: What blocks sign off
# Write blockers(h). h is a dictionary with runbook_used (True or False), drill_age_days (a number),
# owners (a dictionary from part to a name or None) and open_accounts (a list). Return a list of
# strings in this order: "runbook" if the runbook was not used, "drill" if the drill is more than 90
# days old, "owner:PART" for each part with no owner in the order given, and "access:NAME" for each
# open account. Return an empty list when nothing blocks.
# Hint: Check each rule in order and append a short code for every failure.

def blockers(h):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Bus factor of a team", [('bus_factor({"deploy": ["FDE", "Priya"], "restore": ["FDE"]})', 1), ('bus_factor({"deploy": ["A", "B"], "restore": ["B", "C"]})', 2), ('bus_factor({"evals": []})', 0), ('bus_factor({"a": ["x", "y", "z"]})', 3)]))
    results.append(check("Task 2: What blocks sign off", [('blockers({"runbook_used": True, "drill_age_days": 10, "owners": {"app": "Priya"}, "open_accounts": []})', []), ('blockers({"runbook_used": False, "drill_age_days": 120, "owners": {"app": "Priya", "evals": None}, "open_accounts": ["vpn"]})', ['runbook', 'drill', 'owner:evals', 'access:vpn']), ('blockers({"runbook_used": True, "drill_age_days": 90, "owners": {"a": None, "b": None}, "open_accounts": []})', ['owner:a', 'owner:b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
