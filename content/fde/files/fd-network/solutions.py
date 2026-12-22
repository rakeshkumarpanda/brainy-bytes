# 4.1 Corporate networks, proxies and certificates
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


# ================================================================== task 1: Does this host skip the proxy
# Write bypass(host, no_proxy). no_proxy is a comma separated string. Ignore spaces and empty
# entries and compare in lower case. Return True when an entry is "*", equals the host, or when the
# host ends with a dot followed by the entry (a leading dot on the entry is ignored, so
# .corp.example and corp.example both match db.corp.example). Otherwise return False.
# Why it works: Matching on a dot boundary stops evilcorp.example from matching corp.example, a
# classic bug in hand written proxy rules.

def bypass(host, no_proxy):
    host = host.lower()
    for entry in [e.strip().lower() for e in no_proxy.split(",") if e.strip()]:
        if entry == "*" or host == entry or host.endswith("." + entry.lstrip(".")):
            return True
    return False


# ================================================================== task 2: Review a firewall request
# Write review(source, dest, port, reason, expiry_days) that returns a list of problems, in this
# order, or an empty list. Add "source too wide" when source is "any" or its prefix after the slash
# is below 24. Add "destination too wide" when dest is "any" or contains "*". Add "port too wide"
# when port is "any" or contains a dash. Add "no reason" when reason has fewer than 5 words. Add "no
# expiry" when expiry_days is 0 or more than 365.
# Why it works: Checking your own request like a reviewer before you send it saves a week of back
# and forth.

def review(source, dest, port, reason, expiry_days):
    problems = []
    if source == "any" or int(source.split("/")[1]) < 24:
        problems.append("source too wide")
    if dest == "any" or "*" in dest:
        problems.append("destination too wide")
    if port == "any" or "-" in port:
        problems.append("port too wide")
    if len(reason.split()) < 5:
        problems.append("no reason")
    if expiry_days == 0 or expiry_days > 365:
        problems.append("no expiry")
    return problems


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Does this host skip the proxy", [('bypass("db.corp.example", "localhost,.corp.example")', True), ('bypass("api.vendor.example", "localhost,.corp.example")', False), ('bypass("LOCALHOST", " localhost , 127.0.0.1")', True), ('bypass("evilcorp.example", "corp.example")', False), ('bypass("anything.example", "*")', True), ('bypass("corp.example", ".corp.example")', False)]))
    results.append(check("Task 2: Review a firewall request", [('review("10.20.4.0/28", "api.vendor.example", "443", "send redacted claims to vendor API", 90)', []), ('review("any", "*", "any", "needed", 0)', ['source too wide', 'destination too wide', 'port too wide', 'no reason', 'no expiry']), ('review("10.0.0.0/8", "api.vendor.example", "443", "send redacted claims to vendor API", 90)', ['source too wide']), ('review("10.20.4.0/24", "*.vendor.example", "8000-9000", "send redacted claims to vendor API", 400)', ['destination too wide', 'port too wide', 'no expiry'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
