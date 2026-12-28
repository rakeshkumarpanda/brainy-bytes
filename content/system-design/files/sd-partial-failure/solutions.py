# 4.1 The trouble with distributed systems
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


# ================================================================== task 1: A bank that recognises repeated requests
# Write a class Bank(balance, keep). Its method pay(key, amount, now) takes the amount from the
# balance and returns the new balance. If the same key was carried out before, and no more than keep
# seconds ago, it does nothing and returns the old answer. If the same key comes back with another
# amount, it returns the text "key reused" and does nothing. If the balance is too small, it returns
# "refused" and does not remember the key, so that a later try may succeed. The function
# play(balance, keep, calls) makes a bank, carries out the calls and returns the list of answers.
# Why it works: The second test shows why the old answer must be stored. The balance has moved on to
# 850, and the repeated request still gets 900, because that was the truth when it was carried out.
# The last test shows the price of forgetting. After 61 seconds the key is unknown, and the money is
# taken again. So the server must remember for longer than any client keeps trying.

class Bank:
    def __init__(self, balance, keep):
        self.balance = balance
        self.keep = keep
        self.done = {}

    def pay(self, key, amount, now):
        old = self.done.get(key)
        if old and now - old[0] <= self.keep:
            _, old_amount, answer = old
            return answer if amount == old_amount else "key reused"
        if amount > self.balance:
            return "refused"
        self.balance -= amount
        self.done[key] = (now, amount, self.balance)
        return self.balance


def play(balance, keep, calls):
    bank = Bank(balance, keep)
    return [bank.pay(*c) for c in calls]


# ================================================================== task 2: A detector that learns
# Write suspect_after(gaps, k, floor). It returns the length of silence after which a machine is
# suspected: the average of gaps plus k times their spread. The spread is the square root of the
# average of the squared distances from the average, and it is never taken smaller than floor. Round
# the result to a whole number. Then write alarms(arrivals, k, floor, window). arrivals are the
# times at which heartbeats arrived. Go through them in order. As soon as there are at least 3 gaps,
# compare each new gap with suspect_after of the last window gaps before it. Return the list of
# arrival times whose gap was longer.
# Why it works: In the fifth test the rhythm changes from 100 to 300 for good. The first long gap
# causes an alarm, and after that the detector has learned that long gaps occur. This is what one
# wants on a line that has become slower, and it is also a danger: a machine that gets slower little
# by little is never suspected. That is why one adds a fixed upper limit in practice.

import math


def suspect_after(gaps, k, floor):
    mean = sum(gaps) / len(gaps)
    spread = math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps))
    return round(mean + k * max(spread, floor))


def alarms(arrivals, k, floor, window):
    gaps, found = [], []
    for before, now in zip(arrivals, arrivals[1:]):
        gap = now - before
        if len(gaps) >= 3 and gap > suspect_after(gaps[-window:], k, floor):
            found.append(now)
        gaps.append(gap)
    return found


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A bank that recognises repeated requests", [('play(1000, 60, [("a", 100, 0), ("a", 100, 5), ("b", 100, 6)])', [900, 900, 800]), ('play(1000, 60, [("a", 100, 0), ("b", 50, 1), ("a", 100, 2)])', [900, 850, 900]), ('play(1000, 60, [("a", 100, 0), ("a", 200, 5)])', [900, 'key reused']), ('play(50, 60, [("a", 100, 0), ("a", 40, 1), ("a", 40, 2)])', ['refused', 10, 10]), ('play(1000, 60, [("a", 100, 0), ("a", 100, 60), ("a", 100, 61)])', [900, 900, 800])]))
    results.append(check("Task 2: A detector that learns", [('suspect_after([1000, 1000, 1000], 4, 50)', 1200), ('suspect_after([900, 1100, 900, 1100], 3, 50)', 1300), ('suspect_after([500], 2, 0)', 500), ('alarms([0, 100, 200, 300, 400, 600, 700], 3, 10, 10)', [600]), ('alarms([0, 100, 200, 300, 600, 900, 1200], 3, 10, 3)', [600]), ('alarms([0, 100, 500], 1, 1, 5)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
