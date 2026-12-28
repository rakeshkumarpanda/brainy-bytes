# 8.8 Design video streaming and file sync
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
# Why it works: In the first test the third piece is asked for with the old speed of 7 and takes 20
# seconds on a line of 1. The buffer covers a little more than 5 of them. In the third test even the
# smallest size is too large for the line, so the film stops again and again. No rule for choosing
# can help there, only a smaller size in the list.

def player(line, sizes):
    chosen, still, buffer = [], 0.0, 0.0
    for n, speed in enumerate(line):
        fits = [s for s in sizes if n and s <= 0.8 * line[n - 1]]
        size = max(fits) if fits else min(sizes)
        chosen.append(size)
        if n:
            load = 4 * size / speed
            still += max(0, load - buffer)
            buffer = max(0, buffer - load)
        buffer += 4
    return chosen, round(still, 1)


# ================================================================== task 2: The decision of a sync program
# Write decide(laptop, base, server). Each argument is a dictionary from path to content, and a
# missing path means that the file does not exist there. base is the last state on which both
# agreed. Return a dictionary from path to action, for all paths where something must be done. The
# actions are "up" (the laptop has changed the file or made it), "down" (the server has), "delete on
# server", "delete on laptop", and "conflict" if both have changed it to different contents. If one
# side deleted the file and the other one changed it, the change wins, so the action is "up" or
# "down". If both sides are equal, there is nothing to do.
# Why it works: The first two tests have the same laptop and the same server. Only the base differs,
# and the right action is the opposite. This is the whole reason why a sync program must remember
# something. In the last test the laptop deleted both files, but the server had changed one of them,
# so the work of the other person comes back.

def decide(laptop, base, server):
    actions = {}
    for path in sorted(laptop.keys() | base.keys() | server.keys()):
        here, old, there = laptop.get(path), base.get(path), server.get(path)
        if here == there:
            continue
        if there == old:                                  # only the laptop has changed it
            actions[path] = "up" if here is not None else "delete on server"
        elif here == old:                                 # only the server has changed it
            actions[path] = "down" if there is not None else "delete on laptop"
        elif here is None:
            actions[path] = "down"
        elif there is None:
            actions[path] = "up"
        else:
            actions[path] = "conflict"
    return actions


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A player that never stands still if it can", [('player([7, 7, 1], [1, 2.5, 5])', ([1, 5, 5], 14.9)), ('player([5, 5, 2, 1], [1, 2.5, 5])', ([1, 2.5, 2.5, 1], 0.0)), ('player([1, 1, 1], [2, 4])', ([2, 2, 2], 8.0))]))
    results.append(check("Task 2: The decision of a sync program", [('decide({"a": "1"}, {"a": "1"}, {})', {'a': 'delete on laptop'}), ('decide({"a": "1"}, {}, {})', {'a': 'up'}), ('decide({"a": "2", "b": "x"}, {"a": "1", "b": "x"}, {"a": "3", "b": "y"})', {'a': 'conflict', 'b': 'down'}), ('decide({}, {"a": "1", "c": "1"}, {"a": "2", "c": "1"})', {'a': 'down', 'c': 'delete on server'})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
