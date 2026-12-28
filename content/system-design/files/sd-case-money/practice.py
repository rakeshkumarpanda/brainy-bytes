# 8.7 Design payments, a wallet and a stock exchange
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


# ================================================================== task 1: A ledger that says no
# Write post(accounts, transfers). accounts is a dictionary from name to balance in paise. transfers
# is a list of dictionaries from name to amount, plus for getting and minus for giving. Carry them
# out one after the other. Refuse a transfer completely if its amounts do not add up to zero, or if
# any account other than "bank" would fall below zero. Return a pair: the new balances, and the list
# of the places of the refused transfers, beginning with 1. Do not change the dictionary that you
# were given.
# Hint: Calculate the new balances aside, check both rules, and only then take them over.

def post(accounts, transfers):
    # your code here
    return dict(accounts), []


# ================================================================== task 2: Eat through the order book
# Write buy(sells, shares, limit). sells is a list of (price, number, shares) in any order, where
# number is the place in the line of arrival. Somebody wants to buy the given number of shares and
# pays at most limit for each. Return the list of trades as (number, shares, price) in the order in
# which they happen: best price first, then the smaller number.
# Hint: Pairs are sorted by their first part, and by the second one if the first parts are equal.

def buy(sells, shares, limit):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A ledger that says no", [('post({"bank": 0, "asha": 0}, [{"bank": -500, "asha": 500}])', ({'bank': -500, 'asha': 500}, [])), ('post({"asha": 100, "shop": 0, "fees": 0}, [{"asha": -100, "shop": 98, "fees": 2}, {"asha": -1, "shop": 1}])', ({'asha': 0, 'shop': 98, 'fees': 2}, [2])), ('post({"asha": 100, "shop": 0}, [{"asha": -50, "shop": 49}, {"asha": -60, "shop": 60}])', ({'asha': 40, 'shop': 60}, [1]))]))
    results.append(check("Task 2: Eat through the order book", [('buy([(102, 1, 5), (101, 2, 3), (101, 3, 4)], 5, 101)', [(2, 3, 101), (3, 2, 101)]), ('buy([(103, 1, 4), (101, 2, 3), (102, 3, 5)], 10, 103)', [(2, 3, 101), (3, 5, 102), (1, 2, 103)]), ('buy([(105, 1, 5), (104, 2, 2)], 6, 100)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
