# 3.1 Rapid prototyping on customer data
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


# ================================================================== task 1: Keep or toss
# Write keep_or_toss(users, data, weeks, owner, sens). users is "demo", "pilot" or "dept" (0, 1, 2
# points). data is "synth", "sample" or "live" (0, 1, 2). owner is "none", "us" or "cust" (0, 1, 2).
# sens is "none", "internal" or "reg" (0, 1, 2). weeks adds 2 when over 12, 1 when over 4, else 0.
# Return "evolve" when the total is 5 or more, otherwise "throwaway".
# Why it works: Writing the rule down stops a demo from quietly becoming production.

def keep_or_toss(users, data, weeks, owner, sens):
    pts = {"demo": 0, "pilot": 1, "dept": 2}[users]
    pts += {"synth": 0, "sample": 1, "live": 2}[data]
    pts += {"none": 0, "us": 1, "cust": 2}[owner]
    pts += {"none": 0, "internal": 1, "reg": 2}[sens]
    pts += 2 if weeks > 12 else 1 if weeks > 4 else 0
    return "evolve" if pts >= 5 else "throwaway"


# ================================================================== task 2: Real, faked or cut
# Write plan(days, features, allow_fake). features is a list of (name, real, fake) where real and
# fake are costs in half days. Capacity is days times 2. Go through the features in order. If real
# fits in what is left, mark it "real" and subtract it. Else if allow_fake is True and fake fits,
# mark it "faked" and subtract that. Else mark it "cut". Return a dictionary from name to mark.
# Why it works: The list of faked and cut features is your list of demo risks.

def plan(days, features, allow_fake):
    left = days * 2
    marks = {}
    for name, real, fake in features:
        if real <= left:
            marks[name] = "real"
            left -= real
        elif allow_fake and fake <= left:
            marks[name] = "faked"
            left -= fake
        else:
            marks[name] = "cut"
    return marks


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Keep or toss", [('keep_or_toss("demo", "synth", 2, "none", "none")', 'throwaway'), ('keep_or_toss("pilot", "sample", 10, "us", "internal")', 'evolve'), ('keep_or_toss("dept", "live", 52, "cust", "reg")', 'evolve'), ('keep_or_toss("pilot", "synth", 4, "us", "internal")', 'throwaway')]))
    results.append(check("Task 2: Real, faked or cut", [('plan(3, [("load", 2, 1), ("ask", 3, 1), ("login", 4, 1)], True)', {'load': 'real', 'ask': 'real', 'login': 'faked'}), ('plan(3, [("load", 2, 1), ("ask", 3, 1), ("login", 4, 1)], False)', {'load': 'real', 'ask': 'real', 'login': 'cut'}), ('plan(1, [("load", 2, 1), ("ask", 3, 1)], True)', {'load': 'real', 'ask': 'cut'}), ('plan(5, [("a", 4, 1), ("b", 4, 1), ("c", 4, 2)], True)', {'a': 'real', 'b': 'real', 'c': 'faked'})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
