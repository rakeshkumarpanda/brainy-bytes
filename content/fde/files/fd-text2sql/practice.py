# 3.7 Text-to-SQL on the customer’s warehouse
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Is this query read only
# Write is_read_only(sql). Return True only if all of these hold. After removing spaces at both ends
# and one trailing semicolon, the text has no other semicolon. It starts with select or with, in any
# case. It contains none of the words insert, update, delete, drop, alter, create or grant as whole
# words, in any case. Otherwise return False.
# Hint: Use word boundaries in the pattern so created_at is not mistaken for create.

import re

def is_read_only(sql):
    # your code here
    pass


# ================================================================== task 2: Compare two result sets
# Write same_result(want, got, ordered). want and got are lists of rows, each row a tuple. Round
# every float in every row to 2 decimals first. If ordered is True, the lists must be equal in the
# same order. If False, they must hold the same rows the same number of times, in any order. Return
# True or False.
# Hint: Normalise the floats, then sort for the unordered case.

def same_result(want, got, ordered):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Is this query read only", [('is_read_only("SELECT * FROM orders;")', True), ('is_read_only("  with t as (select 1) select * from t")', True), ('is_read_only("DELETE FROM orders")', False), ('is_read_only("SELECT 1; DROP TABLE orders")', False), ('is_read_only("select * from orders where note = \'please update me\'")', False), ('is_read_only("SELECT created_at FROM orders")', True)]))
    results.append(check("Task 2: Compare two result sets", [('same_result([("EU", 900.0), ("US", 450.0)], [("US", 450.0), ("EU", 900.0)], False)', True), ('same_result([("EU", 900.0), ("US", 450.0)], [("US", 450.0), ("EU", 900.0)], True)', False), ('same_result([(337.5,)], [(337.4999999,)], False)', True), ('same_result([(1,), (1,)], [(1,)], False)', False), ('same_result([], [], True)', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
