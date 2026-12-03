# 2.1 Output handling and RAG security: safe answers from safe sources
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Keep only allowed links
# Write keep_links(urls, allowed). Return the URLs whose host (use urlparse(u).hostname) is in the
# set allowed, in order.
# Why it works: Allow lists stop data leaving through links and images.

from urllib.parse import urlparse

def keep_links(urls, allowed):
    return [u for u in urls if (urlparse(u).hostname or "") in allowed]


# ================================================================== task 2: Filter documents by permission
# Write visible(docs, groups). Each doc is a dict with "id" and "groups" (a list). A doc is visible
# if it shares a group with groups, or has the group "all". Return the visible ids in order.
# Why it works: Run this before ranking, never after.

def visible(docs, groups):
    g = set(groups) | {"all"}
    return [d["id"] for d in docs if g & set(d["groups"])]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Keep only allowed links", [('keep_links(["https://a.in/x", "https://b.test/y"], {"a.in"})', ['https://a.in/x']), ('keep_links([], {"a.in"})', []), ('keep_links(["http://a.in", "https://A.in"], {"a.in"})', ['http://a.in', 'https://A.in'])]))
    results.append(check("Task 2: Filter documents by permission", [('visible([{"id": 1, "groups": ["all"]}, {"id": 2, "groups": ["hr"]}], ["staff"])', [1]), ('visible([{"id": 2, "groups": ["hr"]}], ["hr"])', [2]), ('visible([], ["x"])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
