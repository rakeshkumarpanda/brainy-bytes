# 8.8 Design video streaming and file sync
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


# ================================================================== task 1: A player that never stands still if it can
# Write player(line, sizes). line is a list with the speed of the line in megabit per second while
# each piece is loading. sizes is a list of sizes in megabit for each second of film. Each piece
# lasts 4 seconds. For the first piece take the smallest size. For every further piece take the
# largest size that is at most 80 percent of the speed measured during the piece before, or the
# smallest size if none fits. Return a pair: the list of the chosen sizes, and the time that the
# film stood still, rounded to one digit. The buffer begins with 4 seconds after the first piece,
# whose loading time is not counted. For each further piece the loading time is taken from the
# buffer, what is missing is added to the time of standing still, and then the buffer grows by 4
# seconds. There is no upper limit for the buffer.
# Hint: Two things change from piece to piece, the buffer and the last measured speed.

def player(line, sizes):
    # your code here
    return [], 0.0


# ================================================================== task 2: The decision of a sync program
# Write decide(laptop, base, server). Each argument is a dictionary from path to content, and a
# missing path means that the file does not exist there. base is the last state on which both
# agreed. Return a dictionary from path to action, for all paths where something must be done. The
# actions are "up" (the laptop has changed the file or made it), "down" (the server has), "delete on
# server", "delete on laptop", and "conflict" if both have changed it to different contents. If one
# side deleted the file and the other one changed it, the change wins, so the action is "up" or
# "down". If both sides are equal, there is nothing to do.
# Hint: Compare each side with the base before you compare the sides with each other.

def decide(laptop, base, server):
    # your code here
    return {}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A player that never stands still if it can", [('player([7, 7, 1], [1, 2.5, 5])', ([1, 5, 5], 14.9)), ('player([5, 5, 2, 1], [1, 2.5, 5])', ([1, 2.5, 2.5, 1], 0.0)), ('player([1, 1, 1], [2, 4])', ([2, 2, 2], 8.0))]))
    results.append(check("Task 2: The decision of a sync program", [('decide({"a": "1"}, {"a": "1"}, {})', {'a': 'delete on laptop'}), ('decide({"a": "1"}, {}, {})', {'a': 'up'}), ('decide({"a": "2", "b": "x"}, {"a": "1", "b": "x"}, {"a": "3", "b": "y"})', {'a': 'conflict', 'b': 'down'}), ('decide({}, {"a": "1", "c": "1"}, {"a": "2", "c": "1"})', {'a': 'down', 'c': 'delete on server'})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
