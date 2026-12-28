# 2.3 CDNs and the edge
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


# ================================================================== task 1: Read the label like an edge server
# Write edge_ttl(header). header is the text of a Cache-Control header. Return the number of seconds
# for which a shared cache may keep the answer without asking. The rules: if private, no-store or
# no-cache is present, return 0. Otherwise s-maxage counts if it is present, then max-age. If
# neither is present, return 0. Upper and lower case and spaces around the commas do not matter.
# Why it works: The third test is the important one. The age of 600 is meant for the browser of one
# person, and private keeps it off the shared shelf. A program that only searches for max-age would
# store a private page for ten minutes. Returning 0 for an empty header is stricter than the
# standard, which lets a cache choose a time itself, and for your own edge strict is the better
# habit.

def edge_ttl(header):
    words = {}
    for part in header.lower().split(","):
        name, _, value = part.strip().partition("=")
        words[name] = value
    if "private" in words or "no-store" in words or "no-cache" in words:
        return 0
    for name in ("s-maxage", "max-age"):
        if name in words:
            return int(words[name])
    return 0


# ================================================================== task 2: Build a clean cache key
# Write cache_key(path, params, language, allowed). params is a list of pairs (name, value) in the
# order of the address. Keep only the names that are in the list allowed. Sort the pairs. language
# is the text that the browser sent, such as de-AT,de. Use only its first two letters in lower case,
# and use en if they are not de, fr or en. Return the text path?name=value&name=value|language.
# Without parameters leave out the question mark.
# Why it works: With a list of allowed names a new tracking parameter is ignored by itself. With a
# list of forbidden ones it destroys the hit rate until somebody notices. But be careful: if a
# developer adds a parameter that does change the page and forgets the list, visitors get the wrong
# page. So the list belongs next to the code of the route, and the origin should not see parameters
# that are not on it.

def cache_key(path, params, language, allowed):
    kept = sorted((n, v) for n, v in params if n in allowed)
    query = "&".join(n + "=" + v for n, v in kept)
    lang = language[:2].lower()
    if lang not in ("de", "fr", "en"):
        lang = "en"
    return path + ("?" + query if query else "") + "|" + lang


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Read the label like an edge server", [("edge_ttl('public, max-age=10, s-maxage=60')", 60), ("edge_ttl('Max-Age=300')", 300), ("edge_ttl('private, max-age=600')", 0), ("edge_ttl('max-age=60, no-cache')", 0), ("edge_ttl('')", 0)]))
    results.append(check("Task 2: Build a clean cache key", [("cache_key('/shoes', [('size', '42'), ('utm', 'mail'), ('color', 'red')], 'de-AT,de', ['size', 'color'])", '/shoes?color=red&size=42|de'), ("cache_key('/shoes', [('utm', 'x')], 'EN-us', ['size'])", '/shoes|en'), ("cache_key('/', [], 'ja', [])", '/|en')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
