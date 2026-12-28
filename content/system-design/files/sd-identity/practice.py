# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Ask the questions in the right order
# Write decide(token, rules, now). token is a dictionary with alg, seal_ok, iss, aud, exp and sub,
# and any of them can be missing. aud is a text or a list of texts. rules maps each allowed issuer
# to its one allowed method and has the key "me" with your own name. Return the first failing word
# out of "issuer", "method", "seal", "audience", "expired", in this order, or "ok " + sub. A token
# without exp counts as expired, and the clocks may differ by 30 seconds, so a token is refused only
# when now is at least exp + 30.
# Hint: Turn aud into a list first. And look closely at the keys of rules.

def decide(token, rules, now):
    # your code here
    return ""


# ================================================================== task 2: Who holds the same refresh token?
# Write replay(events). events is a list in order of time. An event is ("login", token), which
# begins a new family with this refresh token, or ("refresh", old, new), which means that somebody
# shows old and would get new. A token works once. When a used token is shown again, its whole
# family ends, and all of its tokens are refused from then on. Unknown tokens are refused as well.
# Return a list with one word for each refresh event: "ok", "reuse" for a used token of a living
# family, "dead" for any token of a family that has ended, or "unknown". A refused refresh does not
# create the new token.
# Hint: Remember for each token to which login it goes back.

def replay(events):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Ask the questions in the right order", [('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'ok asha'), ('decide({"alg": "none", "seal_ok": False, "iss": "L", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'method'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["photos", "mail"], "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'audience'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": "my-orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'audience'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["orders"], "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 129)', 'ok asha'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["orders"], "sub": "asha"}, {"L": "RS256", "me": "orders"}, 5)', 'expired'), ('decide({"alg": "orders", "seal_ok": True, "iss": "me", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'issuer')]))
    results.append(check("Task 2: Who holds the same refresh token?", [('replay([("login", "a"), ("refresh", "a", "b"), ("refresh", "b", "c")])', ['ok', 'ok']), ('replay([("login", "a"), ("refresh", "a", "b"), ("refresh", "a", "x"), ("refresh", "b", "c")])', ['ok', 'reuse', 'dead']), ('replay([("login", "a"), ("login", "k"), ("refresh", "a", "b"), ("refresh", "a", "x"), ("refresh", "k", "l"), ("refresh", "x", "y")])', ['ok', 'reuse', 'ok', 'unknown']), ('replay([("refresh", "z", "q")])', ['unknown']), ('replay([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
