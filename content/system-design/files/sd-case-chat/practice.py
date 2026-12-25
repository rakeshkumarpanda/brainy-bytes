# 8.3 Chat and presence
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: A phone that notices holes
# Write receive(have, incoming). The phone has all messages up to number have. incoming is a list of
# numbers in the order in which they arrive, perhaps doubled or mixed up. A message is shown as soon
# as all earlier ones are there. Return a triple: the list of numbers in the order in which they are
# shown, the new have, and the sorted list of numbers that are missing below the largest number that
# has arrived.
# Hint: Keep the early ones aside. After each arrival, ask whether the next number is there.

def receive(have, incoming):
    # your code here
    return [], have, []


# ================================================================== task 2: The ticks of a group
# For each member of a group except the author we keep a pair (delivered, read). Write ticks(n,
# marks) that returns "read" if all members have read message n, else "delivered" if all have it on
# their phone, else "sent". Write also merge(old, new), which joins two pairs of the same member so
# that a late confirmation never moves a mark back.
# Hint: One slow member decides about the tick.

def ticks(n, marks):
    # your code here
    return ""

def merge(old, new):
    # your code here
    return old


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A phone that notices holes", [('receive(50, [51, 52, 53])', ([51, 52, 53], 53, [])), ('receive(50, [52, 51, 52, 54])', ([51, 52], 52, [53])), ('receive(50, [49, 50])', ([], 50, [])), ('receive(0, [3, 2, 5])', ([], 0, [1, 4])), ('receive(0, [3, 2, 1])', ([1, 2, 3], 3, []))]))
    results.append(check("Task 2: The ticks of a group", [('ticks(5, [(7, 6), (5, 5)])', 'read'), ('ticks(5, [(7, 6), (5, 4)])', 'delivered'), ('ticks(5, [(7, 6), (4, 4)])', 'sent'), ('merge((5, 3), (4, 4))', (5, 4)), ('merge(merge((0, 0), (9, 9)), (2, 1))', (9, 9))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
