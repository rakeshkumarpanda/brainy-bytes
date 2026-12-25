# 8.6 Design ticket booking and flash sales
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


# ================================================================== task 1: Holds that end by themselves
# Write seats(events, length). There is one seat. events is a list of (minute, kind, who) in the
# order of time. kind is "hold" or "pay". A hold succeeds if the seat is free or if the last hold
# has ended. A hold made at minute m is valid until minute m + length, and at that minute it has
# ended. A pay succeeds if the seat is held by this person and the hold has not ended. A sold seat
# stays sold. Return the list of answers, True or False, one for each event.
# Hint: Never change the state only because time has passed. Compare the end with the minute of the
# event.

def seats(events, length):
    # your code here
    return []


# ================================================================== task 2: Who still has a chance
# Write line(tickets, basket, share, number, per_minute). basket is the average number of tickets in
# an order, share is the part of the visitors who buy, between 0 and 1. number is the place of a
# person in the line, beginning with 1. per_minute people are let in each minute. Return (True,
# minutes) if the person is let in before the tickets are gone, with the waiting time in whole
# minutes rounded up, else (False, 0). Someone has a chance if number is at most tickets ÷ basket ÷
# share.
# Hint: First find the last number with a chance, then the time.

def line(tickets, basket, share, number, per_minute):
    # your code here
    return (True, 0)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Holds that end by themselves", [('seats([(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10)', [True, False, True, False]), ('seats([(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10)', [True, True, False, True]), ('seats([(0, "hold", "A"), (12, "pay", "A")], 10)', [True, False]), ('seats([], 10)', [])]))
    results.append(check("Task 2: Who still has a chance", [('line(60000, 2.5, 0.6, 5120, 3000)', (True, 2)), ('line(60000, 2.5, 0.6, 40001, 3000)', (False, 0)), ('line(100, 1, 0.5, 200, 50)', (True, 4)), ('line(100, 1, 0.5, 201, 50)', (False, 0))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
