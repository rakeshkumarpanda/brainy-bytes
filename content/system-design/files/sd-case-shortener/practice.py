# 8.1 URL shortener and pastebin
# Practice tasks. Fill in each function, then run this file.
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
# Hint: Divide by 62 and keep the rests. The last rest is the first sign.

LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(n):
    # your code here
    return ""

def decode(code):
    # your code here
    return None


# ================================================================== task 2: May the browser remember it?
# Write keep(status, cache_control). Return for how many seconds a browser may reuse a redirect
# without asking: 0 if it may not, a number if there is a max-age, and None for no limit. Rules, in
# this order: a header that contains no-store or no-cache means 0. A max-age=N means N. Without
# either, 301 and 308 have no limit, and all others give 0. cache_control is a text and may be
# empty.
# Hint: Split the header at the commas and compare in small letters.

def keep(status, cache_control):
    # your code here
    return 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Numbers to codes and back", [('encode(125)', '21'), ('encode(0)', '0'), ('decode("21")', 125), ('decode(encode(6000000000)) == 6000000000', True), ('decode("a-b")', None), ('decode("")', None)]))
    results.append(check("Task 2: May the browser remember it?", [('keep(301, "")', None), ('keep(302, "")', 0), ('keep(302, "private, max-age=90")', 90), ('keep(301, "no-store")', 0), ('keep(308, "max-age=0")', 0), ('keep(301, "Public, Max-Age=60")', 60)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
