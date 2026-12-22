# 5.4 Infrastructure as code, pipelines and safe releases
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


# ================================================================== task 1: Name the plan action
# Write plan_action(in_code, in_state, changed, forces_new). in_code and in_state are True or False.
# changed is a list of attribute names that differ. forces_new is a list of attribute names that
# cannot change in place. Return "create" if the resource is only in the code, "destroy" if it is
# only in the state, "replace" if any changed attribute is in forces_new, "update" if something else
# changed, and "no change" otherwise.
# Why it works: Reading a plan line by line is the habit that stops a rename from deleting a
# customer’s data.

def plan_action(in_code, in_state, changed, forces_new):
    if in_code and not in_state:
        return "create"
    if in_state and not in_code:
        return "destroy"
    if any(a in forces_new for a in changed):
        return "replace"
    if changed:
        return "update"
    return "no change"


# ================================================================== task 2: Run a canary
# Write run_canary(steps, error_rates, line). steps is a list of traffic percents, for example [1,
# 5, 25, 100]. error_rates is a list of the same length with the measured error percent at each
# step. Go through the steps in order. If a step’s error rate is above line, return "rolled back at
# N" where N is that step’s percent. If every step is at or under line, return "released". If steps
# is empty, return "nothing to do".
# Why it works: A rollback rule written as code is applied the same way at 2 a.m. as at 2 p.m.

def run_canary(steps, error_rates, line):
    if not steps:
        return "nothing to do"
    for share, rate in zip(steps, error_rates):
        if rate > line:
            return f"rolled back at {share}"
    return "released"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Name the plan action", [('plan_action(True, False, [], ["name"])', 'create'), ('plan_action(False, True, [], ["name"])', 'destroy'), ('plan_action(True, True, ["tags", "name"], ["name", "region"])', 'replace'), ('plan_action(True, True, ["tags"], ["name"])', 'update'), ('plan_action(True, True, [], ["name"])', 'no change')]))
    results.append(check("Task 2: Run a canary", [('run_canary([1, 5, 25, 100], [0.5, 0.8, 1.0, 1.2], 3)', 'released'), ('run_canary([1, 5, 25, 100], [0.5, 4.0, 1.0, 1.2], 3)', 'rolled back at 5'), ('run_canary([100], [8], 3)', 'rolled back at 100'), ('run_canary([10, 100], [3, 3], 3)', 'released'), ('run_canary([], [], 3)', 'nothing to do')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
