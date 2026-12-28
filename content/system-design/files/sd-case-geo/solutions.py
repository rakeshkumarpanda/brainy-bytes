# 8.5 Design nearby search and ride hailing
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


# ================================================================== task 1: The cells that a circle may touch
# Write cells(x, y, r, size). A map is cut into square cells with side size, and the cell of a point
# has the numbers (x // size, y // size). Return a sorted list of all cells that the square from x −
# r to x + r and from y − r to y + r touches. This works for every radius, also when it is larger
# than a cell. All values are whole numbers and not negative, and cells with negative numbers do not
# exist.
# Why it works: This is a little better than always asking nine cells. In the first test four are
# enough, and in the third the fixed nine would have missed places, since the radius is 2.5 cells
# wide and 36 cells are touched. The tempting starter answer, only your own cell, passes when the
# circle lies in the middle of a cell. That is why such a fault survives a quick test.

def cells(x, y, r, size):
    left, right = max(0, x - r) // size, (x + r) // size
    low, high = max(0, y - r) // size, (y + r) // size
    return [(i, j) for i in range(left, right + 1) for j in range(low, high + 1)]


# ================================================================== task 2: A trip that refuses nonsense
# Write trip(messages). A trip begins in the state asked. Allowed steps: asked with offer becomes
# offered. offered with accept becomes accepted, with decline or timeout it becomes asked again.
# accepted with arrive becomes waiting. waiting with start becomes driving. driving with finish
# becomes finished. cancel is allowed in asked, offered, accepted and waiting and leads to
# cancelled. Every other message is refused and changes nothing. Return a pair: the last state and
# the number of refused messages.
# Why it works: A table of allowed steps is easier to check than a chain of if statements, and
# anything you forgot is refused by default. In the third test the late accept after the timeout is
# refused, and so is the repeated one. With code that only looks at the message, the driver of the
# first offer would have got the trip after somebody else.

def trip(messages):
    steps = {
        ("asked", "offer"): "offered", ("offered", "accept"): "accepted",
        ("offered", "decline"): "asked", ("offered", "timeout"): "asked",
        ("accepted", "arrive"): "waiting", ("waiting", "start"): "driving", ("driving", "finish"): "finished",
    }
    for state in ("asked", "offered", "accepted", "waiting"):
        steps[(state, "cancel")] = "cancelled"
    state, refused = "asked", 0
    for message in messages:
        if (state, message) in steps:
            state = steps[(state, message)]
        else:
            refused += 1
    return (state, refused)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The cells that a circle may touch", [('cells(49, 45, 15, 25)', [(1, 1), (1, 2), (2, 1), (2, 2)]), ('cells(12, 12, 5, 25)', [(0, 0)]), ('len(cells(49, 45, 25, 10))', 36), ('cells(2, 2, 5, 25)', [(0, 0)])]))
    results.append(check("Task 2: A trip that refuses nonsense", [('trip(["offer", "accept", "arrive", "start", "finish"])', ('finished', 0)), ('trip(["offer", "cancel", "accept"])', ('cancelled', 1)), ('trip(["offer", "timeout", "accept", "offer", "accept", "accept"])', ('accepted', 2)), ('trip(["offer", "accept", "arrive", "start", "cancel"])', ('driving', 1))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
