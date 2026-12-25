# 5.2 Idempotency, the outbox, CDC and exactly once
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


# ================================================================== task 1: A memory that forgets in time
# Write total(events, window). events is a list of (minute, id, rupees) in the order of arrival, and
# the minutes never go down. An id is remembered from the minute in which it was counted, and it is
# forgotten as soon as window minutes have passed. An event is counted if its id is not remembered
# at that moment. A repetition that is thrown away does not make the memory longer. Return the sum
# of the counted rupees.
# Why it works: In the fourth test the right sum would be 35, and the program says 45, because the
# last copy of a came after 12 minutes and the memory lasts 10. With 20 minutes the sum is right. So
# the window is a promise with a date. In real life you must also delete the old ids, or the
# dictionary grows for ever. The usual mistake is to refresh the minute when a copy arrives. Then
# the third test gives 10, and a sender that repeats often enough could block an id for all time.

def total(events, window):
    counted = {}                       # id -> minute in which it was counted
    result = 0
    for minute, event_id, rupees in events:
        if event_id in counted and minute - counted[event_id] < window:
            continue
        counted[event_id] = minute
        result += rupees
    return result


# ================================================================== task 2: The relay and its crashes
# Write carry(notes, batch, crashes). notes is the list of ids in the outbox, oldest first. In each
# round the relay takes the first batch notes, sends them one after another and then deletes them
# all at once. crashes is a list of round numbers, starting with 1, in which it crashes after
# sending and before deleting. The next round then starts with the same notes. Return a pair: the
# list of ids in the log, with all repetitions, and the list of what a reader with an inbox has
# handled.
# Why it works: However often the relay crashes, the second list is always the same as the outbox.
# The first list grows with the size of the batch. A large batch is quicker on a good day and
# repeats more on a bad one. If you delete before you send, the first list gets shorter and the
# second one, too, and then no reader can repair it. Try it by moving one line.

def carry(notes, batch, crashes):
    outbox, log, number = list(notes), [], 0
    while outbox:
        number += 1
        some = outbox[:batch]
        log += some
        if number not in crashes:
            outbox = outbox[batch:]
    handled, inbox = [], set()
    for event in log:
        if event not in inbox:
            inbox.add(event)
            handled.append(event)
    return log, handled


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A memory that forgets in time", [('total([(0, "a", 10), (1, "a", 10)], 5)', 10), ('total([(0, "a", 10), (5, "a", 10)], 5)', 20), ('total([(0, "a", 10), (4, "a", 10), (6, "a", 10)], 5)', 20), ('total([(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 10)', 45), ('total([(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 20)', 35), ('total([], 5)', 0)]))
    results.append(check("Task 2: The relay and its crashes", [('carry([1, 2, 3], 2, [])', ([1, 2, 3], [1, 2, 3])), ('carry([1, 2, 3], 2, [1])', ([1, 2, 1, 2, 3], [1, 2, 3])), ('carry([1, 2, 3], 3, [1, 2])', ([1, 2, 3, 1, 2, 3, 1, 2, 3], [1, 2, 3])), ('carry([5, 6], 1, [2])', ([5, 6, 6], [5, 6])), ('carry([], 2, [1])', ([], []))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
