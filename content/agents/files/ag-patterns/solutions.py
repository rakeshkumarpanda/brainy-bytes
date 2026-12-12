# 2.1 Workflow patterns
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


# ================================================================== task 1: Write a gate
# Write gate(outline). outline is a list of headings. Return a list of problems: "too few" if under
# 3 headings, "too many" if over 5, "duplicate" if any heading repeats (ignoring case), and "too
# long" if any heading is over 40 characters. Check in that order. Return an empty list if it
# passes.
# Why it works: Cheap code checks between model calls catch many errors early.

def gate(outline):
    problems = []
    if len(outline) < 3:
        problems.append("too few")
    if len(outline) > 5:
        problems.append("too many")
    if len({h.lower() for h in outline}) != len(outline):
        problems.append("duplicate")
    if any(len(h) > 40 for h in outline):
        problems.append("too long")
    return problems


# ================================================================== task 2: Combine votes
# Write combine(votes, rule). votes is a list of True (flag) and False. rule is "any", "all" or
# "majority" (more than half). Return True or False.
# Why it works: Choose the rule by the cost of a miss: any for safety, majority for balance.

def combine(votes, rule):
    if rule == "any":
        return any(votes)
    if rule == "all":
        return len(votes) > 0 and all(votes)
    return sum(votes) * 2 > len(votes)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write a gate", [('gate(["A", "B", "C"])', []), ('gate(["A", "a"])', ['too few', 'duplicate']), ('gate(["A", "B", "C", "D", "E", "F"])', ['too many']), ('gate(["x" * 41, "B", "C"])', ['too long'])]))
    results.append(check("Task 2: Combine votes", [('combine([False, True, False], "any")', True), ('combine([False, True, False], "majority")', False), ('combine([True, True, False], "majority")', True), ('combine([True, True], "all")', True), ('combine([], "any")', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
