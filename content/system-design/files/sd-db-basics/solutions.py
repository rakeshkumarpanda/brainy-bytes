# 3.1 Database basics for design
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


# ================================================================== task 1: A left join with a lookup table
# Write left_join(customers, orders). customers is a list of (id, name) and orders is a list of
# (order_id, customer_id). Return a list of (name, order_id). Go through the customers in their
# order, and through the orders of each customer in their order. A customer without orders appears
# once with None. Build a lookup table first, so that you go through the orders only once.
# Why it works: This is a hash join. The dictionary is built with one pass over the orders, and each
# customer is one lookup. In the third test, order 8 belongs to customer 7, who does not exist. It
# does not appear, because a LEFT JOIN keeps all rows of the left side only. The tempting version is
# a loop inside a loop. It gives the same answer and takes customers × orders steps.

def left_join(customers, orders):
    by_customer = {}
    for order_id, customer_id in orders:
        by_customer.setdefault(customer_id, []).append(order_id)
    result = []
    for cid, name in customers:
        for order_id in by_customer.get(cid, [None]):
            result.append((name, order_id))
    return result


# ================================================================== task 2: Transfers that happen completely or not at all
# Write run_batch(accounts, transactions). accounts is a dictionary from name to balance. Each
# transaction is a list of transfers (source, target, amount). The transfers of one transaction are
# carried out in order. If a name is unknown, or if a balance would become negative, the whole
# transaction is undone and the next one starts. Return a pair: the final accounts, and a list with
# True for every committed and False for every undone transaction. Do not change the dictionary that
# was passed in.
# Why it works: The copy plays the part of the private changes before COMMIT, and the single line
# state = draft is the commit. In the second test the first transfer of 50 was fine and the second
# one failed, so the 50 must go back too. A program that changes the balances directly passes the
# first test and fails this one, which is the same trap as an UPDATE without BEGIN.

def run_batch(accounts, transactions):
    state = dict(accounts)
    done = []
    for transfers in transactions:
        draft = dict(state)
        ok = True
        for source, target, amount in transfers:
            if source not in draft or target not in draft or draft[source] < amount:
                ok = False
                break
            draft[source] -= amount
            draft[target] += amount
        if ok:
            state = draft
        done.append(ok)
    return state, done


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A left join with a lookup table", [('left_join([(1, "Asha"), (2, "Bilal"), (3, "Chen")], [(100, 1), (101, 1), (102, 2)])', [('Asha', 100), ('Asha', 101), ('Bilal', 102), ('Chen', None)]), ('left_join([(5, "Dina")], [])', [('Dina', None)]), ('left_join([(1, "A"), (2, "B")], [(9, 2), (8, 7), (7, 2)])', [('A', None), ('B', 9), ('B', 7)]), ('left_join([], [(1, 1)])', [])]))
    results.append(check("Task 2: Transfers that happen completely or not at all", [('run_batch({"a": 100, "b": 0}, [[("a", "b", 60)], [("a", "b", 60)]])', ({'a': 40, 'b': 60}, [True, False])), ('run_batch({"a": 100, "b": 0, "c": 0}, [[("a", "b", 50), ("b", "c", 70)], [("a", "c", 10)]])', ({'a': 90, 'b': 0, 'c': 10}, [False, True])), ('run_batch({"a": 5}, [[("a", "x", 1)]])', ({'a': 5}, [False])), ('run_batch({"a": 5}, [])', ({'a': 5}, []))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
