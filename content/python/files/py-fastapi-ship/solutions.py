# 2.3 Shipping FastAPI: workers, containers, proxies, zero downtime
# Model solutions. Try practice.py first.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== task 1: Read a forwarded address safely
# Write client_address(peer, header, trusted). peer is the address of the connection, header the
# text of X-Forwarded-For or None, trusted a set of addresses. If the peer is not trusted or there
# is no header, return the peer. Otherwise go through the list from the end and return the first
# address that is not trusted. If all of them are trusted, return the first one in the list. The
# addresses are separated by commas, with spaces around them.
# Why it works: The version you start from takes the first address, as many answers on the internet
# do. The third example shows how a client would fool it.

def client_address(peer, header, trusted):
    if peer not in trusted or not header:
        return peer
    chain = [a.strip() for a in header.split(",")]
    for address in reversed(chain):
        if address not in trusted:
            return address
    return chain[0]


# ================================================================== task 2: Check a plan for workers
# Write problems(plan). plan is a dict with containers, extra (more containers during a deploy),
# workers, mb (per worker), mb_limit (per container), pool, overflow, max_connections, reserved,
# lame_duck, graceful and kill_after. Return a list with those of the words "memory", "connections"
# and "shutdown" that apply, in this order. Memory: the workers of one container need more than the
# limit. Connections: during a deploy more can be opened than max_connections - reserved. Shutdown:
# lame duck and graceful shutdown together are not shorter than kill_after.
# Why it works: With eight containers and one more during the deploy it is exactly 90, which is
# still allowed. A check like this in the pipeline costs nothing and catches the change that
# somebody makes on a Friday.

BASE = dict(containers=4, extra=1, workers=1, mb=200, mb_limit=512, pool=5, overflow=5,
            max_connections=100, reserved=10, lame_duck=5, graceful=20, kill_after=30)


def problems(plan):
    p, found = plan, []
    if p["workers"] * p["mb"] > p["mb_limit"]:
        found.append("memory")
    most = (p["containers"] + p["extra"]) * p["workers"] * (p["pool"] + p["overflow"])
    if most > p["max_connections"] - p["reserved"]:
        found.append("connections")
    if p["lame_duck"] + p["graceful"] >= p["kill_after"]:
        found.append("shutdown")
    return found


# ================================================================== task 3: Find the errors of a deploy
# Write failed_seconds(servers, routes). servers is a dict from a name to (open, close), the seconds
# between which its port is open, with close not included. routes is a list of (from_second, name),
# sorted by time: from this second on the balancer sends everything to this server, until the next
# entry. The last entry is always (end, None). Return the list of all whole seconds in which
# requests went to a closed port.
# Why it works: In the first example the old server closed at 10 and the balancer noticed at 12. In
# the second it served three seconds longer, and nobody saw an error.

def failed_seconds(servers, routes):
    failed = []
    for (start, name), (end, _) in zip(routes, routes[1:]):
        opened, closed = servers[name]
        failed += [t for t in range(start, end) if not opened <= t < closed]
    return failed


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Read a forwarded address safely", [('client_address("10.0.0.5", "203.0.113.9", {"10.0.0.5"})', '203.0.113.9'), ('client_address("198.51.100.7", "10.0.0.1", {"10.0.0.5"})', '198.51.100.7'), ('client_address("10.0.0.5", "1.1.1.1, 203.0.113.9 , 10.0.0.6", {"10.0.0.5", "10.0.0.6"})', '203.0.113.9'), ('client_address("10.0.0.5", None, {"10.0.0.5"})', '10.0.0.5'), ('client_address("10.0.0.5", "10.0.0.6, 10.0.0.5", {"10.0.0.5", "10.0.0.6"})', '10.0.0.6')]))
    results.append(check("Task 2: Check a plan for workers", [('problems(BASE)', []), ('problems({**BASE, "workers": 4})', ['memory', 'connections']), ('problems({**BASE, "extra": 6})', ['connections']), ('problems({**BASE, "graceful": 25})', ['shutdown']), ('problems({**BASE, "containers": 8})', [])]))
    results.append(check("Task 3: Find the errors of a deploy", [('failed_seconds({"old": (0, 10), "new": (8, 99)}, [(0, "old"), (12, "new"), (20, None)])', [10, 11]), ('failed_seconds({"old": (0, 13), "new": (8, 99)}, [(0, "old"), (12, "new"), (20, None)])', []), ('failed_seconds({"old": (0, 5), "new": (7, 99)}, [(0, "old"), (5, "new"), (9, None)])', [5, 6]), ('failed_seconds({"a": (0, 4), "b": (3, 6), "c": (6, 99)}, [(0, "a"), (5, "b"), (7, "c"), (8, None)])', [4, 6])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
