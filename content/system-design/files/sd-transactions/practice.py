# 4.5 Isolation anomalies and distributed transactions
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


# ================================================================== task 1: Could they have run one after the other
# Several transactions ran at the same time, each on a snapshot from the very beginning, and none of
# them saw the changes of another. A transaction is given as (reads, writes), two strings of row
# names, for example ("xy", "x"). If transaction a read a row that another transaction b wrote, then
# a must have come before b. Write order(transactions). It returns a list of positions in which they
# could have run one after the other. If several are possible, always take the smallest position
# that may come next. If there is a circle, or if two transactions wrote the same row, return None.
# Hint: Collect for each transaction who must come before it. Then take, again and again, the first
# one for which nobody is missing.

def order(transactions):
    # your code here
    return list(range(len(transactions)))


# ================================================================== task 2: After the crash
# Several participants took part in a two phase commit, and the coordinator is gone. Each
# participant is in one of four states: "working" (it has not said yes), "yes" (it has said yes and
# heard nothing), "committed" or "aborted". Write decide(states, log). log is "commit", "abort", ""
# if the log can be read and holds no decision, or None if the log is lost. Return "commit", "abort"
# or "wait". If one participant is committed and another one aborted, or if the states contradict
# the log, return "broken". Nobody commits without a decision in the log, and a coordinator decides
# commit only when all have said yes.
# Hint: Collect all signs for a commit and all signs for an abort. Both together are a
# contradiction, and none at all means waiting.

def decide(states, log):
    # your code here
    return "wait"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Could they have run one after the other", [('order([("xy", "x"), ("xy", "y")])', None), ('order([("y", "a"), ("z", "y"), ("", "z")])', [0, 1, 2]), ('order([("", "z"), ("z", "y"), ("y", "a")])', [2, 1, 0]), ('order([("a", "a"), ("b", "b")])', [0, 1]), ('order([("", "x"), ("", "x")])', None), ('order([("b", "a"), ("c", "b"), ("a", "c")])', None)]))
    results.append(check("Task 2: After the crash", [('decide(["yes", "yes"], "commit")', 'commit'), ('decide(["yes", "yes"], "")', 'abort'), ('decide(["yes", "yes"], None)', 'wait'), ('decide(["yes", "committed"], None)', 'commit'), ('decide(["yes", "working"], None)', 'abort'), ('decide(["yes", "aborted"], None)', 'abort'), ('decide(["committed", "aborted"], None)', 'broken'), ('decide(["committed", "yes"], "")', 'broken'), ('decide(["working", "yes"], "commit")', 'broken')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
