# 1.2 Guardrails and LLM security
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Mask emails and phone numbers
# Write mask(text). Replace every email address (pattern [\w.+-]+@[\w-]+\.[\w.]+) with [EMAIL] and
# every 10 digit Indian mobile number starting with 6, 7, 8 or 9 (pattern [6-9]\d{9}) with [PHONE].
# Replace emails first.
# Why it works: Production systems use tools such as Presidio with many more patterns and checks.

import re

def mask(text):
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]", text)
    return re.sub(r"[6-9]\d{9}", "[PHONE]", text)


# ================================================================== task 2: Approve tool calls
# Write decide(tool, amount, policy, limit). policy maps tool names to "auto", "human", "deny" or
# "limit". Unknown tools are "deny". For "limit", return "auto" if amount is at most limit, else
# "human". Otherwise return the policy value.
# Why it works: Deny by default is a core security habit.

def decide(tool, amount, policy, limit):
    rule = policy.get(tool, "deny")
    if rule == "limit":
        return "auto" if amount <= limit else "human"
    return rule


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Mask emails and phone numbers", [('mask("Mail a.b@x.in or call 9876543210")', 'Mail [EMAIL] or call [PHONE]'), ('mask("No data here")', 'No data here'), ('mask("8123456789, 7000000001")', '[PHONE], [PHONE]')]))
    results.append(check("Task 2: Approve tool calls", [('decide("issue_refund", 1500, {"issue_refund": "limit"}, 2000)', 'auto'), ('decide("issue_refund", 9000, {"issue_refund": "limit"}, 2000)', 'human'), ('decide("run_shell", 0, {"search": "auto"}, 2000)', 'deny'), ('decide("send_email", 0, {"send_email": "human"}, 2000)', 'human')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
