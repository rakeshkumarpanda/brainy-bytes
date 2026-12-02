# 2.1 Active Directory and Entra ID defence: tiers, privileged accounts, Kerberos hygiene, health checks and recovery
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


# ================================================================== task 1: A tier rule checker
# Write violations(signins, acct_tier, host_tier). signins is a list of (account, host) pairs.
# Return a list of the pairs, in order, where the account’s tier number is lower than the host’s
# tier number (for example a Tier 0 account on a Tier 2 host).
# Why it works: Policies block these sign ins, and this check finds any that slip through.

def violations(signins, acct_tier, host_tier):
    return [(a, h) for a, h in signins if acct_tier[a] < host_tier[h]]


# ================================================================== task 2: A privileged group change finder
# Write added(before, after). Both map group names to sets of members. Return a sorted list of
# strings "group:member" for every member present in after but not in before. Groups missing from
# before count as empty.
# Why it works: A daily diff like this catches many real intrusions.

def added(before, after):
    out = []
    for g, members in after.items():
        for m in members - before.get(g, set()):
            out.append(f"{g}:{m}")
    return sorted(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A tier rule checker", [('violations([("a", "dc"), ("a", "pc")], {"a": 0}, {"dc": 0, "pc": 2})', [('a', 'pc')]), ('violations([("h", "pc")], {"h": 2}, {"pc": 2})', []), ('violations([("s", "pc"), ("s", "app")], {"s": 1}, {"pc": 2, "app": 1})', [('s', 'pc')])]))
    results.append(check("Task 2: A privileged group change finder", [('added({"DA": {"a"}}, {"DA": {"a", "b"}})', ['DA:b']), ('added({"DA": {"a"}}, {"DA": {"a"}})', []), ('added({}, {"EA": {"x"}, "DA": {"y"}})', ['DA:y', 'EA:x'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
