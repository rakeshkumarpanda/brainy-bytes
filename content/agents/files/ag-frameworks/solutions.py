# 2.2 Choosing an agent framework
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


# ================================================================== task 1: Shortlist by language
# Write in_lang(frameworks, lang). frameworks is a list of dicts with "name" and "langs" (a list).
# Return the names whose langs contain lang, in the same order.
# Why it works: Language support is the first filter, before any feature.

def in_lang(frameworks, lang):
    return [f["name"] for f in frameworks if lang in f["langs"]]


# ================================================================== task 2: Top framework for a need
# Write best_for(frameworks, need). Each dict has "name" and a score for each need, such as
# "control". Return the name with the highest score for need. On a tie return the first one in the
# list. Return None for an empty list.
# Why it works: A simple score makes the choice explicit and easy to discuss with the team.

def best_for(frameworks, need):
    best = None
    for f in frameworks:
        if best is None or f[need] > best[need]:
            best = f
    return best["name"] if best else None


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Shortlist by language", [('in_lang([{"name": "A", "langs": ["python"]}, {"name": "B", "langs": ["typescript", "python"]}], "python")', ['A', 'B']), ('in_lang([{"name": "A", "langs": ["python"]}, {"name": "M", "langs": ["typescript"]}], "typescript")', ['M']), ('in_lang([], "python")', [])]))
    results.append(check("Task 2: Top framework for a need", [('best_for([{"name": "A", "control": 2}, {"name": "B", "control": 3}], "control")', 'B'), ('best_for([{"name": "A", "speed": 3}, {"name": "B", "speed": 3}], "speed")', 'A'), ('best_for([], "speed")', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
