# 1.1 What an AI agent is: from chatbot to coworker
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


# ================================================================== task 1: An approval rule in the harness
# Write run(plan, risky, approve). plan is a list of tool names the model wants to run in order.
# risky is a set of names that need a yes. approve(name) returns True or False. Run each step: a
# safe step is added to "done". A risky step is added to "done" only if approve(name) is True,
# otherwise the run stops and "stopped_at" is that name. Return a dict with "done" (list) and
# "stopped_at" (a name or None).
# Why it works: This is the core of human in the loop safety in every agent harness.

def run(plan, risky, approve):
    done = []
    for name in plan:
        if name in risky and not approve(name):
            return {"done": done, "stopped_at": name}
        done.append(name)
    return {"done": done, "stopped_at": None}


# ================================================================== task 2: Score a design
# Write level(model_picks_steps, uses_tools, needs_approval) that returns the autonomy level 0 to 4
# from this chapter: no tools at all gives 0. Tools but the model does not pick steps gives 1 if
# needs_approval is True (a person drives every call) and 2 otherwise (a workflow). The model picks
# steps gives 3 if needs_approval is True and 4 otherwise.
# Why it works: Naming the level of a design makes reviews and safety talks much clearer.

def level(model_picks_steps, uses_tools, needs_approval):
    if not uses_tools:
        return 0
    if not model_picks_steps:
        return 1 if needs_approval else 2
    return 3 if needs_approval else 4


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: An approval rule in the harness", [('run(["search", "book"], {"book"}, lambda n: True)', {'done': ['search', 'book'], 'stopped_at': None}), ('run(["search", "pay", "email"], {"pay", "email"}, lambda n: n != "pay")', {'done': ['search'], 'stopped_at': 'pay'}), ('run([], {"x"}, lambda n: False)', {'done': [], 'stopped_at': None})]))
    results.append(check("Task 2: Score a design", [('level(False, False, False)', 0), ('level(False, True, True)', 1), ('level(False, True, False)', 2), ('level(True, True, True)', 3), ('level(True, True, False)', 4)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
