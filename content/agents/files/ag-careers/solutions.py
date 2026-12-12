# 2.4 Careers and next steps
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


# ================================================================== task 1: Find your skill gaps
# Write skill_gaps(needed, mine). needed is a list of skills, mine a dict from skill to a rating 0
# to 3 (missing means 0). Return the needed skills rated below 2, sorted by rating from lowest,
# keeping the original order for equal ratings.
# Why it works: Learning the weakest skills first gives the biggest jump.

def skill_gaps(needed, mine):
    low = [s for s in needed if mine.get(s, 0) < 2]
    return sorted(low, key=lambda s: mine.get(s, 0))


# ================================================================== task 2: Score a portfolio project
# Write portfolio_score(has). The wanted items are "working agent", "tools or MCP", "eval suite",
# "traces", "security notes" and "write up". Return a tuple (count of wanted items in has, list of
# missing items in the order above).
# Why it works: A checklist keeps every project telling the full engineering story.

def portfolio_score(has):
    want = ["working agent", "tools or MCP", "eval suite", "traces", "security notes", "write up"]
    missing = [w for w in want if w not in has]
    return (len(want) - len(missing), missing)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find your skill gaps", [('skill_gaps(["evals", "mcp", "python"], {"python": 3, "mcp": 1})', ['evals', 'mcp']), ('skill_gaps(["a", "b"], {"a": 2, "b": 3})', []), ('skill_gaps(["x", "y", "z"], {"x": 1, "z": 1})', ['y', 'x', 'z'])]))
    results.append(check("Task 2: Score a portfolio project", [('portfolio_score(["working agent", "eval suite"])', (2, ['tools or MCP', 'traces', 'security notes', 'write up'])), ('portfolio_score(["working agent", "tools or MCP", "eval suite", "traces", "security notes", "write up"])', (6, [])), ('portfolio_score([])', (0, ['working agent', 'tools or MCP', 'eval suite', 'traces', 'security notes', 'write up']))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
