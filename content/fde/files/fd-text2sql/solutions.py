# 3.7 Text-to-SQL on the customer’s warehouse
# Model solutions. Try practice.py first.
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
# Why it works: A blunt filter like this blocks some harmless queries, such as a note that says
# update. That is the safe side to err on, and the read only role is the second wall.

import re

BAD = re.compile(r"\b(insert|update|delete|drop|alter|create|grant)\b", re.I)

def is_read_only(sql):
    s = sql.strip()
    if s.endswith(";"):
        s = s[:-1]
    if ";" in s:
        return False
    if not re.match(r"(select|with)\b", s, re.I):
        return False
    return not BAD.search(s)


# ================================================================== task 2: Compare two result sets
# Write same_result(want, got, ordered). want and got are lists of rows, each row a tuple. Round
# every float in every row to 2 decimals first. If ordered is True, the lists must be equal in the
# same order. If False, they must hold the same rows the same number of times, in any order. Return
# True or False.
# Why it works: This is the heart of execution accuracy. It forgives a different query and a
# rounding difference, and catches a wrong total.

def same_result(want, got, ordered):
    def norm(rows):
        return [tuple(round(v, 2) if isinstance(v, float) else v for v in row) for row in rows]
    a, b = norm(want), norm(got)
    if ordered:
        return a == b
    return sorted(a, key=repr) == sorted(b, key=repr)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Is this query read only", [('is_read_only("SELECT * FROM orders;")', True), ('is_read_only("  with t as (select 1) select * from t")', True), ('is_read_only("DELETE FROM orders")', False), ('is_read_only("SELECT 1; DROP TABLE orders")', False), ('is_read_only("select * from orders where note = \'please update me\'")', False), ('is_read_only("SELECT created_at FROM orders")', True)]))
    results.append(check("Task 2: Compare two result sets", [('same_result([("EU", 900.0), ("US", 450.0)], [("US", 450.0), ("EU", 900.0)], False)', True), ('same_result([("EU", 900.0), ("US", 450.0)], [("US", 450.0), ("EU", 900.0)], True)', False), ('same_result([(337.5,)], [(337.4999999,)], False)', True), ('same_result([(1,), (1,)], [(1,)], False)', False), ('same_result([], [], True)', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
