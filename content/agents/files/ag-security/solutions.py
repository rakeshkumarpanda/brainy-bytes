# 2.2 Securing agents
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Apply the Rule of Two
# Write rule_of_two(a, b, c, supervised). a, b and c are True or False for the three powers. Return
# "ok" if at most two are True. If all three are True, return "needs approval" when supervised is
# True, otherwise "unsafe".
# Why it works: Counting powers turns a vague worry into a clear design rule.

def rule_of_two(a, b, c, supervised):
    if a and b and c:
        return "needs approval" if supervised else "unsafe"
    return "ok"


# ================================================================== task 2: Egress allowlist
# Write allowed_host(url, allowed). Return True only if the host name of url (use
# urllib.parse.urlparse) is exactly one of the names in the set allowed.
# Why it works: Substring checks are a classic mistake that lookalike domains exploit.

from urllib.parse import urlparse

def allowed_host(url, allowed):
    return (urlparse(url).hostname or "") in allowed


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Apply the Rule of Two", [('rule_of_two(True, True, False, False)', 'ok'), ('rule_of_two(True, True, True, False)', 'unsafe'), ('rule_of_two(True, True, True, True)', 'needs approval'), ('rule_of_two(False, False, False, False)', 'ok')]))
    results.append(check("Task 2: Egress allowlist", [('allowed_host("https://api.hotels.example/book", {"api.hotels.example"})', True), ('allowed_host("https://api.hotels.example.evil.example/x", {"api.hotels.example"})', False), ('allowed_host("https://other.example/", {"api.hotels.example"})', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
