# 6.7 Capstone: a full simulated engagement
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Forecast the monthly model cost
# Write forecast(emails_per_week, tokens_per_email, price_per_million). Use 4.3 weeks a month.
# Return the monthly cost in dollars, rounded to 2 decimal places with round().
# Why it works: The forecast goes into the model ADR, so the customer sees the bill before the
# build.

def forecast(emails_per_week, tokens_per_email, price_per_million):
    tokens = emails_per_week * 4.3 * tokens_per_email
    return round(tokens / 1_000_000 * price_per_million, 2)


# ================================================================== task 2: Decide sign off from an eval run
# Write signoff(results, bar). results is a list of dictionaries with keys "ok" and "critical", both
# True or False. Return "reject" if any critical case is not ok. Otherwise return "accept" if the
# share of ok cases is at least bar, else "more work". An empty list returns "more work".
# Why it works: A high pass rate cannot buy back a critical failure. That rule is what makes the
# eval a real gate.

def signoff(results, bar):
    if any(r["critical"] and not r["ok"] for r in results):
        return "reject"
    if not results:
        return "more work"
    rate = sum(r["ok"] for r in results) / len(results)
    return "accept" if rate >= bar else "more work"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Forecast the monthly model cost", [('forecast(2000, 3000, 2.0)', 51.6), ('forecast(1000, 1000, 1.0)', 4.3), ('forecast(0, 3000, 2.0)', 0.0), ('forecast(500, 2000, 5.0)', 21.5)]))
    results.append(check("Task 2: Decide sign off from an eval run", [('signoff([{"ok": True, "critical": True}, {"ok": True, "critical": False}], 0.9)', 'accept'), ('signoff([{"ok": False, "critical": True}, {"ok": True, "critical": False}], 0.5)', 'reject'), ('signoff([{"ok": True, "critical": False}, {"ok": False, "critical": False}], 0.9)', 'more work'), ('signoff([], 0.9)', 'more work'), ('signoff([{"ok": True, "critical": False}] * 9 + [{"ok": False, "critical": False}], 0.9)', 'accept')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
