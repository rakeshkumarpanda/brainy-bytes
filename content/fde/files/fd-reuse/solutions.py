# 6.4 Build vs custom: what to productise and what to throw away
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


# ================================================================== task 1: Keep or toss
# Write keep_or_toss(customers, lifetime, hours). Reach is 2 for 3 or more customers, 1 for exactly
# 2, else 0. Lifetime is "weeks", "months" or "years", worth 0, 1 and 2. Upkeep is 2 when hours is
# more than 8, 1 when hours is 3 or more, else 0. Return "productise" for a total of 5 or more,
# "template" for 3 or 4, otherwise "throwaway".
# Why it works: A shared rule makes the whole field team sort fixes the same way.

def keep_or_toss(customers, lifetime, hours):
    reach = 2 if customers >= 3 else 1 if customers == 2 else 0
    life = {"weeks": 0, "months": 1, "years": 2}[lifetime]
    upkeep = 2 if hours > 8 else 1 if hours >= 3 else 0
    total = reach + life + upkeep
    if total >= 5:
        return "productise"
    if total >= 3:
        return "template"
    return "throwaway"


# ================================================================== task 2: Flag scripts from their headers
# Write flags(header, today). header is a string of lines like # owner: priya, with keys owner,
# customers (comma separated) and expires (a date like 2026-04-30, or never). today is a date string
# in the same form. Return a list in this order: "no owner" if owner is none, "expired" if expires
# is a date before today, "no end date" if expires is never and there is exactly one customer, and
# "product candidate" if there are 3 or more customers.
# Why it works: A register that flags itself is one the team will keep using.

def flags(header, today):
    h = {}
    for line in header.splitlines():
        if line.startswith("# ") and ":" in line:
            key, value = line[2:].split(":", 1)
            h[key.strip()] = value.strip()
    customers = [c for c in h["customers"].split(",") if c.strip()]
    out = []
    if h["owner"] == "none":
        out.append("no owner")
    if h["expires"] != "never" and h["expires"] < today:
        out.append("expired")
    if h["expires"] == "never" and len(customers) == 1:
        out.append("no end date")
    if len(customers) >= 3:
        out.append("product candidate")
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Keep or toss", [('keep_or_toss(4, "years", 10)', 'productise'), ('keep_or_toss(1, "weeks", 0)', 'throwaway'), ('keep_or_toss(2, "months", 3)', 'template'), ('keep_or_toss(1, "years", 6)', 'template'), ('keep_or_toss(3, "weeks", 8)', 'template')]))
    results.append(check("Task 2: Flag scripts from their headers", [('flags("# owner: none\\n# customers: bank\\n# expires: never", "2026-06-01")', ['no owner', 'no end date']), ('flags("# owner: priya\\n# customers: insurer\\n# expires: 2026-04-30", "2026-06-01")', ['expired']), ('flags("# owner: team\\n# customers: a, b, c\\n# expires: never", "2026-06-01")', ['product candidate']), ('flags("# owner: sam\\n# customers: a, b\\n# expires: 2027-01-01", "2026-06-01")', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
