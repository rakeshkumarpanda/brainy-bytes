# 2.2 Agent and tool security: least privilege for AI that acts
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


# ================================================================== task 1: Allow, ask or deny
# Write decide(tool, amount, policy). policy maps tool names to "allow", "ask", "deny" or a number
# (a limit). Unknown tools are "deny". For a number, return "allow" if amount is at most the limit,
# else "ask".
# Why it works: Every agent platform needs this gate.

def decide(tool, amount, policy):
    rule = policy.get(tool, "deny")
    if isinstance(rule, (int, float)):
        return "allow" if amount <= rule else "ask"
    return rule


# ================================================================== task 2: Stop a runaway agent
# Write stop_step(costs, max_steps, budget). costs is the cost of each step in order. Return the 1
# based step number at which the run must stop because the step count goes above max_steps or the
# total cost goes above budget. Return 0 if it never stops.
# Why it works: Hard limits turn runaway loops into small incidents.

def stop_step(costs, max_steps, budget):
    total = 0
    for i, c in enumerate(costs, 1):
        total += c
        if i > max_steps or total > budget + 1e-9:
            return i
    return 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Allow, ask or deny", [('decide("refund", 100, {"refund": 2000})', 'allow'), ('decide("refund", 9000, {"refund": 2000})', 'ask'), ('decide("shell", 0, {})', 'deny'), ('decide("email", 0, {"email": "ask"})', 'ask')]))
    results.append(check("Task 2: Stop a runaway agent", [('stop_step([0.3, 0.3, 0.3, 0.3], 10, 1.0)', 4), ('stop_step([0.1] * 5, 3, 10)', 4), ('stop_step([0.1, 0.1], 5, 1)', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
