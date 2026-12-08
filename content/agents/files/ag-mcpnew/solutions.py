# 2.2 Stateless MCP: the 2026-07-28 revision
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Check a signed requestState
# Write verify(state, secret, user, now). state is a string "BODY.TAG" where BODY is JSON with
# "user" and "exp" and TAG is the first 16 hex characters of HMAC SHA 256 of BODY with secret
# (bytes). Return the dict if the tag matches, the user matches and exp is greater than now.
# Otherwise return one of "bad tag", "wrong user" or "expired", checked in that order.
# Why it works: These are the checks the MCP spec asks servers to make on every retry.

import hmac, hashlib, json

def verify(state, secret, user, now):
    body, tag = state.rsplit(".", 1)
    good = hmac.new(secret, body.encode(), hashlib.sha256).hexdigest()[:16]
    if not hmac.compare_digest(good, tag):
        return "bad tag"
    data = json.loads(body)
    if data["user"] != user:
        return "wrong user"
    if data["exp"] <= now:
        return "expired"
    return data


# ================================================================== task 2: Is the cached list stale?
# Write fetches(times, ttl). times is a sorted list of moments (in ms) when the client needs the
# tool list. The first need always fetches. Later needs fetch again only if at least ttl ms have
# passed since the last fetch. Return how many fetches happen.
# Why it works: Caching lists with ttlMs saves calls and keeps prompts stable.

def fetches(times, ttl):
    count, last = 0, None
    for t in times:
        if last is None or t - last >= ttl:
            count += 1
            last = t
    return count


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a signed requestState", [('verify(\'{"exp": 100, "user": "asha"}.\' + hmac.new(b"k", b\'{"exp": 100, "user": "asha"}\', hashlib.sha256).hexdigest()[:16], b"k", "asha", 50)', {'exp': 100, 'user': 'asha'}), ('verify(\'{"exp": 100, "user": "asha"}.0000000000000000\', b"k", "asha", 50)', 'bad tag'), ('verify(\'{"exp": 100, "user": "asha"}.\' + hmac.new(b"k", b\'{"exp": 100, "user": "asha"}\', hashlib.sha256).hexdigest()[:16], b"k", "ravi", 50)', 'wrong user'), ('verify(\'{"exp": 100, "user": "asha"}.\' + hmac.new(b"k", b\'{"exp": 100, "user": "asha"}\', hashlib.sha256).hexdigest()[:16], b"k", "asha", 100)', 'expired')]))
    results.append(check("Task 2: Is the cached list stale?", [('fetches([0, 5000, 30000, 59000, 61000, 90000], 60000)', 2), ('fetches([], 1000)', 0), ('fetches([0, 10, 20], 10)', 3)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
