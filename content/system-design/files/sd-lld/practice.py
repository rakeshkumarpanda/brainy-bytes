# 8.14 The low level design round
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


# ================================================================== task 1: Settle the debts of a group
# Write settle(expenses). Each expense is a triple: who paid, how many cents, and the list of people
# who share it equally. The first people in the list take the cents that are left over, one each.
# Return the payments as a list of lists [from, to, cents]. In each round the person who owes the
# most pays the person who gets the most, as much as possible. If two people are equal, take the one
# whose name comes first in the alphabet.
# Hint: Work out one number for each person first. The payments come afterwards.

def settle(expenses):
    # your code here
    return []


# ================================================================== task 2: Which floors does the lift visit?
# Write visits(floor, calls). The lift stands on floor. calls is a list of floors that are all
# waiting already. A call for the floor on which the lift stands is served first. Then the lift goes
# in the direction of the nearest call, and if two are equally near, down. It keeps its direction
# while calls are ahead, and turns when none is left. Return a pair: the list of floors in the order
# in which they are served, each once, and the number of floors travelled.
# Hint: With all calls known, the lift turns at most once. So there is a part above and a part
# below.

def visits(floor, calls):
    # your code here
    return [], 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Settle the debts of a group", [('settle([("Ana", 9000, ["Ana", "Ben", "Cem"])])', [['Ben', 'Ana', 3000], ['Cem', 'Ana', 3000]]), ('settle([("Ana", 1000, ["Ana", "Ben", "Cem"]), ("Ben", 100, ["Cem"])])', [['Cem', 'Ana', 433], ['Ben', 'Ana', 233]]), ('settle([("Ana", 500, ["Ben"]), ("Ben", 500, ["Ana"])])', []), ('settle([("Ana", 500, ["Ben"]), ("Ben", 500, ["Cem"])])', [['Cem', 'Ana', 500]])]))
    results.append(check("Task 2: Which floors does the lift visit?", [('visits(3, [5, 2, 8, 1])', [[2, 1, 5, 8], 9]), ('visits(4, [7, 1, 5])', [[5, 7, 1], 9]), ('visits(5, [6, 4, 5, 6])', [[5, 4, 6], 3]), ('visits(2, [])', [[], 0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
