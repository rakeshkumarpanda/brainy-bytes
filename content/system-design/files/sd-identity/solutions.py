# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Model solutions. Try practice.py first.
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
# Why it works: The issuer comes first here, because it decides which method and which key are used.
# The fourth test is a classic trap: in Python "orders" in "my-orders" is true for two texts, so a
# careless check lets the token in. The last test uses the word me as an issuer, which is a key of
# the rules but not an issuer. Mixing settings and data in one dictionary invites such mistakes. In
# this order an attacker also learns nothing useful, because you answer 401 to all of them and write
# the word only into your own log.

def decide(token, rules, now):
    issuer = token.get("iss")
    if issuer == "me" or issuer not in rules:
        return "issuer"
    if token.get("alg") != rules[issuer]:
        return "method"
    if token.get("seal_ok") is not True:
        return "seal"
    aud = token.get("aud")
    if rules["me"] not in ([aud] if isinstance(aud, str) else aud or []):
        return "audience"
    if "exp" not in token or now >= token["exp"] + 30:
        return "expired"
    return "ok " + str(token.get("sub"))


# ================================================================== task 2: Who holds the same refresh token?
# Write replay(events). events is a list in order of time. An event is ("login", token), which
# begins a new family with this refresh token, or ("refresh", old, new), which means that somebody
# shows old and would get new. A token works once. When a used token is shown again, its whole
# family ends, and all of its tokens are refused from then on. Unknown tokens are refused as well.
# Return a list with one word for each refresh event: "ok", "reuse" for a used token of a living
# family, "dead" for any token of a family that has ended, or "unknown". A refused refresh does not
# create the new token.
# Why it works: In the second test the thief comes second, and the honest owner, who holds b, is
# thrown out, too. This looks unfair and is right, because the server cannot see who is who, and the
# owner simply logs in again. The third test shows that a second device with a family of its own is
# not touched. Real apps sometimes send the same refresh twice because an answer was lost, so many
# servers forgive a repetition within a few seconds.

def replay(events):
    family, used, dead, out = {}, set(), set(), []
    for event in events:
        if event[0] == "login":
            family[event[1]] = event[1]
            continue
        _, old, new = event
        if old not in family:
            out.append("unknown")
        elif family[old] in dead:
            out.append("dead")
        elif old in used:
            dead.add(family[old])
            out.append("reuse")
        else:
            used.add(old)
            family[new] = family[old]
            out.append("ok")
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Ask the questions in the right order", [('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'ok asha'), ('decide({"alg": "none", "seal_ok": False, "iss": "L", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'method'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["photos", "mail"], "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'audience'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": "my-orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'audience'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["orders"], "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 129)', 'ok asha'), ('decide({"alg": "RS256", "seal_ok": True, "iss": "L", "aud": ["orders"], "sub": "asha"}, {"L": "RS256", "me": "orders"}, 5)', 'expired'), ('decide({"alg": "orders", "seal_ok": True, "iss": "me", "aud": "orders", "exp": 100, "sub": "asha"}, {"L": "RS256", "me": "orders"}, 50)', 'issuer')]))
    results.append(check("Task 2: Who holds the same refresh token?", [('replay([("login", "a"), ("refresh", "a", "b"), ("refresh", "b", "c")])', ['ok', 'ok']), ('replay([("login", "a"), ("refresh", "a", "b"), ("refresh", "a", "x"), ("refresh", "b", "c")])', ['ok', 'reuse', 'dead']), ('replay([("login", "a"), ("login", "k"), ("refresh", "a", "b"), ("refresh", "a", "x"), ("refresh", "k", "l"), ("refresh", "x", "y")])', ['ok', 'reuse', 'ok', 'unknown']), ('replay([("refresh", "z", "q")])', ['unknown']), ('replay([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
