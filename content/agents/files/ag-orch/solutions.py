# 1.2 Orchestrators and workers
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


# ================================================================== task 1: Find the gaps in a brief
# Write brief_gaps(b). b is a dict that may have keys "goal", "format", "tools" and "boundary".
# Return a list of the missing or empty keys, in that order.
# Why it works: Checking briefs in code catches the vague ones before they waste a worker.

def brief_gaps(b):
    return [k for k in ["goal", "format", "tools", "boundary"] if not b.get(k)]


# ================================================================== task 2: Pick the effort band
# Write helpers_for(kind, options). For kind "fact" return 0. For "compare" return the number of
# options, but at least 2 and at most 4. For anything else return 10.
# Why it works: Plain number rules stop the lead from starting 50 helpers for a simple question.

def helpers_for(kind, options):
    if kind == "fact":
        return 0
    if kind == "compare":
        return max(2, min(4, options))
    return 10


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the gaps in a brief", [('brief_gaps({"goal": "Find prices", "format": "table", "tools": ["web"], "boundary": "prices only"})', []), ('brief_gaps({"goal": "Research"})', ['format', 'tools', 'boundary']), ('brief_gaps({"goal": "", "format": "x", "tools": [], "boundary": "y"})', ['goal', 'tools'])]))
    results.append(check("Task 2: Pick the effort band", [('helpers_for("fact", 5)', 0), ('helpers_for("compare", 3)', 3), ('helpers_for("compare", 9)', 4), ('helpers_for("compare", 1)', 2), ('helpers_for("deep", 0)', 10)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
