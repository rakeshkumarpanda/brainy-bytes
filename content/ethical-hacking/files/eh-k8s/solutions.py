# 1.2 Container and Kubernetes defence: images, Pod Security, RBAC, network policies and runtime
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


# ================================================================== task 1: A restricted pod checker
# Write fails(s) where s is a dictionary with keys privileged, runAsNonRoot,
# allowPrivilegeEscalation (booleans) and drop (a list). Return the list of problems, in this order
# and with these exact words: "privileged", "root", "escalation", "capabilities".
# Why it works: This is the core of what Pod Security Admission does for restricted.

def fails(s):
    out = []
    if s["privileged"]: out.append("privileged")
    if not s["runAsNonRoot"]: out.append("root")
    if s["allowPrivilegeEscalation"]: out.append("escalation")
    if "ALL" not in s["drop"]: out.append("capabilities")
    return out


# ================================================================== task 2: A network policy evaluator
# Write decide(allowed, flows). allowed is a list of (source, destination) pairs. Return a list of
# "allow" or "deny" for each flow, as default deny would.
# Why it works: Direction matters: web to api does not allow api to web.

def decide(allowed, flows):
    ok = set(allowed)
    return ["allow" if f in ok else "deny" for f in flows]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A restricted pod checker", [('fails({"privileged": False, "runAsNonRoot": True, "allowPrivilegeEscalation": False, "drop": ["ALL"]})', []), ('fails({"privileged": True, "runAsNonRoot": False, "allowPrivilegeEscalation": True, "drop": []})', ['privileged', 'root', 'escalation', 'capabilities']), ('fails({"privileged": False, "runAsNonRoot": True, "allowPrivilegeEscalation": True, "drop": ["ALL"]})', ['escalation'])]))
    results.append(check("Task 2: A network policy evaluator", [('decide([("web", "api")], [("web", "api"), ("api", "web")])', ['allow', 'deny']), ('decide([], [("a", "b")])', ['deny']), ('decide([("a", "b"), ("b", "c")], [("b", "c")])', ['allow'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
