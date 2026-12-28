# 6.7 Resilience: when the neighbours are in trouble
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: A purse for retries
# Write retries(results, most, ratio). results is a text of the letters s (success) and f (failure),
# one for each call. The purse starts with most tokens. A success adds ratio, up to most. A failure
# takes 1, down to 0, and after that a retry is allowed only if more than half of most is left.
# Return how many failures may be repeated.
# Why it works: With 10 tokens the failures leave 9, 8, 7, 6 and then 5. Five is not more than half,
# so four retries are allowed. The client needs no clock and no message from anybody to notice that
# something is wrong.

def retries(results, most, ratio):
    tokens, allowed = most, 0
    for r in results:
        if r == "s":
            tokens = min(most, tokens + ratio)
        else:
            tokens = max(0, tokens - 1)
            if tokens > most / 2:
                allowed += 1
    return allowed


# ================================================================== task 2: Who goes down with him
# Write blast(hands, bad). hands is a dict from the name of a customer to the list of his servers.
# The customer bad kills all servers of his hand. Return a dict with three sorted lists of the other
# customers: "down" for those who have no server left, "part" for those who lost some, and "fine"
# for the rest.
# Why it works: The order of the cards does not matter, so customer c with [4, 1] has the same hand
# as a with [1, 4]. That is why there are 28 hands of two from eight servers and not 56.

def blast(hands, bad):
    dead = set(hands[bad])
    out = {"down": [], "part": [], "fine": []}
    for name in sorted(hands):
        if name == bad:
            continue
        lost = dead & set(hands[name])
        kind = "fine" if not lost else "down" if lost == set(hands[name]) else "part"
        out[kind].append(name)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A purse for retries", [('retries("ssfss", 10, 0.1)', 1), ('retries("ffffffff", 10, 0.1)', 4), ('retries("sfsfsfsf", 4, 1)', 4), ('retries("ffss" * 3, 4, 0.5)', 1), ('retries("", 10, 0.1)', 0)]))
    results.append(check("Task 2: Who goes down with him", [('blast({"a": [1, 4], "b": [1, 2], "c": [4, 1], "d": [5, 6]}, "a")', {'down': ['c'], 'part': ['b'], 'fine': ['d']}), ('blast({"a": [1, 2], "b": [1, 2], "c": [3, 4], "d": [3, 4]}, "c")', {'down': ['d'], 'part': [], 'fine': ['a', 'b']}), ('blast({"a": [1]}, "a")', {'down': [], 'part': [], 'fine': []})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
