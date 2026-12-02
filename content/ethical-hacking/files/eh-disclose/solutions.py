# 2.1 Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure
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


# ================================================================== task 1: A security.txt checker
# Write check_txt(text) that returns a list of problems: add "no contact" if no line starts with
# Contact: and "no expires" if no line starts with Expires:. Return an empty list when both exist.
# Why it works: Two required fields, two checks.

def check_txt(text):
    lines = [l.strip() for l in text.splitlines()]
    out = []
    if not any(l.startswith("Contact:") for l in lines): out.append("no contact")
    if not any(l.startswith("Expires:") for l in lines): out.append("no expires")
    return out


# ================================================================== task 2: A duplicate finder
# Write dups(reports). Each report is (id, path). Return a dictionary mapping each duplicate id to
# the id of the first report with the same path.
# Why it works: Fast duplicate handling keeps triage queues short.

def dups(reports):
    first, out = {}, {}
    for rid, path in reports:
        if path in first:
            out[rid] = first[path]
        else:
            first[path] = rid
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A security.txt checker", [('check_txt("Contact: mailto:a@b.example\\nExpires: 2027-01-01T00:00:00Z")', []), ('check_txt("Policy: https://x.example")', ['no contact', 'no expires']), ('check_txt("Contact: mailto:a@b.example")', ['no expires'])]))
    results.append(check("Task 2: A duplicate finder", [('dups([(1, "/a"), (2, "/b"), (3, "/a")])', {3: 1}), ('dups([])', {}), ('dups([(5, "/x"), (6, "/x"), (7, "/x")])', {6: 5, 7: 5})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
