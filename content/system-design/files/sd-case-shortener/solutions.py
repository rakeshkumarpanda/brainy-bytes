# 8.1 URL shortener and pastebin
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Numbers to codes and back
# Write encode(n) and decode(code). The signs are the digits, then the small letters, then the
# capital letters, in this order, so LETTERS is given. encode(0) is "0", and there are no other
# leading zeros. decode returns the number, or None if the text is empty or contains a sign that is
# not in LETTERS.
# Why it works: The loop runs at least once, so that 0 becomes the text 0 and not an empty text,
# which is the usual mistake. In decode the check comes first. Without it a strange sign from a
# visitor would end in an exception, and your server would answer 500 where 404 is right.

LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(n):
    out = ""
    while True:
        n, rest = divmod(n, 62)
        out = LETTERS[rest] + out
        if n == 0:
            return out

def decode(code):
    if not code or any(c not in LETTERS for c in code):
        return None
    n = 0
    for c in code:
        n = n * 62 + LETTERS.index(c)
    return n


# ================================================================== task 2: May the browser remember it?
# Write keep(status, cache_control). Return for how many seconds a browser may reuse a redirect
# without asking: 0 if it may not, a number if there is a max-age, and None for no limit. Rules, in
# this order: a header that contains no-store or no-cache means 0. A max-age=N means N. Without
# either, 301 and 308 have no limit, and all others give 0. cache_control is a text and may be
# empty.
# Why it works: The header has the last word, and the status counts only when the header is silent.
# Many solutions look at the status first and return no limit for every 301, which fails in the
# fourth and the sixth test. The names in this header may be written with capital letters, so
# compare them in one form. For real, no limit is a simplification: a browser chooses a time of its
# own and may drop the entry earlier.

def keep(status, cache_control):
    parts = [p.strip().lower() for p in cache_control.split(",")]
    if "no-store" in parts or "no-cache" in parts:
        return 0
    for p in parts:
        if p.startswith("max-age="):
            return int(p[len("max-age="):])
    return None if status in (301, 308) else 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Numbers to codes and back", [('encode(125)', '21'), ('encode(0)', '0'), ('decode("21")', 125), ('decode(encode(6000000000)) == 6000000000', True), ('decode("a-b")', None), ('decode("")', None)]))
    results.append(check("Task 2: May the browser remember it?", [('keep(301, "")', None), ('keep(302, "")', 0), ('keep(302, "private, max-age=90")', 90), ('keep(301, "no-store")', 0), ('keep(308, "max-age=0")', 0), ('keep(301, "Public, Max-Age=60")', 60)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
