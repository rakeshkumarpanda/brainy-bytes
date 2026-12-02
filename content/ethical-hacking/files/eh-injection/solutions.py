# 2.1 Injection defence: parameterised queries, safe commands and detection (OWASP A05:2025)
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


# ================================================================== task 1: A safe sort mapper
# Write order_clause(choice). Map "name" to "ORDER BY name", "city" to "ORDER BY city" and "newest"
# to "ORDER BY id DESC". For anything else return None. Never put the choice itself into the result.
# Why it works: Only text you wrote yourself ever reaches the query, which is the whole point of an
# allow list.

ALLOWED = {"name": "name", "city": "city", "newest": "id DESC"}

def order_clause(choice):
    col = ALLOWED.get(choice)
    return None if col is None else "ORDER BY " + col


# ================================================================== task 2: Database error burst detector
# Write bursty(events, limit). events is a list of (client, error_type). Return the sorted list of
# clients with at least limit events whose error_type is "db_syntax".
# Why it works: In a SIEM this is one short rule, and it catches most automated injection probing.

def bursty(events, limit):
    count = {}
    for client, err in events:
        if err == "db_syntax":
            count[client] = count.get(client, 0) + 1
    return sorted(c for c, n in count.items() if n >= limit)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A safe sort mapper", [('order_clause("name")', 'ORDER BY name'), ('order_clause("newest")', 'ORDER BY id DESC'), ('order_clause("price")', None), ('order_clause("")', None)]))
    results.append(check("Task 2: Database error burst detector", [('bursty([("a", "db_syntax"), ("a", "db_syntax"), ("b", "timeout")], 2)', ['a']), ('bursty([("a", "db_syntax"), ("b", "db_syntax")], 2)', []), ('bursty([], 1)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
