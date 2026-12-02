# 2.2 DNS and email defence: SPF, DKIM, DMARC, MTA-STS and protecting your domains
# Model solutions. Try practice.py first.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A small SPF checker
# Write spf_result(record, ip). record is a string like "v=spf1 ip4:192.0.2.0/28 -all". Return
# "pass" if ip is inside any ip4 network in the record, "fail" if the record ends with -all,
# "softfail" if it ends with ~all, else "neutral". Ignore include terms.
# Why it works: Real SPF also follows include, a and mx terms with the ten lookup limit.

import ipaddress

def spf_result(record, ip):
    terms = record.split()[1:]
    for t in terms:
        if t.startswith("ip4:") and ipaddress.ip_address(ip) in ipaddress.ip_network(t[4:]):
            return "pass"
    if terms and terms[-1] == "-all":
        return "fail"
    if terms and terms[-1] == "~all":
        return "softfail"
    return "neutral"


# ================================================================== task 2: DMARC record parser
# Write dmarc_policy(record). record is a DMARC TXT value like "v=DMARC1; p=quarantine;
# rua=mailto:r@x". Return a dict with keys "p" (default "none" if missing) and "reports" (True if a
# rua tag exists). Return None if the record does not start with "v=DMARC1".
# Why it works: Run this over all your domains to find any still at p=none.

def dmarc_policy(record):
    if not record.strip().startswith("v=DMARC1"):
        return None
    tags = {}
    for part in record.split(";"):
        if "=" in part:
            k, v = part.strip().split("=", 1)
            tags[k] = v
    return {"p": tags.get("p", "none"), "reports": "rua" in tags}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A small SPF checker", [('spf_result("v=spf1 ip4:192.0.2.0/28 -all", "192.0.2.5")', 'pass'), ('spf_result("v=spf1 ip4:192.0.2.0/28 -all", "203.0.113.9")', 'fail'), ('spf_result("v=spf1 ip4:10.0.0.0/8 ~all", "192.0.2.1")', 'softfail'), ('spf_result("v=spf1 ip4:10.0.0.0/8", "192.0.2.1")', 'neutral')]))
    results.append(check("Task 2: DMARC record parser", [('dmarc_policy("v=DMARC1; p=reject; rua=mailto:a@b")', {'p': 'reject', 'reports': True}), ('dmarc_policy("v=DMARC1")', {'p': 'none', 'reports': False}), ('dmarc_policy("v=spf1 -all")', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
