# 2.1 Customer discovery and shadowing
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


# ================================================================== task 1: Grade an interview question
# Write grade(question). Lower case the question. Return "opinion" if it contains "do you like" or
# "do you think". Else return "future" if it contains "would you" or "will you". Else return "past"
# if it contains "last time" or "walk me through". Otherwise return "unclear".
# Why it works: A team that grades its own questions before an interview gets facts instead of
# compliments.

def grade(question):
    q = question.lower()
    if "do you like" in q or "do you think" in q:
        return "opinion"
    if "would you" in q or "will you" in q:
        return "future"
    if "last time" in q or "walk me through" in q:
        return "past"
    return "unclear"


# ================================================================== task 2: Hours lost a year
# Write yearly(people, minutes, per_week, weeks) that returns the hours lost in a year, rounded to a
# whole number with round(). Then write top(pains), where pains is a list of (name, people, minutes,
# per_week) tuples, that returns the name with the most hours in a 46 week year.
# Why it works: Ranking pains by hours lost tells the customer where to start.

def yearly(people, minutes, per_week, weeks):
    return round(people * minutes * per_week * weeks / 60)

def top(pains):
    best = max(pains, key=lambda p: yearly(p[1], p[2], p[3], 46))
    return best[0]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Grade an interview question", [('grade("Do you like it?")', 'opinion'), ('grade("Would you use this?")', 'future'), ('grade("Tell me about the last time it broke.")', 'past'), ('grade("Walk me through Monday.")', 'past'), ('grade("Is it blue?")', 'unclear'), ('grade("Do you think you would use it?")', 'opinion')]))
    results.append(check("Task 2: Hours lost a year", [('yearly(12, 15, 20, 46)', 2760), ('yearly(1, 60, 1, 50)', 50), ('yearly(3, 10, 4, 46)', 92), ('top([("retype", 12, 15, 20), ("chase", 12, 10, 8)])', 'retype'), ('top([("a", 1, 5, 5), ("b", 2, 30, 10)])', 'b')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
