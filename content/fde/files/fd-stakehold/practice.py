# 1.4 Stakeholders, champions and hard conversations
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


# ================================================================== task 1: A strategy for each stakeholder
# Write strategy(power, interest). Both are scores from 0 to 10. A score of 6 or more counts as
# high. Return "manage closely" for high power and high interest, "keep satisfied" for high power
# and low interest, "keep informed" for low power and high interest, and "monitor" otherwise.
# Hint: Check power first, then interest.

def strategy(power, interest):
    # your code here
    pass


# ================================================================== task 2: Find the problems in a RACI
# Write raci_problems(rows). Each row is (task, roles) where roles is a dict from person to a letter
# "R", "A", "C" or "I". Return a list of messages in row order. A row whose number of A is not
# exactly 1 gives "TASK: N accountable". Otherwise a row with no R gives "TASK: nobody responsible".
# Good rows give nothing.
# Hint: Count the A letters first, then look for an R.

def raci_problems(rows):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A strategy for each stakeholder", [('strategy(9, 8)', 'manage closely'), ('strategy(8, 2)', 'keep satisfied'), ('strategy(3, 9)', 'keep informed'), ('strategy(2, 2)', 'monitor'), ('strategy(6, 6)', 'manage closely')]))
    results.append(check("Task 2: Find the problems in a RACI", [('raci_problems([("measure", {"Priya": "A", "Sam": "R"})])', []), ('raci_problems([("support", {})])', ['support: 0 accountable']), ('raci_problems([("evals", {"Priya": "A", "Lee": "A", "FDE": "R"}), ("access", {"Lee": "A", "Sam": "C"})])', ['evals: 2 accountable', 'access: nobody responsible']), ('raci_problems([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
