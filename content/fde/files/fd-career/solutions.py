# 6.5 The FDE career path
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


# ================================================================== task 1: Days away from home
# Write travel_days(percent, work_days). It returns how many working days you travel: percent of
# work_days, rounded to the nearest whole day with round().
# Why it works: A travel share in a post becomes real once you count the days and nights it means.

def travel_days(percent, work_days):
    return round(percent / 100 * work_days)


# ================================================================== task 2: Real FDE or relabelled
# Write label_post(post). Lower case the text. Count real signals from ["production code", "deploy",
# "own the outcome", "product team"] and sales signals from ["quota", "commission", "pipeline", "win
# the deal"]. Return "relabelled" if "quota" appears or there are 2 or more sales signals. Otherwise
# return "real FDE" if there are 2 or more real signals. Otherwise return "unclear".
# Why it works: The order of the checks is the judgement: a quota outweighs any number of nice
# words.

def label_post(post):
    text = post.lower()
    real = sum(w in text for w in ["production code", "deploy", "own the outcome", "product team"])
    sales = sum(w in text for w in ["quota", "commission", "pipeline", "win the deal"])
    if "quota" in text or sales >= 2:
        return "relabelled"
    if real >= 2:
        return "real FDE"
    return "unclear"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Days away from home", [('travel_days(25, 200)', 50), ('travel_days(40, 230)', 92), ('travel_days(0, 200)', 0), ('travel_days(50, 226)', 113)]))
    results.append(check("Task 2: Real FDE or relabelled", [('label_post("Write production code and deploy it. Own the outcome.")', 'real FDE'), ('label_post("Carry a QUOTA and deploy demos.")', 'relabelled'), ('label_post("Grow the pipeline and win the deal, deploy production code.")', 'relabelled'), ('label_post("Work with customers on AI and deploy tools.")', 'unclear')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
