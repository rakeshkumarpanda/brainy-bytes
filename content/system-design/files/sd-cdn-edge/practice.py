# 2.3 CDNs and the edge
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


# ================================================================== task 1: Read the label like an edge server
# Write edge_ttl(header). header is the text of a Cache-Control header. Return the number of seconds
# for which a shared cache may keep the answer without asking. The rules: if private, no-store or
# no-cache is present, return 0. Otherwise s-maxage counts if it is present, then max-age. If
# neither is present, return 0. Upper and lower case and spaces around the commas do not matter.
# Hint: Turn the header into a dictionary first.

def edge_ttl(header):
    # your code here
    return -1


# ================================================================== task 2: Build a clean cache key
# Write cache_key(path, params, language, allowed). params is a list of pairs (name, value) in the
# order of the address. Keep only the names that are in the list allowed. Sort the pairs. language
# is the text that the browser sent, such as de-AT,de. Use only its first two letters in lower case,
# and use en if they are not de, fr or en. Return the text path?name=value&name=value|language.
# Without parameters leave out the question mark.
# Hint: A list of allowed names is safer than a list of forbidden ones.

def cache_key(path, params, language, allowed):
    # your code here
    return ""


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Read the label like an edge server", [("edge_ttl('public, max-age=10, s-maxage=60')", 60), ("edge_ttl('Max-Age=300')", 300), ("edge_ttl('private, max-age=600')", 0), ("edge_ttl('max-age=60, no-cache')", 0), ("edge_ttl('')", 0)]))
    results.append(check("Task 2: Build a clean cache key", [("cache_key('/shoes', [('size', '42'), ('utm', 'mail'), ('color', 'red')], 'de-AT,de', ['size', 'color'])", '/shoes?color=red&size=42|de'), ("cache_key('/shoes', [('utm', 'x')], 'EN-us', ['size'])", '/shoes|en'), ("cache_key('/', [], 'ja', [])", '/|en')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
