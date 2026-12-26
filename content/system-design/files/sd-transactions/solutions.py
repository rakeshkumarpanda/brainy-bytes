# 4.5 Isolation anomalies and distributed transactions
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


# ================================================================== task 1: Could they have run one after the other
# Several transactions ran at the same time, each on a snapshot from the very beginning, and none of
# them saw the changes of another. A transaction is given as (reads, writes), two strings of row
# names, for example ("xy", "x"). If transaction a read a row that another transaction b wrote, then
# a must have come before b. Write order(transactions). It returns a list of positions in which they
# could have run one after the other. If several are possible, always take the smallest position
# that may come next. If there is a circle, or if two transactions wrote the same row, return None.
# Why it works: The first test is the pair of doctors. The third test shows that the sequence of the
# list means nothing, and the transaction that was written last must come first. In the last test
# the circle has three members. No pair of them is in conflict in both directions, so comparing only
# pairs would not find it.

def order(transactions):
    n = len(transactions)
    before = {i: set() for i in range(n)}           # who must run before i
    for a, (reads, writes_a) in enumerate(transactions):
        for b, (_, writes) in enumerate(transactions):
            if a == b:
                continue
            if set(writes_a) & set(writes):
                return None
            if set(reads) & set(writes):
                before[b].add(a)
    result = []
    while len(result) < n:
        free = [i for i in range(n) if i not in result and before[i] <= set(result)]
        if not free:
            return None
        result.append(free[0])
    return result


# ================================================================== task 2: After the crash
# Several participants took part in a two phase commit, and the coordinator is gone. Each
# participant is in one of four states: "working" (it has not said yes), "yes" (it has said yes and
# heard nothing), "committed" or "aborted". Write decide(states, log). log is "commit", "abort", ""
# if the log can be read and holds no decision, or None if the log is lost. Return "commit", "abort"
# or "wait". If one participant is committed and another one aborted, or if the states contradict
# the log, return "broken". Nobody commits without a decision in the log, and a coordinator decides
# commit only when all have said yes.
# Why it works: Only one case is left in which nobody can decide: all have said yes, and the log is
# lost. This is the famous blocking state. In all other cases somebody knows enough. That is why
# participants should ask each other before they only wait. The fifth test is worth a second look.
# Somebody who has not said yes proves that no commit can have been decided.

def decide(states, log):
    yes = log == "commit" or "committed" in states
    no = log in ("abort", "") or "aborted" in states or "working" in states
    if yes and no:
        return "broken"
    return "commit" if yes else "abort" if no else "wait"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Could they have run one after the other", [('order([("xy", "x"), ("xy", "y")])', None), ('order([("y", "a"), ("z", "y"), ("", "z")])', [0, 1, 2]), ('order([("", "z"), ("z", "y"), ("y", "a")])', [2, 1, 0]), ('order([("a", "a"), ("b", "b")])', [0, 1]), ('order([("", "x"), ("", "x")])', None), ('order([("b", "a"), ("c", "b"), ("a", "c")])', None)]))
    results.append(check("Task 2: After the crash", [('decide(["yes", "yes"], "commit")', 'commit'), ('decide(["yes", "yes"], "")', 'abort'), ('decide(["yes", "yes"], None)', 'wait'), ('decide(["yes", "committed"], None)', 'commit'), ('decide(["yes", "working"], None)', 'abort'), ('decide(["yes", "aborted"], None)', 'abort'), ('decide(["committed", "aborted"], None)', 'broken'), ('decide(["committed", "yes"], "")', 'broken'), ('decide(["working", "yes"], "commit")', 'broken')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
