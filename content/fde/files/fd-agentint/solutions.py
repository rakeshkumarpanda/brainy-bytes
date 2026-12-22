# 3.8 Agents and MCP inside the enterprise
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


# ================================================================== task 1: Sort a tool into its risk tier
# Write tier(tool). Return "read" if the name starts with get_, list_ or search_. Return "money" if
# it starts with refund_, pay_ or credit_. Return "delete" if it starts with delete_ or purge_.
# Otherwise return "write".
# Why it works: Naming tools with a tier prefix makes the policy readable for the customer’s
# security team.

def tier(tool):
    if tool.startswith(("get_", "list_", "search_")):
        return "read"
    if tool.startswith(("refund_", "pay_", "credit_")):
        return "money"
    if tool.startswith(("delete_", "purge_")):
        return "delete"
    return "write"


# ================================================================== task 2: Run a loop under a budget
# Write budget_run(costs, max_steps, max_spend). costs is the list of step costs in order. Go
# through them. Before each step, stop with reason "steps" if the number of steps done already
# equals max_steps. Stop with reason "spend" if adding the step’s cost would make the total more
# than max_spend. Otherwise do the step. If every step runs, the reason is "done". Return
# [steps_done, total_spent, reason] with the total rounded to 2 decimals.
# Why it works: Checking before the step means a run can never spend past its limit, which is the
# difference between enforcement and an alert.

def budget_run(costs, max_steps, max_spend):
    steps, spent = 0, 0
    for cost in costs:
        if steps == max_steps:
            return [steps, round(spent, 2), "steps"]
        if spent + cost > max_spend + 1e-9:
            return [steps, round(spent, 2), "spend"]
        spent += cost
        steps += 1
    return [steps, round(spent, 2), "done"]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Sort a tool into its risk tier", [('tier("get_order")', 'read'), ('tier("search_kb")', 'read'), ('tier("refund_order")', 'money'), ('tier("purge_logs")', 'delete'), ('tier("add_note")', 'write'), ('tier("credit_account")', 'money')]))
    results.append(check("Task 2: Run a loop under a budget", [('budget_run([0.2, 0.3, 0.4], 5, 2.0)', [3, 0.9, 'done']), ('budget_run([0.5, 0.5, 0.5, 0.5], 3, 5.0)', [3, 1.5, 'steps']), ('budget_run([0.5, 0.6, 0.7], 10, 1.0)', [1, 0.5, 'spend']), ('budget_run([], 3, 1.0)', [0, 0, 'done']), ('budget_run([0.5, 0.5], 10, 1.0)', [2, 1.0, 'done'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
