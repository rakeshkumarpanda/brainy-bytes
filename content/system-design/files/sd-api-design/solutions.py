# 6.1 API design: REST, GraphQL, gRPC and webhooks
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


# ================================================================== task 1: Walk through pages that have ties
# Write page(rows, size, cursor). rows is a list of pairs (second, id) in any order. The list is
# read newest first: larger second first, and for equal seconds larger id first. cursor is None for
# the first page, or the last pair the reader has seen. Return a pair: the list of up to size pairs
# of this page, and the cursor for the next page, which is None if nothing follows.
# Why it works: The third test adds a new order at the front, and the page does not change, since
# the pair (9, 8) is not smaller than the cursor. If you compare only the seconds, the second test
# loses the order (5, 5). If you return a cursor whenever the page is full, the second test fails,
# too, because the reader would be sent to an empty page. That is why real servers fetch one row
# more than they need.

def page(rows, size, cursor):
    behind = [r for r in rows if cursor is None or r < cursor]     # pairs are compared from left to right
    behind.sort(reverse=True)
    some = behind[:size]
    return some, some[-1] if len(behind) > size else None


# ================================================================== task 2: Can this change go live?
# Write breaks(old, new). Both are dictionaries with the keys request and answer. request maps a
# field name to True (required) or False (optional). answer maps a field name to its type as a text.
# Return the sorted list of field names whose change can break an old client. A field breaks if it
# is a request field that is required now and was not required before, or an answer field that
# disappeared or changed its type. A name that breaks on both sides appears once.
# Why it works: For the request the new contract decides, because it can ask for more. For the
# answer the old contract decides, because it can promise more than the new one keeps. The fourth
# test removes a request field, and this is harmless as long as the server ignores fields it does
# not know. Many people mark it as broken by habit.

def breaks(old, new):
    bad = {f for f, needed in new["request"].items() if needed and not old["request"].get(f, False)}
    bad |= {f for f, kind in old["answer"].items() if new["answer"].get(f) != kind}
    return sorted(bad)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Walk through pages that have ties", [('page([(5, 7), (5, 6), (5, 5), (4, 4)], 2, None)', ([(5, 7), (5, 6)], (5, 6))), ('page([(5, 7), (5, 6), (5, 5), (4, 4)], 2, (5, 6))', ([(5, 5), (4, 4)], None)), ('page([(4, 4), (5, 5), (9, 8), (5, 6), (5, 7)], 2, (5, 6))', ([(5, 5), (4, 4)], None)), ('page([(1, 1), (2, 2), (3, 3)], 2, None)', ([(3, 3), (2, 2)], (2, 2))), ('page([(1, 1)], 3, (1, 1))', ([], None)), ('page([], 3, None)', ([], None))]))
    results.append(check("Task 2: Can this change go live?", [('breaks({"request": {"a": True}, "answer": {"x": "int"}}, {"request": {"a": True}, "answer": {"x": "int", "y": "int"}})', []), ('breaks({"request": {"a": True}, "answer": {"x": "int"}}, {"request": {"a": True, "b": True, "c": False}, "answer": {"x": "text"}})', ['b', 'x']), ('breaks({"request": {"a": False}, "answer": {"x": "int", "z": "int"}}, {"request": {"a": True}, "answer": {"x": "int"}})', ['a', 'z']), ('breaks({"request": {"a": True}, "answer": {}}, {"request": {}, "answer": {}})', []), ('breaks({"request": {}, "answer": {"n": "int"}}, {"request": {"n": True}, "answer": {}})', ['n'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
