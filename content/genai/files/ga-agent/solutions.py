# 1.1 AI agents: the loop that thinks and acts
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: A scripted agent loop
# Write run_agent(actions, tools, max_steps). actions is a list of [name, args] pairs the model
# chooses in order. ["final", text] ends the run. For other names call tools[name](**args) and
# record the result. Return a dict: "results" (list of tool results in order), and "answer" (the
# final text, or "stopped" if max_steps tool calls were used before a final action, or "no answer"
# if actions ran out).
# Why it works: This is the agent loop with a scripted model in place of a real one.

def run_agent(actions, tools, max_steps):
    results, used = [], 0
    for name, arg in actions:
        if name == "final":
            return {"results": results, "answer": arg}
        if used >= max_steps:
            return {"results": results, "answer": "stopped"}
        results.append(tools[name](**arg))
        used += 1
    return {"results": results, "answer": "no answer"}


# ================================================================== task 2: Compounded success
# Write success(p, n, catch). Each of n steps is right with chance p. A check after each step
# catches a fraction catch of the errors and fixes them. Return the chance all n steps end up right,
# (p + (1 − p) × catch) to the power n, rounded to 3 decimals.
# Why it works: This is why agents need checks between steps.

def success(p, n, catch):
    step = float(p + (1 - p) * catch)
    return round(step ** n, 3)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A scripted agent loop", [('run_agent([["add", {"a": 1, "b": 2}], ["final", "3"]], {"add": lambda a, b: a + b}, 5)', {'results': [3], 'answer': '3'}), ('run_agent([["add", {"a": 1, "b": 1}], ["add", {"a": 2, "b": 2}], ["final", "x"]], {"add": lambda a, b: a + b}, 1)', {'results': [2], 'answer': 'stopped'}), ('run_agent([], {}, 3)', {'results': [], 'answer': 'no answer'})]))
    results.append(check("Task 2: Compounded success", [('success(0.95, 10, 0)', 0.599), ('success(0.95, 10, 0.8)', 0.904), ('success(0.9, 3, 0)', 0.729), ('success(1, 50, 0)', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
