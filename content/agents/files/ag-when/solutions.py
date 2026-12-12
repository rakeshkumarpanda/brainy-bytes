# 1.3 Workflow or agent: choosing the simplest design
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


# ================================================================== task 1: Choose a design
# Write choose(steps, known, costly). Return "single call" if steps is 1. Else "workflow" if known
# is "yes", "routing" if known is "mostly". Else "agent with approval" if costly, otherwise
# "autonomous agent".
# Why it works: This is the decision every agent project should write down first.

def choose(steps, known, costly):
    if steps == 1:
        return "single call"
    if known == "yes":
        return "workflow"
    if known == "mostly":
        return "routing"
    return "agent with approval" if costly else "autonomous agent"


# ================================================================== task 2: Per step success you need
# Write needed(target, steps) that returns the per step success p with psteps = target, rounded to 4
# decimals.
# Why it works: This tells you how good each step must be before you build a long agent.

def needed(target, steps):
    return round(target ** (1 / steps), 4)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Choose a design", [('choose(1, "no", True)', 'single call'), ('choose(4, "yes", True)', 'workflow'), ('choose(4, "mostly", False)', 'routing'), ('choose(9, "no", True)', 'agent with approval'), ('choose(9, "no", False)', 'autonomous agent')]))
    results.append(check("Task 2: Per step success you need", [('needed(0.9, 10)', 0.9895), ('needed(0.5, 1)', 0.5), ('needed(0.81, 2)', 0.9), ('needed(1.0, 7)', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
