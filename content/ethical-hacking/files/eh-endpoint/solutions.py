# 2.2 Endpoint monitoring: Sysmon, EDR, osquery and hunting on laptops and servers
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


# ================================================================== task 1: A parent and child checker
# Write odd(events). events is a list of (parent_image, child_image) pairs. Return the list of
# pairs, in order, where the parent is one of WINWORD.EXE, EXCEL.EXE or POWERPNT.EXE and the child
# is one of powershell.exe, cmd.exe, wscript.exe or mshta.exe. Compare without caring about upper or
# lower case.
# Why it works: Many EDR and Sigma rules start from exactly this check.

OFFICE = {"winword.exe", "excel.exe", "powerpnt.exe"}
SCRIPT = {"powershell.exe", "cmd.exe", "wscript.exe", "mshta.exe"}

def odd(events):
    return [(p, c) for p, c in events if p.lower() in OFFICE and c.lower() in SCRIPT]


# ================================================================== task 2: A coverage gap finder
# Write gaps(inventory, last_seen, now, max_hours). inventory is a list of host names. last_seen
# maps host names to the hour (an int) each last reported. Return a sorted list of hosts that never
# reported or whose last report is more than max_hours before now.
# Why it works: Daily coverage reports are one of the simplest, most valuable SOC checks.

def gaps(inventory, last_seen, now, max_hours):
    return sorted(h for h in inventory if h not in last_seen or now - last_seen[h] > max_hours)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A parent and child checker", [('odd([("WINWORD.EXE", "powershell.exe"), ("explorer.exe", "cmd.exe")])', [('WINWORD.EXE', 'powershell.exe')]), ('odd([("excel.exe", "CMD.EXE")])', [('excel.exe', 'CMD.EXE')]), ('odd([("chrome.exe", "chrome.exe")])', [])]))
    results.append(check("Task 2: A coverage gap finder", [('gaps(["a", "b", "c"], {"a": 100, "b": 70}, 100, 24)', ['b', 'c']), ('gaps(["a"], {"a": 90}, 100, 24)', []), ('gaps([], {}, 5, 1)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
