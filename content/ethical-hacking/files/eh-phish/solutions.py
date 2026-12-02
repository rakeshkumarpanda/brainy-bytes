# 2.2 Phishing response: SPF, DKIM, DMARC, lookalikes, the playbook and people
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


# ================================================================== task 1: A link defanger
# Write defang(text) that replaces http with hxxp, every dot with [.] and every @ with [@].
# Why it works: Safe sharing of indicators is a daily SOC habit.

def defang(text):
    return text.replace("http", "hxxp").replace(".", "[.]").replace("@", "[@]")


# ================================================================== task 2: A DMARC record reader
# Write policy(record). A record looks like "v=DMARC1; p=reject; rua=mailto:r@x.example", made of
# tag=value parts separated by semicolons. Return the value of p, or "missing" if the record does
# not start with v=DMARC1 or has no p tag.
# Why it works: Reading DMARC records is the first step in every email security review.

def policy(record):
    parts = [p.strip() for p in record.split(";") if p.strip()]
    if not parts or parts[0] != "v=DMARC1":
        return "missing"
    tags = dict(p.split("=", 1) for p in parts[1:] if "=" in p)
    return tags.get("p", "missing")


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A link defanger", [('defang("https://a.example/x")', 'hxxps://a[.]example/x'), ('defang("bob@b.example")', 'bob[@]b[.]example'), ('defang("plain")', 'plain')]))
    results.append(check("Task 2: A DMARC record reader", [('policy("v=DMARC1; p=reject; rua=mailto:r@x.example")', 'reject'), ('policy("v=DMARC1;p=none")', 'none'), ('policy("v=spf1 -all")', 'missing'), ('policy("v=DMARC1; rua=mailto:r@x.example")', 'missing')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
