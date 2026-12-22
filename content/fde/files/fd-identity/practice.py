# 4.2 SSO, provisioning and service accounts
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


# ================================================================== task 1: Map groups to roles
# Write roles_for(groups, mapping). groups is a list of group names and mapping is a dictionary from
# group name to role. Return the sorted list of distinct roles for the groups that appear in
# mapping. Groups not in mapping give nothing, so a user with no mapped group gets an empty list.
# Hint: A set comprehension removes duplicates, then sort it.

def roles_for(groups, mapping):
    # your code here
    return ["viewer"]


# ================================================================== task 2: Check token claims
# Write claim_problems(claims, now, issuer, audience, skew) that returns a list of problems in this
# order, or an empty list. Add "wrong issuer" when claims["iss"] differs from issuer. Add "wrong
# audience" when audience is not claims["aud"], where aud may be a string or a list of strings. Add
# "expired" when now is greater than claims["exp"] + skew. Add "not yet valid" when claims["iat"] is
# greater than now + skew.
# Hint: Turn a string aud into a one item list, then use in.

def claim_problems(claims, now, issuer, audience, skew):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Map groups to roles", [('roles_for(["Staff-All", "APP-Agents"], {"APP-Agents": "agent", "APP-Readers": "viewer"})', ['agent']), ('roles_for(["Staff-All"], {"APP-Agents": "agent"})', []), ('roles_for(["APP-Readers", "APP-Agents", "APP-Readers2"], {"APP-Agents": "agent", "APP-Readers": "viewer", "APP-Readers2": "viewer"})', ['agent', 'viewer']), ('roles_for([], {"APP-Agents": "agent"})', [])]))
    results.append(check("Task 2: Check token claims", [('claim_problems({"iss": "idp", "aud": "app", "exp": 100, "iat": 10}, 50, "idp", "app", 5)', []), ('claim_problems({"iss": "evil", "aud": "hr", "exp": 100, "iat": 10}, 50, "idp", "app", 5)', ['wrong issuer', 'wrong audience']), ('claim_problems({"iss": "idp", "aud": ["hr", "app"], "exp": 100, "iat": 10}, 104, "idp", "app", 5)', []), ('claim_problems({"iss": "idp", "aud": "app", "exp": 100, "iat": 10}, 106, "idp", "app", 5)', ['expired']), ('claim_problems({"iss": "idp", "aud": "app", "exp": 900, "iat": 70}, 50, "idp", "app", 5)', ['not yet valid'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
