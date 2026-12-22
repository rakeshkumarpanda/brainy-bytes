# 4.6 Enterprise integrations: APIs, webhooks, files and legacy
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


# ================================================================== task 1: A capped backoff delay
# Write delay(attempt, base, cap) that returns the wait in seconds before retry number attempt
# (counting from 0): base times 2 to the power attempt, but never more than cap. If the response was
# a 429 with a Retry-After value, the caller uses that instead, so you only handle the backoff here.
# Why it works: A cap keeps a long outage from turning into waits of hours between tries.

def delay(attempt, base, cap):
    return min(cap, base * 2 ** attempt)


# ================================================================== task 2: Parse a fixed width record
# Write parse(line, layout). layout is a list of tuples (name, start, length, kind). Cut
# line[start:start + length] for each field. For kind "text" strip the spaces. For "int" return an
# int. For "cents" return the int divided by 100 as a float. Return a dict of name to value. If the
# line is shorter than the end of the last field, return None.
# Why it works: A layout table checked on every record is how you read a partner’s file without
# surprises.

def parse(line, layout):
    end = max(start + length for name, start, length, kind in layout)
    if len(line) < end:
        return None
    row = {}
    for name, start, length, kind in layout:
        part = line[start:start + length]
        if kind == "text":
            row[name] = part.strip()
        elif kind == "int":
            row[name] = int(part)
        else:
            row[name] = int(part) / 100
    return row


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A capped backoff delay", [('delay(0, 1, 30)', 1), ('delay(3, 1, 30)', 8), ('delay(6, 1, 30)', 30), ('delay(2, 0.5, 30)', 2.0), ('delay(4, 2, 20)', 20)]))
    results.append(check("Task 2: Parse a fixed width record", [('parse("000042ANA SILVA   0012575N01", [("id", 0, 6, "int"), ("name", 6, 12, "text"), ("amount", 18, 7, "cents"), ("branch", 25, 3, "text")])', {'id': 42, 'name': 'ANA SILVA', 'amount': 125.75, 'branch': 'N01'}), ('parse("000001BEN", [("id", 0, 6, "int"), ("name", 6, 12, "text")])', None), ('parse("12  X", [("a", 0, 2, "int"), ("b", 2, 3, "text")])', {'a': 12, 'b': 'X'})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
