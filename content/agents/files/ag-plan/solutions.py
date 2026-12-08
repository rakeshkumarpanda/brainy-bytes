# 1.3 Planning and reasoning
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Run a to-do list
# Write run(items, fail). items is a list of step names. Go through them in order. If a step name is
# in the set fail, mark it "failed" and stop. Otherwise mark it "done". Steps never reached are
# "pending". Return the list of (name, status) pairs.
# Why it works: A real agent would replan at the failure.

def run(items, fail):
    out, stopped = [], False
    for name in items:
        if stopped:
            out.append((name, "pending"))
        elif name in fail:
            out.append((name, "failed"))
            stopped = True
        else:
            out.append((name, "done"))
    return out


# ================================================================== task 2: Replan after a failure
# Write replan(plan, failed, fix). plan is a list of steps, failed is the name of a step that
# failed, fix is a new step. Return a new list where fix is inserted right after failed. If failed
# is not in the plan, return the plan unchanged. Do not change the original list.
# Why it works: Keep finished steps, add the fix, keep the rest of the plan.

def replan(plan, failed, fix):
    if failed not in plan:
        return list(plan)
    i = plan.index(failed)
    return plan[:i + 1] + [fix] + plan[i + 1:]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Run a to-do list", [('run(["a", "b", "c"], set())', [('a', 'done'), ('b', 'done'), ('c', 'done')]), ('run(["a", "b", "c"], {"b"})', [('a', 'done'), ('b', 'failed'), ('c', 'pending')]), ('run([], {"x"})', [])]))
    results.append(check("Task 2: Replan after a failure", [('replan(["search", "book", "pay"], "book", "try next day")', ['search', 'book', 'try next day', 'pay']), ('replan(["a"], "z", "y")', ['a']), ('replan(["a", "b"], "b", "c")', ['a', 'b', 'c'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
