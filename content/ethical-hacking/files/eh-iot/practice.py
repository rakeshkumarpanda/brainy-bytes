# 2.2 IoT and OT defence: default passwords, the Purdue model, zones and passive monitoring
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


# ================================================================== task 1: A default password finder
# Write weak(fleet, defaults). fleet is a list of (device, user, password) and defaults is a set of
# (user, password) pairs. Return the list of device names that still use a default pair, in order.
# Hint: One list comprehension with a membership test.

def weak(fleet, defaults):
    # your code here
    pass


# ================================================================== task 2: A zone checker
# Write blocked(level_a, level_b) for a flow between two Purdue levels (numbers such as 4, 3.5, 2).
# Return True if one side is 4 or above and the other is 3 or below, because IT must never talk
# straight to OT.
# Hint: Check both directions, and remember the DMZ at 3.5 sits between the two.

def blocked(level_a, level_b):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A default password finder", [('weak([("a", "admin", "admin"), ("b", "admin", "x9!long")], {("admin", "admin")})', ['a']), ('weak([], {("root", "1")})', []), ('weak([("c", "root", "1"), ("d", "root", "1")], {("root", "1")})', ['c', 'd'])]))
    results.append(check("Task 2: A zone checker", [('blocked(4, 1)', True), ('blocked(4, 3.5)', False), ('blocked(3.5, 2)', False), ('blocked(2, 5)', True), ('blocked(3, 2)', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
