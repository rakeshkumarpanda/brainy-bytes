# 8.5 Design nearby search and ride hailing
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


# ================================================================== task 1: The cells that a circle may touch
# Write cells(x, y, r, size). A map is cut into square cells with side size, and the cell of a point
# has the numbers (x // size, y // size). Return a sorted list of all cells that the square from x −
# r to x + r and from y − r to y + r touches. This works for every radius, also when it is larger
# than a cell. All values are whole numbers and not negative, and cells with negative numbers do not
# exist.
# Hint: Find the first and the last column, then the first and the last row.

def cells(x, y, r, size):
    # your code here
    return [(x // size, y // size)]


# ================================================================== task 2: A trip that refuses nonsense
# Write trip(messages). A trip begins in the state asked. Allowed steps: asked with offer becomes
# offered. offered with accept becomes accepted, with decline or timeout it becomes asked again.
# accepted with arrive becomes waiting. waiting with start becomes driving. driving with finish
# becomes finished. cancel is allowed in asked, offered, accepted and waiting and leads to
# cancelled. Every other message is refused and changes nothing. Return a pair: the last state and
# the number of refused messages.
# Hint: Write the allowed steps into a dictionary with the pair of state and message as the key.

def trip(messages):
    state, refused = "asked", 0
    # your code here
    return (state, refused)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The cells that a circle may touch", [('cells(49, 45, 15, 25)', [(1, 1), (1, 2), (2, 1), (2, 2)]), ('cells(12, 12, 5, 25)', [(0, 0)]), ('len(cells(49, 45, 25, 10))', 36), ('cells(2, 2, 5, 25)', [(0, 0)])]))
    results.append(check("Task 2: A trip that refuses nonsense", [('trip(["offer", "accept", "arrive", "start", "finish"])', ('finished', 0)), ('trip(["offer", "cancel", "accept"])', ('cancelled', 1)), ('trip(["offer", "timeout", "accept", "offer", "accept", "accept"])', ('accepted', 2)), ('trip(["offer", "accept", "arrive", "start", "cancel"])', ('driving', 1))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
