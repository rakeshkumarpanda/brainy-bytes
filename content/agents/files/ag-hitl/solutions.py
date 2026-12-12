# 2.2 Humans in the loop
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


# ================================================================== task 1: Run, ask or refuse
# Write decide(risk, amount, limit). risk is 0 to 4. Return "refuse" if risk is 4 or more, "run" if
# risk is 0 or 1, and for risk 2 or 3 return "run" if amount is at most limit, otherwise "ask".
# Why it works: Limits let small, common cases flow and keep people for the big ones.

def decide(risk, amount, limit):
    if risk >= 4:
        return "refuse"
    if risk <= 1:
        return "run"
    return "run" if amount <= limit else "ask"


# ================================================================== task 2: Apply a reviewer’s answer
# Write apply(args, answer). args is a dict of the action’s arguments. answer is a dict with "kind":
# "approve" (return ("run", args)), "edit" with "changes" (return ("run", args updated with changes,
# without changing the original dict)), "reject" with "why" (return ("skip", why)), or "timeout"
# (return ("skip", "no answer")).
# Why it works: Edits beat yes or no: the reviewer fixes the detail instead of blocking the whole
# task.

def apply(args, answer):
    kind = answer["kind"]
    if kind == "approve":
        return ("run", args)
    if kind == "edit":
        return ("run", {**args, **answer["changes"]})
    if kind == "reject":
        return ("skip", answer["why"])
    return ("skip", "no answer")


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Run, ask or refuse", [('decide(0, 0, 500)', 'run'), ('decide(3, 300, 500)', 'run'), ('decide(3, 2400, 500)', 'ask'), ('decide(4, 0, 500)', 'refuse'), ('decide(2, 500, 500)', 'run')]))
    results.append(check("Task 2: Apply a reviewer’s answer", [('apply({"amount": 2400}, {"kind": "approve"})', ('run', {'amount': 2400})), ('apply({"amount": 2400, "order": 1}, {"kind": "edit", "changes": {"amount": 1200}})', ('run', {'amount': 1200, 'order': 1})), ('apply({"amount": 1}, {"kind": "reject", "why": "policy"})', ('skip', 'policy')), ('apply({}, {"kind": "timeout"})', ('skip', 'no answer'))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
