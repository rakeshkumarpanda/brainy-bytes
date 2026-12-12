# 1.3 Security and access control
# Model solutions. Try practice.py first.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Permission filtered search
# Write visible(docs, groups, k). Each doc is a dict with title, groups (a set) and score. The
# reader belongs to groups plus all. Return the titles of the top k docs they may read, highest
# score first.
# Why it works: Filtering before ranking is the whole point.

def visible(docs, groups, k):
    mine = groups | {"all"}
    ok = [d for d in docs if d["groups"] & mine]
    return [d["title"] for d in sorted(ok, key=lambda d: -d["score"])[:k]]


# ================================================================== task 2: Redact emails
# Write redact(text) that replaces every email address with [email]. An email is one or more of
# letters, digits, dot, plus, minus or underscore, then @, then a domain with at least one dot. Use
# the re module.
# Why it works: Run redaction before chunking, embedding and logging.

import re

def redact(text):
    return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]", text)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Permission filtered search", [('visible([{"title": "a", "groups": {"hr"}, "score": 0.9}, {"title": "b", "groups": {"all"}, "score": 0.5}], set(), 2)', ['b']), ('visible([{"title": "a", "groups": {"hr"}, "score": 0.9}, {"title": "b", "groups": {"all"}, "score": 0.5}], {"hr"}, 1)', ['a']), ('visible([], {"x"}, 3)', [])]))
    results.append(check("Task 2: Redact emails", [('redact("Mail a.b@example.com now")', 'Mail [email] now'), ('redact("x@y.co and z+1@q.org")', '[email] and [email]'), ('redact("no email here")', 'no email here')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
