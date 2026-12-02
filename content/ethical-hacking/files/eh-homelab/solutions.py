# 2.2 Your home defence lab: VirtualBox, Wazuh, Sysmon, Suricata and safe training apps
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


# ================================================================== task 1: Will the lab fit?
# Write fits(laptop_gb, host_gb, vms) where vms is a list of memory sizes in GB. Return the spare
# memory (laptop minus host minus all VMs) if it is 0 or more, or None if the lab does not fit.
# Why it works: Planning memory first avoids a lab that freezes your laptop when every machine
# starts.

def fits(laptop_gb, host_gb, vms):
    spare = laptop_gb - host_gb - sum(vms)
    return spare if spare >= 0 else None


# ================================================================== task 2: A port binding audit
# Write exposed(mappings). Each mapping looks like "127.0.0.1:3000->3000/tcp". Return the sorted
# list of host ports (as ints) whose bind address is not 127.0.0.1 or [::1].
# Why it works: Running a check like this after every install catches the common mistake of a
# training app listening on every network.

def exposed(mappings):
    out = []
    for m in mappings:
        left = m.split("->")[0]
        bind, port = left.rsplit(":", 1)
        if bind not in ("127.0.0.1", "[::1]"):
            out.append(int(port))
    return sorted(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Will the lab fit?", [('fits(16, 4, [8, 4])', 0), ('fits(16, 4, [8, 4, 2])', None), ('fits(32, 4, [])', 28)]))
    results.append(check("Task 2: A port binding audit", [('exposed(["127.0.0.1:3000->3000/tcp", "0.0.0.0:4280->80/tcp"])', [4280]), ('exposed(["[::]:8080->8080/tcp", "[::1]:9000->9000/tcp"])', [8080]), ('exposed([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
