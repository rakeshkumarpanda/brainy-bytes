# 4.3 Consistency: what readers may expect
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


# ================================================================== task 1: Find the reads that came too late
# A value is written by one writer only: version 1, then 2 and so on, never two writes at the same
# time. A history is a list of operations (kind, version, start, end). Write violations(history). It
# returns the start times of all reads that break linearizability, in rising order. A read breaks it
# in one of three ways. It returns a version smaller than one whose write had ended before the read
# began. Or it returns a version smaller than one that another read returned which had ended before
# this read began. Or it returns a version whose write began only after the read had ended.
# Why it works: With a single writer the check is easy, because the versions already give the order.
# No search is needed. That is a trick that real test tools use too: they choose the operations so
# that the history contains the order. The second test is the pair with overlapping bars, and it
# must not be reported.

def violations(history):
    bad = []
    for kind, version, start, end in history:
        if kind != "read":
            continue
        known = [v for k, v, s, e in history if e < start]
        too_old = known and version < max(known)
        from_future = any(k == "write" and v == version and s > end for k, v, s, e in history)
        if too_old or from_future:
            bad.append(start)
    return sorted(bad)


# ================================================================== task 2: A copy that waits for reasons
# There are several writers, and each numbers its own messages 1, 2, 3. A message is a tuple
# (writer, number, seen). seen is a dictionary that says how many messages of each other writer the
# author had seen. Write deliver(messages). It gets the messages in the order of their arrival and
# returns the list of pairs (writer, number) in the order in which they are shown. A message may be
# shown when the number before it from the same writer has been shown, and when at least as many
# messages as in seen have been shown from the others. If several waiting messages become free, show
# the one first that arrived first. A message that arrives twice is shown only once.
# Why it works: The dictionary of shown counts is a vector clock, and seen is the vector of the
# message. In the last test nothing is shown, since message 1 of a never arrived. A real copy would
# ask for it after some time. The test with the double message works without extra code, because its
# number is no longer the next one. It stays in the waiting list, though, and a real program would
# clean that up.

def deliver(messages):
    shown, out, waiting = {}, [], []

    def free(m):
        writer, number, seen = m
        return number == shown.get(writer, 0) + 1 and all(shown.get(w, 0) >= n for w, n in seen.items())

    for m in messages:
        waiting.append(m)
        while True:
            ready = next((x for x in waiting if free(x)), None)
            if ready is None:
                break
            waiting.remove(ready)
            shown[ready[0]] = ready[1]
            out.append((ready[0], ready[1]))
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the reads that came too late", [('violations([("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 5, 8)])', [5]), ('violations([("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 3, 8)])', []), ('violations([("write", 1, 0, 2), ("read", 0, 3, 4), ("write", 2, 5, 9), ("read", 1, 6, 7)])', [3]), ('violations([("read", 1, 0, 1), ("write", 1, 2, 3)])', [0]), ('violations([("write", 1, 0, 2), ("write", 2, 3, 9), ("read", 2, 4, 5), ("read", 1, 6, 7), ("read", 1, 8, 10)])', [6, 8])]))
    results.append(check("Task 2: A copy that waits for reasons", [('deliver([("asha", 1, {}), ("bilal", 1, {"asha": 2}), ("asha", 2, {})])', [('asha', 1), ('asha', 2), ('bilal', 1)]), ('deliver([("asha", 2, {}), ("chen", 1, {}), ("asha", 1, {})])', [('chen', 1), ('asha', 1), ('asha', 2)]), ('deliver([("asha", 1, {}), ("asha", 1, {}), ("asha", 2, {})])', [('asha', 1), ('asha', 2)]), ('deliver([("c", 1, {"b": 1}), ("b", 1, {"a": 1}), ("a", 1, {})])', [('a', 1), ('b', 1), ('c', 1)]), ('deliver([("a", 2, {}), ("b", 1, {"a": 2})])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
