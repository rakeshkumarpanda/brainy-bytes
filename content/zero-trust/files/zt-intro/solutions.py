# 1.1 What identity and access management is
# Model solutions. Try practice.py first.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Name the step
# Write step(question). Return "identify" if the text contains "who do you say", "authenticate" if
# it contains "prove", "authorise" if it contains "allowed", "account" if it contains "log". Check
# in that order on lower case text. Otherwise return "?".
# Why it works: Naming the step is the first move in any access design review.

def step(question):
    q = question.lower()
    for word, name in [("who do you say", "identify"), ("prove", "authenticate"), ("allowed", "authorise"), ("log", "account")]:
        if word in q:
            return name
    return "?"


# ================================================================== task 2: Build the four step check
# Write enter(users, rooms, name, password, room). users maps names to passwords and rooms maps
# names to a set of rooms. Return "unknown person", "wrong password", "not allowed" or "welcome", in
# the same order as the lesson.
# Why it works: Real systems never store plain passwords. The next section shows how they store them
# safely.

def enter(users, rooms, name, password, room):
    if name not in users:
        return "unknown person"
    if users[name] != password:
        return "wrong password"
    if room not in rooms.get(name, set()):
        return "not allowed"
    return "welcome"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Name the step", [('step("Who do you say you are?")', 'identify'), ('step("Can you PROVE it")', 'authenticate'), ('step("are you allowed in")', 'authorise'), ('step("write it to the log")', 'account'), ('step("hello")', '?')]))
    results.append(check("Task 2: Build the four step check", [('enter({"a": "x"}, {"a": {"lab"}}, "a", "x", "lab")', 'welcome'), ('enter({"a": "x"}, {"a": {"lab"}}, "b", "x", "lab")', 'unknown person'), ('enter({"a": "x"}, {"a": {"lab"}}, "a", "y", "lab")', 'wrong password'), ('enter({"a": "x"}, {"a": {"lab"}}, "a", "x", "hall")', 'not allowed')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
