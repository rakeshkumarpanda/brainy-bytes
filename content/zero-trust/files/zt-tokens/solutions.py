# 2.1 Tokens in depth: audience, introspection, DPoP, rotation and exchange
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


# ================================================================== task 1: Check the audience
# Write accept(token, me, now). Return "aud" if token["aud"] differs from me, "exp" if now is at or
# after token["exp"], else "ok".
# Why it works: Audience first, then expiry.

def accept(token, me, now):
    if token["aud"] != me:
        return "aud"
    if now >= token["exp"]:
        return "exp"
    return "ok"


# ================================================================== task 2: Spot refresh token reuse
# Write first_reuse(events). events is a list of refresh tokens in the order they were presented.
# Return the first token that appears a second time, or None.
# Why it works: This is how reuse detection spots a copied refresh token.

def first_reuse(events):
    seen = set()
    for t in events:
        if t in seen:
            return t
        seen.add(t)
    return None


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check the audience", [('accept({"aud": "a", "exp": 10}, "a", 5)', 'ok'), ('accept({"aud": "b", "exp": 10}, "a", 5)', 'aud'), ('accept({"aud": "a", "exp": 10}, "a", 10)', 'exp')]))
    results.append(check("Task 2: Spot refresh token reuse", [('first_reuse(["r1", "r2", "r3"])', None), ('first_reuse(["r1", "r2", "r2", "r3"])', 'r2'), ('first_reuse(["r1", "r2", "r1", "r2"])', 'r1')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
