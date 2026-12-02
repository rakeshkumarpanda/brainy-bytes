# 2.3 Ransomware readiness: prevention, backups, early detection and recovery
# Model solutions. Try practice.py first.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A 3-2-1-1-0 checker
# Write missing(copies, media, offsite, offline, errors) that returns a list of the rules not met,
# using these labels in this order: "3 copies", "2 media", "1 offsite", "1 offline", "0 errors".
# Why it works: A quick check like this belongs in every quarterly review.

def missing(copies, media, offsite, offline, errors):
    out = []
    if copies < 3: out.append("3 copies")
    if media < 2: out.append("2 media")
    if offsite < 1: out.append("1 offsite")
    if offline < 1: out.append("1 offline")
    if errors != 0: out.append("0 errors")
    return out


# ================================================================== task 2: A restore order planner
# Write plan(needs), where needs maps each service to the list of services it depends on. Return a
# list in which every service comes after everything it needs. When several are ready at once, take
# them in alphabetical order. Return None if the dependencies form a loop.
# Why it works: This is a topological sort, and it is exactly how recovery plans are ordered.

def plan(needs):
    done = []
    while len(done) < len(needs):
        ready = sorted(s for s, d in needs.items() if s not in done and all(x in done for x in d))
        if not ready:
            return None
        done.append(ready[0])
    return done


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A 3-2-1-1-0 checker", [('missing(3, 2, 1, 1, 0)', []), ('missing(2, 1, 0, 0, 3)', ['3 copies', '2 media', '1 offsite', '1 offline', '0 errors']), ('missing(3, 2, 1, 0, 0)', ['1 offline'])]))
    results.append(check("Task 2: A restore order planner", [('plan({"app": ["db"], "db": ["ad"], "ad": []})', ['ad', 'db', 'app']), ('plan({"b": [], "a": []})', ['a', 'b']), ('plan({"x": ["y"], "y": ["x"]})', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
