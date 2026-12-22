# 5.6 Debugging and incidents at a customer site
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Set the severity
# Write severity(users_pct, at_risk, workaround). Return 1 if at_risk is True or users_pct is 50 or
# more. Else return 2 if users_pct is 10 or more and workaround is False. Else return 3 if users_pct
# is 1 or more. Otherwise return 4.
# Why it works: A severity rule in code gives the same answer at 3 a.m. as in the planning meeting.

def severity(users_pct, at_risk, workaround):
    if at_risk or users_pct >= 50:
        return 1
    if users_pct >= 10 and not workaround:
        return 2
    if users_pct >= 1:
        return 3
    return 4


# ================================================================== task 2: First bad line and top error
# Write triage(lines). Each line is "TIME LEVEL message", for example "14:01 ERROR provider 503",
# separated by single spaces. Return a tuple (first, top): first is the TIME of the first line whose
# LEVEL is ERROR or WARN, and top is the most common message among ERROR lines only (ties go to the
# message seen first). If there is no such line, use None for that part.
# Why it works: The first bad line tells you when to look, the top error tells you what to look at.

def triage(lines):
    first, counts, order = None, {}, []
    for line in lines:
        time, level, msg = line.split(" ", 2)
        if level in ("ERROR", "WARN") and first is None:
            first = time
        if level == "ERROR":
            if msg not in counts:
                order.append(msg)
            counts[msg] = counts.get(msg, 0) + 1
    top = max(order, key=lambda m: (counts[m], -order.index(m))) if order else None
    return (first, top)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Set the severity", [('severity(100, False, False)', 1), ('severity(2, True, True)', 1), ('severity(20, False, False)', 2), ('severity(20, False, True)', 3), ('severity(1, False, True)', 3), ('severity(0, False, True)', 4)]))
    results.append(check("Task 2: First bad line and top error", [('triage(["14:00 INFO ok", "14:01 WARN slow", "14:02 ERROR provider 503", "14:03 ERROR parse failed", "14:04 ERROR provider 503"])', ('14:01', 'provider 503')), ('triage(["14:00 INFO ok"])', (None, None)), ('triage(["09:00 ERROR a", "09:01 ERROR b"])', ('09:00', 'a')), ('triage(["09:00 WARN slow", "09:05 INFO ok"])', ('09:00', None))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
