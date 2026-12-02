# 1.2 Linux hardening: SSH, firewalls, patching, least privilege, AppArmor and SELinux, and audit logging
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


# ================================================================== task 1: An SSH config checker
# Write problems(text). text holds sshd_config lines such as PermitRootLogin yes. Return a sorted
# list of the setting names (lower case) that are wrong. Wrong means: permitrootlogin is not no, or
# passwordauthentication is not no. A missing line counts as wrong.
# Why it works: Config checks like this run in CI pipelines before a change reaches a server.

def problems(text):
    have = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            have[parts[0].lower()] = parts[1].lower()
    bad = [k for k in ("permitrootlogin", "passwordauthentication") if have.get(k) != "no"]
    return sorted(bad)


# ================================================================== task 2: A failed sign in counter
# Write to_block(lines, limit). Each line may contain Failed password for ... from IP port. Count
# failures per IP address and return a sorted list of addresses with at least limit failures.
# Why it works: This is the core of fail2ban and of many SIEM rules.

import re
from collections import Counter

def to_block(lines, limit):
    c = Counter()
    for line in lines:
        m = re.search(r"Failed password for .*? from (\S+)", line)
        if m:
            c[m.group(1)] += 1
    return sorted(ip for ip, n in c.items() if n >= limit)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: An SSH config checker", [('problems("PermitRootLogin yes\\nPasswordAuthentication no")', ['permitrootlogin']), ('problems("PermitRootLogin no\\nPasswordAuthentication no")', []), ('problems("Port 22")', ['passwordauthentication', 'permitrootlogin'])]))
    results.append(check("Task 2: A failed sign in counter", [('to_block(["Failed password for root from 203.0.113.7 port 1 ssh2"] * 5, 5)', ['203.0.113.7']), ('to_block(["Failed password for root from 203.0.113.7 port 1 ssh2"] * 4, 5)', []), ('to_block(["Accepted publickey for asha from 198.51.100.2 port 2 ssh2"], 1)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
