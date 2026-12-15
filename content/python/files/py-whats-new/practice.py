# 9.1 What is new in Python: from 3.12 to 3.15
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== task 1: Escape the values of a template
# Write safe(template) that takes a Python 3.14 Template (made with a t-string) and returns a str in
# which every interpolated VALUE has &, < and > replaced by &amp;, &lt; and &gt;, while the fixed
# text parts stay as they are. Walk the template with a for loop and check each part with
# isinstance(part, Interpolation).
# Hint: Replace & first, otherwise the & of a new &lt; would be escaped again. The fixed parts (the
# <p> tags) must not be escaped.

from string.templatelib import Interpolation, Template


def safe(template):
    return "".join(str(p) for p in template)


def page(user):
    return safe(t"<p>Hi {user}</p>")


# ================================================================== task 2: Which version added it?
# Write needs(features) that takes a list of feature names and returns the smallest Python version
# (as a str like "3.14") that has all of them, using this table: "walrus": 3.8, "match": 3.10,
# "ExceptionGroup": 3.11, "tomllib": 3.11, "batched": 3.12, "type statement": 3.12, "copy.replace":
# 3.13, "t-strings": 3.14, "zstd": 3.14, "frozendict": 3.15, "lazy import": 3.15. The answer is
# never below "3.10", the oldest version this course supports, so an empty list needs "3.10".
# Compare versions as numbers, not text.
# Hint: As text, "3.9" would be bigger than "3.10". Give max a key that turns the version into a
# tuple of ints.

ADDED = {"walrus": "3.8", "match": "3.10", "ExceptionGroup": "3.11", "tomllib": "3.11", "batched": "3.12", "type statement": "3.12",
         "copy.replace": "3.13", "t-strings": "3.14", "zstd": "3.14", "frozendict": "3.15", "lazy import": "3.15"}


def needs(features):
    return max([ADDED[f] for f in features] + ["3.10"])


# ================================================================== task 3: Plan an upgrade from end of life dates
# Write plan(current, year). current is a version such as "3.11" and year is this year. Each version
# 3.n came out in 2011 + n and reaches end of life 5 years later. Return a dict with "eol" (the end
# of life year of current), "supported" (True if year < eol) and "steps" (the list of versions to
# upgrade through, one minor at a time, up to the newest version released by that year).
# Hint: Release year is 2011 + n, end of life is 5 years later. The newest version out by a year is
# n = year − 2011. List every minor version between them.

def plan(current, year):
    n = int(current.split(".")[1])
    return {"eol": 2011 + n, "supported": True, "steps": []}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Escape the values of a template", [('page("Asha")', '<p>Hi Asha</p>'), ('page("<b>Ben</b>")', '<p>Hi &lt;b&gt;Ben&lt;/b&gt;</p>'), ('page("Tom & Jerry")', '<p>Hi Tom &amp; Jerry</p>')]))
    results.append(check("Task 2: Which version added it?", [('needs(["batched", "match"])', '3.12'), ('needs([])', '3.10'), ('needs(["zstd", "tomllib", "frozendict"])', '3.15'), ('needs(["match", "copy.replace"])', '3.13'), ('needs(["walrus"])', '3.10')]))
    results.append(check("Task 3: Plan an upgrade from end of life dates", [('plan("3.11", 2026)', {'eol': 2027, 'supported': True, 'steps': ['3.12', '3.13', '3.14', '3.15']}), ('plan("3.10", 2026)', {'eol': 2026, 'supported': False, 'steps': ['3.11', '3.12', '3.13', '3.14', '3.15']}), ('plan("3.15", 2026)', {'eol': 2031, 'supported': True, 'steps': []})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
