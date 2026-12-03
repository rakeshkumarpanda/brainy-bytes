# 2.2 Threat modelling AI systems: STRIDE, trust boundaries and ATLAS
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


# ================================================================== task 1: Count trust boundary crossings
# Write crossings(zone, flows). zone maps each part to a zone name and flows is a list of (from, to)
# pairs. Return how many flows go between different zones.
# Why it works: Each crossing is a place to put a check.

def crossings(zone, flows):
    return sum(1 for a, b in flows if zone[a] != zone[b])


# ================================================================== task 2: Map words to STRIDE
# Write letter(threat). Return "S" if the text contains "pretend", "T" if "change", "R" if "deny",
# "I" if "leak", "D" if "flood", "E" if "power". Check in that order on lower case text. Return "?"
# if none match.
# Why it works: Tagging threats helps check that every letter was considered.

def letter(threat):
    t = threat.lower()
    for word, L in [("pretend", "S"), ("change", "T"), ("deny", "R"), ("leak", "I"), ("flood", "D"), ("power", "E")]:
        if word in t:
            return L
    return "?"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count trust boundary crossings", [('crossings({"u": "net", "a": "co"}, [("u", "a"), ("a", "a")])', 1), ('crossings({"x": "z"}, [])', 0), ('crossings({"a": "1", "b": "2", "c": "3"}, [("a", "b"), ("b", "c"), ("c", "a")])', 3)]))
    results.append(check("Task 2: Map words to STRIDE", [('letter("Attacker may LEAK files")', 'I'), ('letter("flood of prompts")', 'D'), ('letter("agent gains power")', 'E'), ('letter("nothing")', '?'), ('letter("pretend to be admin and change data")', 'S')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
