# 2.2 Cross site scripting defence: output encoding, sanitising, CSP and Trusted Types
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Write an HTML encoder
# Write encode(text) that replaces & with &amp;, < with &lt;, > with &gt;, the double quote with
# &quot; and the single quote with &#x27;. Replace the ampersand first.
# Hint: Do the ampersand first, otherwise you would encode the ampersands of your own codes again.

def encode(text):
    # your code here
    pass


# ================================================================== task 2: CSP report triage
# Write triage(reports, limit). reports is a list of (page, source). Ignore sources starting with
# "chrome-extension" or "moz-extension". Return the sorted list of pages with at least limit reports
# whose source is "inline".
# Hint: Skip extension noise, count inline blocks per page, filter by the limit.

def triage(reports, limit):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write an HTML encoder", [('encode("Tom & Jerry")', 'Tom &amp; Jerry'), ('encode("<b>hi</b>")', '&lt;b&gt;hi&lt;/b&gt;'), ('encode("It\'s")', 'It&#x27;s'), ('encode("")', '')]))
    results.append(check("Task 2: CSP report triage", [('triage([("/a", "inline"), ("/a", "inline"), ("/b", "inline")], 2)', ['/a']), ('triage([("/a", "chrome-extension://x"), ("/a", "inline")], 2)', []), ('triage([], 1)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
