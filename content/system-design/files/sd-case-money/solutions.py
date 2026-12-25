# 8.7 Design payments, a wallet and a stock exchange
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


# ================================================================== task 1: A ledger that says no
# Write post(accounts, transfers). accounts is a dictionary from name to balance in paise. transfers
# is a list of dictionaries from name to amount, plus for getting and minus for giving. Carry them
# out one after the other. Refuse a transfer completely if its amounts do not add up to zero, or if
# any account other than "bank" would fall below zero. Return a pair: the new balances, and the list
# of the places of the refused transfers, beginning with 1. Do not change the dictionary that you
# were given.
# Why it works: Working aside first is what a transaction does for you. Whoever changes the accounts
# line by line and finds the problem at the second line has to undo the first one. In the third test
# the first transfer loses one paisa on the way and is refused, so Asha still has 100 for the second
# one.

def post(accounts, transfers):
    now, refused = dict(accounts), []
    for place, lines in enumerate(transfers, 1):
        after = {name: now[name] + amount for name, amount in lines.items()}
        if sum(lines.values()) != 0 or any(b < 0 for name, b in after.items() if name != "bank"):
            refused.append(place)
        else:
            now.update(after)
    return now, refused


# ================================================================== task 2: Eat through the order book
# Write buy(sells, shares, limit). sells is a list of (price, number, shares) in any order, where
# number is the place in the line of arrival. Somebody wants to buy the given number of shares and
# pays at most limit for each. Return the list of trades as (number, shares, price) in the order in
# which they happen: best price first, then the smaller number.
# Why it works: Because each offer begins with the price and goes on with the number, plain sorting
# already is the rule of price and time. The first two tests are the examples from the animation.
# For the side of the buyers you would have to sort by the highest price and still by the smallest
# number, so a plain reversed sort would be wrong there.

def buy(sells, shares, limit):
    trades = []
    for price, number, offered in sorted(sells):
        if price > limit or shares == 0:
            break
        n = min(shares, offered)
        trades.append((number, n, price))
        shares -= n
    return trades


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A ledger that says no", [('post({"bank": 0, "asha": 0}, [{"bank": -500, "asha": 500}])', ({'bank': -500, 'asha': 500}, [])), ('post({"asha": 100, "shop": 0, "fees": 0}, [{"asha": -100, "shop": 98, "fees": 2}, {"asha": -1, "shop": 1}])', ({'asha': 0, 'shop': 98, 'fees': 2}, [2])), ('post({"asha": 100, "shop": 0}, [{"asha": -50, "shop": 49}, {"asha": -60, "shop": 60}])', ({'asha': 40, 'shop': 60}, [1]))]))
    results.append(check("Task 2: Eat through the order book", [('buy([(102, 1, 5), (101, 2, 3), (101, 3, 4)], 5, 101)', [(2, 3, 101), (3, 2, 101)]), ('buy([(103, 1, 4), (101, 2, 3), (102, 3, 5)], 10, 103)', [(2, 3, 101), (3, 5, 102), (1, 2, 103)]), ('buy([(105, 1, 5), (104, 2, 2)], 6, 100)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
