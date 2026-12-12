# 1.2 Zero trust principles: never trust, always verify
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Write the policy decision
# Write decide(user_ok, device_ok, high, strong_mfa, risk). Return "deny" if the user or the device
# is not ok. Return "step up" if the resource is high sensitivity without strong MFA, or if risk is
# above 70. Otherwise return "allow".
# Hint: Deny first, then step up, then allow.

def decide(user_ok, device_ok, high, strong_mfa, risk):
    # your code here
    pass


# ================================================================== task 2: Measure the blast radius
# Write radius(servers, allowed, model). servers is a list, allowed is a set. For model "castle"
# return how many servers can be reached (all of them). For any other model return how many servers
# are also in allowed.
# Hint: Count only servers in the allowed set.

def radius(servers, allowed, model):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write the policy decision", [('decide(True, True, True, True, 10)', 'allow'), ('decide(True, False, False, True, 0)', 'deny'), ('decide(True, True, True, False, 0)', 'step up'), ('decide(True, True, False, False, 71)', 'step up'), ('decide(False, True, False, True, 0)', 'deny')]))
    results.append(check("Task 2: Measure the blast radius", [('radius(["a", "b", "c"], {"a"}, "castle")', 3), ('radius(["a", "b", "c"], {"a"}, "zero trust")', 1), ('radius([], set(), "zero trust")', 0), ('radius(["a", "b"], {"a", "b", "z"}, "zt")', 2)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
