# 1.2 Networking that changes designs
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


# ================================================================== task 1: Time to first byte
# Write ttfb(stack, rtt, server_ms). stack is one of "tls12" (TCP plus TLS 1.2, 3 handshake round
# trips), "tls13" (2), "quic" (1) or "0rtt" (0). Add one round trip for the request and its reply
# and add the server time. Return the time to first byte in ms.
# Why it works: The same formula tells you how much a protocol upgrade is worth to far away users.

def ttfb(stack, rtt, server_ms):
    handshake = {"tls12": 3, "tls13": 2, "quic": 1, "0rtt": 0}[stack]
    return (handshake + 1) * rtt + server_ms


# ================================================================== task 2: A caching resolver
# Write upstream_queries(lookups, ttl). lookups is a list of (second, name) pairs in time order. The
# resolver keeps each answer for ttl seconds: a lookup at second t is served from cache if the name
# was fetched at second f with t < f + ttl. Otherwise it asks the authoritative server and caches
# the answer from second t. Return how many lookups went upstream.
# Why it works: The same count shows how a TTL trades freshness against load on your DNS provider.

def upstream_queries(lookups, ttl):
    expires = {}
    count = 0
    for t, name in lookups:
        if name in expires and t < expires[name]:
            continue
        expires[name] = t + ttl
        count += 1
    return count


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Time to first byte", [('ttfb("tls12", 100, 20)', 420), ('ttfb("tls13", 80, 20)', 260), ('ttfb("quic", 50, 0)', 100), ('ttfb("0rtt", 80, 20)', 100)]))
    results.append(check("Task 2: A caching resolver", [('upstream_queries([(0, "a"), (1, "a"), (3, "b"), (4, "a"), (6, "a"), (7, "b"), (12, "a")], 5)', 4), ('upstream_queries([(0, "a"), (59, "a"), (60, "a")], 60)', 2), ('upstream_queries([], 30)', 0), ('upstream_queries([(0, "x"), (0, "y"), (0, "x")], 1)', 2)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
