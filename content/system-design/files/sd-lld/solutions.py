# 8.14 The low level design round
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


# ================================================================== task 1: Settle the debts of a group
# Write settle(expenses). Each expense is a triple: who paid, how many cents, and the list of people
# who share it equally. The first people in the list take the cents that are left over, one each.
# Return the payments as a list of lists [from, to, cents]. In each round the person who owes the
# most pays the person who gets the most, as much as possible. If two people are equal, take the one
# whose name comes first in the alphabet.
# Why it works: In the last test Ben owes Ana and Cem owes Ben. In the balances Ben is at zero and
# disappears, so Cem pays Ana directly. With a table of single debts you would have had to discover
# this chain. In the second test the shares are 334, 333 and 333, and Cem owes 100 more for what Ben
# bought him.

def settle(expenses):
    balance = {}
    for payer, cents, people in expenses:
        balance[payer] = balance.get(payer, 0) + cents
        share, rest = divmod(cents, len(people))
        for i, person in enumerate(people):
            balance[person] = balance.get(person, 0) - share - (1 if i < rest else 0)
    plan = []
    while balance:
        poor = min(balance, key=lambda p: (balance[p], p))
        rich = min(balance, key=lambda p: (-balance[p], p))
        cents = min(-balance[poor], balance[rich])
        if cents <= 0:
            break
        balance[poor] += cents
        balance[rich] -= cents
        plan.append([poor, rich, cents])
    return plan


# ================================================================== task 2: Which floors does the lift visit?
# Write visits(floor, calls). The lift stands on floor. calls is a list of floors that are all
# waiting already. A call for the floor on which the lift stands is served first. Then the lift goes
# in the direction of the nearest call, and if two are equally near, down. It keeps its direction
# while calls are ahead, and turns when none is left. Return a pair: the list of floors in the order
# in which they are served, each once, and the number of floors travelled.
# Why it works: Because no new calls arrive, the whole trip is one part in the first direction and
# one part in the other. The lower part is visited from high to low and the upper one from low to
# high. The class in the lesson must work step by step, since there somebody may press a button on
# the way.

def visits(floor, calls):
    waiting = set(calls)
    order, way = [], 0
    if floor in waiting:
        waiting.remove(floor)
        order.append(floor)
    if not waiting:
        return order, 0
    below = sorted((f for f in waiting if f < floor), reverse=True)
    above = sorted(f for f in waiting if f > floor)
    down_first = bool(below) and (not above or floor - below[0] <= above[0] - floor)
    at = floor
    for f in (below + above if down_first else above + below):
        way += abs(f - at)
        at = f
        order.append(f)
    return order, way


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Settle the debts of a group", [('settle([("Ana", 9000, ["Ana", "Ben", "Cem"])])', [['Ben', 'Ana', 3000], ['Cem', 'Ana', 3000]]), ('settle([("Ana", 1000, ["Ana", "Ben", "Cem"]), ("Ben", 100, ["Cem"])])', [['Cem', 'Ana', 433], ['Ben', 'Ana', 233]]), ('settle([("Ana", 500, ["Ben"]), ("Ben", 500, ["Ana"])])', []), ('settle([("Ana", 500, ["Ben"]), ("Ben", 500, ["Cem"])])', [['Cem', 'Ana', 500]])]))
    results.append(check("Task 2: Which floors does the lift visit?", [('visits(3, [5, 2, 8, 1])', [[2, 1, 5, 8], 9]), ('visits(4, [7, 1, 5])', [[5, 7, 1], 9]), ('visits(5, [6, 4, 5, 6])', [[5, 4, 6], 3]), ('visits(2, [])', [[], 0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
