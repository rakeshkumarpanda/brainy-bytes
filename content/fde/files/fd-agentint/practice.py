# 3.8 Agents and MCP inside the enterprise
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


# ================================================================== task 1: Sort a tool into its risk tier
# Write tier(tool). Return "read" if the name starts with get_, list_ or search_. Return "money" if
# it starts with refund_, pay_ or credit_. Return "delete" if it starts with delete_ or purge_.
# Otherwise return "write".
# Hint: str.startswith accepts a tuple of prefixes.

def tier(tool):
    # your code here
    pass


# ================================================================== task 2: Run a loop under a budget
# Write budget_run(costs, max_steps, max_spend). costs is the list of step costs in order. Go
# through them. Before each step, stop with reason "steps" if the number of steps done already
# equals max_steps. Stop with reason "spend" if adding the step’s cost would make the total more
# than max_spend. Otherwise do the step. If every step runs, the reason is "done". Return
# [steps_done, total_spent, reason] with the total rounded to 2 decimals.
# Hint: Check both limits before the step, not after it.

def budget_run(costs, max_steps, max_spend):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Sort a tool into its risk tier", [('tier("get_order")', 'read'), ('tier("search_kb")', 'read'), ('tier("refund_order")', 'money'), ('tier("purge_logs")', 'delete'), ('tier("add_note")', 'write'), ('tier("credit_account")', 'money')]))
    results.append(check("Task 2: Run a loop under a budget", [('budget_run([0.2, 0.3, 0.4], 5, 2.0)', [3, 0.9, 'done']), ('budget_run([0.5, 0.5, 0.5, 0.5], 3, 5.0)', [3, 1.5, 'steps']), ('budget_run([0.5, 0.6, 0.7], 10, 1.0)', [1, 0.5, 'spend']), ('budget_run([], 3, 1.0)', [0, 0, 'done']), ('budget_run([0.5, 0.5], 10, 1.0)', [2, 1.0, 'done'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
