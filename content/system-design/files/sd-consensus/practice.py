# 4.4 Consensus, leases and coordination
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


# ================================================================== task 1: Vote and commit, the two rules of Raft
# A list is given by the terms of its entries, for example [1, 1, 2]. Write may_vote(voter,
# candidate). It returns True if the list of the candidate is at least as new as the one of the
# voter: compare the last term first, and the length if the terms are equal. An empty list has the
# last term 0. Then write commit(leader, stored, term). leader is the list of the leader, stored
# says for every server, the leader included, how many entries it shares with the leader, and term
# is the current term. Return the highest position that the leader may confirm by counting, or 0.
# Hint: A pair of last term and length can be compared as it is. For the commit go from the end to
# the front.

def may_vote(voter, candidate):
    # your code here
    return True


def commit(leader, stored, term):
    # your code here
    return 0


# ================================================================== task 2: A storage with a fence for each file
# Write a class Storage with two methods. write(file, token, text) stores the text if the token is
# not smaller than the highest token that this file has seen, and returns "ok". Otherwise it returns
# "too old". read(file, token) returns the text, or None if there is none. A read with a token also
# counts as seen: after it, writers with smaller tokens are refused. If the token of a read is
# itself too old, return "too old". Different files have separate fences. The function play(calls)
# makes one storage, carries out calls such as ("write", "a", 33, "x") and ("read", "a", 34) and
# returns the list of answers.
# Hint: One dictionary for the texts and one for the highest tokens. Both methods begin with the
# same check.

class Storage:
    def write(self, file, token, text):
        # your code here
        return "ok"

    def read(self, file, token):
        # your code here
        return None


def play(calls):
    s = Storage()
    return [getattr(s, name)(*rest) for name, *rest in calls]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Vote and commit, the two rules of Raft", [('may_vote([1, 1, 2], [1, 1, 1, 1])', False), ('may_vote([1, 1, 2], [1, 1, 2])', True), ('may_vote([], [])', True), ('commit([1, 1, 2, 2], [4, 3, 3, 1, 1], 2)', 3), ('commit([1, 2], [2, 2, 2, 1, 1], 3)', 0), ('commit([1, 2, 3], [3, 3, 3, 1, 1], 3)', 3), ('commit([1, 1], [2, 2, 1, 1], 1)', 1)]))
    results.append(check("Task 2: A storage with a fence for each file", [('play([("write", "a", 33, "x"), ("write", "a", 34, "y"), ("write", "a", 33, "z"), ("read", "a", 34)])', ['ok', 'ok', 'too old', 'y']), ('play([("write", "a", 33, "x"), ("read", "a", 34), ("write", "a", 33, "late")])', ['ok', 'x', 'too old']), ('play([("write", "a", 34, "x"), ("write", "b", 33, "y")])', ['ok', 'ok']), ('play([("write", "a", 34, "x"), ("write", "a", 34, "y"), ("read", "a", 33)])', ['ok', 'ok', 'too old']), ('play([("read", "c", 5), ("write", "c", 4, "x"), ("write", "c", 5, "y")])', [None, 'too old', 'ok'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
