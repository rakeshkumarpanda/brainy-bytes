# 3.1 Authentication and session defence: passwords, MFA, passkeys and safe sessions (OWASP A07:2025)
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


# ================================================================== task 1: A NIST style password checker
# Write ok_password(pw, has_mfa, blocklist). Return False if pw is shorter than 15 characters
# without MFA or shorter than 8 with MFA, or if pw lower cased is in blocklist. Otherwise True. Do
# not require digits or symbols.
# Why it works: Length and breach checks beat composition rules.

def ok_password(pw, has_mfa, blocklist):
    if len(pw) < (8 if has_mfa else 15):
        return False
    return pw.lower() not in blocklist


# ================================================================== task 2: Credential stuffing detector
# Write stuffers(events, min_accounts). events is a list of (ip, user, ok) where ok is True or
# False. Return the sorted list of IPs that tried at least min_accounts different users and had more
# failures than successes.
# Why it works: This is the core of a common SIEM rule for credential stuffing.

def stuffers(events, min_accounts):
    users, fails, oks = {}, {}, {}
    for ip, user, ok in events:
        users.setdefault(ip, set()).add(user)
        if ok:
            oks[ip] = oks.get(ip, 0) + 1
        else:
            fails[ip] = fails.get(ip, 0) + 1
    return sorted(ip for ip in users if len(users[ip]) >= min_accounts and fails.get(ip, 0) > oks.get(ip, 0))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A NIST style password checker", [('ok_password("short pw", True, set())', True), ('ok_password("short pw", False, set())', False), ('ok_password("Password123", True, {"password123"})', False), ('ok_password("a long sentence i like", False, set())', True)]))
    results.append(check("Task 2: Credential stuffing detector", [('stuffers([("a", "u1", False), ("a", "u2", False), ("a", "u3", True)], 3)', ['a']), ('stuffers([("b", "u1", True), ("b", "u2", True)], 2)', []), ('stuffers([], 1)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
