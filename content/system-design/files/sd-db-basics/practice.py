# 3.1 Database basics for design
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


# ================================================================== task 1: A left join with a lookup table
# Write left_join(customers, orders). customers is a list of (id, name) and orders is a list of
# (order_id, customer_id). Return a list of (name, order_id). Go through the customers in their
# order, and through the orders of each customer in their order. A customer without orders appears
# once with None. Build a lookup table first, so that you go through the orders only once.
# Hint: Collect the orders by customer number in a dictionary of lists.

def left_join(customers, orders):
    # your code here
    return []


# ================================================================== task 2: Transfers that happen completely or not at all
# Write run_batch(accounts, transactions). accounts is a dictionary from name to balance. Each
# transaction is a list of transfers (source, target, amount). The transfers of one transaction are
# carried out in order. If a name is unknown, or if a balance would become negative, the whole
# transaction is undone and the next one starts. Return a pair: the final accounts, and a list with
# True for every committed and False for every undone transaction. Do not change the dictionary that
# was passed in.
# Hint: Work on a copy, and replace the original only at the end.

def run_batch(accounts, transactions):
    # your code here
    return accounts, []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A left join with a lookup table", [('left_join([(1, "Asha"), (2, "Bilal"), (3, "Chen")], [(100, 1), (101, 1), (102, 2)])', [('Asha', 100), ('Asha', 101), ('Bilal', 102), ('Chen', None)]), ('left_join([(5, "Dina")], [])', [('Dina', None)]), ('left_join([(1, "A"), (2, "B")], [(9, 2), (8, 7), (7, 2)])', [('A', None), ('B', 9), ('B', 7)]), ('left_join([], [(1, 1)])', [])]))
    results.append(check("Task 2: Transfers that happen completely or not at all", [('run_batch({"a": 100, "b": 0}, [[("a", "b", 60)], [("a", "b", 60)]])', ({'a': 40, 'b': 60}, [True, False])), ('run_batch({"a": 100, "b": 0, "c": 0}, [[("a", "b", 50), ("b", "c", 70)], [("a", "c", 10)]])', ({'a': 90, 'b': 0, 'c': 10}, [False, True])), ('run_batch({"a": 5}, [[("a", "x", 1)]])', ({'a': 5}, [False])), ('run_batch({"a": 5}, [])', ({'a': 5}, []))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
