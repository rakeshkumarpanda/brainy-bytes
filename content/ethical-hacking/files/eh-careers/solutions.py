# 2.3 Careers, certifications and revision: your path in defensive security
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: A role fit scorer
# Write fit(skills, needs). skills maps skill names to scores from 0 to 5, and needs is a list of
# skill names. Return the average score of the needed skills, rounded to one decimal place. A
# missing skill counts as 0.
# Why it works: Knowing your fit helps you choose what to learn next.

def fit(skills, needs):
    return round(sum(skills.get(s, 0) for s in needs) / len(needs), 1)


# ================================================================== task 2: A review date planner
# Write review_dates(start) where start is a datetime.date. Return a list of the five review dates
# as ISO strings, at 1, 3, 7, 14 and 30 days after start.
# Why it works: Put these dates in your calendar and the revision takes care of itself.

from datetime import date, timedelta

def review_dates(start):
    return [(start + timedelta(days=g)).isoformat() for g in [1, 3, 7, 14, 30]]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A role fit scorer", [('fit({"logs": 3, "networking": 4, "writing": 4}, ["logs", "networking", "writing"])', 3.7), ('fit({"coding": 2}, ["coding", "cloud"])', 1.0), ('fit({}, ["x"])', 0.0)]))
    results.append(check("Task 2: A review date planner", [('review_dates(date(2026, 12, 2))', ['2026-12-03', '2026-12-05', '2026-12-09', '2026-12-16', '2027-01-01']), ('review_dates(date(2027, 2, 27))', ['2027-02-28', '2027-03-02', '2027-03-06', '2027-03-13', '2027-03-29'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
