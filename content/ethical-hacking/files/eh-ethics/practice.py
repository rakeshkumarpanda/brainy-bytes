# 1.1 Ethics, law and authorisation: testing only what you are allowed to
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A scope checker
# Write in_scope(ip, scope, exclude). scope and exclude are lists of networks such as "10.0.0.0/24".
# Return "excluded" if ip is in any excluded network, "in" if it is in any scope network, and "out"
# otherwise. Use the ipaddress module.
# Hint: Check the exclude list first, because an excluded address may also sit inside a scope
# network.

import ipaddress

def in_scope(ip, scope, exclude):
    # your code here
    pass


# ================================================================== task 2: A disclosure deadline
# Write publish_day(reported, fixed, days=90, grace=30) where all values are day numbers. If fixed
# is not None and fixed <= reported + days, return fixed + grace. Otherwise return reported + days.
# Hint: Work out the deadline first, then decide which rule applies.

def publish_day(reported, fixed, days=90, grace=30):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A scope checker", [('in_scope("10.0.0.5", ["10.0.0.0/24"], [])', 'in'), ('in_scope("10.0.0.1", ["10.0.0.0/24"], ["10.0.0.1/32"])', 'excluded'), ('in_scope("10.0.1.5", ["10.0.0.0/24"], [])', 'out')]))
    results.append(check("Task 2: A disclosure deadline", [('publish_day(0, 40)', 70), ('publish_day(10, None)', 100), ('publish_day(0, 120)', 90)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
