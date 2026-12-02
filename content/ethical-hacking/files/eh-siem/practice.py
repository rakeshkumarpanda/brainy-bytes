# 1.1 SIEM and log management: collecting, normalising, correlating and tuning alerts with Wazuh, Elastic and Sentinel
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: A log normaliser
# Write parse(line) for lines like "Failed password for root from 203.0.113.7 port 50122 ssh2" or
# "Accepted publickey for asha from 198.51.100.20 port 61002 ssh2". Return a dict with keys
# "user.name", "source.ip" and "event.outcome" ("failure" or "success"). Return None for other
# lines.
# Hint: One regular expression with three groups.

import re

def parse(line):
    # your code here
    pass


# ================================================================== task 2: A failure then success detector
# Write detect(events, n, window). events is a time ordered list of (minute, ip, outcome) with
# outcome "fail" or "success". Return a list of (minute, ip) for each success that follows at least
# n failures from the same ip within the last window minutes (inclusive).
# Hint: Keep a list of recent failure times per address and drop old ones as you go.

def detect(events, n, window):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A log normaliser", [('parse("Failed password for root from 203.0.113.7 port 50122 ssh2")', {'user.name': 'root', 'source.ip': '203.0.113.7', 'event.outcome': 'failure'}), ('parse("Accepted publickey for asha from 198.51.100.20 port 61002 ssh2")', {'user.name': 'asha', 'source.ip': '198.51.100.20', 'event.outcome': 'success'}), ('parse("hello")', None)]))
    results.append(check("Task 2: A failure then success detector", [('detect([(0, "a", "fail"), (1, "a", "fail"), (2, "a", "success")], 2, 10)', [(2, 'a')]), ('detect([(0, "a", "fail"), (20, "a", "fail"), (21, "a", "success")], 2, 10)', []), ('detect([(0, "a", "fail"), (1, "b", "success")], 1, 10)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
