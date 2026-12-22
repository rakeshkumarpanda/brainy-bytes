# 5.5 Observability, SLOs and cost for a customer deployment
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


# ================================================================== task 1: Error budget left
# Write budget_left(slo, incidents). slo is a percent such as 99.9. incidents is a list of (minutes,
# percent_failing) pairs. The budget is (1 − slo / 100) × 43200 minutes. Each incident uses minutes
# × percent_failing / 100. Return the minutes left, rounded to 1 decimal place. It can be negative.
# Why it works: A shared number for the budget ends arguments about whether you can still ship this
# month.

def budget_left(slo, incidents):
    left = (1 - slo / 100) * 43200
    for minutes, pct in incidents:
        left -= minutes * pct / 100
    return round(left, 1)


# ================================================================== task 2: Enforce a token budget
# Write run_calls(calls, per_task, per_day). calls is a list of (task_id, tokens) in the order they
# happen. Keep a total per task and a total for the day. A call is allowed only if the task total
# after it stays at or under per_task and the day total after it stays at or under per_day. Allowed
# calls add their tokens. A refused call adds nothing, and every later call of that same task is
# refused too. Return the list of allowed task ids, one entry per allowed call, in order.
# Why it works: The guard every model call goes through is what turns a cost policy into a bill that
# cannot run away.

def run_calls(calls, per_task, per_day):
    task_total, day, stopped, allowed = {}, 0, set(), []
    for task, tokens in calls:
        if task in stopped:
            continue
        if task_total.get(task, 0) + tokens > per_task or day + tokens > per_day:
            stopped.add(task)
            continue
        task_total[task] = task_total.get(task, 0) + tokens
        day += tokens
        allowed.append(task)
    return allowed


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Error budget left", [('budget_left(99.9, [])', 43.2), ('budget_left(99.9, [(20, 100)])', 23.2), ('budget_left(99.9, [(120, 10), (10, 50)])', 26.2), ('budget_left(99.5, [(100, 100), (200, 50)])', 16.0), ('budget_left(99.9, [(60, 100)])', -16.8)]))
    results.append(check("Task 2: Enforce a token budget", [('run_calls([("a", 10), ("a", 10), ("b", 5)], 30, 100)', ['a', 'a', 'b']), ('run_calls([("a", 20), ("a", 20), ("a", 5)], 30, 100)', ['a']), ('run_calls([("a", 40), ("b", 40), ("c", 40)], 50, 100)', ['a', 'b']), ('run_calls([("a", 30), ("b", 30), ("a", 1)], 30, 1000)', ['a', 'b']), ('run_calls([], 10, 10)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
