# 1.1 What a forward deployed engineer is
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


# ================================================================== task 1: Score a decision
# Write door(undo, hours, reach). undo is one of "easy", "hard" or "never" worth 0, 2 and 4 points.
# reach is one of "me", "team", "org" or "all" worth 0, 1, 2 and 3. Add hours divided by 10. Return
# "one way" when the total is 4 or more, otherwise "two way".
# Why it works: Writing the rule down as code makes your team decide the same way every time.

def door(undo, hours, reach):
    points = {"easy": 0, "hard": 2, "never": 4}[undo]
    points += hours / 10
    points += {"me": 0, "team": 1, "org": 2, "all": 3}[reach]
    return "one way" if points >= 4 else "two way"


# ================================================================== task 2: Who owns the task
# Write owner(code, customer, presale). code and customer are scores from 0 to 10, presale is True
# or False. If code is 6 or more, return "FDE" when customer is 4 or more, else "SWE". Else if code
# is 3 or more, return "Solutions architect". Else if customer is 4 or more, return "Sales engineer"
# when presale is True, else "Consultant". Otherwise return "Not an engineering task".
# Why it works: The same two questions sort almost every customer facing job.

def owner(code, customer, presale):
    if code >= 6:
        return "FDE" if customer >= 4 else "SWE"
    if code >= 3:
        return "Solutions architect"
    if customer >= 4:
        return "Sales engineer" if presale else "Consultant"
    return "Not an engineering task"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Score a decision", [('door("easy", 2, "me")', 'two way'), ('door("never", 0, "me")', 'one way'), ('door("hard", 10, "team")', 'one way'), ('door("hard", 9, "me")', 'two way')]))
    results.append(check("Task 2: Who owns the task", [('owner(8, 8, False)', 'FDE'), ('owner(9, 2, False)', 'SWE'), ('owner(4, 6, False)', 'Solutions architect'), ('owner(2, 7, True)', 'Sales engineer'), ('owner(1, 8, False)', 'Consultant'), ('owner(1, 1, False)', 'Not an engineering task')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
